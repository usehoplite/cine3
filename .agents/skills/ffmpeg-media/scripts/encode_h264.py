import argparse
import json
import os
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path


def encode(args):
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    count = args.end - args.start + 1
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    duration = f"{float(count / args.fps):.9f}"
    range_tag = "tv" if args.range == "limited" else "pc"
    command = [
        tools["ffmpeg"], "-nostdin", "-n", "-xerror", "-v", "error", "-framerate", str(args.fps),
        "-start_number", str(args.start), "-start_number_range", "1", "-i", args.sequence,
    ]
    if args.dither == "fsb":
        command.extend(["-filter_threads", "1"])
    if args.audio:
        command.extend(["-ss", str(args.audio_offset), "-i", str(args.audio.resolve(strict=True))])
    command.extend(["-map", "0:v:0"])
    if args.audio:
        command.extend(["-map", "1:a:0", "-c:a", "aac"])
    filtergraph = (
        "scale=in_range=full:out_range=full:out_color_matrix=bt709,format=yuv444p12le,"
        f"colorspace=iall=bt709:all=bt709:itrc={args.transfer}:trc={args.transfer}:"
        f"irange=pc:range={range_tag}:format=yuv420p:dither={args.dither}"
    )
    command.extend([
        "-vf", filtergraph, "-fps_mode:v", "passthrough", "-t", duration, "-c:v", "libx264", "-crf", str(args.crf),
        "-maxrate", args.maxrate, "-bufsize", args.bufsize, "-color_range", range_tag,
        "-color_primaries", "bt709", "-color_trc", args.transfer, "-colorspace", "bt709",
        "-movflags", "+faststart+write_colr",
    ])
    with tempfile.TemporaryDirectory(prefix=".cine3-encode-", dir=output.parent) as directory:
        movie = Path(directory) / "encode.mp4"
        subprocess.run([*command, str(movie)], check=True)
        probe = subprocess.check_output([
            tools["ffprobe"], "-v", "error", "-show_streams", "-of", "json", str(movie),
        ])
        streams = json.loads(probe)["streams"]
        video = next(stream for stream in streams if stream["codec_type"] == "video")
        expected = {
            "nb_frames": str(count), "codec_name": "h264", "color_range": range_tag,
            "color_space": "bt709", "color_transfer": args.transfer, "color_primaries": "bt709",
        }
        for field, value in expected.items():
            if video.get(field) != value:
                raise ValueError(f"Encoded {field} is {video.get(field)!r}, expected {value!r}")
        if Fraction(video["avg_frame_rate"]) != args.fps:
            raise ValueError(f"Encoded frame rate is {video['avg_frame_rate']}, expected {args.fps}")
        if args.audio and not any(s["codec_name"] == "aac" for s in streams):
            raise ValueError("Encoded audio stream is missing")
        output.touch(exist_ok=False)
        try:
            os.replace(movie, output)
        except OSError:
            output.unlink()
            raise
    print(json.dumps({"output": str(output), "streams": streams}, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Encode a display-referred Rec.709-primary RGB sequence to H.264")
    parser.add_argument("sequence", help="FFmpeg image2 pattern such as progress/frame.%06d.tiff")
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fps", type=Fraction, default=Fraction(24000, 1001))
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--audio-offset", type=float, default=0, help="Source audio offset in seconds")
    parser.add_argument("--crf", type=int, choices=range(52), metavar="0..51", default=18)
    parser.add_argument("--maxrate", default="100M")
    parser.add_argument("--bufsize", default="200M")
    parser.add_argument("--range", choices=("limited", "full"), default="limited")
    parser.add_argument("--transfer", choices=("bt709", "iec61966-2-1"), default="bt709")
    parser.add_argument("--dither", choices=("fsb", "none"), default="fsb",
                        help="Floyd–Steinberg error diffusion or rounding when quantizing to 8-bit YUV")
    args = parser.parse_args()
    if args.start < 0 or args.end < args.start or args.fps <= 0:
        parser.error("Use an inclusive nonnegative image2 frame range and a positive frame rate")
    if args.audio_offset < 0 or (args.audio_offset and not args.audio):
        parser.error("Use --audio with a nonnegative --audio-offset")
    if args.output.suffix.lower() != ".mp4" or Path(args.sequence).suffix.lower() not in {".png", ".tif", ".tiff"}:
        parser.error("Supply display-encoded RGB PNG or TIFF frames and an .mp4 destination")
    encode(args)


if __name__ == "__main__":
    main()
