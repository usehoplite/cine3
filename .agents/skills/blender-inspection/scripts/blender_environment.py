import json
import os
from pathlib import Path


def blender_environment(project):
    project = Path(project).resolve()
    env = {**os.environ, "PWD": str(project)}
    manifest = project / ".cine3/blender-env.json"
    if manifest.is_file():
        config = json.loads(manifest.read_text(encoding="utf-8"))["OCIO"]
        if not env.get("OCIO") or env["OCIO"] == env.get("CINE3_PROJECT_OCIO"):
            env["OCIO"] = config
        env["CINE3_PROJECT_OCIO"] = config
    return env
