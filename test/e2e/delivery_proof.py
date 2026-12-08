import json
import re
import shlex
import struct
import subprocess


def check_review_still(guide, directory, tools):
    recipes = guide.split("## Review stills and headless scopes")[1]
    still, scopes = re.findall(r"^```sh\n(.+?)^```", recipes, flags=re.MULTILINE | re.DOTALL)
    for command in [*still.strip().splitlines(), scopes]:
        tool, *args = shlex.split(command)
        subprocess.run([tools[tool], *args], cwd=directory, check=True, timeout=60)
    shape = subprocess.check_output([
        tools["ffprobe"], "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
        "-of", "csv=p=0", directory / "progress/review-scopes.png",
    ], timeout=30)
    assert shape.strip() == b"1536,512", shape


def exercise_proof(scratch, directory, tools):
    master = directory / "progress/master"
    master.mkdir(parents=True)
    proof_color = (54000, 12000, 38000)
    frames = bytearray()
    for number in range(81, 91):
        color = proof_color if number == 85 else (26000, 33000, 46000)
        row = bytes(6 * 64) + b"\xff" * (6 * 64) + struct.pack("<3H", *color) * 128
        frames.extend(row * 192)
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb48le", "-video_size", "256x192",
        "-i", "pipe:0", "-pix_fmt", "rgb48le", "-start_number", "81", master / "frame.%04d.tif",
    ], input=frames, check=True, timeout=60)

    guide = scratch.parent / ".agents/skills/video-delivery/references/signal-and-encode.md"
    recipes = guide.read_text(encoding="utf-8")
    check_review_still(recipes, directory, tools)
    examples = recipes.split("## Investigate missing or conflicting metadata")[0]
    means = []
    proof_stream = None
    for block in re.findall(r"^```sh\n(.+?)^```", examples, flags=re.MULTILINE | re.DOTALL):
        for line in block.strip().splitlines():
            name, *args = shlex.split(line)
            if name == "python":
                args[0] = scratch / args[0]
            result = subprocess.run([tools[name], *args], cwd=directory, capture_output=True, text=True, timeout=90)
            assert result.returncode == 0, (line, result.stdout, result.stderr)
            if name == "python":
                report = json.loads(result.stdout)
                assert report["color_check"]["matched"], report
                proof_stream, = report["streams"]
            if name == "oiiotool":
                average = re.search(r"Stats Avg:\s*([.\d ]+?)\s*\((?:of (\d+)|float)\)", result.stdout)
                assert average, result.stdout
                means.append([float(value) / int(average[2] or 1) for value in average[1].split()])
    assert proof_stream and proof_stream["avg_frame_rate"] == "24000/1001" and proof_stream["nb_frames"] == "10"
    source, decoded = means
    expected = [value / 65535 for value in proof_color]
    assert len(source) == len(decoded) == 3
    assert max(abs(a - b) for a, b in zip(expected, source)) < 0.0001, (expected, source)
    assert max(abs(a - b) for a, b in zip(source, decoded)) < 0.018, (source, decoded)
    levels = (directory / "progress/proof-levels.txt").read_text()
    for field, expected_code in (("YLOW", 16), ("YHIGH", 235)):
        codes = re.findall(rf"lavfi\.signalstats\.{field}=(\d+)", levels)
        assert len(codes) == 10 and all(abs(int(code) - expected_code) <= 2 for code in codes), (field, codes)

    bars = subprocess.run([
        tools["ffmpeg"], "-v", "error", "-i", directory / "progress/control-709.mp4", "-frames:v", "1",
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-f", "rawvideo", "pipe:1",
    ], check=True, capture_output=True, timeout=60).stdout
    assert len(bars) == 1280 * 720 * 3 // 2
    patches = [(240, 600, 16), (500, 600, 235), (782, 600, 12), (874, 600, 20), (966, 600, 25)]
    patches.extend([(1046, 510, 230), (1062, 510, 235), (1078, 510, 240)])
    for x, y, code in patches:
        sample = bars[y * 1280 + x]
        assert abs(sample - code) <= 2, (x, y, code, sample)
