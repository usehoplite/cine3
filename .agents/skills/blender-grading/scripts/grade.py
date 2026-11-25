import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camera_nodes import CAMERAS, add_camera_input


def movie_timing(source, fallback_frames, allow_untagged):
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    probe = subprocess.check_output([
        tools["ffprobe"], "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=avg_frame_rate,nb_frames,pix_fmt,color_space,color_range,sample_aspect_ratio",
        "-of", "json", str(source),
    ])
    stream = json.loads(probe)["streams"][0]
    is_rgb = stream["pix_fmt"].startswith(("rgb", "bgr", "gbr", "gray", "ya", "xyz"))
    if not is_rgb and (stream.get("color_space") in (None, "unknown", "unspecified")
                       or stream.get("color_range") not in ("pc", "tv")):
        message = "The YCbCr movie has an unspecified matrix or range"
        if not allow_untagged:
            raise ValueError(f"{message}. Decode RGB with verified in_color_matrix and in_range, "
                             "or use --allow-untagged-movie to evaluate Blender's native decode.")
        print(f"{message}. Using Blender's native decode for comparison with a source reference.", file=sys.stderr)
    count = stream.get("nb_frames", "")
    aspect = stream.get("sample_aspect_ratio", "")
    pixel_aspect = Fraction(aspect.replace(":", "/")) if aspect not in ("", "N/A", "0:1") else Fraction(1)
    return Fraction(stream["avg_frame_rate"]), int(count) if count.isdigit() else fallback_frames, pixel_aspect


def sequence_offset(source, frame_count):
    number = re.search(r"(\d+)$", source.stem)
    if number is None or not frame_count:
        raise ValueError("Supply the first numbered plate and the sequence length with --frames")
    start = int(number[0])
    for index in range(start, start + frame_count):
        name = f"{source.stem[:number.start()]}{index:0{len(number[0])}d}{source.suffix}"
        if not source.with_name(name).is_file():
            raise FileNotFoundError(source.with_name(name))
    return start - 1


def add_balance(tree, rgb, gains, stops):
    balance = tree.nodes.new("CompositorNodeMixRGB")
    balance.name = "Balance"
    balance.label = "White balance"
    balance.location = (500, 0)
    balance.blend_type = "MULTIPLY"
    balance.inputs[0].default_value = 1
    balance.inputs[2].default_value = (*gains, 1)
    tree.links.new(rgb, balance.inputs[1])
    exposure = tree.nodes.new("CompositorNodeExposure")
    exposure.name = "Exposure"
    exposure.location = (735, 0)
    exposure.inputs["Exposure"].default_value = stops
    tree.links.new(balance.outputs["Image"], exposure.inputs["Image"])
    return exposure.outputs["Image"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--input-space", required=True)
    parser.add_argument("--allow-untagged-movie", action="store_true")
    parser.add_argument("--sequence", action="store_true")
    parser.add_argument("--frames", type=int)
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--fps", type=Fraction)
    parser.add_argument("--gains", type=float, nargs=3, default=(1, 1, 1))
    parser.add_argument("--stops", type=float, default=0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--format", choices=("OPEN_EXR", "TIFF", "PNG"), default="OPEN_EXR")
    parser.add_argument("--display", default="Rec.1886")
    parser.add_argument("--sequencer-space", default="sRGB")
    parser.add_argument("--view", default="Standard")
    parser.add_argument("--device", choices=("CPU", "GPU"), default="CPU")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source = args.source.resolve(strict=True)
    checkpoint = args.checkpoint.resolve()
    if checkpoint.suffix.lower() != ".blend":
        parser.error("Use a .blend checkpoint")
    if checkpoint.exists():
        raise FileExistsError(checkpoint)
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    image = bpy.data.images.load(str(source), check_existing=False)
    camera = args.input_space in CAMERAS
    image.colorspace_settings.name = "Non-Color" if camera else args.input_space
    width, height = image.size
    if min(width, height) < 1:
        raise ValueError(f"Blender could not decode {source}")
    count, rate, aspect, offset = 1, Fraction(24000, 1001), Fraction(1), 0
    if args.sequence:
        offset = sequence_offset(source, args.frames)
        image.source = "SEQUENCE"
    elif image.source == "MOVIE":
        rate, count, aspect = movie_timing(source, image.frame_duration, args.allow_untagged_movie)
        if args.frames is not None and args.frames > count:
            parser.error("--frames exceeds the movie duration")
    count = args.frames if args.frames is not None else count
    rate = args.fps if args.fps is not None else rate
    if count < 1 or rate <= 0:
        parser.error("Use a positive frame count and frame rate")
    scene.frame_start = args.start
    scene.frame_end = args.start + count - 1
    scene.render.fps = max(1, round(rate))
    scene.render.fps_base = float(scene.render.fps / rate)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = float(max(aspect, 1))
    scene.render.pixel_aspect_y = float(max(1 / aspect, 1))
    scene.render.use_sequencer = False
    scene.render.use_compositing = True
    scene.render.compositor_device = args.device
    scene.render.compositor_precision = "FULL"
    plate = tree.nodes.new("CompositorNodeImage")
    plate.name = "Plate"
    plate.location = (0, 0)
    plate.image = image
    plate.frame_start = args.start
    plate.frame_duration = count
    plate.frame_offset = offset
    plate.use_auto_refresh = True
    scene.frame_set(args.start)
    rgb = plate.outputs["Image"]
    if camera:
        rgb = add_camera_input(tree, rgb, args.input_space)
    rgb = add_balance(tree, rgb, args.gains, args.stops)
    composite = tree.nodes.new("CompositorNodeComposite")
    composite.name = "Delivery"
    composite.location = (985, 0)
    tree.links.new(rgb, composite.inputs["Image"])
    scene.display_settings.display_device = args.display
    scene.sequencer_colorspace_settings.name = args.sequencer_space
    scene.view_settings.view_transform = args.view
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.view_settings.use_curve_mapping = False
    scene.render.image_settings.color_management = "FOLLOW_SCENE"
    scene.render.dither_intensity = 0
    settings = scene.render.image_settings
    settings.file_format = args.format
    settings.color_mode = "RGBA"
    settings.color_depth = "32" if args.format == "OPEN_EXR" else "16"
    if args.format == "OPEN_EXR":
        settings.exr_codec = "ZIP"
    if args.format == "TIFF":
        settings.tiff_codec = "DEFLATE"
    output = args.output.resolve()
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output)
    bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint))


if __name__ == "__main__":
    main()
