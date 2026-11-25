import argparse
import csv
import glob
import json
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


AP1_TO_XYZ = np.array([
    [0.6624541811, 0.1340042065, 0.1561876870],
    [0.2722287168, 0.6740817658, 0.0536895174],
    [-0.0055746495, 0.0040607335, 1.0103391003],
])
BRADFORD = np.array([
    [0.8951, 0.2664, -0.1614],
    [-0.7502, 1.7135, 0.0367],
    [0.0389, -0.0685, 1.0296],
])
D50 = np.array([0.96422, 1.0, 0.82521])
cone_gain = (BRADFORD @ D50) / (BRADFORD @ AP1_TO_XYZ.sum(axis=1))
AP1_TO_D50 = np.linalg.solve(BRADFORD, (cone_gain[:, None] * BRADFORD) @ AP1_TO_XYZ)


def read_reference(path):
    by_patch = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        if not {"patch", "L", "a", "b"}.issubset(rows.fieldnames or ()):
            raise ValueError("Reference CSV needs columns patch,L,a,b in CIELAB D50")
        for row in rows:
            patch = int(row["patch"])
            if patch in by_patch:
                raise ValueError(f"Duplicate reference for patch {patch}")
            by_patch[patch] = [float(row[name]) for name in ("L", "a", "b")]
    if set(by_patch) != set(range(1, 25)):
        raise ValueError("Reference CSV must contain exactly patches 1 through 24")
    lab = np.array([by_patch[i] for i in range(1, 25)])
    if not np.isfinite(lab).all() or np.any((lab[:, 0] < 0) | (lab[:, 0] > 100)):
        raise ValueError("Reference contains invalid Lab data")
    if np.any(np.diff(lab[18:, 0]) >= 0):
        raise ValueError("Patches 19 through 24 in the reference must run from white to black")
    return lab


def lab_to_acescg(lab):
    light, a, b = lab.T
    y = (light + 16) / 116
    f = np.stack((y + a / 500, y, y - b / 200), axis=1)
    relative = np.where(f > 6 / 29, f**3, 3 * (6 / 29)**2 * (f - 4 / 29))
    return np.linalg.solve(AP1_TO_D50, (relative * D50).T).T


def acescg_to_lab(rgb):
    relative = (rgb @ AP1_TO_D50.T) / D50
    f = np.where(relative > (6 / 29)**3, np.cbrt(relative),
                 relative / (3 * (6 / 29)**2) + 4 / 29)
    x, y, z = f.T
    return np.stack((116 * y - 16, 500 * (x - y), 200 * (y - z)), axis=1)


def delta_e_2000(first, second):
    light1, a1, b1 = np.asarray(first).T
    light2, a2, b2 = np.asarray(second).T
    chroma = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    gain = 0.5 * (1 - np.sqrt(chroma**7 / (chroma**7 + 25**7)))
    a1, a2 = a1 * (1 + gain), a2 * (1 + gain)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1 = np.mod(np.degrees(np.arctan2(b1, a1)), 360)
    h2 = np.mod(np.degrees(np.arctan2(b2, a2)), 360)
    h1, h2 = np.where(c1 == 0, 0, h1), np.where(c2 == 0, 0, h2)
    hue_difference = h2 - h1
    wraps = np.abs(hue_difference) > 180
    achromatic = c1 * c2 == 0
    delta_hue = np.where(wraps, hue_difference - np.sign(hue_difference) * 360, hue_difference)
    delta_h = 2 * np.sqrt(c1 * c2) * np.sin(np.radians(np.where(achromatic, 0, delta_hue)) / 2)
    mean_hue = (h1 + h2) / 2
    mean_hue = np.where(wraps, np.mod(mean_hue + 180, 360), mean_hue)
    mean_hue = np.where(achromatic, h1 + h2, mean_hue)
    t = (1 - 0.17 * np.cos(np.radians(mean_hue - 30)) + 0.24 * np.cos(np.radians(2 * mean_hue))
         + 0.32 * np.cos(np.radians(3 * mean_hue + 6)) - 0.20 * np.cos(np.radians(4 * mean_hue - 63)))
    chroma = (c1 + c2) / 2
    offset = ((light1 + light2) / 2 - 50)**2
    d_light = (light2 - light1) / (1 + 0.015 * offset / np.sqrt(20 + offset))
    d_chroma = (c2 - c1) / (1 + 0.045 * chroma)
    d_hue = delta_h / (1 + 0.015 * chroma * t)
    rotation = np.radians(60 * np.exp(-((mean_hue - 275) / 25)**2))
    cross = -2 * np.sqrt(chroma**7 / (chroma**7 + 25**7)) * np.sin(rotation)
    return np.sqrt(d_light**2 + d_chroma**2 + d_hue**2 + cross * d_chroma * d_hue)


