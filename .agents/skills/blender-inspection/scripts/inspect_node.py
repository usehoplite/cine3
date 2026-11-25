import argparse
import json
import subprocess
from pathlib import Path

from blender_environment import blender_environment
from patch_meter import SPACES, measure


def render_probe(checkpoint, tap, frame, output, socket, bypass=None):
    project = next((p for p in checkpoint.parents if (p / ".cine3/tools.json").is_file()), None)
    if project is None:
        raise ValueError("Save the checkpoint inside an initialized Cine3 project")
    tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))
    script = Path(__file__).with_name("probe_node.py").resolve()
    command = [tools["blender"], "--background", checkpoint, "--python-exit-code", "1", "--python", script,
               "--", bypass or tap, tap, str(frame), output]
    if bypass is None:
        command.append("--single")
    if socket:
        command.extend(["--socket", socket])
    output.mkdir(parents=True, exist_ok=False)
    subprocess.run(command, cwd=project, env=blender_environment(project), stdin=subprocess.DEVNULL, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("tap", help="node or group instance path")
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--socket")
    parser.add_argument("--crop", type=int, nargs=4, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--space", required=True, choices=SPACES)
    args = parser.parse_args()
    checkpoint = args.checkpoint.resolve(strict=True)
    output = args.output.resolve()
    render_probe(checkpoint, args.tap, args.frame, output, args.socket)
    report = measure(output / "tap.exr", args.crop, args.space, output / "vectorscope.png")
    report.update(checkpoint=str(checkpoint), tap=args.tap, socket=args.socket, frame=args.frame)
    result = json.dumps(report, indent=2, allow_nan=False)
    (output / "measurement.json").write_text(result + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
