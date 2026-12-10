# OpenACE Studio Demo 真实 GPU 纯净试听验收报告

- GPU：`Tesla T4`，总显存 `15360 MiB`，驱动 `580.196.07`
- 工程时长/主混音时长：`74.5542` s
- 结论：`PASS`
- 本演示全程未设置 `OPENACE_CI_SYNTH_FIXTURE`；关闭主歌 Unison 与多余伴奏叠轨，专门验证 24k→48k 多相抗混叠重采样、clip-local 首字 pre-roll 保护及自然呼吸混音。

## 核心客观门禁

| 项目 | 实测 | 门禁 | 结果 |
|---|---:|---:|---|
| Integrated loudness | -14.04 LUFS | -14.0 ± 0.3 | PASS |
| True peak | -1.10 dBTP | < -1.0 | PASS |
| F0 median error | 4.5 cents | <= 45 | PASS |
| ASR intelligibility | 0.639 | >= 0.50 | PASS |
| Clip boundary seams | 0.036008 | < 0.22 | PASS |
| MP4 duration delta | 0.0128 s | <= 0.08 | PASS |

## 音质专项诊断（Pre-roll + 抗混叠高频能量）

```json
{
  "clip_preroll_seconds": {
    "Demo vocal section 1": 0.1,
    "Demo vocal section 2": 0.1,
    "Demo vocal section 3": 0.1
  },
  "clip_onset_rms_db": {
    "Demo vocal section 1": -29.01,
    "Demo vocal section 2": -30.5,
    "Demo vocal section 3": -21.42
  },
  "vocal_12_20khz_ratio": {
    "vocal_upsampled_48k": {
      "sample_rate": 48000.0,
      "ratio_6_12khz": 0.002913,
      "ratio_12_20khz": 2e-06
    },
    "master_48k": {
      "sample_rate": 48000.0,
      "ratio_6_12khz": 0.001598,
      "ratio_12_20khz": 9.3e-05
    }
  }
}
```

## 证据文件索引

- `report.json`：完整机器可读指标与 job 信息。
- `studio_demo_master_192k.mp3`：纯净独唱版完整主混音（192 kbps）。
- `studio_demo_vocal_dry_192k.mp3`：SoulX 原始人声干声轨直接导出试听（未经伴奏混合与 Demucs 分离）。
- `studio_demo_bgm_192k.mp3`：ACE-Step `vocal2bgm` 纯伴奏轨（192 kbps）。
- `studio_demo_spectrogram.png`：主混音频谱图（用于核查 `12–20 kHz` 镜像抑制）。
- `studio_demo_vocal_xray.png`：人声 F0 与音素对齐诊断。
- `studio_demo_karaoke_*.png`：1080p 卡拉 OK MP4 关键帧截图。
