import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image


def run(*args, cwd, env=None, timeout=600):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=cwd, env=env, check=True, timeout=timeout, stdin=subprocess.DEVNULL)


def capture_panels(project, native, saved):
    capture_dir = Path(os.environ["RUNNER_TEMP"]) / "cine3-capture"
    capture_dir.mkdir()
    capture_script = project / ".agents/skills/natron-inspection/scripts/capture_panels.py"
    config = project / "test-config/INRIA/Natron.conf"
    config.parent.mkdir(parents=True)
    config.write_text(
        "[General]\ncheckForUpdates=false\nappearanceVersion=1\n"
        "NATRON_SHORTCUTS_DEFAULT_VERSION=8\nstartupCheckOCIO=false\n"
    )
    env = {
        **os.environ,
        "CINE3_CAPTURE_DIR": str(capture_dir),
        "CINE3_CAPTURE_NODE": "Balance",
        "CINE3_CAPTURE_FRAME": "1",
        "CINE3_CAPTURE_QUIT": "1",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "XDG_CONFIG_HOME": str(config.parents[1]),
    }
    run(
        "xvfb-run", "-a", "-s", "-screen 0 1600x1000x24 +extension GLX",
        native["Natron"], "--onload", capture_script, saved,
        cwd=project, env=env, timeout=120,
    )
    report = json.loads((capture_dir / "capture.json").read_text(encoding="utf-8"))
    assert report["status"] == "ok", report
    panels = {}
    for name in ("node-graph", "viewer", "histogram"):
        with Image.open(capture_dir / f"{name}.png") as image:
            assert min(image.size) >= 64, (name, image.size)
            image = image.convert("RGB")
            image.thumbnail((256, 256))
            colors = image.getcolors(65536)
            assert len(colors) > 24, (name, len(colors))
            panels[name] = image
    viewer = panels["viewer"]
    orange_suit = sum(
        count for count, (r, g, b) in viewer.getcolors(65536)
        if r > 110 and r > 1.45 * g and g > 1.1 * b
    )
    assert orange_suit > viewer.width * viewer.height * 0.003, orange_suit
    traces = sum(
        count for count, rgb in panels["histogram"].getcolors(65536)
        if max(rgb) - min(rgb) > 25
    )
    assert traces > 20, traces


def smoke(project):
    repo = os.environ["PACKAGE_REPO"]
    sha = os.environ["PACKAGE_SHA"]
    spec = f"git+https://github.com/{repo}.git#{sha}"
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    assert npx, "npx is missing"
    unrelated = project / ".agents/skills/local/SKILL.md"
    unrelated.parent.mkdir(parents=True)
    unrelated.write_text("local skill")
    run(npx, "--yes", "--allow-git=root", spec, cwd=project)

    manifest = project / ".cine3/natron.json"
    native = json.loads(manifest.read_text(encoding="utf-8"))
    for name in ("Natron", "NatronRenderer"):
        path = Path(native[name])
        assert path.is_absolute() and path.is_file(), (name, path)
    run(npx, "--yes", "--allow-git=root", spec, cwd=project)
    assert json.loads(manifest.read_text(encoding="utf-8")) == native
    assert unrelated.read_text() == "local skill"

    skills = Path(__file__).resolve().parents[1] / ".agents/skills"
    for source in skills.glob("natron-*/**/*"):
        if source.is_file():
            for home in (".agents/skills", ".claude/skills"):
                installed = project / home / source.relative_to(skills)
                assert installed.read_bytes() == source.read_bytes(), installed
    recipe = project / ".agents/skills/natron-grading/scripts/balance.py"
    renderer = project / ".cine3/bin" / ("NatronRenderer.exe" if os.name == "nt" else "NatronRenderer")
    fixture = Path(__file__).with_name("portrait.png")
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == "88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5"
    with Image.open(fixture) as portrait:
        plate = portrait.convert("RGB")
    plate.paste((128, 128, 128), (0, 0, 24, 24))
    plate.save(project / "plate.png")
    run(renderer, recipe, "1-1", cwd=project)
    saved = project / "balance.ntp"
    assert saved.is_file(), saved
    with Image.open(project / "grade.0001.png") as image:
        assert image.size == plate.size, image.size
        rgb = image.convert("RGB")
        red, green, blue = rgb.getpixel((12, 12))
        assert red > green > blue, (red, green, blue)
    override = project / "alternate frame ####.png"
    run(native["NatronRenderer"], "-w", "Delivery", override, "1-1", saved, cwd=project)
    with Image.open(project / "alternate frame 0001.png") as image:
        assert image.convert("RGB").tobytes() == rgb.tobytes()
    if sys.platform == "linux":
        capture_panels(project, native, saved)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 project ", dir=os.environ["RUNNER_TEMP"]) as directory:
        smoke(Path(directory))
