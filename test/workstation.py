import json
import os
import subprocess
from pathlib import Path


runtime = Path(".cine3")
tools = json.loads((runtime / "tools.json").read_text(encoding="utf-8"))
for name in ("gimp", "kdenlive", "blender", "ffmpeg", "ffprobe", "ffplay", "mediainfo", "postPython"):
    assert Path(tools[name]).is_absolute() and Path(tools[name]).is_file(), name
environment = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
for name in ("gimp", "kdenlive", "blender"):
    subprocess.run([tools[name], "--version"], check=True, timeout=60, env=environment)
subprocess.run([tools["postPython"], "-I", "-c", "import bagit, opentimelineio, scipy.signal, soundfile"], check=True)
