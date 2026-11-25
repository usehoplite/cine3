import json
import os
import subprocess
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
row = bytes((105, 105, 105)) * 8 + bytes((150, 24, 24)) * 8
subprocess.run([
    tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
    "-video_size", "16x16", "-framerate", "1", "-i", "-", "-frames:v", "1",
    "-c:v", "ffv1", "-pix_fmt", "bgr0", "camera-samples.mkv",
], input=row * 16, check=True, timeout=60)
graph = Path(__file__).with_name("color_input.py")
arguments = ["-t", graph] if os.name == "nt" else [graph, "1-1"]
subprocess.run([tools["NatronRenderer"], *arguments], stdin=subprocess.DEVNULL, check=True, timeout=120)
frame = oiio.ImageInput.open("camera-linear.0001.exr")
if frame is None:
    raise RuntimeError(oiio.geterror())
try:
    channels = list(frame.spec().channelnames)
    image = frame.read_image(format=oiio.FLOAT)
finally:
    frame.close()
assert image.shape[:2] == (16, 16), image.shape
samples = image[8, [4, 12]][:, [channels.index(channel) for channel in "RGB"]]
expected = [[0.182078, 0.182078, 0.182078], [0.870552, -0.046869, -0.022632]]
np.testing.assert_allclose(samples, expected, atol=0.002, rtol=0)
