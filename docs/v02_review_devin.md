# OpenACE v0.2.0 发版前深度审查（Devin / GPU 会话）

审查基线：`origin/main` 的 `0f8dd8b`。已先通读 `KNOWN_ISSUES.md` 与 `docs/TECHNICAL_NOTES.md`；其中明确声明的上游模型限制、刻意取舍、已知 UI/音质边界不重复计入缺陷。

## 已直接修复的确定性缺陷

| 严重度 | 位置 | 根因与影响 | 修复与回归测试 |
|---|---|---|---|
| P1 | `openace/server/events.py:25` | FastAPI 普通端点在线程池执行，直接触碰事件循环拥有的 `asyncio.Queue`，跨线程 SSE 发布存在竞态/丢事件风险。 | 按订阅者所属 loop 使用 `call_soon_threadsafe` 回投；`tests/test_event_bus.py` 覆盖 worker-thread 发布与同 loop 发布。 |
| P1 | `openace/importers/ufdata.py:57` | 畸形 UFDATA 嵌套字段把标量当数组/对象，`0` 等合法 falsy 值被误当缺失，异常表现为未受控 `AttributeError/TypeError`。 | 增加结构化 schema/数值校验并保持 `None` 缺失语义；`tests/test_ufdata.py` 覆盖畸形与合法边界。 |
| P1 | `openace/importers/ustx.py:33` | 畸形 USTX  tempo/track/voice/wave 嵌套对象可触发未受控 `AttributeError`，导入端点返回 500 而非可诊断 422。 | 增加对象/数组/有限数值校验并捕获 YAML/Unicode 错误；`tests/test_interop.py` 增加畸形嵌套回归。 |
| P1 | `openace/engines/processes.py:44` | POSIX 子进程忽略 SIGTERM 后升级 SIGKILL，但未对升级路径再次 `wait()`，会留下 zombie。 | SIGKILL 后再次回收；`tests/test_render_cancellation.py` 用 `/proc` 状态验证无 zombie。 |
| P1 | `openace/core/audio.py:57` | 静音输入响度为 `-inf` 时增益为 `inf`，`0 * inf` 产生 NaN；非有限输入也可能继续流入混音。 | 静音/空输入有限直通，NaN/Inf 明确拒绝，非有限增益防御；`tests/test_audio_resampling.py` 回归。 |
| P1 | `openace/server/render_service.py:609`、`:642` | 取消端点在线程池、FIFO worker 在事件循环；取消 token 创建与 queued→running 状态切换不是同一临界区，可能出现两个 token 或已取消任务又被置为 running。 | 以 `RLock` 保护 token/job 状态迁移，先原子 claim 再执行；确定性并发回归测试通过。 |
| P1 | `openace/server/render_service.py:574`、`:1001` | 取消端点线程池持久化 jobs.json 时会直接遍历 `self.jobs`，事件循环同时创建/插入新 job 可能触发 dict resize 竞态，取消请求 500；虽然原子写避免半截文件，但取消可用性受损。 | 插入与持久化快照共用 `RLock`，序列化前稳定快照；`tests/test_render_cancellation.py` 增加确定性并发回归。 |
| P1 | `openace/server/app.py:3733` | REST MP4 导出复用同名标题的旧 WAV，项目编辑后会把过期主混音烧入视频；CLI/MCP 则总是重新渲染，契约漂移。 | REST 与 CLI/MCP 一致地在每请求临时目录重渲染当前 master；`tests/test_video_export.py` 验证不使用陈旧缓存。 |
| P1 | `openace/cli.py`、`openace/mcp_server.py`、`openace/core/service_discovery.py:89` | CLI/MCP loopback 通知/取消硬编码 `127.0.0.1:8787`，而服务端和启动脚本支持 `OPENACE_PORT`；自定义端口时 REST 联动失效。 | 统一通过 `OPENACE_PORT` 解析 loopback 地址；服务端用命令行 `--port` 启动时还会写入按数据目录隔离且带存活 PID 防护的 runtime discovery 文件，供 CLI/MCP 兄弟进程发现；`tests/test_service_discovery.py` 验证显式端口、命令行端口发现和 CLI/MCP 请求。 |
| P1 | `openace/engines/acestep.py:40`、`:287` | ACE-Step VRAM 预约仍为 4 GB 占位；真 T4 `complete/vocal2bgm` 进程实测峰值 10366 MiB，跨进程协作时会严重过度承诺显存。 | 调整为 10.5 GB 物理测量储备；`tests/test_acestep_hardware_adapter.py` 验证调度预约值。 |
| P1 | `openace/importers/musicxml.py:91`、`openace/server/app.py:3559`、`:3576`、`:3595` | 压缩 MusicXML container 指向缺失 rootfile 时泄漏 `KeyError`；项目级 MIDI/MusicXML/USTX 导入端点未统一把畸形输入解析错误转为 422，随机/截断文件会触发 500。 | rootfile 缺失转成受控 `RuntimeError`；项目级导入端点与拖放导入一致返回 422；`tests/test_musicxml_import.py` 覆盖缺失 rootfile、截断 MIDI、坏 USTX zip。 |
| P1 | `openace/engines/soulx.py:657-665` | 上游 SoulX 预处理会在输入音频旁盲写 `.json` sidecar；OpenACE 直接传内置/用户参考声路径，导致仓库资源目录或用户素材目录被缓存文件污染，只读安装目录还可能写失败。 | 预处理和缓存键仍以原始音频内容为准，但先把参考声复制进临时工作目录再调用上游；`tests/test_soulx_cli_contract.py` 验证源目录无 sidecar。 |