def patch_geometry(corners):
    points = np.array(corners).reshape(4, 2)
    polygon = points[[0, 1, 3, 2]]
    edges = np.roll(polygon, -1, axis=0) - polygon
    turns = edges[:, 0] * np.roll(edges[:, 1], -1) - edges[:, 1] * np.roll(edges[:, 0], -1)
    if not np.isfinite(points).all() or not (np.all(turns > 0) or np.all(turns < 0)):
        raise ValueError("Corners must enclose a convex chart in patch order 1, 6, 19, 24")

    system = []
    for (u, v), (x, y) in zip([(0, 0), (5, 0), (0, 3), (5, 3)], points):
        system.extend(([u, v, 1, 0, 0, 0, -u*x, -v*x], [0, 0, 0, u, v, 1, -u*y, -v*y]))
    transform = np.append(np.linalg.solve(system, points.ravel()), 1).reshape(3, 3)
    grid = np.array([(x, y, 1) for y in range(4) for x in range(6)]) @ transform.T
    centres = (grid[:, :2] / grid[:, 2:]).reshape(4, 6, 2)
    pitch = min(np.linalg.norm(np.diff(centres, axis=i), axis=2).min() for i in (0, 1))
    return np.rint(centres.reshape(24, 2)).astype(int), max(1, int(pitch * 0.12)), pitch


def measure_frame(filename, centres, radius, warnings):
    reader = oiio.ImageInput.open(filename)
    if reader is None:
        raise ValueError(f"{filename}: {oiio.geterror()}")
    try:
        spec = reader.spec()
        channels = [spec.channelindex(name) for name in "RGB"]
        formats = {"openexr": {"float", "half"}, "tiff": {"float"}}.get(reader.format_name(), set())
        if min(channels) < 0 or any(str(spec.channelformat(i)) not in formats for i in channels):
            raise ValueError(f"{filename}: supply RGB float EXR or 32-bit float TIFF in linear ACEScg")
        pixels = reader.read_image(format=oiio.FLOAT)
        if pixels is None:
            raise ValueError(f"{filename}: {reader.geterror()}")
    finally:
        reader.close()

    readings = []
    height, width = pixels.shape[:2]
    for patch, (x, y) in enumerate(centres, 1):
        if x-radius < 0 or y-radius < 0 or x+radius >= width or y+radius >= height:
            raise ValueError(f"Patch {patch} falls outside {filename}")
        rgb = pixels[y-radius:y+radius+1, x-radius:x+radius+1, :][:, :, channels]
        if not np.isfinite(rgb).all():
            raise ValueError(f"Patch {patch} contains non-finite data in {filename}")
        luminance = rgb @ AP1_TO_XYZ[1]
        low, middle, high = np.percentile(luminance, [10, 50, 90])
        if middle <= 0:
            raise ValueError(f"Patch {patch} has no measurable luminance in {filename}")
        if max(high - middle, middle - low) > 0.05 * middle:
            warnings.add(f"Patch {patch} varies by more than 5% inside the sample")
        readings.append(np.median(rgb, axis=(0, 1)))
    return np.array(readings, dtype=float)


