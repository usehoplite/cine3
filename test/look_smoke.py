import json
import shutil
import subprocess
from pathlib import Path


def check_look(project, renderer, env=None):
    from PIL import Image

    plate = Image.new("RGBA", (384, 96))
    for index, value in enumerate((3, 6, 16, 64, 128, 255)):
        x = index * 64
        plate.paste((value, value, value, 255), (x, 0, x + 64, 96))
        plate.paste((value, value, value, 128), (x, 0, x + 64, 12))
    plate.save(project / "look-plate.png")
    script = Path(__file__).with_name("look_graph.py").resolve()
    subprocess.run([renderer, "--background", "--factory-startup", "--python-exit-code", "1",
                    "--python", script], cwd=project, env=env, check=True, timeout=180)
    directory = project / "progress/look validation"
    shutil.copyfile(directory / "complete.0001.exr", directory / "first-save.0001.exr")
    checkpoint = project / "look-preset.blend"
    assert checkpoint.stat().st_size > 1024
    subprocess.run([renderer, "--background", checkpoint, "-s", "1", "-e", "2", "-a"],
                   cwd=project, env=env, check=True, timeout=180)
    tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))
    subprocess.run([tools["python"], Path(__file__).resolve()], cwd=project, env=env,
                   check=True, timeout=30)


def verify():
    import numpy as np
    import OpenImageIO as oiio

    def read(name, frame=1):
        path = Path("progress/look validation") / f"{name}.{frame:04}.exr"
        buf = oiio.ImageBuf(str(path))
        values = buf.get_pixels(oiio.FLOAT)
        assert not buf.has_error, buf.geterror()
        indices = [list(buf.spec().channelnames).index(c) for c in "RGBA"]
        result = values[..., indices]
        assert result.shape == (96, 384, 4) and np.isfinite(result).all(), name
        return result

    source, scene = read("source"), read("scene")
    printed, halo, curve, grain, complete = [read(name) for name in ("print", "halation", "curve", "grain", "complete")]
    assert abs(source[5, 20, 3] - 128 / 255) < 0.002
    for stage in (printed, halo, curve, grain, complete):
        np.testing.assert_allclose(stage[..., 3], source[..., 3], atol=0.0001)
    np.testing.assert_allclose(read("bypass"), scene, atol=0.0001)
    r, g, b = printed[48, 96, :3]
    assert r > g > b, (r, g, b)
    residual = (halo - scene)[48, 4 * 64 - 1, :3]
    assert residual[0] > residual[1] > residual[2] > 0.0001, residual
    np.testing.assert_allclose(halo[48, 32], scene[48, 32], atol=0.0001)
    for result in (curve, complete):
        levels = result[48, 32::64, 0]
        assert np.all(np.diff(levels) > 0), levels
        assert 0.08 < levels[1] < 0.14 and 0.70 < levels[-1] < 0.93, levels
        assert result[48, -32, 0] > result[48, -32, 1] > result[48, -32, 2]
    assert np.max(np.abs(complete - read("nested-bypass"))) > 0.001
    np.testing.assert_allclose(read("first-save"), complete, atol=0.0001)

    density_residual = np.maximum(grain[20:80, :, 1], 0) ** (1 / 2.4) - source[20:80, :, 1] ** (1 / 2.4)
    dark = density_residual[:, 72:120].std()
    bright = density_residual[:, 264:312].std()
    assert dark > bright > 0.0005, (dark, bright)
    assert np.max(np.abs(grain - read("grain", 2))) > 0.001


if __name__ == "__main__":
    verify()
