from unittest.mock import patch

from openace.engines.acestep import uses_pre_ampere_cuda


def test_pre_ampere_cuda_detection_for_auto_and_cuda():
    with patch("torch.cuda.is_available", return_value=True), patch("torch.cuda.get_device_capability", return_value=(7, 5)):
        assert uses_pre_ampere_cuda("auto")
        assert uses_pre_ampere_cuda("cuda")
        assert not uses_pre_ampere_cuda("cpu")


def test_ampere_cuda_is_not_pre_ampere():
    with patch("torch.cuda.is_available", return_value=True), patch("torch.cuda.get_device_capability", return_value=(8, 0)):
        assert not uses_pre_ampere_cuda("auto")


def test_cuda_unavailable_is_not_pre_ampere():
    with patch("torch.cuda.is_available", return_value=False):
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
