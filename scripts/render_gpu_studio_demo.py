#!/usr/bin/env python3
"""Musicality-first real-GPU studio demo renderer for OpenACE.

Demonstrates pure solo singing quality with clip-local consonant pre-roll protection,
polyphase 24k->48k export resampling, clean breath donor selection, and cohesive
ACE-Step Vocal2BGM accompaniment without stacking conflicting backing instruments.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
# Editable installs can place ROOT after site-packages, where nemo_toolkit's
# top-level "scripts" package would otherwise shadow this repository package.
sys.path.insert(0, str(ROOT))

from openace.core.audio import read_audio, resample_audio  # noqa: E402
from openace.core.diagnostics import (  # noqa: E402
    extract_f0,
    rendered_vocal_acoustic_metrics,
    write_acoustic_metrics,
    write_diagnostic,
)
from openace.core.models import (  # noqa: E402
    Breath,
    EffectInstance,
    EnvelopePoint,
    Note,
    Project,
    ReverbSettings,
    TempoPoint,
    Track,
    TrackType,
    Vibrato,
    VocalClip,
)
from openace.importers.audio import transcribe_lyric_words  # noqa: E402
from scripts import verify_gpu_longform as longform  # noqa: E402

PPQ = 480
BAR = PPQ * 4
INTRO_BARS = 1
CLIP_BARS = 8
CLIP_TICKS = BAR * CLIP_BARS
SONG_END_TICKS = BAR * (INTRO_BARS + CLIP_BARS * 3)
REFERENCE_ZH = ROOT / "external/SoulX-Singer/example/audio/zh_prompt.mp3"
DOCS_OUT = ROOT / "docs" / "gpu_studio_demo"
WORK_OUT = ROOT / "artifacts" / "gpu_studio_demo_work"

D_VERSE = (480, 480, 480, 480, 480, 480, 720)
D_CHORUS = (480, 480, 480, 480, 480, 360, 840)
D_BREATHE = (480, 480, 480, 480, 480, 360, 600)
D_FINAL = (480, 480, 480, 480, 480, 360, 840)

STUDIO_DEMO_PHRASES: list[tuple[str, tuple[int, ...], tuple[int, ...]]] = [
    ("夜色轻落满窗台", (60, 62, 64, 67, 64, 62, 62), D_VERSE),
    ("微光照沉默人海", (64, 67, 69, 67, 64, 62, 64), D_VERSE),
    ("心事折成小纸船", (65, 67, 69, 67, 65, 64, 64), D_VERSE),
    ("晚风吹江岸漂来", (62, 64, 65, 64, 62, 62, 67), D_BREATHE),
    ("星光落无声肩头", (67, 69, 72, 69, 67, 64, 67), D_CHORUS),
    ("把梦唱成这暖流", (69, 72, 74, 72, 69, 67, 67), D_CHORUS),
    ("就算黑夜太难走", (65, 67, 69, 72, 69, 67, 64), D_CHORUS),
    ("这歌陪你到最后", (62, 64, 65, 67, 64, 62, 62), D_BREATHE),
    ("穿云越海仍炙热", (69, 67, 65, 69, 67, 64, 67), D_VERSE),
    ("你的名字多清澈", (64, 67, 71, 69, 67, 67, 69), D_VERSE),
    ("星辰为你而闪烁", (69, 72, 74, 72, 69, 67, 67), D_CHORUS),
    ("微光终照亮银河", (64, 67, 65, 64, 62, 62, 60), D_FINAL),
]
DEMO_LYRIC_PHRASES = [phrase for phrase, _, _ in STUDIO_DEMO_PHRASES]
DEMO_LYRICS = "".join(DEMO_LYRIC_PHRASES)


def _make_demo_note(start: int, duration: int, pitch: int, lyric: str, index: int) -> Note:
    kwargs: dict[str, Any] = {}
    if duration >= 720:
        kwargs["vibrato"] = Vibrato(
            start_ratio=0.34,
            depth_cents=20.0 + (index % 3) * 3.0,
            frequency_hz=4.8 + (index % 2) * 0.4,
            attack_ratio=0.25,
            release_ratio=0.20,
        )
    return Note(start_ticks=start, duration_ticks=duration, pitch=pitch, lyric=lyric, **kwargs)


def build_studio_demo_project(project_id: str) -> Project:
    """Create a pure solo-vocal Mandarin ballad demo with generous syllable pacing."""
    vocal_start = BAR * INTRO_BARS
    clip2_start = vocal_start + CLIP_TICKS
    clip3_start = vocal_start + CLIP_TICKS * 2
    project = Project(
        id=project_id,
        title="OpenACE Studio Demo：星河归途（纯净人声版）",
        bpm=82.0,
        tempo_map=[
            TempoPoint(ticks=0, bpm=82.0),
            TempoPoint(ticks=clip2_start, bpm=84.0),
            TempoPoint(ticks=clip3_start + BAR * 6, bpm=76.0),
        ],
        room_size="choir_16",
        metadata={
            "karaoke_style": {
                "background_theme": "midnight",
                "background_effect": "aurora",
                "background_motion": True,
                "visualizer": "spectrum",
                "visualizer_position": "bottom",
                "visualizer_height": 150,
                "visualizer_opacity": 0.58,
                "font_size": 68,
                "lyric_position": "bottom",
            }
        },
    )
    vocal = Track(
        name="SoulX 纯净独唱",
        type=TrackType.VOCAL,
        language="zh",
        reference_voice_path=str(REFERENCE_ZH),
        unison_enabled=False,
        volume=0.95,
        room_x=0.0,
        room_distance=0.16,
        effects=[EffectInstance(type="little_reverb", little_reverb=ReverbSettings(preset="hall", wet_percent=14.0))],
    )
    phrase_len = BAR * 2
    note_index = 0
    for phrase_idx, (phrase, pitches, durations) in enumerate(STUDIO_DEMO_PHRASES):
        cursor = vocal_start + phrase_idx * phrase_len
        for ch, pitch, dur in zip(phrase, pitches, durations, strict=True):
            vocal.notes.append(_make_demo_note(cursor, dur, pitch, ch, note_index))
            cursor += dur
            note_index += 1
    for clip_index in range(3):
        start = vocal_start + clip_index * CLIP_TICKS
        clip = VocalClip(name=f"Demo vocal section {clip_index + 1}", start_ticks=start, duration_ticks=CLIP_TICKS)
        vocal.vocal_clips.append(clip)
        for note in vocal.notes:
            if start <= note.start_ticks < start + CLIP_TICKS:
                note.clip_id = clip.id
    for phrase_idx in (2, 4, 6, 8, 10):
        phrase_start = vocal_start + phrase_idx * phrase_len
        breath_start = phrase_start - (320 if phrase_idx in (4, 8) else 220)
        vocal.breaths.append(Breath(start_ticks=breath_start, duration_ticks=180, intensity=0.55, timbre="soft"))
    vocal.automation.pitch_cents = [
        EnvelopePoint(ticks=0, value=0.0),
        EnvelopePoint(ticks=clip2_start + BAR * 2, value=6.0),
        EnvelopePoint(ticks=clip3_start, value=0.0),
        EnvelopePoint(ticks=clip3_start + BAR * 4, value=8.0),
        EnvelopePoint(ticks=SONG_END_TICKS, value=0.0),
    ]
    project.tracks.append(vocal)
    return project


def balance_studio_demo_mix(project: Project, bgm_job_id: str) -> Project:
    """Balance the single vocal2bgm backing track without any conflicting extra stems."""
    for track in project.tracks:
        if track.created_by_job_id == bgm_job_id or any(clip.created_by_job_id == bgm_job_id for clip in track.clips):
            track.volume = 0.52
            track.mute = False
    project.touch()
    return project


def asr_studio_demo(path: Path) -> dict[str, Any]:
    expected = sorted(set(DEMO_LYRICS))
    os.environ.setdefault("OPENACE_WHISPER_MODEL", "medium")
    model_name = os.environ["OPENACE_WHISPER_MODEL"]
    try:
        words, detected = transcribe_lyric_words(path, "zh")
        transcript = "".join(str(word.get("text", word.get("word", ""))) for word in words).replace(" ", "")
        hits = sum(1 for token in expected if token in transcript)
        score = hits / len(expected)
        return {
            "ok": score >= 0.5,
            "score": round(score, 3),
            "hits": hits,
            "total": len(expected),
            "transcript": transcript,
            "detected_language": detected,
            "model": model_name,
            "threshold": 0.5,
        }
    except Exception as exc:
        return {"ok": False, "error": repr(exc), "model": model_name, "threshold": 0.5}


def hf_band_ratios(path: Path, *, target_sr: int | None = None) -> dict[str, float]:
    data, sr = read_audio(path)
    if target_sr is not None and sr != target_sr:
        data = resample_audio(data, sr, target_sr)
        sr = target_sr
    samples = data.mean(axis=1) if data.ndim > 1 else data
    if not len(samples):
        return {"sample_rate": float(sr), "ratio_6_12khz": 0.0, "ratio_12_20khz": 0.0}
    spec = np.abs(np.fft.rfft(samples)) ** 2
    freqs = np.fft.rfftfreq(len(samples), 1.0 / sr)
    total = float(spec.sum()) + 1e-12
    e_6_12 = float(spec[(freqs >= 6000.0) & (freqs < 12000.0)].sum()) / total
    e_12_20 = float(spec[(freqs >= 12000.0) & (freqs <= 20000.0)].sum()) / total
    return {
        "sample_rate": float(sr),
        "ratio_6_12khz": round(e_6_12, 6),
        "ratio_12_20khz": round(e_12_20, 6),
    }


def run_studio_demo_chain(base: str, work: Path) -> dict[str, Any]:
    project_id = longform.create_project(base, "OpenACE Studio Demo：星河归途（纯净人声版）")
    project = build_studio_demo_project(project_id)
    longform.put_project(base, project)
    vocal_track = project.tracks[0]
    vocal_start = BAR * INTRO_BARS
    clip2_start = vocal_start + CLIP_TICKS
    clip3_start = vocal_start + CLIP_TICKS * 2
    result: dict[str, Any] = {
        "project_id": project_id,
        "jobs": {},
        "timeline": {
            "clip1_start_s": round(project.ticks_to_seconds(vocal_start), 3),
            "clip2_start_s": round(project.ticks_to_seconds(clip2_start), 3),
            "clip3_start_s": round(project.ticks_to_seconds(clip3_start), 3),
            "phrase1_frame_s": round(project.ticks_to_seconds(vocal_start + 1200), 2),
            "chorus_frame_s": round(project.ticks_to_seconds(clip2_start + 1200), 2),
            "final_chorus_frame_s": round(project.ticks_to_seconds(clip3_start + BAR * 2 + 1200), 2),
        },
    }

    vocal_job = longform.submit_and_wait(base, project_id, "vocal", {"track_id": vocal_track.id}, "Studio Demo SoulX solo SVS", 10800)
    result["jobs"]["svs"] = vocal_job
    current = longform.fetch_project(base, project_id)
    vocal_state = next(track for track in current["tracks"] if track["id"] == vocal_track.id)
    vocal_render = vocal_state.get("render_path") or vocal_job.get("output_path")
    if not vocal_render or not Path(vocal_render).exists():
        raise RuntimeError("studio demo vocal render missing")
    result["vocal_render_path"] = vocal_render
    result["vocal_render_mode"] = vocal_state.get("vocal_render_mode")

    bgm_job = longform.submit_and_wait(
        base,
        project_id,
        "vocal2bgm",
        {
            "track_id": vocal_track.id,
            "caption": "warm intimate mandarin pop ballad studio backing, acoustic grand piano chords, soft acoustic guitar arpeggio, warm round bass, gentle brushed drums entering softly in chorus, subtle legato strings pad, clean airy studio mix leaving generous space for solo female lead vocal",
            "music_track_classes": ["keyboard", "bass", "strings", "drums"],
        },
        "Studio Demo ACE-Step vocal2bgm",
        10800,
    )
    result["jobs"]["vocal2bgm"] = bgm_job

    after_bgm = Project.model_validate(longform.fetch_project(base, project_id))
    balance_studio_demo_mix(after_bgm, bgm_job["id"])
    longform.put_project(base, after_bgm)

    master_work = work / "studio_demo_master.wav"
    mp4_work = work / "studio_demo_karaoke.mp4"
    longform.http_download(f"{base}/api/projects/{project_id}/export/wav", master_work, timeout=1200)
    longform.http_download(f"{base}/api/projects/{project_id}/export/mp4", mp4_work, timeout=1800)
    result["exports"] = {"master_wav": str(master_work), "karaoke_mp4": str(mp4_work)}
    return result


def analyze_studio_demo(chain: dict[str, Any], work: Path) -> dict[str, Any]:
    failures: list[str] = []
    master = Path(chain["exports"]["master_wav"])
    vocal = Path(chain["vocal_render_path"])
    mp4 = Path(chain["exports"]["karaoke_mp4"])
    master_metrics = longform.multichannel_metrics(master)
    failures.extend("master " + item for item in longform.metric_failures(master_metrics))
    ffmpeg_master = longform._ffmpeg_loudness_measurement(master)
    if abs(ffmpeg_master["input_i"] + 14.0) > 0.3:
        failures.append(f"master loudness {ffmpeg_master['input_i']:.2f} outside -14±0.3 LUFS")
    if ffmpeg_master["input_tp"] >= -1.0:
        failures.append(f"master true peak {ffmpeg_master['input_tp']:.2f} >= -1.0 dBTP")

    vocal_metrics = longform.multichannel_metrics(vocal)
    failures.extend("vocal " + item for item in longform.metric_failures(vocal_metrics))
    project = Project.model_validate(longform.fetch_project(chain["base"], chain["project_id"]))
    vocal_track = project.tracks[0]
    times, f0 = extract_f0(vocal)
    acoustic = rendered_vocal_acoustic_metrics(
        project,
        vocal_track.notes,
        times,
        f0,
        pitch_automation=vocal_track.active_vocal_automation().pitch_cents,
    )
    write_acoustic_metrics(work / "studio_demo_vocal_acoustic_metrics.json", acoustic)
    pitch_median = acoustic.get("pitch", {}).get("median_abs_error_cents")
    if pitch_median is None or pitch_median > 45.0:
        failures.append(f"F0 median pitch error {pitch_median} >45 cents/unmeasured")
    xray = work / "studio_demo_vocal_xray.png"
    vocal_mono, vocal_sr = longform.mono(vocal)
    write_diagnostic(
        xray,
        project,
        vocal_track.notes,
        vocal_mono,
        vocal_sr,
        (times, f0),
        "OpenACE Studio Demo: SoulX solo vocal + clip-local preroll + polyphase export",
        pitch_automation=vocal_track.active_vocal_automation().pitch_cents,
    )

    asr = asr_studio_demo(vocal)
    if not asr.get("ok"):
        failures.append("studio demo vocal ASR intelligibility below threshold")

    dry_end = project.ticks_to_seconds(max(note.end_ticks for note in vocal_track.notes))
    tail = longform.tail_metrics(master, dry_end)
    failures.extend(tail.get("failures", []))

    timeline = chain.get("timeline") or {}
    seam_times = [float(timeline["clip2_start_s"]), float(timeline["clip3_start_s"])]
    seams = longform.seam_metrics(master, seam_times)
    if not seams["ok"]:
        failures.append("hard click/discontinuity detected at a clip boundary seam")

    clip_prerolls = {
        clip.name: round(float(getattr(clip, "render_preroll_seconds", 0.0) or 0.0), 4)
        for clip in vocal_track.vocal_clips
    }
    if not vocal_track.vocal_clips or any(val < 0.095 for val in clip_prerolls.values()):
        failures.append(f"expected clip-local preroll >= 0.095s on all delayed clips, got {clip_prerolls}")

    clip_onset_rms_db: dict[str, float] = {}
    for clip in vocal_track.vocal_clips:
        t_onset = float(project.ticks_to_seconds(clip.start_ticks))
        a = max(0, int(round((t_onset - 0.05) * vocal_sr)))
        b = min(len(vocal_mono), int(round((t_onset + 0.25) * vocal_sr)))
        seg = vocal_mono[a:b]
        rms = float(np.sqrt(np.mean(np.square(seg)))) if len(seg) else 0.0
        rms_db = round(20.0 * float(np.log10(max(rms, 1e-9))), 2)
        clip_onset_rms_db[clip.name] = rms_db
        if rms_db <= -32.0:
            failures.append(f"clip '{clip.name}' onset too quiet ({rms_db} dB <= -32 dB)")

    hf_audit = {
        "vocal_upsampled_48k": hf_band_ratios(vocal, target_sr=48000),
        "master_48k": hf_band_ratios(master),
    }

    probe = longform.ffprobe_json(mp4)
    video_stream = next((stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"), {})
    audio_stream = next((stream for stream in probe.get("streams", []) if stream.get("codec_type") == "audio"), {})
    mp4_duration = float(probe.get("format", {}).get("duration") or 0.0)
    duration_delta = abs(mp4_duration - master_metrics["duration_s"])
    video = {
        "duration_s": round(mp4_duration, 4),
        "master_duration_s": master_metrics["duration_s"],
        "duration_delta_s": round(duration_delta, 4),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": audio_stream.get("codec_name"),
        "frame_rate": video_stream.get("avg_frame_rate"),
    }
    if video["width"] != 1920 or video["height"] != 1080:
        failures.append("karaoke MP4 is not 1920x1080")
    if duration_delta > 0.08:
        failures.append(f"karaoke MP4/audio duration delta {duration_delta:.3f}s >0.08s")

    return {
        "ok": not failures,
        "failures": failures,
        "master": {**master_metrics, "ffmpeg_loudness": ffmpeg_master},
        "vocal": vocal_metrics,
        "f0_acoustic": acoustic,
        "asr": asr,
        "tail": tail,
        "seams": seams,
        "clip_preroll_seconds": clip_prerolls,
        "clip_onset_rms_db": clip_onset_rms_db,
        "vocal_12_20khz_ratio": hf_audit,
        "video": video,
        "dry_vocal_end_s": round(dry_end, 3),
        "xray_path": str(xray),
    }


def write_studio_demo_report(report: dict[str, Any]) -> None:
    DOCS_OUT.mkdir(parents=True, exist_ok=True)
    analysis = report.get("analysis", {})
    gpu = report.get("gpu", {})
    loud = analysis.get("master", {}).get("ffmpeg_loudness", {})
    video_delta = analysis.get("video", {}).get("duration_delta_s")
    lines = [
        "# OpenACE Studio Demo 真实 GPU 纯净试听验收报告",
        "",
        f"- GPU：`{gpu.get('name', 'unknown')}`，总显存 `{gpu.get('memory_total', 'unknown')}`，驱动 `{gpu.get('driver_version', 'unknown')}`",
        f"- 工程时长/主混音时长：`{analysis.get('master', {}).get('duration_s', 'n/a')}` s",
        f"- 结论：`{'PASS' if report.get('ok') else 'FAIL'}`",
        "- 本演示全程未设置 `OPENACE_CI_SYNTH_FIXTURE`；关闭主歌 Unison 与多余伴奏叠轨，专门验证 24k→48k 多相抗混叠重采样、clip-local 首字 pre-roll 保护及自然呼吸混音。",
        "",
        "## 核心客观门禁",
        "",
        "| 项目 | 实测 | 门禁 | 结果 |",
        "|---|---:|---:|---|",
        f"| Integrated loudness | {loud.get('input_i', float('nan')):.2f} LUFS | -14.0 ± 0.3 | {'PASS' if abs(float(loud.get('input_i', -99)) + 14.0) <= 0.3 else 'FAIL'} |",
        f"| True peak | {loud.get('input_tp', float('nan')):.2f} dBTP | < -1.0 | {'PASS' if float(loud.get('input_tp', 0)) < -1.0 else 'FAIL'} |",
        f"| F0 median error | {analysis.get('f0_acoustic', {}).get('pitch', {}).get('median_abs_error_cents')} cents | <= 45 | {'PASS' if (analysis.get('f0_acoustic', {}).get('pitch', {}).get('median_abs_error_cents') or 999) <= 45 else 'FAIL'} |",
        f"| ASR intelligibility | {analysis.get('asr', {}).get('score')} | >= 0.50 | {'PASS' if analysis.get('asr', {}).get('ok') else 'FAIL'} |",
        f"| Clip boundary seams | {analysis.get('seams', {}).get('worst_max_sample_step')} | < 0.22 | {'PASS' if analysis.get('seams', {}).get('ok') else 'FAIL'} |",
        f"| MP4 duration delta | {video_delta} s | <= 0.08 | {'PASS' if video_delta is not None and float(video_delta) <= 0.08 else 'FAIL'} |",
        "",
        "## 音质专项诊断（Pre-roll + 抗混叠高频能量）",
        "",
        "```json",
        json.dumps(
            {
                "clip_preroll_seconds": analysis.get("clip_preroll_seconds", {}),
                "clip_onset_rms_db": analysis.get("clip_onset_rms_db", {}),
                "vocal_12_20khz_ratio": analysis.get("vocal_12_20khz_ratio", {}),
            },
            ensure_ascii=False,
            indent=2,
        ),
        "```",
        "",
        "## 证据文件索引",
        "",
        "- `report.json`：完整机器可读指标与 job 信息。",
        "- `studio_demo_master_192k.mp3`：纯净独唱版完整主混音（192 kbps）。",
        "- `studio_demo_vocal_dry_192k.mp3`：SoulX 原始人声干声轨直接导出试听（未经伴奏混合与 Demucs 分离）。",
        "- `studio_demo_bgm_192k.mp3`：ACE-Step `vocal2bgm` 纯伴奏轨（192 kbps）。",
        "- `studio_demo_spectrogram.png`：主混音频谱图（用于核查 `12–20 kHz` 镜像抑制）。",
        "- `studio_demo_vocal_xray.png`：人声 F0 与音素对齐诊断。",
        "- `studio_demo_karaoke_*.png`：1080p 卡拉 OK MP4 关键帧截图。",
        "",
    ]
    (DOCS_OUT / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8892)
    parser.add_argument("--keep-work", action="store_true")
    args = parser.parse_args()
    os.environ.pop("OPENACE_CI_SYNTH_FIXTURE", None)
    if os.environ.get("OPENACE_CI_SYNTH_FIXTURE") == "1":
        raise RuntimeError("fixture mode is forbidden for real GPU studio demo")
    WORK_OUT.mkdir(parents=True, exist_ok=True)
    DOCS_OUT.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "fixture_mode": False,
        "gpu": longform.nvidia_gpu_info(),
        "failures": [],
    }
    process, _log_path = longform.start_server(WORK_OUT, args.port)
    base = f"http://127.0.0.1:{args.port}"
    try:
        longform.wait_health(base)
        diagnostics = longform.http_json("GET", f"{base}/api/system/diagnostics", timeout=30)
        diag_result = longform.validate_diagnostics(diagnostics)
        report["diagnostics_validation"] = diag_result
        if not diag_result["ok"]:
            raise RuntimeError("diagnostics not ready: " + "; ".join(diag_result["failures"]))
        chain = run_studio_demo_chain(base, WORK_OUT)
        chain["base"] = base
        report["chain"] = chain
        analysis = analyze_studio_demo(chain, WORK_OUT)
        report["analysis"] = analysis

        master = Path(chain["exports"]["master_wav"])
        vocal_dry = Path(chain["vocal_render_path"])
        bgm = Path(chain["jobs"]["vocal2bgm"]["output_path"])
        longform.encode_mp3(master, DOCS_OUT / "studio_demo_master_192k.mp3")
        longform.encode_mp3(vocal_dry, DOCS_OUT / "studio_demo_vocal_dry_192k.mp3")
        longform.encode_mp3(bgm, DOCS_OUT / "studio_demo_bgm_192k.mp3")
        longform.write_spectrogram(master, DOCS_OUT / "studio_demo_spectrogram.png")
        shutil.copy2(analysis["xray_path"], DOCS_OUT / "studio_demo_vocal_xray.png")

        timeline = chain.get("timeline") or {}
        frame_times = [
            float(timeline["phrase1_frame_s"]),
            float(timeline["chorus_frame_s"]),
            float(timeline["final_chorus_frame_s"]),
        ]
        extracted = longform.extract_video_frames(Path(chain["exports"]["karaoke_mp4"]), DOCS_OUT, frame_times)
        keyframes = []
        for index, name in enumerate(extracted, 1):
            target = DOCS_OUT / f"studio_demo_karaoke_{index}.png"
            (DOCS_OUT / name).replace(target)
            keyframes.append(target.name)

        report["artifacts"] = {
            "master_mp3": "studio_demo_master_192k.mp3",
            "vocal_dry_mp3": "studio_demo_vocal_dry_192k.mp3",
            "bgm_mp3": "studio_demo_bgm_192k.mp3",
            "master_spectrogram": "studio_demo_spectrogram.png",
            "vocal_xray": "studio_demo_vocal_xray.png",
            "karaoke_keyframes": keyframes,
        }
        report["failures"] = list(analysis.get("failures", []))
        report["ok"] = not report["failures"]
        report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (DOCS_OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        write_studio_demo_report(report)
        print(json.dumps({"ok": report["ok"], "failures": report["failures"], "report_md": str(DOCS_OUT / "REPORT.md")}, ensure_ascii=False))
        return 0 if report["ok"] else 1
    finally:
        process.terminate()
        try:
            process.wait(timeout=20)
        except Exception:
            process.kill()
        if not args.keep_work:
            shutil.rmtree(WORK_OUT, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
