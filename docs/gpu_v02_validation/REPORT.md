# OpenACE v0.2.0 真 NVIDIA T4 GPU 验收矩阵报告

- GPU：`Tesla T4`，显存 `15360 MiB`，驱动 `580.196.07`
- 结论：`PASS`
- 全程未设置 `OPENACE_CI_SYNTH_FIXTURE`；所有音频均由物理 GPU 上的真实 SoulX/ACE-Step 推理产生。
- 所有 `_192k.mp3` 证据文件在封装后强制 ffprobe 复验为 48 kHz stereo / 192 kbps；客观 DSP/F0 指标仍直接来自原始 WAV。

## 多语种 `--control score` 干声样本

| 语种 | resolved mode | 时长(s) | F0 median(cents) | ASR hit rate | 试听 | 结果 |
|---|---|---:|---:|---:|---|---|
| en | score | 13.375 | 20.0 | 1.0 | `en_score_dry_192k.mp3` | PASS |
| yue | score | 13.9452 | 10.0 | 0.9 | `yue_score_dry_192k.mp3` | PASS |
| mixed | score | 12.85 | 10.0 | 0.8 | `mixed_score_dry_192k.mp3` | PASS |

## ACE-Step 物理卡链路

| 链路 | 时长/范围 | 边界或时长指标 | 试听 | 结果 |
|---|---|---:|---|---|
| repaint | [5.0, 10.0] | worst step 0.037552, duration delta 0.0s | `repaint_before_192k.mp3` / `repaint_after_192k.mp3` | PASS |
| lego strings | [3.0, 15.0] | layer duration 12.0s | `lego_before_total_mix_192k.mp3` / `lego_total_mix_192k.mp3`, layer `lego_strings_layer_192k.mp3` | PASS |
| music enhancer | [2.0, 14.0] | duration delta 0.0s, TP -1.0dBTP | `music_enhance_before_192k.mp3` / `music_enhance_after_192k.mp3` | PASS |

## 客观数据与排障入口

- `report.json`：完整机器可读指标、job id、ASR transcript、DSP/响度数据与失败列表。
- 干声样本：`en_score_dry_192k.mp3`、`yue_score_dry_192k.mp3`、`mixed_score_dry_192k.mp3`。
- ACE-Step 对比样本：`repaint_before/after`、`lego_before_total_mix/lego_total_mix`（另附独立 `lego_strings_layer`）、`music_enhance_before/after`。
