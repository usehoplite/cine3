import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


if __name__ == "__main__":
    scripts = Path(".agents/skills/blender-inspection/scripts").resolve()
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    frame = Path("progress/measurement sample.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0.125,0.25,0.75",
                    "4x2", "3", "-d", "float", "-o", frame], check=True)
    scope = Path("progress/patch-vectorscope.png")
    command = [sys.executable, scripts / "patch_meter.py", frame, "--space", "encoded-rec709",
               "--crop", "1", "0", "2", "1", "--vectorscope", scope]
    report = json.loads(subprocess.check_output(command))
    np.testing.assert_allclose(report["mean_rgb"], [0.125, 0.25, 0.75])
    np.testing.assert_allclose(report["hsv_of_mean_signal"], [228, 5 / 6, 0.75])
    assert 270 < report["vectorscope_degrees"] < 360, report
    assert abs(report["mean_luma_prime"] - 0.259525) < 1e-6, report
    assert report["vectorscope"]["plotted_samples"] == 2, report
    scope_pixels = oiio.ImageBuf(str(scope)).get_pixels(oiio.UINT8)
    assert scope_pixels.shape == (513, 513, 3)
    x, y = round((0.5 + report["cb"]) * 512), round((0.5 - report["cr"]) * 512)
    assert np.all(scope_pixels[y, x] == 255), (x, y)
    signed = Path("progress/signed.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0,-0.01,-0.02", "2x2", "3",
                    "-d", "float", "-o", signed], check=True)
    extended = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py", signed,
                                                   "--space", "linear-rec709-to-bt709"]))
    assert extended["hsv_of_mean_signal"] is None and extended["min_rgb"][2] < 0, extended
