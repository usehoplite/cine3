import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys


COLOR_FIELDS = ("color_primaries", "color_transfer", "color_space", "color_range")
TARGETS = {
    "rec709": ((1, 1, 1), ("bt709", "bt709", "bt709", "tv")),
    "pq": ((9, 16, 9), ("bt2020", "smpte2084", "bt2020nc", "tv")),
    "hlg": ((9, 18, 9), ("bt2020", "arib-std-b67", "bt2020nc", "tv")),
}
STREAM_FIELDS = (
    "index", "id", "codec_type", "codec_name", "profile", "codec_tag_string",
    "width", "height", "sample_aspect_ratio", "display_aspect_ratio",
    "pix_fmt", "bits_per_raw_sample", "chroma_location", "field_order",
    "r_frame_rate", "avg_frame_rate", "time_base", "start_time", "duration", "nb_frames",
    "sample_rate", "channels", "channel_layout", "tags", "disposition", "side_data_list",
    *COLOR_FIELDS,
)


def read_at(file, position, length, end):
    if position + length > end:
        raise ValueError("Truncated MOV/MP4 metadata")
    file.seek(position)
    data = file.read(length)
    if len(data) != length:
        raise ValueError("Unexpected end of file")
    return data


def boxes(file, start, end):
    while start < end:
        size, kind = struct.unpack(">I4s", read_at(file, start, 8, end))
        payload = start + 8
        if size == 1:
            size = int.from_bytes(read_at(file, payload, 8, end), "big")
            payload += 8
        elif size == 0:
            size = end - start
        stop = start + size
        if not payload <= stop <= end:
            raise ValueError(f"Invalid {kind!r} box size at offset {start}")
        yield kind, payload, stop
        start = stop


def descendants(file, start, end, path):
    for kind, payload, stop in boxes(file, start, end):
        if kind == path[0]:
            if len(path) == 1:
                yield payload, stop
            else:
                yield from descendants(file, payload, stop, path[1:])


def colr_box(file, payload, end):
    kind = read_at(file, payload, 4, end)
    record = {"type": kind.decode("ascii", "replace")}
    if kind in (b"nclc", b"nclx"):
        record["primaries_transfer_matrix"] = list(struct.unpack(">HHH", read_at(file, payload + 4, 6, end)))
        if kind == b"nclx":
            flags = read_at(file, payload + 10, 1, end)[0]
            record["full_range"] = bool(flags & 0x80)
    return record


def container_color(path, format_name, stream):
    if "mov" not in format_name.split(","):
        return {"status": "unsupported", "reason": "Container inspection supports MOV/MP4 sample descriptions"}
    try:
        track_id = int(str(stream["id"]), 0)
        with path.open("rb") as file:
            for start, end in descendants(file, 0, os.fstat(file.fileno()).st_size, (b"moov", b"trak")):
                header = next(descendants(file, start, end, (b"tkhd",)), None)
                if header is None:
                    continue
                pos, limit = header
                version = read_at(file, pos, 1, limit)[0]
                if version not in (0, 1):
                    continue
                ident = read_at(file, pos + (20 if version else 12), 4, limit)
                if int.from_bytes(ident, "big") != track_id:
                    continue
                entries = []
                for pos, limit in descendants(file, start, end, (b"mdia", b"minf", b"stbl", b"stsd")):
                    version_flags, count = struct.unpack(">II", read_at(file, pos, 8, limit))
                    if version_flags or count != 1:
                        return {"status": "unsupported", "reason": "Expected a single version-0 video sample description"}
                    for kind, payload, stop in boxes(file, pos + 8, limit):
                        read_at(file, payload, 78, stop)
                        colors = [colr_box(file, a, b) for a, b in descendants(file, payload + 78, stop, (b"colr",))]
                        entries.append({"sample_entry": kind.decode("ascii", "replace"), "colr": colors})
                if len(entries) == 1:
                    return {"status": "inspected", "track_id": track_id, **entries[0]}
                break
    except (KeyError, ValueError) as exc:
        return {"status": "unverified", "reason": str(exc)}
    return {"status": "unverified", "reason": "Could not locate the selected track's visual sample description"}


