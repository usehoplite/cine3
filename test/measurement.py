import json
import math
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


def check_measurement(project, tools):
    for name in ("python", "oiiotool", "dot"):
        binary = Path(tools[name])
        assert binary.is_absolute() and binary.is_file(), binary

    image = project / "progress/measurement sample.exr"
    subprocess.run(
        [tools["oiiotool"], "--pattern", "constant:color=0.125,0.25,0.75", "4x2", "3", "-d", "float", "-o", image],
        cwd=project, check=True, timeout=30,
    )
    sample = """
import sys
import numpy as np
import OpenImageIO as oiio

reader = oiio.ImageInput.open(sys.argv[1])
assert reader is not None, oiio.geterror()
try:
    samples = reader.read_image(format=oiio.FLOAT)
finally:
    reader.close()
assert samples.shape == (2, 4, 3), samples.shape
assert np.allclose(samples, [0.125, 0.25, 0.75]), samples

pixels = np.array([
    [[0.5, 0.5, 0.5], [1, 0, 0], [np.nan, 0, 0]],
    [[0, 0, 0], [-0.25, 0.25, 0.5], [1.75, 0.75, 1.5]],
], dtype=np.float32)
spec = oiio.ImageSpec(3, 2, 3, oiio.FLOAT)
spec.x, spec.y = 12, -7
target = sys.argv[2]
output = oiio.ImageOutput.create(target)
assert output.open(target, spec), output.geterror()
assert output.write_image(pixels), output.geterror()
assert output.close(), output.geterror()
codes = np.array([[[32000, 32001, 32002]]], dtype=np.uint16)
target = sys.argv[3]
output = oiio.ImageOutput.create(target)
assert output.open(target, oiio.ImageSpec(1, 1, 3, oiio.UINT16)), output.geterror()
assert output.write_image(codes), output.geterror()
assert output.close(), output.geterror()
"""
    varied = project / "progress/patch sample.exr"
    png = project / "progress/16-bit sample.png"
    subprocess.run([tools["python"], "-I", "-c", sample, image, varied, png], cwd=project, check=True, timeout=30)
    command = [tools["python"], "-I", project / ".cine3/patch_meter.py"]

    def measure(*args, frame=varied):
        return json.loads(subprocess.check_output([*command, frame, *args], cwd=project, timeout=30))

    patch = measure("1", "1", "2", "1")
    assert patch["mean"] == [0.75, 0.5, 1] and patch["stddev"] == [1, 0.25, 0.5], patch
    assert patch["min"] == [-0.25, 0.25, 0.5] and patch["max"] == [1.75, 0.75, 1.5], patch
    assert "rec709_signal" not in patch, patch
    red = measure("1", "0", "1", "1", "--rec709-signal")["rec709_signal"]
    assert math.isclose(red["mean_luma"], 0.2126) and math.isclose(red["mean_cr"], 0.5), red
    assert 102 < red["hue_degrees"] < 104, red
    neutral = measure("0", "0", "1", "1", "--rec709-signal")["rec709_signal"]
    assert neutral["hue_degrees"] is None, neutral
    for x, error in (("2", "non-finite"), ("3", "data window")):
        invalid = subprocess.run([*command, varied, x, "0", "1", "1"], cwd=project,
                                 capture_output=True, text=True, timeout=30)
        assert invalid.returncode and error in invalid.stderr, invalid
    png_report = measure("0", "0", "1", "1", frame=png)
    assert [round(channel * 65535) for channel in png_report["mean"]] == [32000, 32001, 32002], png_report

    graph = subprocess.run(
        [tools["dot"], "-Tsvg"], input="digraph sample { plate -> grade }",
        cwd=project, capture_output=True, text=True, check=True, timeout=30,
    )
    svg = ET.fromstring(graph.stdout)
    assert svg.tag == "{http://www.w3.org/2000/svg}svg"
    assert {"plate", "grade"}.issubset(set(svg.itertext()))


if __name__ == "__main__":
    project = Path.cwd()
    if (project / "cinescratch/.cine3/tools.json").is_file():
        project /= "cinescratch"
    tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))
    check_measurement(project, tools)
