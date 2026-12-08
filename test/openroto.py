import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


def check_tracking(command):
    with TemporaryDirectory() as temporary:
        plate = Path(temporary) / "plate"
        matte = Path(temporary) / "matte"
        plate.mkdir()
        for frame in range(3):
            image = Image.new("RGB", (320, 240), "#d9e1ec")
            left = 64 + frame * 24
            ImageDraw.Draw(image).rounded_rectangle((left, 60, left + 90, 180), 16, fill="#365fa8")
            image.save(plate / f"{frame:08d}.png")

        subprocess.run([command, plate, matte, "--include", "0", "0.35", "0.5"], check=True)
        for frame in range(3):
            with Image.open(matte / f"mask_{frame:08d}.png") as mask:
                assert mask.size == (320, 240)
                assert mask.getpixel((140 + frame * 24, 120)) == 255
                assert mask.getpixel((8, 8)) == 0


if __name__ == "__main__":
    check_tracking(sys.argv[1])
