import argparse
import errno
from pathlib import Path
import shutil
import sys
import tempfile

import bpy


CAMERA_SPACES = {
    "Sony S-Log3 S-Gamut3.Cine": "SONY_SLOG3-SGAMUT3.CINE_to_ACES2065-1",
    "Sony S-Log3 S-Gamut3": "SONY_SLOG3-SGAMUT3_to_ACES2065-1",
    "Panasonic V-Log V-Gamut": "PANASONIC_VLOG-VGAMUT_to_ACES2065-1",
    "ARRI LogC3 EI800 AWG3": "ARRI_ALEXA-LOGC-EI800-AWG_to_ACES2065-1",
    "ACEScct": "ACEScct_to_ACES2065-1",
}


def merged_config(stock):
    lines = stock.splitlines(keepends=True)
    start = next(i for i, line in enumerate(lines) if line.rstrip() == "colorspaces:") + 1
    end = next((i for i in range(start, len(lines)) if lines[i][0].isalpha()), len(lines))
    stock_names = {
        line.removeprefix("    name: ").strip().strip("'\"").casefold()
        for line in lines[start:end] if line.startswith("    name: ")
    }
    additions = []
    for name, style in CAMERA_SPACES.items():
        if name.casefold() in stock_names:
            continue
        additions.append(f"""
  - !<ColorSpace>
    name: {name}
    family: Camera
    bitdepth: 32f
    isdata: false
    to_scene_reference: !<GroupTransform>
      children:
        - !<BuiltinTransform> {{style: {style}}}
        - !<ColorSpaceTransform> {{src: aces_interchange, dst: reference}}
""")
    return "".join(lines[:end] + additions + lines[end:])


def generate(destination):
    resource = bpy.utils.system_resource("DATAFILES", path="colormanagement")
    if not resource:
        raise FileNotFoundError("Blender’s stock colormanagement directory")
    stock = Path(resource).resolve()
    if destination.is_relative_to(stock):
        raise ValueError("Choose an output directory outside Blender's stock config")
    config = merged_config((stock / "config.ocio").read_text(encoding="utf-8"))
    result = destination / "config.ocio"
    if destination.exists():
        if result.is_file() and result.read_text(encoding="utf-8") == config:
            return result
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "colormanagement"
        shutil.copytree(stock, staged)
        (staged / "config.ocio").write_text(config, encoding="utf-8")
        try:
            staged.rename(destination)
        except OSError as error:
            if error.errno not in (errno.EEXIST, errno.ENOTEMPTY) or not result.is_file():
                raise
            if result.read_text(encoding="utf-8") != config:
                raise FileExistsError(destination) from error
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    print(generate(args.directory.resolve()))
