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
        filtered = bootstrap._requirements_for_local_hardware(requirements)
    if bootstrap.is_windows():
        # flash-attn has no Windows wheels; ACE-Step uses SDPA/eager there even on Ampere+.
        assert "flash-attn" not in filtered.read_text(encoding="utf-8")
    else:
        assert filtered == requirements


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


def test_no_flash_requirements_use_platform_tempdir(tmp_path: Path):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("torch\nflash-attn\n", encoding="utf-8")
    platform_temp = tmp_path / "platform-temp"
    platform_temp.mkdir()

    with patch.object(bootstrap, "_cuda_compute_capability", return_value=(7, 5)), patch.object(bootstrap.tempfile, "gettempdir", return_value=str(platform_temp)):
        filtered = bootstrap._requirements_for_local_hardware(requirements)

    assert filtered.parent == platform_temp
    assert filtered.exists()


def test_clone_or_update_skips_pull_when_downstream_patches_are_present(tmp_path: Path):
    from unittest.mock import Mock

    from openace.engines.downloader import clone_or_update

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return Mock(stdout=" M patched.py\n")

    with patch("openace.engines.downloader.subprocess.run", side_effect=fake_run):
        assert clone_or_update("https://example.invalid/repo.git", repo) == repo

    assert calls == [["git", "-C", str(repo), "status", "--porcelain"]]


def test_clone_or_update_pulls_clean_existing_repo(tmp_path: Path):
    from unittest.mock import Mock

    from openace.engines.downloader import clone_or_update

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return Mock(stdout="")

    with patch("openace.engines.downloader.subprocess.run", side_effect=fake_run):
        assert clone_or_update("https://example.invalid/repo.git", repo) == repo

    assert calls == [
        ["git", "-C", str(repo), "status", "--porcelain"],
        ["git", "-C", str(repo), "pull", "--ff-only"],
    ]
