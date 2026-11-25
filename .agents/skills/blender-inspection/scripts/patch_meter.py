import argparse
import colorsys
import json
import math
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


def pixels(filename, crop):
    image = oiio.ImageBuf(str(filename))
    spec = image.spec()
    if image.has_error or spec.nchannels == 0:
        raise ValueError(f"Could not read {filename}: {image.geterror()}")
    bounds = (spec.x, spec.y, spec.width, spec.height)
    x, y, width, height = crop or bounds
    if (min(width, height) <= 0 or x < spec.x or y < spec.y
            or x + width > spec.x + spec.width or y + height > spec.y + spec.height):
        raise ValueError(f"Crop {(x, y, width, height)} outside {filename} data window {bounds}")
    roi = oiio.ROI(x, x + width, y, y + height, spec.z, spec.z + 1, 0, spec.nchannels)
    data = image.get_pixels(oiio.FLOAT, roi)
    if image.has_error or data is None or not np.isfinite(data).all():
        raise ValueError(f"Invalid samples in {filename}: {image.geterror()}")
    return bounds, tuple(spec.channelnames), data.reshape(-1, spec.nchannels)


def measure(filename, crop, space):
    bounds, channels, data = pixels(filename, crop)
    rgb = data[:, [channels.index(c) for c in "RGB"]].astype(np.float64)
    coefficients = np.array([0.2126, 0.7152, 0.0722])
    signal = rgb
    if space == "linear-rec709-to-rec1886":
        signal = np.maximum(rgb, 0) ** (1 / 2.4)
    elif space == "linear-rec709-to-bt709":
        signal = np.where(rgb < 0.018, 4.5 * rgb, 1.099 * np.maximum(rgb, 0) ** 0.45 - 0.099)
    signal_mean = signal.mean(axis=0)
    red, green, blue = signal_mean
    luma = float(signal_mean @ coefficients)
    cb = (blue - luma) / 1.8556
    cr = (red - luma) / 1.5748
    hsv = None
    if min(signal_mean) >= 0:
        hue, saturation, value = colorsys.rgb_to_hsv(*signal_mean)
        hsv = [hue * 360, saturation, value]
    return {
        "source": str(filename), "space": space, "crop": crop or bounds,
        "mean_rgb": rgb.mean(axis=0).tolist(), "min_rgb": rgb.min(axis=0).tolist(),
        "max_rgb": rgb.max(axis=0).tolist(), "mean_luma_prime": luma,
        "hsv_of_mean_signal": hsv,
        "cb": cb, "cr": cr,
        "vectorscope_degrees": math.degrees(math.atan2(cr, cb)) % 360 if math.hypot(cb, cr) > 1e-8 else None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("frame", type=Path)
    parser.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--space", required=True, choices=("linear-rec709-to-rec1886", "linear-rec709-to-bt709", "encoded-rec709"))
    args = parser.parse_args()
    print(json.dumps(measure(args.frame, args.crop, args.space), indent=2, allow_nan=False))
