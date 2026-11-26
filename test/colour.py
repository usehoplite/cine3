import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


scripts = Path(".agents/skills/colour/scripts")
fixtures = Path("progress/colour fixtures")


def probe(script, *args):
    return subprocess.check_output([sys.executable, scripts / script, *args], text=True, timeout=60)


def write_image(path, pixels, format):
    height, width, channels = pixels.shape
    writer = oiio.ImageOutput.create(str(path))
    assert writer is not None, oiio.geterror()
    assert writer.open(str(path), oiio.ImageSpec(width, height, channels, format)), writer.geterror()
    try:
        assert writer.write_image(pixels), writer.geterror()
    finally:
        assert writer.close(), writer.geterror()


def check_chart():
    sys.path.insert(0, str(scripts.resolve()))
    from chart_fit import delta_e_2000

    sharma_pair = delta_e_2000([[50, 2.6772, -79.7751]], [[50, 0, -82.7485]])
    np.testing.assert_allclose(sharma_pair, [2.0425], atol=0.0001)
    patches = np.empty((24, 3))
    patches[:2] = [[0.32, 0.18, 0.12], [0.62, 0.39, 0.23]]
    patches[2:18] = np.random.default_rng(42).uniform(0.08, 0.65, (16, 3))
    patches[18:] = np.array([0.85, 0.60, 0.42, 0.24, 0.12, 0.035])[:, None]
    expected_matrix = np.array([[0.88, 0.07, 0.05], [0.04, 0.91, 0.05], [0.04, 0.04, 0.92]])
    xyz_d50_from_acescg = np.array([[0.68985351, 0.14975190, 0.12461458],
                                    [0.28450154, 0.67168588, 0.04381257],
                                    [-0.00604468, 0.00999535, 0.82125933]])
    xyz = patches @ expected_matrix.T @ xyz_d50_from_acescg.T
    fx, fy, fz = np.cbrt(xyz / [0.96422, 1, 0.82521]).T
    refs = fixtures / "references.csv"
    np.savetxt(refs, np.column_stack((np.arange(1, 25), 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))),
               delimiter=",", fmt=["%d", "%.8f", "%.8f", "%.8f"], header="patch,L,a,b", comments="")
    frame = fixtures / "chart.exr"
    grid = patches.reshape((4, 6, 3)).repeat(64, axis=0).repeat(64, axis=1)
    write_image(frame, grid.astype(np.float32), oiio.FLOAT)
    args = [frame, "--corners", "32", "32", "352", "32", "32", "224", "352", "224", "--ref", refs]
    report = json.loads(probe("chart_fit.py", *args))
    assert report["accepted"] and not report["warnings"], report
    assert report["before"]["mean"] > 1 and report["after"]["mean"] < 0.1, report
    np.testing.assert_allclose(report["matrix"], expected_matrix, atol=0.001)
    unchanged = json.loads(probe("chart_fit.py", *args, "--strength", "0"))
    assert not unchanged["accepted"] and unchanged["warnings"], unchanged
    assert unchanged["after"] == unchanged["before"], unchanged


if __name__ == "__main__":
    fixtures.mkdir()
    check_chart()
