import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_studio_demo_script_survives_dependency_scripts_package_collision(tmp_path: Path):
    fake_site = tmp_path / "site-packages"
    fake_scripts = fake_site / "scripts"
    fake_scripts.mkdir(parents=True)
    (fake_scripts / "__init__.py").write_text("", encoding="utf-8")
    env = os.environ.copy()
    env["PYTHONPATH"] = str(fake_site) + os.pathsep + str(ROOT)

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "render_gpu_studio_demo.py"), "--help"],
        cwd=tmp_path,
        env=env,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0, result.stderr
    assert "render_gpu_studio_demo" in result.stdout