### 浏览器复测后的修正：Arrangement `AudioContext` 项改列为防御性 hardening

初审曾把 `frontend/src/components/ArrangementView.tsx` 的波形解码 `AudioContext` 未在卸载时关闭列为 P1。后续真实浏览器 E2E 复核确认：当前 UI 中 `ArrangementView` 在加载项目后无条件常驻挂载，项目切换/删除/编辑器切换均不会回到 `project == null`，因此不存在用户可达的“反复进入/离开 Arrangement 页面”卸载路径；该项不是当前已触发的 P1。`closeAudioContextRef()` 与 `frontend/scripts/test-arrangement-audio-context-cleanup.mjs` 仍作为低风险防御性清理保留，但不计入上表 12 项确定性 P1。是否引入真正的“关闭项目/卸载 workspace”边界见下方第 10 项。

## 留待共同决策 / 不建议在本分支强行大改

### 1. 项目整图读-改-写缺乏版本/事务边界

- 位置：`openace/core/project_store.py:50`、`openace/server/app.py:1047`
- 根因：`ProjectStore.save()` 对完整项目 JSON 做原子替换，但加载、修改、保存之间没有 per-project 锁或版本 CAS。`merge_unacknowledged_render_outputs()` 只缓解渲染输出回写，不覆盖一般编辑。
- 触发条件：浏览器、CLI、MCP、后台渲染完成回调或多窗口几乎同时修改同一项目。
- 真实影响：不会产生半截 JSON，但可能发生后写者静默覆盖先写者的音符、轨道、媒体或组织结构（lost update）。
- 可选方案：A. per-project `RLock` 覆盖 REST/CLI/MCP 所有 mutation；B. `updated_at`/ETag 乐观锁并让前端处理 409；C. 继续拆成原子操作端点，减少整图 `PUT`。这涉及 API/并发模型取舍，建议单独设计。

### 2. REST 导出文件按标题命名，存在同名项目/并发导出覆盖

- 位置：`openace/server/app.py:3683-3785`
- 根因：输出路径只由 `project.title` 派生，不包含 project id 或请求唯一性；多数格式直接写共享 `EXPORTS` 目标。
- 触发条件：两个同名项目先后/并发导出，或同一项目并发导出同一格式。
- 真实影响：后一个导出覆盖前一个；并发 ffmpeg/zip 写入还可能返回截断或混用的文件。本次已修复 MP4 使用旧 WAV 的确定性 bug，但未重构所有最终输出命名。
- 可选方案：A. 文件名追加短 project id；B. 每请求临时目录完成后原子 rename；C. 导出去重/任务化并返回任务句柄。涉及用户可见文件命名和 API 兼容，需拍板。

### 3. 本地导入/上传缺乏统一资源配额

- 位置：`openace/server/app.py:3028`、`openace/server/app.py:3595`、`openace/importers/musicxml.py:74`
- 根因：媒体上传直接流式落盘但没有大小上限；USTX zip 防穿越/ symlink 已具备，但没有成员数量、压缩比、解压总量上限；`.mxl` 直接 `archive.read()` 入内存，也无显式 zip-bomb 防护。
- 触发条件：误选超大文件，或导入恶意/损坏 zip/mxl。
- 真实影响：本地磁盘或内存耗尽，服务进程被拖垮；这是本地单用户场景下的可用性/健壮性问题，不是远程网络服务模型。
- 可选方案：A. 全局 `OPENACE_MAX_UPLOAD_BYTES` 与 zip 成员/总解压配额；B. 对 MusicXML/USTX 分格式独立限额；C. 明确文档化本地可信输入模型。配额默认值需要产品决策。

