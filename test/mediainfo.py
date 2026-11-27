import json
import os
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


INSTALLER = (Path(__file__).resolve().parents[1] / "lib/measurement.mjs").as_uri()
NODE = shutil.which("node")


def install(tools, env):
    result = subprocess.run(
        [NODE, "--input-type=module", "-e",
         "const {ensureMediaInfo} = await import(process.argv[1]); "
         "console.log(JSON.stringify(await ensureMediaInfo(process.argv[2])))",
         INSTALLER, str(tools)],
        env=env, capture_output=True, text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    return Path(json.loads(result.stdout)["mediainfo"])


def exercise(root):
    tools = root / ".cine3/tools"
    host = tools / "host"
    host.mkdir(parents=True)
    env = os.environ.copy()
    env.pop("CINE3_MEDIAINFO_DIR", None)
    if os.name == "nt":
        system_root = os.environ["SystemRoot"]
        env["PATH"] = os.pathsep.join([str(Path(system_root) / "System32"), system_root])
    else:
        for name, target in (("usr-bin", "/usr/bin"), ("bin", "/bin")):
            (host / name).symlink_to(target, target_is_directory=True)
        env["PATH"] = os.pathsep.join(str(path) for path in host.iterdir())
    binary = install(tools, env)
    assert binary.is_absolute() and binary.is_file() and binary.is_relative_to(tools / "mediainfo"), binary
    assert install(tools, env) == binary
    override = root / "unused"
    assert install(override, {**env, "CINE3_MEDIAINFO_DIR": str(binary.parent)}) == binary
    assert not override.exists()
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
