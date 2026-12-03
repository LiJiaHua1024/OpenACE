import asyncio
from pathlib import Path

import numpy as np
import soundfile as sf

from openace.core.audio import read_audio
from openace.core.models import Note, RenderMode, TempoPoint, Track, VocalClip
from openace.core.project_store import ProjectStore
from openace.exporters.master import export_master_wav
from openace.server.render_service import RenderService


def make_two_clip_project(store):
    project = store.create("clip-local-render")
    track = project.tracks[0]
    first = VocalClip(start_ticks=0, duration_ticks=960, name="A")
    second = VocalClip(start_ticks=2880, duration_ticks=480, name="B")
    track.vocal_clips = [first, second]
    track.notes = [
        Note(start_ticks=0, duration_ticks=480, pitch=60, lyric="你", clip_id=first.id),
        Note(start_ticks=480, duration_ticks=480, pitch=64, lyric="好", clip_id=first.id),
        Note(start_ticks=2880, duration_ticks=480, pitch=67, lyric="呀", clip_id=second.id),
    ]
    store.save(project)
    return project, track, first, second


def test_clip_local_render_assembles_timeline_and_reuses_unchanged_clip_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENACE_CI_SYNTH_FIXTURE", "1")
    store = ProjectStore(tmp_path / "projects")
    project, track, first, second = make_two_clip_project(store)
    service = RenderService(store, tmp_path / "renders")
    calls = []
    original = service.vocal_engine.render_score

    def counting_render(project_arg, track_arg, output_path, **kwargs):
        calls.append(([note.start_ticks for note in track_arg.notes], track_arg.automation.model_dump(mode="json")))
        return original(project_arg, track_arg, output_path, **kwargs)

    service.vocal_engine.render_score = counting_render
    job = service.create_job(project.id, RenderMode.SVS_SCORE, track.id)
    result = asyncio.run(service.run_vocal_render(job.id))
    assert result.status == "completed", result.error
    assert len(calls) == 2
    assert calls[0][0] == [0, 480]
    assert calls[1][0] == [0]
    assert "clip-local 2 clip(s), 0 cache reuse(s)" in result.message

    stored = store.get(project.id)
    stored_track = stored.track(track.id)
    clips = {clip.id: clip for clip in stored_track.vocal_clips}
    assert clips[first.id].render_path and clips[second.id].render_path
    assert clips[first.id].render_fingerprint != clips[second.id].render_fingerprint
    assert Path(clips[first.id].render_path).exists()
    assert Path(clips[second.id].render_path).exists()

    audio, sr = read_audio(Path(result.output_path))
    first_region = audio[int(0.05 * sr):int(0.45 * sr)]
    gap_region = audio[int(1.20 * sr):int(2.70 * sr)]
    second_region = audio[int(3.02 * sr):int(3.40 * sr)]
    assert float(np.max(np.abs(first_region))) > 0.01
    assert float(np.max(np.abs(gap_region))) < 1e-5
    assert float(np.max(np.abs(second_region))) > 0.01

    first_path_before = clips[first.id].render_path
    second_path_before = clips[second.id].render_path
    first_fingerprint_before = clips[first.id].render_fingerprint
    calls.clear()
    edited = store.get(project.id)
    edited_track = edited.track(track.id)
    edited_track.notes[-1].pitch = 72
    store.save(edited)
    rerun = service.create_job(project.id, RenderMode.SVS_SCORE, track.id)
    rerun_result = asyncio.run(service.run_vocal_render(rerun.id))
    assert rerun_result.status == "completed", rerun_result.error
    assert len(calls) == 1
    assert calls[0][0] == [0]
    assert "clip-local 2 clip(s), 1 cache reuse(s)" in rerun_result.message

    stored = store.get(project.id)
    clips = {clip.id: clip for clip in stored.track(track.id).vocal_clips}
    assert clips[first.id].render_path == first_path_before
    assert clips[first.id].render_fingerprint == first_fingerprint_before
    assert clips[second.id].render_path != second_path_before



