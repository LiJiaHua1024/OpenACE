# OpenACE Studio Demo 真实 GPU 自然演唱验收报告

- GPU：`Tesla T4`，总显存 `15360 MiB`，驱动 `596.86`
- 工程时长/主混音时长：`77.9901` s
- 结论：`PASS`
- 本演示全程未设置 `OPENACE_CI_SYNTH_FIXTURE`；F 大调流行抒情编曲走默认 `--control score` 自然人声路线（关闭 Unison 与房间双混响），搭配 EQ/De-Esser/压缩/Hall 轻混响、24k→48k 多相抗混叠重采样及 clip-local 首字 pre-roll 保护。
- ACE-Step 伴奏 prompt 显式要求柔和圆润刷鼓攻击，并避免在四小节段落边界产生硬重拍军鼓/镲片瞬态，防止把自然伴奏边界误判为 clip 接缝爆音。

## 核心客观门禁

| 项目 | 实测 | 门禁 | 结果 |
|---|---:|---:|---|
| Integrated loudness | -14.03 LUFS | -14.0 ± 0.3 | PASS |
| True peak | -1.10 dBTP | < -1.0 | PASS |
| F0 median error | 20.0 cents | <= 45 | PASS |
| ASR intelligibility | 0.973 | >= 0.50 | PASS |
| Clip boundary seams | 0.150831 | < 0.22 | PASS |
| MP4 duration delta | 0.0099 s | <= 0.08 | PASS |

## 音质专项诊断（Score Control + Pre-roll + 抗混叠高频能量）

```json
{
  "soulx_control_modes": {
    "Verse 1A": "score",
    "Verse 1B": "score",
    "Pre-Chorus": "score",
    "Chorus 1": "score",
    "Chorus 2": "score",
    "Outro": "score"
  },
  "clip_preroll_seconds": {
    "Verse 1A": 0.1,
    "Verse 1B": 0.1,
    "Pre-Chorus": 0.1,
    "Chorus 1": 0.1,
    "Chorus 2": 0.1,
    "Outro": 0.1
  },
  "clip_onset_rms_db": {
    "Verse 1A": -28.38,
    "Verse 1B": -27.98,
    "Pre-Chorus": -29.62,
    "Chorus 1": -26.61,
    "Chorus 2": -21.6,
    "Outro": -24.45
  },
  "vocal_12_20khz_ratio": {
    "vocal_upsampled_48k": {
      "sample_rate": 48000.0,
      "ratio_6_12khz": 0.005109,
      "ratio_12_20khz": 6e-06
    },
    "master_48k": {
      "sample_rate": 48000.0,
      "ratio_6_12khz": 0.004567,
      "ratio_12_20khz": 0.003971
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
