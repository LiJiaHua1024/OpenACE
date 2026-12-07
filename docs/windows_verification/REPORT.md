# OpenACE Windows 10/11 真机深度验证报告

基准：`origin/main` `d5f55a9`，唯一分支 `feat/windows-verification`（未创建任何 PR）。
宿主机：Windows Server 2022 Standard (Build 20348, NT 10.0)，PowerShell 5.1，Python 3.13.12，Node v24.22.2，FFmpeg 9.0.2 (rubberband/libass/drawtext/loudnorm 全具备)，NVIDIA Tesla T4（驱动 596.86, CUDA 13.2, 15GB VRAM）。

## 验证结论总览

| 阶段 | 内容 | 结果 |
|------|------|------|
| 0 | 环境采集 / 分支初始化 | PASS |
| 1 | 前端构建 + start.bat/start.ps1 冷热启动 | PASS（修复 2 个真缺陷） |
| 2 | 核心测试矩阵（139+ 核心 + 音频/导出批） | PASS（修复 6 类真缺陷） |
| 3 | 极端路径/中文/FFmpeg 卡拉OK/CLI/MCP stdio | PASS（抽帧亲自目检无豆腐块） |
| 4 | HTTP 服务 + 取消语义 + 浏览器 UI | PASS（中/英 UI 截图证据） |
| 5 | 真 NVIDIA GPU 全链路（无 fixture） | PASS（六种 ACE 任务+SVS+SVC+Demucs+whisper 全真） |
| 6 | 全量回归 + 证据包 | PASS（矩阵仅可视化超时一项，已修；证据包 559KB≤5MB） |

## 修复的真实 Windows 缺陷清单（全部改源码修复，非记录式甩锅）

1. **start.ps1 依赖探测在 PowerShell 5.1 下必死**：`$ErrorActionPreference="Stop"` 时，原生 stderr 经 `*> $null` 重定向会触发终止性 `NativeCommandError`，冷启动在 "Creating .venv..." 后无声退出。修复：新增 `Test-PythonCommand`，探测期间临时放宽 EAP。
2. **基础依赖缺 scipy/numba**：`openace/core/effects.py` 无条件 `import scipy.signal`/`numba`，但两者原来只在 audio/gpu extras —— 最小安装的服务器启动即 `ModuleNotFoundError`。修复：移入 base dependencies，并加 AST 守卫。
3. **FFmpeg filtergraph 撇号转义错误**：原 `ffmpeg_filter_path` 用 shell 式 `'\''` 拼接，FFmpeg 并不实现 shell quoting —— 真实含 apostrophe 路径（如 `O'Connor`）的卡拉OK/字幕导出必然失败，且错误地把 `,format=yuv420p` 吞进文件名。修复：按 FFmpeg 官方文档实现 filter option + filtergraph 两级反斜杠转义、去掉外层单引号，真机 ffmpeg 复测通过；`exporters/master.py`、`core/audio.py` 同步去掉单引号包裹。
4. **Windows 原子保存 vs 并发读者死锁**（生产级）：`MoveFileExW`/`os.replace` 在目标文件被任何句柄打开时**必然** Access Denied（即使读者授予 FILE_SHARE_DELETE），重试 8 次也穿不过密集并发读者 —— `Project.save` 在服务器并发读取下持续失败。修复：`read_text_shared`（CreateFileW FILE_SHARE_READ|WRITE|DELETE 打开，读者永不久钉文件）+ `atomic_replace` Windows 兜底（rename-aside → move-in → delete-old）+ 读者对 rename 窗口期的短暂重试。全仓 9 个模块 16 处原子状态文件读取点全部扫改。
5. **MIDI-DDSP 脚本执行不可移植**：测试与代码假设 Linux shebang/`chmod`；Windows 无 shebang 语义。修复：`_executable_command`（.py→sys.executable 包装，.bat/.cmd→cmd /c），兄弟解释器候选含 python.exe/bat/cmd/py。
6. **测试大规模 Linux 硬编码**：78 个 e2e 文件硬编码 `/home/ubuntu/.local/bin/google-chrome`、3 个文件硬编码仓库路径、多处 `Path.read_text()` 无 encoding（Windows 默认 cp1252 直接 UnicodeDecodeError）、26 个测试 `subprocess text=True` 用区域编码解码 UTF-8 JSON 输出导致中文/破折号变 `�`、路径分隔符断言写死 `/`。全部扫改为跨平台（新增 `tests/browser_utils.py` 浏览器发现）。
7. **torch 2.14+cu126 Windows 轮子在 Server 2022 上 c10.dll WinError 1114 不可用**；且 bootstrap 原来装**未钉版** torch —— 必然拉到 bleeding-edge 坏轮子。修复：钉住 ACE-Step win32 同款 `torch==2.7.1+cu128`（实测 CUDA 可用，T4 sm_75 matmul 验证通过）。
8. **SoulX 上游 pins 在 py3.13/Windows 死局**：`torch==2.2.0`（无 cp313 轮子且会砸掉 CUDA torch）、`numpy<2.0`（numpy 1.x 从无 cp313 轮子）、`transformers==4.41.2`（其 tokenizers<0.20 链无 cp313 轮子只能源码编译且 PyO3 不支持 3.13）。修复：bootstrap 在 Windows 剥离上游 torch  pins（中央供给 CUDA torch）、py3.13+ 放松 numpy/transformers pins。
9. **MSVC 源码编译依赖在 Windows Server 装不上**：editdistance/pyworld/webrtcvad 需 C 编译器；setuptools 在 server SKU 常找不到 Build Tools。修复：`_windows_msvc_env()` 显式初始化 vcvarsall 环境并注入 `DISTUTILS_USE_SDK=1` 到 pip 子进程（实测 editdistance 编译安装成功）。
10. **过时/平台盲区测试契约**：`test_flash_attention` 未考虑 Windows 无 flash-attn 轮子（SDPA/eager 是有意行为）、`test_acestep_text2music` 契约未跟上 duration 净化重构、voice_library 原子测试缺 try/finally（失败时非 daemon 线程永久挂死 pytest —— 这也是 pytest 假根因）。

