import argparse
import colorsys
import json
import math
from pathlib import Path

import numpy as np
import OpenImageIO as oiio

SPACES = ("linear-rec709-to-rec1886", "linear-rec709-to-bt709", "encoded-rec709")
LUMA = np.array([0.2126, 0.7152, 0.0722])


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


def save_vectorscope(filename, signal):
    size = 513
    luma = signal @ LUMA
    cb = (signal[:, 2] - luma) / 1.8556
    cr = (signal[:, 0] - luma) / 1.5748
    inside = (np.abs(cb) <= 0.5) & (np.abs(cr) <= 0.5)
    x = np.rint((cb[inside] + 0.5) * (size - 1)).astype(int)
    y = np.rint((0.5 - cr[inside]) * (size - 1)).astype(int)
    counts = np.bincount(y * size + x, minlength=size * size).reshape(size, size)
    image = np.full((size, size, 3), 10, dtype=np.uint8)
    image[::128, :, :] = 37
    image[:, ::128, :] = 37
    image[size // 2, :, :] = 64
    image[:, size // 2, :] = 64
    for target in ((1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (1, 0, 1)):
        rgb = 0.75 * np.array(target)
        target_y = rgb @ LUMA
        cx = round((0.5 + (rgb[2] - target_y) / 1.8556) * (size - 1))
        cy = round((0.5 - (rgb[0] - target_y) / 1.5748) * (size - 1))
        color = (rgb * 255).astype(np.uint8)
        image[[cy - 3, cy + 3], cx - 3:cx + 4] = color
        image[cy - 3:cy + 4, [cx - 3, cx + 3]] = color
    occupied = counts > 0
    if occupied.any():
        density = 75 + 180 * np.log1p(counts[occupied]) / np.log1p(counts.max())
        image[occupied] = density.astype(np.uint8)[:, None]
    raster = oiio.ImageBuf(oiio.ImageSpec(size, size, 3, oiio.UINT8))
    raster.set_pixels(raster.roi, image)
    if not raster.write(str(filename)):
        raise OSError(f"Could not write {filename}: {raster.geterror()}")
    return {"image": str(filename), "plotted_samples": int(inside.sum()),
            "out_of_range_samples": int((~inside).sum())}


def measure(filename, crop, space, vectorscope=None):
    bounds, channels, data = pixels(filename, crop)
    rgb = data[:, [channels.index(c) for c in "RGB"]].astype(np.float64)
    signal = rgb
    if space == "linear-rec709-to-rec1886":
        signal = np.maximum(rgb, 0) ** (1 / 2.4)
    elif space == "linear-rec709-to-bt709":
        signal = np.where(rgb < 0.018, 4.5 * rgb, 1.099 * np.maximum(rgb, 0) ** 0.45 - 0.099)
    signal_mean = signal.mean(axis=0)
    red, green, blue = signal_mean
    luma = float(signal_mean @ LUMA)
    cb = (blue - luma) / 1.8556
    cr = (red - luma) / 1.5748
    hsv = None
    if min(signal_mean) >= 0:
        hue, saturation, value = colorsys.rgb_to_hsv(*signal_mean)
        hsv = [hue * 360, saturation, value]
    report = {
        "source": str(filename), "space": space, "crop": crop or bounds,
        "mean_rgb": rgb.mean(axis=0).tolist(), "min_rgb": rgb.min(axis=0).tolist(),
        "max_rgb": rgb.max(axis=0).tolist(), "mean_luma_prime": luma,
        "hsv_of_mean_signal": hsv,
        "cb": cb, "cr": cr,
        "vectorscope_degrees": math.degrees(math.atan2(cr, cb)) % 360 if math.hypot(cb, cr) > 1e-8 else None,
    }
    if vectorscope is not None:
        report["vectorscope"] = save_vectorscope(vectorscope, signal)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("frame", type=Path)
    parser.add_argument("--crop", nargs=4, type=int, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--space", required=True, choices=SPACES)
    parser.add_argument("--vectorscope", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.frame, args.crop, args.space, args.vectorscope), indent=2, allow_nan=False))
