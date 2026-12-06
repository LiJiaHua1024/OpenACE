# OpenACE NVIDIA T4 真实 GPU 验收包

本目录是人工验收用紧凑试听包。所有音频均来自真实本地模型推理；真实 GPU 验收未设置 `OPENACE_CI_SYNTH_FIXTURE`。

## 一次性试听顺序（约 34 秒）

| 文件 | 内容 | 客观结果 |
|---|---|---|
| `01_svs_zh.mp3` | SoulX 中文 SVS | 4.25s peak 0.24 / -26.0 LUFS / onset 40ms / pitch 0c / ASR 7/8 |
| `02_svs_en.mp3` | SoulX 英文 SVS | 4.25s peak 0.51 / -17.6 LUFS / onset 20ms / pitch 0c / ASR 5/8 |
| `03_svs_yue.mp3` | SoulX 粤语 SVS | 4.25s peak 0.21 / -25.2 LUFS / onset 40ms / pitch 0c |
| `04_svs_mixed.mp3` | 中英混合 SVS | 4.25s peak 0.57 / -17.4 LUFS |
| `05_svc_shift.mp3` | SVC +3 semitones | 4.25s peak 0.65 / -17.6 LUFS / measured shift 295.0c |
| `06_vocal2bgm_mix.mp3` | ACE vocal2bgm 混音 | 4.00s peak 0.89 / -11.7 LUFS / TP -1.0 dBTP |
| `07_repaint_compare.mp3` | repaint 前 4 秒 + 后 4 秒 | outside corr 1.000 / inside corr 0.089；内部明确变化、外部不变 |
| `08_text2music_or_cover.mp3` | ACE text2music 歌词生成 | 4.00s peak 0.89 / -26.0 LUFS / TP -1.0 dBTP |

## X-ray 自检图

- `xray_svs_zh.png` / `xray_svs_en.png` / `xray_svs_yue.png`：频谱连续、目标/实测 F0 贴合、onset 在门禁内。
- `xray_svs_pitch_envelope.png`：音高包络/颤音自动化在实测 F0 中可见并跟随目标。

## 机器耳朵摘要

- SVS 9/9 场景通过：zh/en/yue coverage 100%，onset 20–40ms，zh/en pitch median error 0c；clip-local gap 输出 7.25s 且主动发声区内最长死寂 0.05s。
- SVC preserve/auto/+3 通过：输入/preserve 相关 -0.0225，+3 实测 295.0c。
- ACE 6/6 任务通过：全部 4.0s、无 NaN/Inf、无 clipping；repaint outside corr 1.000 / inside corr 0.089。
- Demucs 真实分离通过：vocal peak 0.234/-23.5 LUFS；accompaniment peak 0.235/-21.6 LUFS。
- Piper 真实 TTS 通过：1.96s、peak 0.891、true peak -1.0 dBTP。
- HTTP 全链通过：clip-local SVS、vocal2bgm、并行 text2music、time-selected layer/enhancer、WAV/MP4、diagnostics、clean shutdown；导出 -13.99 LUFS / -1.28 dBTP，queue观察 `['completed/completed', 'completed/running', 'running/queued']`，外部采样峰值 9.88GB。

完整结构化指标见 `report.json`；仓库级汇总见 `VERIFICATION_REPORT.md`。
