"""Keeps render.yaml in step with the app, because nothing else would notice if they drifted apart."""
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from main import app

ROOT = Path(__file__).resolve().parent.parent


def service() -> dict:
    blueprint = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    return next(s for s in blueprint["services"] if s["name"] == "pam50-api")


def test_runs_on_the_free_python_runtime():
    s = service()
    assert s["type"] == "web"
    assert s["runtime"] == "python"
    assert s["plan"] == "free"


def test_health_check_path_exists_in_the_app():
    r = TestClient(app).get(service()["healthCheckPath"])
    assert r.status_code == 200


def test_build_command_installs_an_existing_requirements_file():
    command = service()["buildCommand"]
    assert "backend/requirements.txt" in command
    assert (ROOT / "backend" / "requirements.txt").exists()


def test_start_command_serves_the_app_on_the_port_render_provides():
    command = service()["startCommand"]
    assert "main:app" in command
    assert "--host 0.0.0.0" in command
    assert "--port $PORT" in command
    assert command.startswith("cd backend")


def test_python_version_is_pinned_to_the_one_used_in_ci():
    env = {e["key"]: e for e in service()["envVars"]}
    assert env["PYTHON_VERSION"]["value"].startswith("3.12")
    assert "PAM50_ORIGINS" in env
