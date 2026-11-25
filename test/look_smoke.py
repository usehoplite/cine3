import statistics
import subprocess
from pathlib import Path

from PIL import Image


def check_look(project, renderer, env=None):
    plate = Image.new("RGBA", (576, 128))
    for stripe, value in enumerate((3, 6, 16, 64, 128, 255)):
        x = stripe * 96
        plate.paste((value, value, value, 255), (x, 0, x + 96, 128))
        plate.paste((value, value, value, 128), (x, 0, x + 96, 12))
    plate.save(project / "look-plate.png")

    script = Path(__file__).with_name("look_graph.py").resolve()
    def render(writer, checkpoint, frame_range, output=None):
        arguments = [renderer, "-w", writer]
        if output is not None:
            arguments.append(output)
        subprocess.run(
            [*arguments, frame_range, checkpoint], cwd=project, env=env,
            stdin=subprocess.DEVNULL, check=True, timeout=120,
        )

    render("ProbeComplete", script, "1-1")
    saved = project / "look-preset.ntp"
    assert saved.stat().st_size > 1024
    for stage in ("Source", "Scene", "Print", "Halation", "Bypass", "Curve", "Grain"):
        render("Probe" + stage, saved, "1-2" if stage == "Grain" else "1-1")

    def read(name, frame=1):
        with Image.open(project / f"look-{name}.{frame:04d}.png") as image:
            assert image.size == plate.size, (name, image.size)
            return image.convert("RGBA")

    source = read("source")
    scene = read("scene")
    printed = read("print")
    halo = read("halation")
    curve = read("curve")
    grain = read("grain")
    complete = read("complete")
    assert source.getpixel((20, 5))[3] in (127, 128), source.getpixel((20, 5))
    for name, result in (("print", printed), ("halation", halo), ("curve", curve), ("grain", grain), ("complete", complete)):
        assert result.getchannel("A").tobytes() == source.getchannel("A").tobytes(), name

    middle = printed.getpixel((130, 64))[:3]
    assert middle[0] > middle[2] and middle != scene.getpixel((130, 64))[:3], middle
    bypass = read("bypass")
    assert bypass.tobytes() == scene.tobytes()
    for edge in ((285, 32), (286, 64), (287, 96)):
        lit = halo.getpixel(edge)[:3]
        unlit = bypass.getpixel(edge)[:3]
        residual = tuple(a - b for a, b in zip(lit, unlit))
        assert 2 <= residual[0] < 15 and residual[0] > residual[1] >= residual[2], (edge, lit, unlit)
    assert halo.getpixel((32, 64)) == scene.getpixel((32, 64))

    xs = [stripe * 96 + 48 for stripe in range(6)]
    for name, image in (("curve", curve), ("complete", complete)):
        levels = [image.getpixel((x, 64))[0] for x in xs]
        assert all(low < high for low, high in zip(levels, levels[1:])), (name, levels)
        assert 85 <= levels[1] <= 115 and 216 <= levels[-1] < 250, (name, levels)
    for x in xs[-2:]:
        assert abs(curve.getpixel((x, 64))[0] - complete.getpixel((x, 64))[0]) < 12

    def grain_sigma(x):
        differences = [
            grain.getpixel((i, j))[1] - source.getpixel((i, j))[1]
            for i in range(x + 8, x + 88) for j in range(24, 112)
        ]
        return statistics.pstdev(differences)

    dark, bright = grain_sigma(96 * 2), grain_sigma(96 * 4)
    assert dark > bright > 0.5, (dark, bright)
    assert grain.tobytes() != read("grain", 2).tobytes()
    render("ProbeComplete", saved, "1-1", project / "look-reopened.####.png")
    assert read("reopened").tobytes() == complete.tobytes()
