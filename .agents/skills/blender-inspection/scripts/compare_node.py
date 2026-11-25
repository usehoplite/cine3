import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from patch_meter import pixels


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("node")
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--tap", help="downstream node to measure, defaults to the toggled node")
    parser.add_argument("--socket", help="output socket on the tap node")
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
    tap = args.tap or args.node
    script = Path(__file__).resolve().with_name("probe_node.py")
    command = [tools["blender"], "--background", checkpoint, "--python-exit-code", "1", "--python", script,
               "--", args.node, tap, str(args.frame), output]
    if args.socket:
        command.extend(["--socket", args.socket])
    subprocess.run(command, cwd=project, stdin=subprocess.DEVNULL, check=True)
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
        "socket": args.socket,
        "frame": args.frame,
        "crop": args.crop or on_bounds,
        "channels": measurements,
    }
    result = json.dumps(report, indent=2, allow_nan=False)
    (output / "comparison.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