def render_two_clip_fixture(monkeypatch, tmp_path, mutate=None):
    monkeypatch.setenv("OPENACE_CI_SYNTH_FIXTURE", "1")
    store = ProjectStore(tmp_path / "projects")
    project, track, first, second = make_two_clip_project(store)
    if mutate:
        mutate(project, track, first, second)
        store.save(project)
    service = RenderService(store, tmp_path / "renders")
    calls = []
    original = service.vocal_engine.render_score

    def counting_render(project_arg, track_arg, output_path, **kwargs):
        calls.append([note.start_ticks for note in track_arg.notes])
        return original(project_arg, track_arg, output_path, **kwargs)

    service.vocal_engine.render_score = counting_render
    job = service.create_job(project.id, RenderMode.SVS_SCORE, track.id)
    result = asyncio.run(service.run_vocal_render(job.id))
    return project, track, first, second, result, calls


def test_curved_tempo_falls_back_to_one_exact_whole_track_render(monkeypatch, tmp_path):
    def curve(project, track, first, second):
        project.tempo_map = [TempoPoint(ticks=960, bpm=150, curve="linear", curve_mid_bpm=90)]
    project, track, first, second, result, calls = render_two_clip_fixture(monkeypatch, tmp_path, curve)
    assert result.status == "completed", result.error
    assert "clip-local" not in result.message
    assert calls == [[0, 480, 2880]]


def test_disabled_clip_is_excluded_from_clip_local_render(monkeypatch, tmp_path):
    def disable(project, track, first, second):
        second.disabled = True
    project, track, first, second, result, calls = render_two_clip_fixture(monkeypatch, tmp_path, disable)
    assert result.status == "completed", result.error
    assert calls == [[0, 480]]
    audio, sr = read_audio(Path(result.output_path))
    assert float(np.max(np.abs(audio[int(0.05 * sr):int(0.45 * sr)]))) > 0.01
    assert len(audio) < int(3.0 * sr)


def test_step_tempo_positions_clips_on_global_timeline(monkeypatch, tmp_path):
    def tempo(project, track, first, second):
        project.tempo_map = [TempoPoint(ticks=1920, bpm=60)]
    project, track, first, second, result, calls = render_two_clip_fixture(monkeypatch, tmp_path, tempo)
    assert result.status == "completed", result.error
    assert calls == [[0, 480], [0]]
    audio, sr = read_audio(Path(result.output_path))
    # 2880 ticks is 4 seconds with 120 BPM before tick 1920 and 60 BPM after it.
    assert float(np.max(np.abs(audio[int(3.10 * sr):int(3.80 * sr)]))) < 1e-5
    assert float(np.max(np.abs(audio[int(4.02 * sr):int(4.40 * sr)]))) > 0.01



def silence_audio_file(path: str):
    audio, sr = read_audio(Path(path))
    sf.write(str(path), np.zeros_like(audio), sr, subtype="PCM_24")


def rendered_two_clip_state(monkeypatch, tmp_path, mutate=None):
    monkeypatch.setenv("OPENACE_CI_SYNTH_FIXTURE", "1")
    store = ProjectStore(tmp_path / "projects")
    project, track, first, second = make_two_clip_project(store)
    if mutate:
        mutate(project, track, first, second)
        store.save(project)
    service = RenderService(store, tmp_path / "renders")
    job = service.create_job(project.id, RenderMode.SVS_SCORE, track.id)
    result = asyncio.run(service.run_vocal_render(job.id))
    assert result.status == "completed", result.error
    return store, service, project.id, track.id, first.id, second.id, result


