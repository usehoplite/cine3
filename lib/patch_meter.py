import argparse
import json
import math
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


def measure_patch(path, x, y, width, height, rec709_signal):
    image = oiio.ImageBuf(str(path))
    spec = image.spec()
    if image.has_error:
        raise ValueError(image.geterror())
    if spec.deep or spec.depth != 1:
        raise ValueError("Choose a flat, two-dimensional image")
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > spec.width or y + height > spec.height:
        raise ValueError(f"Choose a positive patch inside the {spec.width} x {spec.height} data window")
    channels = list(spec.channelnames)
    if any(channel not in channels for channel in "RGB"):
        raise ValueError(f"Expected named R, G and B channels, found {channels}")
    left, top = spec.x + x, spec.y + y
    roi = oiio.ROI(left, left + width, top, top + height, spec.z, spec.z + 1, 0, spec.nchannels)
    pixels = image.get_pixels(oiio.DOUBLE, roi)
    if pixels is None or image.has_error:
        raise ValueError(image.geterror() or "Could not read the requested pixels")
    rgb = pixels[..., [channels.index(channel) for channel in "RGB"]].reshape(-1, 3)
    if not np.isfinite(rgb).all():
        raise ValueError("The patch contains non-finite RGB samples")
    mean = rgb.mean(axis=0)
    report = {
        "image": str(path),
        "patch": {"x": x, "y": y, "width": width, "height": height},
        "channels": list("RGB"),
        "mean": mean.tolist(),
        "stddev": rgb.std(axis=0).tolist(),
        "min": rgb.min(axis=0).tolist(),
        "max": rgb.max(axis=0).tolist(),
    }
    if rec709_signal:
        red, green, blue = mean
        luma = 0.2126 * red + 0.7152 * green + 0.0722 * blue
        cb = (blue - luma) / 1.8556
        cr = (red - luma) / 1.5748
        report["rec709_signal"] = {
            "mean_luma": float(luma), "mean_cb": float(cb), "mean_cr": float(cr),
            "hue_degrees": math.degrees(math.atan2(cr, cb)) % 360 if math.hypot(cb, cr) > 1e-12 else None,
            "hue_convention": "0 degrees at +Cb, increasing toward +Cr, null at neutral",
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=(
        "Measure an opaque patch of the first image part in stored orientation, starting at the top-left "
        "of the data window (0, 0). Measure OpenImageIO's decoded RGB in its existing colour space "
        "and alpha association. Integer samples are normalized. Alpha is ignored."
    ))
    parser.add_argument("image", type=Path)
    for coordinate in ("x", "y", "width", "height"):
        parser.add_argument(coordinate, type=int)
    parser.add_argument("--rec709-signal", action="store_true",
                        help="Compute luma and chroma from already encoded full-range Rec.709 RGB")
    args = parser.parse_args()
    try:
        result = measure_patch(args.image, args.x, args.y, args.width, args.height, args.rec709_signal)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
