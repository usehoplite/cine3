import argparse
import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("node")
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tap", help="downstream node to measure, defaults to the toggled node")
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    args = parser.parse_args()
    checkpoint = args.checkpoint.resolve(strict=True)
    project = next((p for p in checkpoint.parents if (p / ".cine3/tools.json").is_file()), None)
    if project is None:
        parser.error("Save the checkpoint inside an initialized Cine3 project")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    runtime = project / ".cine3"
    tools = json.loads((runtime / "tools.json").read_text(encoding="utf-8"))
    env = os.environ.copy()
    settings = json.loads((runtime / "natron-env.json").read_text(encoding="utf-8"))
    if settings.get("OCIO") and not env.get("OCIO"):
        env["OCIO"] = settings["OCIO"]
    env["NATRON_PLUGIN_PATH"] = ";".join(filter(None, (settings["NATRON_PLUGIN_PATH"], env.get("NATRON_PLUGIN_PATH"))))
    tap = args.tap or args.node
    writer_name = "Cine3Probe" + uuid4().hex
    qualified_writer = tap.rpartition(".")[0] + "." + writer_name if "." in tap else writer_name
    script = Path(__file__).resolve().with_name("probe_node.py")
    env.update(CINE3_PROBE_NODE=args.node, CINE3_PROBE_TAP=tap, CINE3_PROBE_WRITER=writer_name,
               CINE3_PROBE_FRAME=str(args.frame))
    for state in ("on", "off"):
        filename = output / (state + ".exr")
        env.update(CINE3_PROBE_STATE=state, CINE3_PROBE_FILE=str(filename))
        arguments = ["-l", script, "-w", qualified_writer, filename, f"{args.frame}-{args.frame}", checkpoint]
        if os.name == "nt":
            arguments = ["-t", "-l", script, checkpoint]
        subprocess.run([tools["NatronRenderer"], *arguments], cwd=project, env=env, stdin=subprocess.DEVNULL, check=True)
    on_bounds, channels, enabled = pixels(output / "on.exr", args.crop)
    off_bounds, off_channels, bypassed = pixels(output / "off.exr", args.crop)
    if (on_bounds, channels) != (off_bounds, off_channels):
        raise ValueError("Enabled and bypassed frames have different data windows or channels")
    measurements = {}
    for i, name in enumerate(channels):
        delta = np.subtract(enabled[:, i], bypassed[:, i], dtype=np.float64)
        measurements[name] = {
            "mean_on": float(enabled[:, i].mean(dtype=np.float64)),
            "mean_off": float(bypassed[:, i].mean(dtype=np.float64)),
            "max_abs_delta": float(np.abs(delta).max()),
            "rms_delta": float(np.sqrt(np.square(delta).mean())),
        }
    report = {
        "checkpoint": str(checkpoint),
        "node": args.node,
        "tap": tap,
        "frame": args.frame,
        "crop": args.crop or on_bounds,
        "channels": measurements,
    }
    result = json.dumps(report, indent=2, allow_nan=False)
    (output / "comparison.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
