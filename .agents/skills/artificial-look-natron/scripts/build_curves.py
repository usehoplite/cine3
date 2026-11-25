import math
from pathlib import Path


def cineon_to_linear(code):
    black = 10 ** ((95.0 - 685.0) / 300.0)
    return (10 ** ((1023.0 * code - 685.0) / 300.0) - black) / (1.0 - black)


def output_code(linear):
    peak = 0.975 ** 2.4
    toe = 0.01
    grey = 0.105
    scale = (peak + math.sqrt(peak * peak + 4 * peak * toe)) / 2
    middle = (grey + math.sqrt(grey * grey + 4 * grey * toe)) / 2
    pivot = 0.18 * ((scale / middle) ** (1 / 1.20) - 1)
    light = max(0.0, linear)
    film = scale * (light / (light + pivot)) ** 1.20
    return (film * film / (film + toe)) ** (1 / 2.4)


def write_lut(path, function):
    low, high = -0.125, 1.625
    count = 4096
    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write(f"Version 1\nFrom {low} {high}\nLength {count}\nComponents 1\n{{\n")
        for index in range(count):
            code = low + (high - low) * index / (count - 1)
            stream.write(f"  {function(code):.10g}\n")
        stream.write("}\n")


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "pyplugs" / "luts"
    destination.mkdir(exist_ok=True)
    write_lut(destination / "cineon-to-linear.spi1d", cineon_to_linear)
    write_lut(destination / "cineon-to-display.spi1d", lambda code: output_code(cineon_to_linear(code)))
