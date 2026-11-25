import json
import subprocess
import sys
from pathlib import Path

import numpy as np


if __name__ == "__main__":
    checkpoint = Path(sys.argv[1]).resolve(strict=True)
    scripts = Path(".agents/skills/blender-inspection/scripts").resolve()
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    frame = Path("progress/measurement sample.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0.125,0.25,0.75",
                    "4x2", "3", "-d", "float", "-o", frame], check=True)
    command = [sys.executable, scripts / "patch_meter.py", frame, "--space", "encoded-rec709",
               "--crop", "1", "0", "2", "1"]
    report = json.loads(subprocess.check_output(command))
    np.testing.assert_allclose(report["mean_rgb"], [0.125, 0.25, 0.75])
    np.testing.assert_allclose(report["hsv_of_mean_signal"], [228, 5 / 6, 0.75])
    assert 270 < report["vectorscope_degrees"] < 360, report
    assert abs(report["mean_luma_prime"] - 0.259525) < 1e-6, report
    signed = Path("progress/signed.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0,-0.01,-0.02", "2x2", "3",
                    "-d", "float", "-o", signed], check=True)
    extended = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py", signed,
                                                   "--space", "linear-rec709-to-bt709"]))
    assert extended["hsv_of_mean_signal"] is None and extended["min_rgb"][2] < 0, extended
    graph = Path("progress/grade.dot").resolve()
    subprocess.run([tools["blender"], "-b", checkpoint, "--python-exit-code", "1",
                    "-P", scripts / "export_graph.py", "--", graph], check=True)
    assert "Balance" in graph.read_text(encoding="utf-8")
    subprocess.run([tools["dot"], "-Tsvg", graph, "-o", graph.with_suffix(".svg")], check=True)
    frames = Path("progress/chunk render")
    subprocess.run([sys.executable, scripts / "render_chunks.py", checkpoint, "1", "2", frames,
                    "--workers", "2"], check=True)
    outputs = sorted(frames.glob("frame.*.png"))
    assert [output.name for output in outputs] == ["frame.000001.png", "frame.000002.png"], outputs
    first = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py", outputs[0],
                                               "--space", "encoded-rec709", "--crop", "0", "0", "24", "24"]))
    original = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py",
                                                  "grade.0001.png", "--space", "encoded-rec709",
                                                  "--crop", "0", "0", "24", "24"]))
    np.testing.assert_allclose(first["mean_rgb"], original["mean_rgb"], atol=1 / 65535)
