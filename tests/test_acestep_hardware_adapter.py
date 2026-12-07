import sys
from types import SimpleNamespace
from unittest.mock import patch

from openace.engines.acestep import uses_pre_ampere_cuda


def test_pre_ampere_cuda_detection_for_auto_and_cuda(monkeypatch):
    fake_torch = SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: True, get_device_capability=lambda _idx=0: (7, 5))
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    assert uses_pre_ampere_cuda("auto")
    assert uses_pre_ampere_cuda("cuda")
    assert not uses_pre_ampere_cuda("cpu")


def test_ampere_cuda_is_not_pre_ampere(monkeypatch):
    fake_torch = SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: True, get_device_capability=lambda _idx=0: (8, 0))
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    assert not uses_pre_ampere_cuda("auto")


def test_cuda_unavailable_is_not_pre_ampere(monkeypatch):
    fake_torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: False))
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    assert not uses_pre_ampere_cuda("auto")


def test_write_toml_escapes_multiline_lyrics_and_quotes(tmp_path):
    import tomllib

    from openace.engines.acestep import write_toml

    target = tmp_path / "generation.toml"
    write_toml(target, {"lyrics": "[verse]\nla \"bright\" lyrics", "caption": "pop\\bright", "instrumental": False, "duration": 4.0})

    parsed = tomllib.loads(target.read_text(encoding="utf-8"))
    assert parsed["lyrics"] == "[verse]\nla \"bright\" lyrics"
    assert parsed["caption"] == "pop\\bright"
    assert parsed["instrumental"] is False
    assert parsed["duration"] == 4.0


def test_text_to_music_generates_at_upstream_minimum_then_fits_requested_duration(tmp_path):
    from openace.engines.acestep import ACEStepEngine

    engine = ACEStepEngine(repo_path=tmp_path)
    output = tmp_path / "music.wav"
    with patch.object(engine, "_run_generation", return_value=output) as generation:
        assert engine.text_to_music(output, "bright pop", 4.0, 120.0, lyrics="[Instrumental]") == output

    config = generation.call_args.args[0]
    assert config["task_type"] == "text2music"
    assert config["duration"] == 10.0
    assert generation.call_args.kwargs["fit_duration"] == 4.0


def test_text_to_music_preserves_already_safe_duration(tmp_path):
    from openace.engines.acestep import ACEStepEngine

    engine = ACEStepEngine(repo_path=tmp_path)
    output = tmp_path / "music.wav"
    with patch.object(engine, "_run_generation", return_value=output) as generation:
        engine.text_to_music(output, "bright pop", 12.0, 120.0)

    assert generation.call_args.args[0]["duration"] == 12.0
    assert generation.call_args.kwargs["fit_duration"] == 12.0


def test_safe_text2music_generation_duration_rejects_invalid_values():
    import pytest

    from openace.engines.acestep import safe_text2music_generation_duration

    assert safe_text2music_generation_duration(4.0) == 10.0
    assert safe_text2music_generation_duration(15.0) == 15.0
    for invalid in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="positive"):
            safe_text2music_generation_duration(invalid)


def test_default_inference_steps_match_upstream_model_type():
    from openace.engines.acestep import default_inference_steps_for_task

    assert default_inference_steps_for_task("extract") == 32
    assert default_inference_steps_for_task("lego") == 32
    assert default_inference_steps_for_task("complete") == 32
    assert default_inference_steps_for_task("text2music") == 8
    assert default_inference_steps_for_task("cover") == 8
    assert default_inference_steps_for_task("repaint") == 8


def test_default_shift_matches_upstream_model_type():
    from openace.engines.acestep import default_shift_for_task

    assert default_shift_for_task("extract") == 1.0
    assert default_shift_for_task("lego") == 1.0
    assert default_shift_for_task("complete") == 1.0
    assert default_shift_for_task("text2music") == 3.0
    assert default_shift_for_task("cover") == 3.0
    assert default_shift_for_task("repaint") == 3.0
