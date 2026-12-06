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
