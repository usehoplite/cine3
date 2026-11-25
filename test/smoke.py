import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from look_smoke import check_look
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
    local_bin = project / ".cine3/bin"
    for name in ("ffmpeg", "ffprobe", "ffplay"):
        run(native[name] if os.name == "nt" else local_bin / name, "-version", cwd=project)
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
    with Image.open(spectrum) as image:
        assert image.convert("L").getextrema()[0] < image.convert("L").getextrema()[1]
    scene = project / "test scene.blend"
    run(
        native["blender"] if os.name == "nt" else local_bin / "blender",
        "--background", "--factory-startup", "--python-exit-code", "1",
        "--python-expr", "import bpy, os; bpy.data.objects['Cube'].name = 'Cine3 mesh'; "
        "bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('test scene.blend'), compress=False)",
        cwd=project,
    )
    assert scene.stat().st_size > 1024
    run(
        native["blender"], "--background", scene, "--python-exit-code", "1",
        "--python-expr", "import bpy; assert bpy.data.objects['Cine3 mesh'].type == 'MESH'",
        cwd=project,
    )


def check_encode_preflight(project, native):
    directory = project / "encode fixture"
    frames = directory / "progress"
    frames.mkdir(parents=True)
    for frame in range(1001, 1011):
        shutil.copyfile(project / "grade.0001.png", frames / f"graded.{frame:04}.png")
    run(native["ffmpeg"], "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-c:a", "pcm_s16le", "source.mov", cwd=directory)
    guide = (project / ".agents/skills/ffmpeg-media/SKILL.md").read_text(encoding="utf-8")
    example = guide.split("```bash\n", 1)[1].split("\n```", 1)[0]
    env = {**os.environ, "PATH": str(project / ".cine3/bin") + os.pathsep + os.environ["PATH"]}
    run("bash", "-eu", "-o", "pipefail", "-c", example, cwd=directory, env=env)
    probe = subprocess.check_output([native["ffprobe"], "-v", "error", "-count_frames", "-show_streams",
                                     "-show_frames", "-of", "json", frames / "encode-test.mp4"])
    report = json.loads(probe)
    video, audio = report["streams"]
    assert video["nb_read_frames"] == "10" and video["avg_frame_rate"] == "24000/1001", video
    assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p", video
    assert audio["codec_name"] == "aac", audio
    tags = dict(color_range="tv", color_space="bt709", color_primaries="bt709", color_transfer="bt709")
    pictures = [f for f in report["frames"] if f["media_type"] == "video"]
    assert len(pictures) == 10
    for info in [video, *pictures]:
        assert all(info.get(key) == value for key, value in tags.items()), info


