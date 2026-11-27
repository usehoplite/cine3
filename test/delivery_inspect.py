import json
from pathlib import Path
import subprocess
import tempfile

from delivery_proof import exercise_proof


def run_inspector(scratch, tools, video, *args, expected=0):
    result = subprocess.run([
        tools["python"], scratch / ".cine3/delivery_inspect.py", video, *args,
    ], cwd=scratch, capture_output=True, timeout=60)
    assert result.returncode == expected, (result.returncode, result.stdout, result.stderr)
    return json.loads(result.stderr if expected == 2 else result.stdout)


def exercise(scratch, directory, tools):
    clean = directory / "tagged sample.mp4"
    encode = [
        tools["ffmpeg"], "-nostdin", "-v", "error", "-f", "lavfi", "-i", "color=gray:size=64x64:rate=24",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "0:v", "-map", "1:a",
        "-t", "0.125", "-c:v", "libx264", "-threads:v", "1", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
        "-color_primaries:v:1", "bt2020", "-color_trc:v:1", "arib-std-b67", "-colorspace:v:1", "bt2020nc",
        "-filter:v:0", "setparams=color_primaries=bt709:color_trc=bt709",
        "-filter:v:1", "setparams=color_primaries=bt2020:color_trc=arib-std-b67",
        "-movflags", "+write_colr",
    ]
    subprocess.run([*encode, clean], check=True, timeout=60)
    report = run_inspector(scratch, tools, clean, "--expect", "rec709")
    assert report["color_check"]["matched"] and report["selected_stream"] == 0, report
    assert report["container_color"]["colr"] == [
        {"type": "nclx", "primaries_transfer_matrix": [1, 1, 1], "full_range": False},
    ]
    assert report["elementary_color"]["frame"]["color_transfer"] == "bt709"
    assert report["streams"][2]["channels"] == 2
    report = run_inspector(scratch, tools, clean, "--stream", "1", "--expect", "hlg")
    assert report["selected_stream"] == 1 and report["color_check"]["matched"]
    assert report["container_color"]["colr"][0]["primaries_transfer_matrix"] == [9, 18, 9]
    assert "error" in run_inspector(scratch, tools, clean, "--stream", "2", expected=2)

    original = clean.read_bytes()
    packets = subprocess.run([
        tools["ffprobe"], "-v", "error", "-select_streams", "0", "-show_packets",
        "-show_entries", "packet=pos,size", "-of", "json", clean,
    ], check=True, capture_output=True, timeout=60)
    damaged = bytearray(original)
    for packet in json.loads(packets.stdout)["packets"]:
        start, length = int(packet["pos"]), int(packet["size"])
        damaged[start:start + length] = b"\xff" * length
    invalid_sample = directory / "invalid-elementary-sample.mp4"
    invalid_sample.write_bytes(damaged)
    report = run_inspector(scratch, tools, invalid_sample)
    assert report["container_color"]["status"] == "inspected" and report["streams"][2]["channels"] == 2
    assert report["elementary_color"]["status"] == "unverified", report
    assert not run_inspector(scratch, tools, invalid_sample, "--expect", "rec709", expected=1)["color_check"]["matched"]

    marker = bytes.fromhex("636f6c726e636c7800010001000100")
    assert original.count(marker) == 1
    for name, replacement, finding in (
        ("missing-colr", b"free" + marker[4:], "Expected one colr"),
        ("wrong-transfer", marker[:10] + bytes.fromhex("000d") + marker[12:], "Expected container primaries"),
        ("wrong-range", marker[:-1] + bytes([128]), "Expected limited range in nclx"),
    ):
        variant = directory / f"{name}.mp4"
        variant.write_bytes(original.replace(marker, replacement))
        report = run_inspector(scratch, tools, variant, "--expect", "rec709", expected=1)
        assert report["elementary_color"]["frame"]["color_transfer"] == "bt709"
        assert any(finding in detail for detail in report["color_check"]["findings"]), report

    hlg_marker = bytes.fromhex("636f6c726e636c7800090012000900")
    assert original.count(hlg_marker) == 1
    masked = directory / "rec709-container-hlg-bitstream.mp4"
    masked.write_bytes(original.replace(hlg_marker, marker))
    report = run_inspector(scratch, tools, masked, "--stream", "1", "--expect", "rec709", expected=1)
    assert report["container_color"]["colr"][0]["primaries_transfer_matrix"] == [1, 1, 1]
    assert any("Elementary sample color_transfer" in detail for detail in report["color_check"]["findings"])

    wrong = directory / "incorrect-srgb-tags.mp4"
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-i", clean, "-map", "0", "-c", "copy",
        "-bsf:v:0", "h264_metadata=transfer_characteristics=13", "-color_trc:v:0", "iec61966-2-1",
        "-movflags", "+write_colr", wrong,
    ], check=True, timeout=60)
    report = run_inspector(scratch, tools, wrong, "--expect", "rec709", expected=1)
    assert report["container_color"]["colr"][0]["primaries_transfer_matrix"] == [1, 13, 1], report
    assert report["elementary_color"]["frame"]["color_transfer"] == "iec61966-2-1"
    repaired = directory / "repaired.mp4"
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-i", wrong, "-map", "0", "-c", "copy",
        "-bsf:v:0", "h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
        "-color_range:v:0", "tv", "-color_primaries:v:0", "bt709", "-color_trc:v:0", "bt709",
        "-colorspace:v:0", "bt709", "-movflags", "+write_colr", repaired,
    ], check=True, timeout=60)
    report = run_inspector(scratch, tools, repaired, "--expect", "rec709")
    assert report["color_check"]["matched"] and report["streams"][2]["channels"] == 2
    assert run_inspector(scratch, tools, repaired, "--stream", "1", "--expect", "hlg")["color_check"]["matched"]
    hashes = []
    for video in (wrong, repaired):
        hashes.append(subprocess.run([
            tools["ffmpeg"], "-v", "error", "-i", video, "-map", "0:v:0", "-c:v", "rawvideo",
            "-pix_fmt", "yuv420p", "-f", "hash", "-hash", "sha256", "pipe:1",
        ], check=True, capture_output=True, timeout=60).stdout)
    assert hashes[0] == hashes[1], hashes

    mov = directory / "sample.mov"
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-i", clean, "-map", "0:v:0", "-c", "copy", "-movflags", "+write_colr", mov,
    ], check=True, timeout=60)
    report = run_inspector(scratch, tools, mov, "--expect", "rec709")
    assert report["container_color"]["colr"] == [{"type": "nclc", "primaries_transfer_matrix": [1, 1, 1]}]

    pq = directory / "sample-pq.mp4"
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-f", "lavfi", "-i", "color=gray:size=64x64:rate=24",
        "-frames:v", "1", "-vf", "setparams=color_primaries=bt2020:color_trc=smpte2084",
        "-c:v", "libx265", "-pix_fmt", "yuv420p10le",
        "-x265-params", "pools=none:frame-threads=1:log-level=error", "-color_range", "tv",
        "-color_primaries", "bt2020", "-color_trc", "smpte2084", "-colorspace", "bt2020nc",
        "-movflags", "+write_colr", pq,
    ], check=True, timeout=60)
    report = run_inspector(scratch, tools, pq, "--expect", "pq")
    assert report["container_color"]["colr"][0]["primaries_transfer_matrix"] == [9, 16, 9]
    assert report["elementary_color"]["frame"]["color_transfer"] == "smpte2084"

    raw = directory / "sample.h264"
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-i", clean, "-map", "0:v:0", "-c", "copy",
        "-bsf:v", "h264_mp4toannexb", "-f", "h264", raw,
    ], check=True, timeout=60)
    assert run_inspector(scratch, tools, raw)["container_color"]["status"] == "unsupported"
    assert not run_inspector(scratch, tools, raw, "--expect", "rec709", expected=1)["color_check"]["matched"]
    assert "error" in run_inspector(scratch, tools, directory / "nonexistent.mp4", expected=2)


if __name__ == "__main__":
    scratch = Path.cwd()
    if (scratch / "cinescratch/.cine3/tools.json").is_file():
        scratch /= "cinescratch"
    tools = json.loads((scratch / ".cine3/tools.json").read_bytes())
    with tempfile.TemporaryDirectory(dir=scratch) as temporary:
        exercise(scratch, Path(temporary), tools)
        exercise_proof(scratch, Path(temporary), tools)
