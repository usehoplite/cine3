import json
import subprocess
import tempfile
import wave
from pathlib import Path


def exercise(root):
    binary = json.loads((Path.cwd() / ".cine3/tools.json").read_bytes())["mediainfo"]
    sample = root / "delivery audio.wav"
    with wave.open(str(sample), "wb") as sound:
        sound.setparams((1, 2, 48000, 0, "NONE", ""))
        sound.writeframes(bytes(960))
    result = subprocess.run([binary, "--Output=JSON", sample], capture_output=True, check=True)
    tracks = json.loads(result.stdout)["media"]["track"]
    assert any(track["@type"] == "Audio" and int(track["SamplingRate"]) == 48000 for track in tracks), tracks


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 delivery ") as temporary:
        exercise(Path(temporary))
