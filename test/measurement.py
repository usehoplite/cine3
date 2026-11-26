import json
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
"""
    subprocess.run([tools["python"], "-I", "-c", sample, image], cwd=project, check=True, timeout=30)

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