### 4. USTX wave part 可引用包外/绝对路径音频

- 位置：`openace/importers/ustx.py:158`、`openace/importers/ustx.py:257`
- 根因：`_resolve_wave_path()` 保留绝对路径，并把相对路径解析到 `.ustx` 所在目录；这可能是有意的 OpenUtau 工程兼容行为。
- 触发条件：导入引用工程目录外音频的 USTX。
- 真实影响：项目会依赖用户机器上任意路径的音频；若该工程后续被分享/导出，可能暴露用户本无意放入包内的本地音频。另一方面，禁止它会破坏真实 OpenUtau 工程。
- 可选方案：A. 保持兼容但在 UI/API 导入结果中显式列出外部依赖；B. zip 包导入默认限制包内，单文件 USTX 允许外部路径；C. 增加用户确认/严格模式开关。属于兼容性与安全边界取舍。

### 5. ffmpeg 调用普遍没有按媒体时长伸缩的超时/取消模型

- 位置：例：`openace/exporters/master.py:80`、`:132`、`:762`、`:1111`，`openace/exporters/video.py:55`、`:263`
- 根因：多数导出/测量用 `subprocess.run(...)` 阻塞执行且无 timeout；输入文件损坏、ffmpeg 卡死或超长媒体会永久占用 endpoint worker。
- 触发条件：异常媒体、ffmpeg 滤镜死循环、超长导出或存储阻塞。
- 真实影响：线程池 worker 被占满后服务不可用；无法通过 render cancellation 取消这些非排队导出。
- 可选方案：A. 根据输入时长设置 `base + duration * factor` 超时；B. 将重导出纳入 render-job/cancellation 框架；C. 只对测量类短任务加保守超时。需要避免误杀合法长视频导出，因此不在本分支硬编码固定短超时。

### 6. faster-whisper CUDA 模型常驻在 VRAMManager 之外

- 位置：`openace/importers/audio.py:144-152`、`:172-175`
- 根因：`_whisper_model()` 用 `lru_cache` 在 API/CLI 进程内长期缓存模型，默认 `OPENACE_WHISPER_DEVICE=auto` 在 NVIDIA 机器上会占 CUDA 显存；该内存不参与 `VRAMManager` 的 SoulX/ACE-Step 串行预算。
- 触发条件：先执行音频导入/Vocal to MIDI ASR，再运行 ACE-Step/SoulX 大模型；本次真 T4 验证中 medium ASR 进程在转写完成后仍常驻约 2036 MiB。
- 真实影响：12 GB 级显卡上，ASR 常驻 2 GB 与 ACE-Step 实测约 10 GB 峰值叠加后接近或超过可用显存，可能造成本可避免的 OOM；这也削弱了文档中“大模型家族串行调度”的实际保证。
- 可选方案：A. 把 Whisper 也纳入统一 VRAM 预算/生命周期；B. 将 ASR 放入独立子进程，退出后由 OS 真正释放 CUDA 上下文；C. 默认 CPU 并保留显式 CUDA  opt-in；D. 至少文档化 `OPENACE_WHISPER_DEVICE=cpu` 的 12 GB 推荐配置。涉及性能与架构取舍，未在本分支硬改。

### 7. 全局 Space 播放快捷键与原生按钮激活语义冲突

- 位置：`frontend/src/App.tsx:3235`
- 根因：除 input/textarea/select 外全局拦截 Space；当焦点在 button 或自定义控件上时，浏览器原生的“按 Space 激活按钮”被 `preventDefault()` 覆盖。
- 触发条件：键盘用户 Tab 到按钮后按 Space。
- 真实影响：可访问性受损，按钮无法按预期激活；但也可能是有意的 DAW 式全局走带控制。
- 可选方案：A. 焦点在 `button/[role=button]` 时不拦截；B. 提供“全局走带快捷键”设置；C. 保持现状并文档化。涉及交互设计，需产品拍板。

### 8. 启动脚本的 partial-venv 探测过窄

- 位置：`start.sh:5-21`、`start.bat:23-37`
- 根因：只以 `import fastapi` 判断 `.venv` 是否完整；依赖安装中断时可能 fastapi 已存在但 OpenACE console script/其余依赖缺失。`frontend/dist` 存在也不保证与当前源码同步。
- 触发条件：首次安装中断、用户手工破坏 venv、拉取代码后未重建前端。
- 真实影响：脚本越过 reinstall/build 后直接启动失败或运行陈旧 UI。
- 可选方案：A. 用 `python -m openace...`/关键依赖探针替代单依赖探测；B. 记录安装/构建 stamp；C. 提供 `--reinstall/--rebuild` 显式修复路径。属于发布/运维策略取舍。

