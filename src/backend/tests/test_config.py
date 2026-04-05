from __future__ import annotations

from pathlib import Path

from app.core import config as config_module


def test_load_env_handles_container_style_paths(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("JWT_SECRET=from-temp-env\n", encoding="utf-8")

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setattr(config_module, "__file__", str(Path("/app/app/core/config.py")))

    config_module._load_env()

    assert config_module.os.environ["JWT_SECRET"] == "from-temp-env"