def capture_panels(project, native, saved, natron_env):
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
        **natron_env,
        "CINE3_CAPTURE_DIR": str(capture_dir),
        "CINE3_CAPTURE_NODE": "Balance",
        "CINE3_CAPTURE_FRAME": "1",
        "CINE3_CAPTURE_QUIT": "1",
        "LIBGL_ALWAYS_SOFTWARE": "1",
        "XDG_CONFIG_HOME": str(config.parents[1]),
    }
    manifest = capture_dir / "capture.json"
    try:
        run(
            "xvfb-run", "-a", "-s", "-screen 0 1600x1000x24 +extension GLX",
            native["Natron"], "--onload", capture_script, saved,
            cwd=project, env=env, timeout=120,
        )
    finally:
        if manifest.exists():
            print(manifest.read_text(encoding="utf-8"), flush=True)
    report = json.loads(manifest.read_text(encoding="utf-8"))
    assert report["status"] == "ok", report
    panels = {}
    for name in ("node-graph", "viewer", "histogram"):
        with Image.open(capture_dir / f"{name}.png") as image:
            assert min(image.size) >= 64, (name, image.size)
            image = image.convert("RGB")
            if name == "node-graph":
                previous_right = 0
                for node in ("Plate", "Balance", "Delivery"):
                    x, y, width, height = report["graph_bounds"][node]
                    assert width >= 35 and height >= 12, (node, width, height)
                    assert x > previous_right and y >= 0, (node, x, y, previous_right)
                    assert x + width <= image.width and y + height <= image.height, (node, report)
                    box = image.crop((round(x), round(y), round(x + width), round(y + height)))
                    assert box.convert("L").entropy() > 1.0, (node, box.getextrema())
                    previous_right = x + width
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
    for name in ("Natron", "NatronRenderer", "blender", "ffmpeg", "ffprobe", "ffplay", "python", "oiiotool", "dot"):
        path = Path(native[name])
        assert path.is_absolute() and path.is_file(), (name, path)
    settings = json.loads((project / ".cine3/natron-env.json").read_text(encoding="utf-8"))
    assert Path(settings["OCIO"]).is_file()
    assert Path(settings["NATRON_PLUGIN_PATH"]).is_dir()
    natron_env = {**os.environ, **settings}
    if os.name == "nt":
        run(
            "pwsh", "-NoProfile", "-Command",
            "$ErrorActionPreference = 'Stop'; . ./.cine3/activate.ps1; "
            "$tools = Get-Content -Raw ./.cine3/tools.json | ConvertFrom-Json -AsHashtable; "
            "foreach ($name in $tools.Keys) { "
            "$selected = (Get-Command -Name $name | Select-Object -First 1).Source; "
            "$wrapper = Join-Path $PWD ('.cine3/bin/' + $name + '.cmd'); "
            "$expected = if (Test-Path $wrapper) { (Resolve-Path $wrapper).Path } else { $tools[$name] }; "
            "if ($selected -ne $expected) { "
            "$all = (Get-Command -Name $name -All).Source -join ', '; "
            "throw \"$name resolves to '$selected', expected '$expected', candidates: $all\" } }",
            cwd=project,
        )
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
    native_help = subprocess.run([native["NatronRenderer"], "--help"], cwd=project, capture_output=True, timeout=60)
    forwarded_help = subprocess.run([*bootstrap, "--help"], cwd=project, capture_output=True, timeout=120)
    assert "--writer" in native_help.stdout.decode(errors="replace"), native_help
    assert native_help.returncode == forwarded_help.returncode, forwarded_help
    assert native_help.stdout.strip() in forwarded_help.stdout, forwarded_help
    assert json.loads(manifest.read_text(encoding="utf-8")) == native
    assert unrelated.read_text() == "local skill"
    assert guide.read_bytes() == initialized_guide
    assert progress.read_bytes() == saved_progress
    check_skills(project, "repeat init")
    recipe = project / ".agents/skills/natron-grading/scripts/balance.py"
    renderer = project / ".cine3/bin" / ("NatronRenderer.cmd" if os.name == "nt" else "NatronRenderer")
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
    probe = project / ".agents/skills/natron-inspection/scripts/compare_node.py"
    comparison = project / "progress/balance-f1"
    run(native["python"], probe, saved, "Balance", "1", comparison, "--crop", "0", "0", "24", "24", cwd=project)
    channels = json.loads((comparison / "comparison.json").read_text())["channels"]
    assert channels["R"]["mean_on"] > channels["R"]["mean_off"], channels
    assert channels["B"]["mean_on"] < channels["B"]["mean_off"], channels
    check_measurement(project, native)
    colour_check = Path(__file__).with_name("colour.py").resolve()
    run(native["python"], colour_check, cwd=project)
    color_check = Path(__file__).with_name("color_input_check.py").resolve()
    run(native["python"], color_check, cwd=project, env=natron_env)
    override = project / "alternate frame ####.png"
    analysis = Path(__file__).with_name("image_statistics.py").resolve()
    run(native["NatronRenderer"], "-l", analysis, "-w", "Delivery", override, "1-1", saved, cwd=project, env=natron_env)
    statistics = json.loads((project / "image-statistics.json").read_text(encoding="utf-8"))
    for low, mean, high in zip(statistics["statMin"][:3], statistics["statMean"][:3], statistics["statMax"][:3], strict=True):
        assert low < mean < high and mean > 0.0, statistics
    with Image.open(project / "alternate frame 0001.png") as image:
        assert image.convert("RGB").tobytes() == rgb.tobytes()
    if sys.platform == "linux":
        check_encode_preflight(project, native)
        capture_panels(project, native, saved, natron_env)
    media_tools(project, native)
    check_look(project, renderer)
    nested = project / "progress/stock-f1"
    run(native["python"], probe, project / "look-preset.ntp", "ArtificialStock.Warmth85", "1", nested,
        "--tap", "ArtificialStock.FromCineon", cwd=project)
    residual = json.loads((nested / "comparison.json").read_text())["channels"]
    assert residual["B"]["rms_delta"] > 0, residual


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 project ", dir=os.environ["RUNNER_TEMP"]) as directory:
        smoke(Path(directory))