### 9. 服务进程崩溃时 GPU 子进程与跨进程 VRAM 锁生命周期不完全绑定

- 位置：`openace/engines/vram.py:150-170`、`openace/engines/processes.py:91-94`
- 根因：VRAM 跨进程文件锁由 OpenACE 父进程持有，而引擎 subprocess 用 `start_new_session=True` 独立会话启动；父进程崩溃/被 SIGKILL 后锁立即释放，但引擎子进程可能仍在占用显存继续运行。
- 触发条件：OpenACE 服务在大模型推理期间崩溃或被强制终止，随后另一个 OpenACE 实例立即启动渲染。
- 真实影响：`available_gb()` 的实际显存查询通常会让新任务等待或失败，但孤儿进程在显存尚未爬到峰值时仍可能让另一个大模型启动，破坏“SoulX/ACE-Step 不共存”的强保证；孤儿也会占用显存直到自行结束。
- 可选方案：A. 让引擎子进程自身持有/继承续期 VRAM 锁；B. POSIX 使用 parent-death-signal 或 supervisor watchdog，Windows 使用 Job Object 绑定父子生命周期；C. 启动前扫描并显式回收已知 OpenACE 引擎孤儿进程。涉及跨平台生命周期设计，不建议在发版分支硬改。

### 10. Arrangement workspace 没有用户级关闭/卸载边界

- 位置：`frontend/src/App.tsx:3383-3385`、`:3575`、`:1246-1288`、`:1321-1346`
- 根因：`ArrangementView` 在加载项目后无条件渲染；没有 react-router 或编辑器 tab 条件挂载。项目打开、创建、删除和切换都直接替换当前 project 对象，不回到 `project == null`。
- 触发条件：用户在同一 Web 会话中反复切换/删除/创建项目。
- 真实影响：Arrangement 的波形解码 `AudioContext` 实际按“每个 Web 会话一个常驻 workspace”生命周期存在；这本身可成立，但浏览器端无法通过真实用户导航验证组件卸载清理，也没有显式关闭项目来释放 Arrangement 级资源。
- 可选方案：A. 接受常驻 workspace 作为明确设计并把共享上下文上移为 app-scoped 所有权；B. 增加“关闭项目/返回启动页”的真实导航边界；C. 若未来引入多 workspace/tab，再统一设计资源所有权。属于交互与资源生命周期架构取舍。

### 11. 播放输出时钟 stall watchdog 对慢速音频设备可能误触发

- 位置：`frontend/src/App.tsx:2984-3009`
- 根因：播放时钟超过 750 ms 未推进即判定输出卡死，关闭/重建输出链并在 400 ms 后自动重试。Devin Chrome for Testing + PulseAudio null sink 冷启动可超过该窗口；当已有独立 oscillator 正在输出时，同一播放路径不再重建且 120 BPM 走带准确。
- 触发条件：冷启动较慢的音频设备/虚拟声卡/蓝牙输出，首次按下播放。
- 真实影响：多数情况下自动恢复最终能播放，但会产生一次不必要的中断、输出重建和用户可见警告；这不是 Arrangement 解码或本次清理回归，但会干扰真实用户与自动化测试对“播放是否顺滑”的判断。
- 可选方案：A. 把阈值提升到约 1.5–2.5 s 并只在时钟曾推进后失速时触发；B. 冷启动宽限期与运行中失速使用不同阈值；C. 保持现状，先收集真实硬件数据。涉及播放可靠性调参，不宜仅凭虚拟 null-sink 环境硬改。

## 已核查但未列为新缺陷的边界

- SoulX `score/melody` 解析、`vocal-clip-v4` 指纹、clip-local consonant pre-roll、FluidSynth close、Demucs subprocess 取消、USTX zip 路径穿越、ffmpeg 中文字幕路径转义、Undo/SSE 本地编辑抑制窗口均有现有测试或明确实现防线；未发现可干净复现的确定性 P0/P1。
- SVP/VPR 在当前仓库为导出方向，无对应导入入口，因此不存在同类畸形导入面。
- `KNOWN_ISSUES.md`/`TECHNICAL_NOTES.md` 已声明的 ACE-Step 上游音质、长时上下文、双语/粤语成熟度、UI 播放近似和计量验证边界未重复报告。