## 阶段 3 实测证据（极端路径 `extreme OpenACE Test 'O'Connor'\测试工程`，全程剥掉 PYTHONUTF8/PYTHONIOENCODING）

- `create-project --title "星夜测试 'Windows'"`：标题精确往返（撇号+中文无失真）
- `batch-add-notes`/`add-note --lyric 星`：中文歌词精确往返
- export wav(864KB)/mp3(122KB)/mp4(297KB)/mid/lrc 全 rc=0；LRC 内中文歌词正确
- 卡拉OK MP4 抽帧 0.5s/1.5s **亲自目检**：`星`/`星夜测` 逐字变琥珀色进度正确、中文无豆腐块、标题 apostrophe 完好（证据 `karaoke_zh_frame_*.png`）
- MCP stdio（无 PYTHONUTF8）：initialize OK + tools/list 140 个工具，rc=0

## 阶段 4 实测证据（真 HTTP uvicorn 服务）

- `/api/health` OK；中文工程标题 `HTTP验证工程` API 往返正确
- render job 完成态 + 输出文件存在；**排队 job 经 API 取消 → canceled**；运行中 job 取消被接受（"terminating engine process"）
- 服务关闭后**零残留子进程**（taskkill /T /F 进程树语义由 test_render_cancellation 矩阵覆盖并通过）
- 浏览器 UI（系统 Edge + 真服务）中文/英文截图：钢琴卷帘中文歌词、UI 文案全部正常渲染（证据 `ui_zh.png`/`ui_en.png`）

## 阶段 5 真 GPU 实测（OPENACE_CI_SYNTH_FIXTURE 绝对未设置）

全部在 Tesla T4 真卡上完成（torch 2.7.1+cu128, `cuda.is_available()=True`）：

- **PyTorch CUDA**：matmul/初始化实测通过
- **SoulX-Singer SVS**：生产适配器全链路（VRAM 调度→参考声预处理→推理），输出 `gpu_soulx_real.mp3`（24kHz, 4.25s, RMS 0.049 非静默）
- **SoulX-Singer SVC**：输出 `gpu_soulx_svc_real.mp3`
- **ACE-Step 1.5 全部六种任务**：`text2music`/`complete(Vocal2BGM)`/`lego(instrument_layer)`/`extract`/`cover`/`repaint` 均经 OpenACE 生产适配器在 GPU 生成非静默音频，时长契约全部在容差内（详见 `gpu_report.json`，`ok=true`）
- **Demucs 人声分离**（GPU）：vocal/accompaniment 双 stem 非静默
- **faster-whisper CUDA**：tiny 模型 GPU 加载+转写通过

### 阶段 5 排查出的真根因（重要）

1. **宿主机完全没有页面文件**（`AutomaticManagedPagefile=False` 且无 pagefile.sys）→ 内存提交上限 = 物理内存。引发三种看似无关的故障：多 GB safetensors mmap 加载报 `os error 1455`、CUDA 在 11GB 空闲 VRAM 下报 OOM（WDDM 分配需要 commit）、原生代码静默崩溃（rc 139）。修复：`wmic pagefileset` 创建 24GB 页面文件（免重启生效）后全部消失。已把"页面文件检查警告"固化进 `bootstrap_models.py`（生产用户同样受益）。
2. **nemo-toolkit 2.6.1 把顶层 `tests/` 包泄进 site-packages**，遮蔽仓库测试命名空间 → pytest 收集失败。修复：仓库 `tests/__init__.py` 正则化（跨平台、对所有机器生效）。
3. ACE-Step CLI 在 stdout 为 cp1252 管道时打印 ✅ 崩溃 —— OpenACE 适配器经 `utf8_subprocess_env`（PYTHONUTF8=1）规避。
4. 该云服务 CPU 竞争下 1080p x264 编码极慢（1.2s 视频 218s 但结果正确）——可视化测试超时上调至 900s。

## 兼容性保证

所有修复均为跨平台语义：POSIX 路径行为不变（read_text_shared 在非 Windows 即普通读取；atomic_replace 仍优先真原子 os.replace）；Linux/macOS 测试契约同步保持。
