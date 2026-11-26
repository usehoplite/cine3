import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from measurement import check_measurement
from package_files import skill_files


def check_skills(project, phase):
    skills = Path(__file__).resolve().parents[1] / ".agents/skills"
    for source in skill_files(skills):
        expected = source.read_bytes()
        for home in (".agents/skills", ".claude/skills"):
            installed = project / home / source.relative_to(skills)
            actual = installed.read_bytes()
            if expected != actual:
                delta = difflib.unified_diff(
                    expected.decode(errors="replace").splitlines(), actual.decode(errors="replace").splitlines(),
                    fromfile=str(source), tofile=str(installed), lineterm="", n=1,
                )
                excerpt = "\n".join(delta)[:1800]
                raise AssertionError(
                    f"{phase}: {installed}\nsource {hashlib.sha256(expected).hexdigest()} "
                    f"installed {hashlib.sha256(actual).hexdigest()}\n{excerpt}"
                )


def run(*args, cwd, env=None, timeout=600):
    print("+", *args, flush=True)
    subprocess.run(args, cwd=cwd, env=env, check=True, timeout=timeout, stdin=subprocess.DEVNULL)


def media_tools(project, native):
    for name in ("ffmpeg", "ffprobe", "ffplay"):
        run(native[name], "-version", cwd=project)
    spectrum = project / "sample spectrogram.png"
    run(
        native["ffmpeg"], "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-filter_complex", "showspectrumpic=s=320x128:legend=0", "-frames:v", "1", "-threads", "1", spectrum,
        cwd=project,
    )
    probe = subprocess.check_output([
        native["ffprobe"], "-v", "error", "-show_entries", "stream=codec_name,width,height",
        "-of", "json", spectrum,
    ], cwd=project, timeout=60)
    stream = json.loads(probe)["streams"][0]
    assert (stream["codec_name"], stream["width"], stream["height"]) == ("png", 320, 128), stream


def smoke(project):
    repo = os.environ["PACKAGE_REPO"]
    sha = os.environ["PACKAGE_SHA"]
    spec = f"git+https://github.com/{repo}.git#{sha}"
    npx = shutil.which("npx.cmd" if os.name == "nt" else "npx")
    assert npx, "npx is missing"
    unrelated = project / ".agents/skills/local/SKILL.md"
    unrelated.parent.mkdir(parents=True)
    unrelated.write_text("local skill")
    guide = project / "AGENTS.md"
    workflow_heading = "## Cine3 project workflow"
    index_heading = "## Cine3 skill index"
    if sys.platform != "linux":
        guide.write_text("Keep the production shot naming conventions.\n")
    if sys.platform == "darwin":
        bundled_guide = (Path(__file__).resolve().parents[1] / "AGENTS.md").read_text(encoding="utf-8")
        previous_index = bundled_guide.split(index_heading, 1)[1].split("\n## Cine3 ", 1)[0]
        with guide.open("a", encoding="utf-8") as stream:
            stream.write(f"\n{workflow_heading}\n\nUse progress/status.md for client approvals.\n")
            stream.write(f"\n{index_heading}{previous_index.rstrip()}\n")
    previous_guide = guide.read_bytes() if guide.exists() else b""
    bootstrap = [npx, "--yes", "--allow-git=root", spec]
    run(*bootstrap, cwd=project)
    check_skills(project, "first init")

    manifest = project / ".cine3/tools.json"
    native = json.loads(manifest.read_text(encoding="utf-8"))
    ocio = Path(json.loads((project / ".cine3/blender-env.json").read_text())["OCIO"])
    assert ocio.is_file()
    if os.name == "nt":
        activate = ["pwsh", "-NoProfile", "-Command", ". ./.cine3/activate.ps1; Write-Output $env:OCIO"]
    else:
        activate = ["sh", "-c", '. ./.cine3/activate; echo "$OCIO"']
    for override in (None, str(project / "custom.ocio")):
        env = {k: v for k, v in os.environ.items() if k not in ("OCIO", "CINE3_PROJECT_OCIO")}
        if override:
            env["OCIO"] = override
        actual = subprocess.check_output(activate, cwd=project, env=env, text=True).strip()
        assert actual == (override or str(ocio)), actual
    assert set(native) == {"blender", "ffmpeg", "ffprobe", "ffplay", "python", "oiiotool", "dot"}, native
    for name in native:
        path = Path(native[name])
        assert path.is_absolute() and path.is_file(), (name, path)
    assert not (project / ".cine3/bin").exists()
    if os.name == "nt":
        shell_lookup = ["pwsh", "-NoProfile", "-Command",
                        ". ./.cine3/activate.ps1; (Get-Command $env:CINE3_TEST_COMMAND).Source"]
    else:
        shell_lookup = ["sh", "-c", '. ./.cine3/activate; command -v "$CINE3_TEST_COMMAND"']
    for executable in native.values():
        env = {**os.environ, "CINE3_TEST_COMMAND": Path(executable).name}
        resolved = subprocess.check_output(shell_lookup, cwd=project, env=env, text=True).strip()
        assert Path(resolved).samefile(executable), (resolved, executable)
    instructions = guide.read_text(encoding="utf-8")
    assert "progress/status.md" in instructions
    assert guide.read_bytes().startswith(previous_guide)
    assert instructions.splitlines().count(workflow_heading) == 1
    assert instructions.splitlines().count(index_heading) == 1
    reference_heading = "## Cine3 Calibrite reference"
    assert instructions.splitlines().count(reference_heading) == 1
    reference = instructions.split(reference_heading, 1)[1].split("\n## ", 1)[0]
    assert "](.agents/skills/colour/SKILL.md)" in reference, reference
    index = instructions.split(index_heading, 1)[1]
    skills = Path(__file__).resolve().parents[1] / ".agents/skills"
    for source in skill_files(skills):
        if source.name == "SKILL.md":
            assert f"](.agents/skills/{source.relative_to(skills).as_posix()})" in index, source
    with guide.open("a", encoding="utf-8") as stream:
        stream.write("\nRetain the camera-native masters.\n")
    initialized_guide = guide.read_bytes()
    progress = project / "progress/status.md"
    assert progress.is_file()
    with progress.open("a", encoding="utf-8") as stream:
        stream.write("\nShot 1 grade approved for review.\n")
    saved_progress = progress.read_bytes()
    rejected = subprocess.run([*bootstrap, "-b"], cwd=project, capture_output=True, text=True, timeout=120)
    assert rejected.returncode and ".cine3/tools.json" in rejected.stderr, rejected
    run(*bootstrap, cwd=project)
    assert json.loads(manifest.read_text(encoding="utf-8")) == native
    assert unrelated.read_text() == "local skill"
    assert guide.read_bytes() == initialized_guide
    assert progress.read_bytes() == saved_progress
    check_skills(project, "repeat init")
    check_measurement(project, native)
    media_tools(project, native)
    for script in ("color_input_check.py", "colour.py", "image_statistics.py"):
        run(native["python"], Path(__file__).with_name(script).resolve(), cwd=project)
    if sys.platform == "linux":
        archive = Path(os.environ["RUNNER_TEMP"]) / "cine3-render"
        archive.mkdir()
        for filename in ("ocio-camera.blend", "ocio-camera.0001.exr"):
            shutil.copyfile(project / "progress" / filename, archive / filename)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 project ", dir=os.environ["RUNNER_TEMP"]) as directory:
        smoke(Path(directory).resolve())
