import importlib.util
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "bootstrap_models", Path(__file__).resolve().parents[1] / "scripts" / "bootstrap_models.py"
)
bootstrap = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(bootstrap)


def test_flash_attention_is_kept_on_ampere_and_newer(tmp_path: Path):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("torch\nflash-attn; sys_platform == 'linux'\nnumpy\n", encoding="utf-8")

    with patch.object(bootstrap, "_cuda_compute_capability", return_value=(8, 0)):
        assert bootstrap._requirements_for_local_hardware(requirements) == requirements


def test_flash_attention_is_removed_on_turing(tmp_path: Path):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("torch\nflash-attn; sys_platform == 'linux'\nnumpy\n", encoding="utf-8")

    with patch.object(bootstrap, "_cuda_compute_capability", return_value=(7, 5)):
        filtered = bootstrap._requirements_for_local_hardware(requirements)

    assert filtered != requirements
    assert "flash-attn" not in filtered.read_text(encoding="utf-8")
    assert "numpy" in filtered.read_text(encoding="utf-8")


def test_nltk_g2p_data_downloads_only_when_missing():
    with patch("nltk.data.find", side_effect=LookupError("missing")), patch("nltk.download", return_value=True) as download:
        bootstrap.ensure_nltk_g2p_data()
    download.assert_called_once_with("averaged_perceptron_tagger_eng", quiet=True)


def test_nltk_g2p_data_noop_when_present():
    with patch("nltk.data.find", return_value="/tmp/tagger"), patch("nltk.download") as download:
        bootstrap.ensure_nltk_g2p_data()
    download.assert_not_called()
