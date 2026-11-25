import argparse
import glob
import json
import math
from pathlib import Path
import re
import subprocess

import numpy as np
import OpenImageIO as oiio


LUMA = np.array([0.272229, 0.674082, 0.053689])
CONFIG = Path(__file__).resolve().parents[2] / "natron-grading/ocio/config.ocio"
CELL_WIDTH, CELL_HEIGHT = 192, 108


def scan_interval(ffmpeg, clip, start, seconds, step):
    filters = (
        f"select='not(mod(n,{step}))',showinfo=checksum=0,"
        f"scale={CELL_WIDTH}:{CELL_HEIGHT}:force_original_aspect_ratio=decrease,"
        f"pad={CELL_WIDTH}:{CELL_HEIGHT}:(ow-iw)/2:(oh-ih)/2"
    )
    run = subprocess.run([
        ffmpeg, "-hide_banner", "-nostdin", "-nostats", "-ss", str(start), "-t", str(seconds),
        "-i", str(clip), "-map", "0:v:0", "-vf", filters, "-fps_mode", "passthrough",
        "-pix_fmt", "rgb24", "-c:v", "rawvideo", "-threads:v", "1", "-f", "rawvideo", "pipe:1",
    ], capture_output=True)
    log = run.stderr.decode(errors="replace")
    if run.returncode:
        raise RuntimeError(log[-2000:])
    times = [start + float(t) for t in re.findall(r"\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:([^\s]+)", log)]
    tiles = np.frombuffer(run.stdout, dtype=np.uint8).reshape(-1, CELL_HEIGHT, CELL_WIDTH, 3)
    if len(times) != len(tiles):
        raise ValueError("The decoded preview count and its timestamps differ")
    return list(zip(times, tiles))


def scan(args):
    if not math.isfinite(args.seconds) or args.seconds <= 0 or args.step <= 0:
        raise ValueError("Choose a positive number of seconds and a positive frame step")
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    samples = scan_interval(tools["ffmpeg"], args.clip, 0, args.seconds, args.step)
    if args.tail:
        duration = float(subprocess.check_output([
            tools["ffprobe"], "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(args.clip),
        ], text=True))
        if duration > args.seconds:
            start = max(args.seconds, duration - args.seconds)
            samples.extend(scan_interval(tools["ffmpeg"], args.clip, start, duration - start, args.step))
    if not samples:
        raise ValueError("No video frames were found in the scan interval")

    columns = min(8, len(samples))
    rows = math.ceil(len(samples) / columns)
    sheet = np.zeros((rows * CELL_HEIGHT, columns * CELL_WIDTH, 3), dtype=np.uint8)
    frames = []
    for index, (seconds, tile) in enumerate(samples):
        row, column = divmod(index, columns)
        y, x = row * CELL_HEIGHT, column * CELL_WIDTH
        sheet[y:y + CELL_HEIGHT, x:x + CELL_WIDTH] = tile
        frames.append({"row": row + 1, "column": column + 1, "time_seconds": seconds})
    args.out.mkdir(parents=True, exist_ok=True)
    image = oiio.ImageBuf(oiio.ImageSpec(sheet.shape[1], sheet.shape[0], 3, oiio.UINT8))
    image.set_pixels(image.roi, sheet)
    if not image.write(str(args.out / "contact_sheet.jpg")):
        raise ValueError(image.geterror())
    (args.out / "frames.json").write_text(json.dumps(frames, indent=2) + "\n", encoding="utf-8")


def read_log_patch(filename, rect, legal):
    if Path(filename).suffix.lower() not in {".tif", ".tiff", ".dpx"}:
        raise ValueError(f"{filename}: supply an untouched S-Log3 RGB TIFF or DPX")
    source = oiio.ImageBuf(filename)
    spec = source.nativespec()
    if source.has_error:
        raise ValueError(source.geterror())
    if spec.format == oiio.UINT8:
        raise ValueError(f"{filename}: an 8-bit transcode is unsuitable for patch measurement")
    x, y, width, height = rect
    if min(x, y) < 0 or min(width, height) < 1 or x + width > spec.width or y + height > spec.height:
        raise ValueError(f"{filename}: rectangle must be inside the frame")
    roi = oiio.ROI(spec.x + x, spec.x + x + width, spec.y + y, spec.y + y + height, spec.z, spec.z + 1)
    channels = list(spec.channelnames)
    samples = source.get_pixels(oiio.FLOAT, roi)
    if source.has_error:
        raise ValueError(source.geterror())
    rgb = samples[:, :, [channels.index(c) for c in "RGB"]]
    if not np.isfinite(rgb).all():
        raise ValueError(f"{filename}: patch contains non-finite values")
    if legal:
        rgb = (rgb * 1023 - 64) / 876
    return rgb


def measure(args):
    means = []
    warnings = set()
    for pattern in args.frames:
        filenames = [pattern] if Path(pattern).is_file() else sorted(glob.glob(pattern))
        if not filenames:
            raise ValueError(f"No frames match {pattern}")
        for filename in filenames:
            log = read_log_patch(filename, args.rect, args.legal)
            if np.any((log <= 1 / 1023) | (log >= 1022 / 1023)):
                warnings.add("The patch reaches the signal floor or ceiling; check for clipping")
            source = oiio.ImageBuf(oiio.ImageSpec(log.shape[1], log.shape[0], 3, oiio.FLOAT))
            source.set_pixels(source.roi, np.ascontiguousarray(log))
            linear = oiio.ImageBufAlgo.colorconvert(
                source, "Input - Sony - S-Log3 - S-Gamut3.Cine", "ACES - ACEScg", False,
                colorconfig=str(CONFIG),
            )
            if linear.has_error:
                raise ValueError(linear.geterror())
            pixels = linear.get_pixels(oiio.FLOAT)
            mean = pixels.mean(axis=(0, 1), dtype=np.float64)
            if not np.isfinite(mean).all() or np.any(mean <= 0):
                raise ValueError(f"{filename}: patch has no positive, finite neutral reading")
            means.append(mean)
            low, mid, high = np.percentile(pixels @ LUMA, [5, 50, 95])
            if mid < 0.02:
                warnings.add("Very dark patch; choose a brighter neutral reference")
            if max(high - mid, mid - low) > 0.05 * mid:
                warnings.add("Patch luminance varies by over 5%; check lighting, glare and framing")

    rgb = np.mean(means, axis=0)
    if np.any(np.ptp(means, axis=0) / rgb > 0.02):
        warnings.add("RGB readings drift by over 2% across frames")
    print(json.dumps({"patch": args.patch, "frames": len(means), "rgb": rgb.tolist(),
                      "gains": ((rgb @ LUMA) / rgb).tolist(), "warnings": sorted(warnings)}, indent=2))


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    previews = commands.add_parser("scan")
    previews.add_argument("clip", type=Path)
    previews.add_argument("--seconds", type=float, default=15)
    previews.add_argument("--step", type=int, default=4, help="Sample every Nth decoded frame")
    previews.add_argument("--tail", action="store_true")
    previews.add_argument("--out", type=Path, default=Path("scan"))
    patch = commands.add_parser("measure")
    patch.add_argument("frames", nargs="+")
    patch.add_argument("--rect", type=int, nargs=4, required=True, metavar=("X", "Y", "W", "H"))
    patch.add_argument("--patch", choices=("passport-grey", "white"), required=True)
    patch.add_argument("--legal", action="store_true", help="Expand RGB stored in nominal video range")
    args = parser.parse_args()
    try:
        if args.command == "scan":
            scan(args)
        else:
            measure(args)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
