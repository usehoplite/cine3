import json
import os
import subprocess
from pathlib import Path


def check_argyll(project):
    tools = json.loads((project / ".cine3/tools.json").read_bytes())
    for name in ("iccdump", "dispcal"):
        binary = Path(tools[name])
        assert binary.is_absolute() and binary.is_file() and os.access(binary, os.X_OK), binary
    profile = Path(__file__).with_name("fixtures") / "sRGB.icm"
    result = subprocess.run(
        [tools["iccdump"], "-v3", "-t", "desc", profile],
        cwd=project, capture_output=True, text=True, check=True, timeout=30,
    )
    assert "sRGB IEC61966-2.1" in result.stdout, result.stdout


if __name__ == "__main__":
    project = Path.cwd()
    if (project / "cinescratch/.cine3/tools.json").is_file():
        project /= "cinescratch"
    check_argyll(project)
