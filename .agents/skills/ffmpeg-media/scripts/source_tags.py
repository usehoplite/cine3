import argparse
import errno
import json
import os
from pathlib import Path
import subprocess
import tempfile


UNSPECIFIED = {None, "unknown", "unspecified", "reserved"}


def video_stream(probe, source):
    output = subprocess.check_output([
        probe, "-v", "error", "-select_streams", "V:0", "-show_entries",
        "stream=index,codec_name,color_space,color_range,color_transfer,color_primaries",
        "-of", "json", str(source),
    ])
    streams = json.loads(output)["streams"]
    if not streams:
        raise ValueError(f"No video stream found in {source}")
    return streams[0]


def publish(staged, destination):
    try:
        os.link(staged, destination)
    except OSError as error:
        if error.errno not in (errno.EPERM, errno.ENOSYS, errno.ENOTSUP):
            raise
        with destination.open("xb"):
            pass
        try:
            os.replace(staged, destination)
        except OSError:
            destination.unlink()
            raise


def repair(tools, source, destination, signal_range, video_only):
    before = video_stream(tools["ffprobe"], source)
    if before.get("color_space") not in UNSPECIFIED:
        return {"status": "matrix present", "path": str(source), "stream": before}
    codec = before["codec_name"]
    if codec not in {"h264", "hevc"}:
        raise ValueError(f"Bitstream matrix repair supports H.264 and HEVC. Found {codec}")
    if destination.exists():
        raise FileExistsError(destination)
    output_index = 0 if video_only else before["index"]
    full_range = signal_range == "full"
    range_tag = "pc" if full_range else "tv"
    bitstream_filter = (
        f"{codec}_metadata=video_full_range_flag={int(full_range)}:matrix_coefficients=1:"
        "colour_primaries=2:transfer_characteristics=2"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / destination.name
        subprocess.run([
            tools["ffmpeg"], "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-i", str(source),
            "-map", f"0:{before['index']}" if video_only else "0", "-copy_unknown", "-c", "copy",
            f"-bsf:{output_index}", bitstream_filter, f"-colorspace:{output_index}", "bt709",
            f"-color_range:{output_index}", range_tag, f"-color_trc:{output_index}", "unknown",
            f"-color_primaries:{output_index}", "unknown", str(staged),
        ], check=True)
        after = video_stream(tools["ffprobe"], staged)
        if (after.get("color_space") != "bt709" or after.get("color_range") != range_tag
                or after.get("color_transfer") not in UNSPECIFIED
                or after.get("color_primaries") not in UNSPECIFIED):
            raise ValueError(f"Remuxed video has unexpected colour tags: {after}")
        publish(staged, destination)
    return {"status": "repaired", "path": str(destination), "source_stream": before, "stream": after}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Repair a missing BT.709 matrix tag on camera log video")
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--range", choices=("full", "limited"), required=True,
                        help="signal range confirmed from the camera or a reference decode")
    parser.add_argument("--video-only", action="store_true", help="copy only the selected video stream")
    args = parser.parse_args()
    native = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    print(json.dumps(repair(native, args.source.resolve(strict=True), args.destination.resolve(),
                            args.range, args.video_only), indent=2))
