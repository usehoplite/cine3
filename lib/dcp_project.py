import argparse
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path


PRESETS = {
    "2k-flat": (1998, 1080, "--twok", "185"),
    "2k-scope": (2048, 858, "--twok", "239"),
    "4k-flat": (3996, 2160, "--fourk", "185"),
    "4k-scope": (4096, 1716, "--fourk", "239"),
}


def check_master(master, width, height, fps, ffprobe):
    report = subprocess.check_output([
        ffprobe, "-v", "error", "-show_streams", "-of", "json", str(master)
    ])
    streams = json.loads(report)["streams"]
    picture = [s for s in streams if s["codec_type"] == "video"]
    sound = [s for s in streams if s["codec_type"] == "audio"]
    if len(picture) != 1 or len(sound) != 1 or len(streams) != 2:
        raise ValueError("Supply a master with one picture stream and one approved mix")
    video, audio = picture[0], sound[0]
    if (video["width"], video["height"]) != (width, height):
        raise ValueError(f"Conform the picture to the approved {width} x {height} framing first")
    if video.get("sample_aspect_ratio", "1:1") not in {"1:1", "N/A"}:
        raise ValueError("Conform the master to square pixels")
    if video.get("field_order", "unknown") not in {"progressive", "unknown"}:
        raise ValueError("Supply progressive picture")
    if any(Fraction(video[key]) != fps for key in ("avg_frame_rate", "r_frame_rate")):
        raise ValueError(f"Conform the master and mix to exactly {fps} fps")
    if video.get("pix_fmt") not in {"rgb48le", "rgb48be", "gbrp16le", "gbrp16be",
                                    "gbrp12le", "gbrp12be", "yuv444p12le", "yuv444p12be",
                                    "yuva444p12le", "yuva444p12be"}:
        raise ValueError("Supply a finished 12- or 16-bit RGB or 4:4:4 master")
    if audio.get("codec_name") not in {"pcm_s24le", "pcm_s24be"} or audio["sample_rate"] != "48000":
        raise ValueError("Supply 48 kHz 24-bit PCM")
    if audio.get("channel_layout") not in {"stereo", "5.1", "5.1(side)"}:
        raise ValueError("Supply a labelled stereo or 5.1 mix and verify its routing in the project")


def main():
    parser = argparse.ArgumentParser(description="Prepare an editable 2D SMPTE JPEG 2000 DCP project")
    parser.add_argument("preset", choices=PRESETS)
    parser.add_argument("master", type=Path)
    parser.add_argument("project", type=Path, help="Fresh authoring directory in scratch")
    parser.add_argument("--name", required=True)
    parser.add_argument("--kind", required=True, choices=("FTR", "SHR", "TLR", "TST", "ADV"))
    parser.add_argument("--input-colour", required=True, choices=("p3", "rec1886", "srgb"))
    parser.add_argument("--fps", type=int, choices=(24, 48), default=24)
    parser.add_argument("--creator", help="Path to dcpomatic2_create")
    args = parser.parse_args()
    width, height, resolution, ratio = PRESETS[args.preset]
    if args.fps == 48 and resolution == "--fourk":
        parser.error("The 48 fps house preset requires 2K")
    runtime = Path(__file__).resolve().parent
    project = args.project.resolve()
    if not project.is_relative_to(runtime.parent):
        parser.error("Choose a project directory inside cinescratch")
    creator = args.creator or shutil.which("dcpomatic2_create")
    if not creator:
        bundled = Path("/Applications/DCP-o-matic 2.app/Contents/MacOS/dcpomatic2_create")
        if not bundled.is_file():
            parser.error("Install DCP-o-matic 2.18 or later, or supply --creator")
        creator = str(bundled)
    ffprobe = json.loads((runtime / "tools.json").read_bytes())["ffprobe"]
    master = args.master.resolve(strict=True)
    try:
        check_master(master, width, height, args.fps, ffprobe)
    except (ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    project.mkdir(parents=True)
    subprocess.run([
        creator, "--output", str(project), "--name", args.name, "--dcp-content-type", args.kind,
        "--standard", "SMPTE", "--twod", "--no-encrypt", resolution, "--container-ratio", ratio,
        "--dcp-frame-rate", str(args.fps), "--video-bit-rate", "230", "--audio-channels", "6",
        "--colourspace", args.input_colour, str(master)
    ], check=True)
    print(f"Open {project} in DCP-o-matic to check the composition and make the DCP")


if __name__ == "__main__":
    main()
