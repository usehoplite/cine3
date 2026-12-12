import json
import os
import subprocess
import tempfile
import tomllib
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[2] / ".agents/skills/kinema"
SERVER = "https://kinema.example.com"
KEY = "cine3-scenario-key"


def initialize(project, **settings):
    env = {name: value for name, value in os.environ.items()
           if name not in {"CINE3_KINEMA", "KINEMA_SERVER", "KINEMA_API_KEY"}}
    return subprocess.run(["cine3-init"], cwd=project, env=env | settings, capture_output=True, text=True)


def configs(project):
    claude = json.loads((project / ".mcp.json").read_bytes())["mcpServers"]
    codex = tomllib.loads((project / ".codex/config.toml").read_text())["mcp_servers"]
    for name in ("cine3_blender", "wave", "fontpool"):
        assert codex[name] == claude[name], name
    return claude, codex


def skill_homes(project):
    return project / ".agents/skills/kinema", project / "cinescratch/.claude/skills/kinema"


def exercise(project):
    refused = initialize(project, CINE3_KINEMA="1")
    assert refused.returncode != 0 and "KINEMA_SERVER" in refused.stderr, refused.stderr
    assert not (project / ".mcp.json").exists()

    result = initialize(project, CINE3_KINEMA="1", KINEMA_SERVER=SERVER + "/", KINEMA_API_KEY=KEY)
    assert result.returncode == 0, result.stderr
    claude, codex = configs(project)
    assert codex["kinema"] == {"url": SERVER + "/mcp", "bearer_token_env_var": "KINEMA_API_KEY"}
    server = claude["kinema"]
    assert {key: server[key] for key in ("type", "url", "headers")} == {
        "type": "http", "url": SERVER + "/mcp", "headers": {"Authorization": "Bearer ${KINEMA_API_KEY:-}"},
    }
    helper = subprocess.run(server["headersHelper"], shell=True, cwd=project, capture_output=True, text=True,
                            check=True, timeout=10)
    assert json.loads(helper.stdout) == {}, helper.stdout
    for home in skill_homes(project):
        assert (home / "SKILL.md").read_bytes() == (SOURCE / "SKILL.md").read_bytes()
    for path in project.rglob("*"):
        if path.is_file() and not path.is_symlink() and ".cine3/tools" not in path.as_posix():
            assert KEY.encode() not in path.read_bytes(), path

    result = initialize(project)
    assert result.returncode == 0, result.stderr
    claude, codex = configs(project)
    assert "kinema" not in claude and "kinema" not in codex
    assert not any(home.exists() for home in skill_homes(project))
    assert not (project / "cinescratch/.cine3/mcp/kinema-headers").exists()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 kinema ") as temporary:
        exercise(Path(temporary))