def test_master_export_uses_fresh_independent_vocal_clip_sources(monkeypatch, tmp_path):
    store, service, project_id, track_id, first_id, second_id, result = rendered_two_clip_state(monkeypatch, tmp_path)
    project = store.get(project_id)
    track = project.track(track_id)
    assert track.vocal_render_mode == "clip_local"
    silence_audio_file(track.render_path)
    output = tmp_path / "master.wav"
    export_master_wav(project, output, sample_rate=48000)
    audio, sr = read_audio(output)
    assert float(np.max(np.abs(audio[int(0.05 * sr):int(0.45 * sr)]))) > 0.01
    assert float(np.max(np.abs(audio[int(3.02 * sr):int(3.40 * sr)]))) > 0.01


def test_master_export_omits_disabled_clip_without_rerender(monkeypatch, tmp_path):
    store, service, project_id, track_id, first_id, second_id, result = rendered_two_clip_state(monkeypatch, tmp_path)
    project = store.get(project_id)
    track = project.track(track_id)
    track.vocal_clips[1].disabled = True
    silence_audio_file(track.render_path)
    output = tmp_path / "master.wav"
    export_master_wav(project, output, sample_rate=48000)
    audio, sr = read_audio(output)
    assert float(np.max(np.abs(audio[int(0.05 * sr):int(0.45 * sr)]))) > 0.01
    assert len(audio) < int(3.0 * sr) or float(np.max(np.abs(audio[int(3.02 * sr):int(3.40 * sr)]))) < 1e-5


def test_master_export_falls_back_to_track_render_when_one_clip_input_is_stale(monkeypatch, tmp_path):
    store, service, project_id, track_id, first_id, second_id, result = rendered_two_clip_state(monkeypatch, tmp_path)
    project = store.get(project_id)
    track = project.track(track_id)
    for clip in track.vocal_clips:
        silence_audio_file(clip.render_path)
    track.notes[-1].pitch += 1
    output = tmp_path / "master.wav"
    export_master_wav(project, output, sample_rate=48000)
    audio, sr = read_audio(output)
    assert float(np.max(np.abs(audio[int(3.02 * sr):int(3.40 * sr)]))) > 0.01


def test_master_export_positions_independent_clips_with_tempo_map(monkeypatch, tmp_path):
    def tempo(project, track, first, second):
        project.tempo_map = [TempoPoint(ticks=1920, bpm=60)]
    store, service, project_id, track_id, first_id, second_id, result = rendered_two_clip_state(monkeypatch, tmp_path, tempo)
    project = store.get(project_id)
    track = project.track(track_id)
    assert track.vocal_render_mode == "clip_local"
    silence_audio_file(track.render_path)
    output = tmp_path / "master.wav"
    export_master_wav(project, output, sample_rate=48000)
    audio, sr = read_audio(output)
    assert float(np.max(np.abs(audio[int(3.10 * sr):int(3.80 * sr)]))) < 1e-5
    assert float(np.max(np.abs(audio[int(4.02 * sr):int(4.40 * sr)]))) > 0.01


def test_whole_track_fallback_mode_does_not_use_stale_clip_provenance(monkeypatch, tmp_path):
    def curve(project, track, first, second):
        project.tempo_map = [TempoPoint(ticks=960, bpm=150, curve="linear", curve_mid_bpm=90)]
    store, service, project_id, track_id, first_id, second_id, result = rendered_two_clip_state(monkeypatch, tmp_path, curve)
    project = store.get(project_id)
    track = project.track(track_id)
    assert track.vocal_render_mode == "whole_track"
    for clip in track.vocal_clips:
        clip.render_path = str(tmp_path / "silent-clip.wav")
        clip.render_fingerprint = "stale"
    sf.write(str(tmp_path / "silent-clip.wav"), np.zeros(4800), 48000, subtype="PCM_24")
    output = tmp_path / "master.wav"
    export_master_wav(project, output, sample_rate=48000)
    audio, sr = read_audio(output)
    assert float(np.max(np.abs(audio[:int(1.0 * sr)]))) > 0.01
