import ctypes
import json
import os
import shutil
import subprocess
from pathlib import Path


tools = json.loads(Path(".cine3/tools.json").read_bytes())
for name, executable in tools.items():
    path = Path(executable)
    assert path.is_absolute() and path.is_file() and os.access(path, os.X_OK), (name, path)

assert Path(shutil.which("fotufilm")).is_file()
fotufilm_contents = Path(tools["fotufilm"]).parents[1]
engine = ctypes.CDLL(str(fotufilm_contents / "Frameworks/libfotufilm.dylib"))
assert engine.fotufilm_api_version() == 1

node = subprocess.check_output(["node", "-p", "process.versions.node"], text=True).strip()
assert node.split(".")[0] == "24", node

for command in (["gimp", "--version"], ["kdenlive", "--version"], ["whisper", "--help"],
                ["ffplay", "-version"], ["colordx", "convert", "#ad7257", "--to", "oklch", "--json"]):
    result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
    assert result.stdout.strip() or result.stderr.strip(), command
    if command[0] == "colordx":
        assert json.loads(result.stdout)

subprocess.run(["cine3-post", "-c", "import bagit, librosa, opentimelineio, scipy.signal, soundfile, yt_dlp"],
               check=True, timeout=120)