def run(command, data=None):
    result = subprocess.run(command, input=data, capture_output=True, timeout=90)
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError(f"{Path(command[0]).name} exited {result.returncode}: {detail[-2000:]}")
    return result.stdout


def elementary_color(path, tools, stream):
    codec = stream.get("codec_name")
    if codec not in ("h264", "hevc"):
        return {"status": "unsupported", "reason": "Elementary sample inspection supports AVC and HEVC"}
    packet = run([
        tools["ffmpeg"], "-nostdin", "-v", "error", "-i", str(path), "-map", f"0:{stream['index']}",
        "-c:v", "copy", "-frames:v", "1", "-bsf:v", f"{codec}_mp4toannexb", "-f", codec, "pipe:1",
    ])
    if not packet:
        return {"status": "unverified", "reason": "No elementary sample copied"}
    evidence = json.loads(run([
        tools["ffprobe"], "-v", "error", "-f", codec, "-show_frames", "-show_entries",
        "frame=" + ",".join(COLOR_FIELDS) + ":frame_side_data", "-of", "json", "pipe:0",
    ], packet))
    frames = evidence.get("frames", [])
    if not frames:
        return {"status": "unverified", "reason": "No decoded frame in the opening elementary sample"}
    return {"status": "sampled", "scope": "FFprobe decoded opening elementary sample", "frame": frames[0]}


def compare(report, stream, target):
    numbers, expected = TARGETS[target]
    findings = []
    container = report["container_color"]
    if container["status"] != "inspected":
        findings.append(container["reason"])
    elif len(container["colr"]) != 1:
        findings.append(f"Expected one colr box, found {len(container['colr'])}")
    else:
        colr = container["colr"][0]
        if colr.get("primaries_transfer_matrix") != list(numbers):
            findings.append(f"Expected container primaries/transfer/matrix {numbers}, observed {colr}")
        if colr.get("full_range"):
            findings.append("Expected limited range in nclx, observed full range")
    sources = {"Container-aware FFprobe": stream}
    elementary = report["elementary_color"]
    if elementary["status"] == "sampled":
        sources["Elementary sample"] = elementary["frame"]
    else:
        findings.append(elementary["reason"])
    for name, values in sources.items():
        for field, desired in zip(COLOR_FIELDS, expected):
            if values.get(field) != desired:
                findings.append(f"{name} {field}: expected {desired}, observed {values.get(field, 'unspecified')}")
    return findings


def inspect(path, tools, index, target):
    if not path.is_file():
        raise ValueError(f"Expected a local video file: {path}")
    probe = json.loads(run([
        tools["ffprobe"], "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path),
    ]))
    videos = [stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"
              and not stream.get("disposition", {}).get("attached_pic")]
    selected = next((stream for stream in videos if index is None or stream["index"] == index), None)
    if selected is None:
        raise ValueError("No matching video stream; select a non-cover video stream by its absolute index")
    try:
        elementary = elementary_color(path, tools, selected)
    except (ValueError, subprocess.TimeoutExpired) as exc:
        elementary = {"status": "unverified", "reason": f"Could not inspect the opening elementary sample: {exc}"}
    report = {
        "file": str(path),
        "format": probe["format"],
        "streams": [{key: stream[key] for key in STREAM_FIELDS if key in stream} for stream in probe["streams"]],
        "selected_stream": selected["index"],
        "container_color": container_color(path, probe["format"]["format_name"], selected),
        "elementary_color": elementary,
    }
    if target:
        findings = compare(report, selected, target)
        report["color_check"] = {"target": target, "range": "limited", "matched": not findings, "findings": findings}
    return report


def main():
    parser = argparse.ArgumentParser(description="Inspect delivery streams and compare opening color signaling")
    parser.add_argument("file", type=Path)
    parser.add_argument("--stream", type=int, help="Absolute FFprobe video stream index (default: first non-cover video)")
    parser.add_argument("--expect", choices=TARGETS, help="Check limited-range YCbCr color signaling in AVC/HEVC MOV/MP4")
    args = parser.parse_args()
    try:
        tools = json.loads(Path(__file__).with_name("tools.json").read_bytes())
        report = inspect(args.file.resolve(), tools, args.stream, args.expect)
    except (KeyError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(bool(report.get("color_check", {}).get("findings")))


if __name__ == "__main__":
    sys.exit(main())