def summarize(errors):
    return {"mean": float(errors.mean()), "max": float(errors.max()),
            "neutrals": errors[18:].tolist(), "skin": errors[:2].tolist()}


def fit_chart(frames, reference, strength, warnings):
    measured = np.median(frames, axis=0)
    reference_rgb = lab_to_acescg(reference)
    luminance = measured @ AP1_TO_XYZ[1]
    if np.any(np.diff(luminance[18:]) >= 0):
        warnings.add("The neutral row is clipped, misidentified, or unevenly lit")
    ratios = (reference_rgb[19:23] @ AP1_TO_XYZ[1]) / luminance[19:23]
    exposure = float(np.median(ratios))
    if np.any(np.abs(ratios / exposure - 1) > 0.05):
        warnings.add("The four middle greys disagree on exposure by more than 5%")
    if np.any(np.linalg.norm(frames - measured, axis=2) > 0.05 * np.linalg.norm(measured, axis=1)):
        warnings.add("Patch readings drift by more than 5% across the selected frames")

    normalized = measured * exposure
    training = normalized[2:18]
    predictors = training[:, :2] - training[:, 2:]
    coefficients, _, rank, singular = np.linalg.lstsq(predictors, reference_rgb[2:18] - training, rcond=None)
    if rank < 2 or singular[0] > 100 * singular[-1]:
        raise ValueError("Chart colour readings cannot constrain a three-channel correction")
    correction = np.vstack((coefficients, -coefficients.sum(axis=0))).T
    matrix = np.eye(3) + strength * correction
    if np.abs(matrix - np.eye(3)).max() > 0.3 or matrix.min() < -0.15:
        warnings.add("The matrix uses large corrections or substantial negative cross-channel weights")

    before = delta_e_2000(acescg_to_lab(normalized), reference)
    after = delta_e_2000(acescg_to_lab(normalized @ matrix.T), reference)
    if before.mean() - after.mean() < max(0.25, before.mean() * 0.05):
        warnings.add("Mean CIEDE2000 improvement is below 0.25 or 5%")
    if after.mean() > 4 or after[18:].max() > 4:
        warnings.add("Mean or neutral CIEDE2000 exceeds 4 after the fit")
    if np.any(after[:2] > before[:2] + 0.1):
        warnings.add("A held-out skin patch worsens by more than 0.1 CIEDE2000")
    return {"accepted": not warnings, "matrix": matrix.tolist(), "strength": strength,
            "exposure_scale": exposure, "before": summarize(before), "after": summarize(after),
            "warnings": sorted(warnings)}


def main():
    parser = argparse.ArgumentParser(description="Fit a white-preserving matrix to linear ACEScg Classic 24 frames")
    parser.add_argument("frames", nargs="+")
    parser.add_argument("--corners", nargs=8, type=float, required=True,
                        help="Top-left-origin x y centres for patches 1, 6, 19, 24")
    parser.add_argument("--ref", type=Path, required=True, help="Official Classic 24 Lab D50 CSV")
    parser.add_argument("--strength", type=float, default=1.0)
    args = parser.parse_args()
    if not 0 <= args.strength <= 1:
        parser.error("--strength must be between 0 and 1")
    try:
        files = []
        for pattern in args.frames:
            matches = [pattern] if Path(pattern).is_file() else sorted(glob.glob(pattern))
            if not matches:
                raise ValueError(f"No frames match {pattern}")
            files.extend(matches)
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            reference = read_reference(args.ref)
            centres, radius, pitch = patch_geometry(args.corners)
            warnings = set()
            if pitch < 40:
                warnings.add("Patch centre spacing is under 40 pixels")
            frames = np.array([measure_frame(f, centres, radius, warnings) for f in files])
            result = fit_chart(frames, reference, args.strength, warnings)
        print(json.dumps(result, indent=2, allow_nan=False))
    except FloatingPointError as error:
        parser.error(f"Unusable numeric values in the chart coordinates, reference or samples: {error}")
    except (OSError, ValueError, np.linalg.LinAlgError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
