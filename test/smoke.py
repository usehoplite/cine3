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
    audio_path = directory / "source.mov"
    run(native["ffmpeg"], "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
        "-c:a", "pcm_s16le", audio_path, cwd=project)
    encode = [native["python"], project / ".agents/skills/ffmpeg-media/scripts/encode_h264.py",
              frames / "graded.%04d.png", "1001"]
    run(*encode, "1010", frames / "encode-test.mp4", "--audio", audio_path, cwd=project)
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
    elementary = frames / "video.h264"
    run(native["ffmpeg"], "-v", "error", "-i", frames / "encode-test.mp4", "-map", "0:v:0",
        "-c:v", "copy", "-bsf:v", "h264_mp4toannexb", elementary, cwd=project)
    bitstream = json.loads(subprocess.check_output([
        native["ffprobe"], "-v", "error", "-show_streams", "-of", "json", elementary,
    ]))["streams"][0]
    assert all(bitstream.get(key) == value for key, value in tags.items()), bitstream
    incomplete = frames / "incomplete.mp4"
    result = subprocess.run([*encode, "1011", incomplete], cwd=project, capture_output=True)
    assert result.returncode and b"nb_frames" in result.stderr and not incomplete.exists(), result

    width, height = 128, 32
    codes = [8192 + 64 * x for x in range(width)]
    row = b"".join(value.to_bytes(2, "little") * 3 for value in codes)
    subprocess.run([native["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb48le",
                    "-video_size", f"{width}x{height}", "-i", "-", "-frames:v", "1", "-threads", "1",
                    "-pix_fmt", "rgb48be", frames / "gradient.0001.png"],
                   input=row * height, cwd=project, check=True, timeout=60)
    luma = {}
    for dither in ("none", "fsb"):
        output = frames / (dither + ".mp4")
        run(native["python"], project / ".agents/skills/ffmpeg-media/scripts/encode_h264.py",
            frames / "gradient.%04d.png", "1", "1", output, "--dither", dither,
            "--transfer", "iec61966-2-1", "--crf", "0", cwd=project)
        decoded = subprocess.check_output([native["ffmpeg"], "-v", "error", "-i", output,
                                          "-map", "0:v:0", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"])
        luma[dither] = decoded[:width * height]
        for x, code in enumerate(codes):
            mean = sum(luma[dither][x::width]) / height
            assert abs(mean - (16 + 219 * code / 65535)) < 2, (dither, x, mean)
    assert luma["fsb"] != luma["none"], "Dithering did not change the 16-bit gradient’s luma samples"


def save_inspection(project, native, fixture):
    directory = Path(os.environ["RUNNER_TEMP"]) / "cine3-inspection"
    directory.mkdir()
    frame = directory / "graded-portrait.png"
    shutil.copyfile(project / "grade.0001.png", frame)
    shutil.copyfile(project / "progress/grade.svg", directory / "graph.svg")
    shutil.copyfile(project / "progress/balance-f1/comparison.json", directory / "balance.json")
    shutil.copytree(project / "progress/inspect-delivery", directory / "delivery-tap")
    shutil.copyfile(project / "progress/movie-benchmark.json", directory / "movie-benchmark.json")
    parade = directory / "rgb-parade.png"
    run(native["ffmpeg"], "-v", "error", "-i", frame, "-vf", "format=gbrp,waveform=display=parade:components=7",
        "-frames:v", "1", "-threads", "1", parade, cwd=project)
    with Image.open(parade) as image:
        assert image.convert("L").entropy() > 0.1

    demo = directory / "portrait"
    demo.mkdir()
    source = demo / "portrait.png"
    shutil.copyfile(fixture, source)
    grading = project / ".agents/skills/blender-grading"
    baseline = project / "progress/portrait-v001.blend"
    run(native["blender"], "-b", "--factory-startup", "--python-exit-code", "1",
        "-P", grading / "scripts/grade.py", "--", source, baseline, "--input-space", "sRGB",
        "--display", "sRGB", "--format", "PNG", "--output", project / "progress/portrait.####", cwd=project)
    run(native["blender"], "-b", baseline, "--python-exit-code", "1",
        "-P", grading / "examples/portrait.py", "--", demo, "--display", "sRGB", cwd=project)
    assert (demo / "portrait-v002.blend").stat().st_size > 1024
    with Image.open(source) as image, Image.open(demo / "balanced.png") as balanced, Image.open(demo / "graded.png") as graded:
        assert image.size == balanced.size == graded.size
        assert balanced.convert("L").entropy() > 1 and graded.convert("L").entropy() > 1
        assert balanced.convert("RGB").tobytes() != graded.convert("RGB").tobytes()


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
    native_help = subprocess.run([native["blender"], "--help"], cwd=project, capture_output=True, timeout=60)
    forwarded_help = subprocess.run([*bootstrap, "--help"], cwd=project, capture_output=True, timeout=120)
    assert "--background" in native_help.stdout.decode(errors="replace"), native_help
    assert native_help.returncode == forwarded_help.returncode, forwarded_help
    assert native_help.stdout.strip() in forwarded_help.stdout, forwarded_help
    assert json.loads(manifest.read_text(encoding="utf-8")) == native
    assert unrelated.read_text() == "local skill"
    assert guide.read_bytes() == initialized_guide
    assert progress.read_bytes() == saved_progress
    check_skills(project, "repeat init")
    renderer = native["blender"] if os.name == "nt" else project / ".cine3/bin/blender"
    recipe = project / ".agents/skills/blender-grading/scripts/grade.py"
    fixture = Path(__file__).with_name("portrait.png")
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == "88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5"
    with Image.open(fixture) as portrait:
        plate = portrait.convert("RGB")
    plate.paste((128, 128, 128), (0, 0, 24, 24))
    plate_path = project / "plate.png"
    plate.save(plate_path)
    saved = project / "progress/balance-v001.blend"
    run(renderer, "-b", "--factory-startup", "--python-exit-code", "1", "-P", recipe, "--",
        plate_path, saved, "--input-space", "sRGB", "--gains", "1.15", "1.0", "0.85",
        "--frames", "2", "--format", "PNG", "--output", project / "grade.####", cwd=project)
    assert saved.is_file(), saved
    run(*bootstrap, "-b", saved.relative_to(project), "-f", "1", cwd=project,
        env={**os.environ, "PWD": str(Path(__file__).resolve().parent)})
    with Image.open(project / "grade.0001.png") as image:
        assert image.size == plate.size, image.size
        rgb = image.convert("RGB")
        red, green, blue = rgb.getpixel((12, 12))
        assert red > green > blue, (red, green, blue)
    probe = project / ".agents/skills/blender-inspection/scripts/compare_node.py"
    comparison = project / "progress/balance-f1"
    run(native["python"], probe, saved, "Balance", "1", comparison, "--crop", "0", "0", "24", "24", cwd=project)
    channels = json.loads((comparison / "comparison.json").read_text())["channels"]
    assert channels["R"]["mean_on"] > channels["R"]["mean_off"], channels
    assert channels["B"]["mean_on"] < channels["B"]["mean_off"], channels
    check_measurement(project, native)
    colour_check = Path(__file__).with_name("colour.py").resolve()
    run(native["python"], colour_check, cwd=project)
    color_check = Path(__file__).with_name("color_input_check.py").resolve()
    run(native["python"], color_check, cwd=project)
    analysis = Path(__file__).with_name("image_statistics.py").resolve()
    run(native["python"], analysis, saved, cwd=project)
    if sys.platform == "linux":
        save_inspection(project, native, fixture)
    check_encode_preflight(project, native)
    media_tools(project, native)
    check_look(project, renderer)
    nested = project / "progress/stock-f1"
    run(native["python"], probe, project / "look-preset.blend", "Look/Halation", "1", nested,
        "--tap", "Look", cwd=project)
    residual = json.loads((nested / "comparison.json").read_text())["channels"]
    assert residual["R"]["rms_delta"] > 0, residual


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 project ", dir=os.environ["RUNNER_TEMP"]) as directory:
        smoke(Path(directory).resolve())
