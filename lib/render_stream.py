import argparse
import errno
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def add_compositor_device_argument(parser):
    parser.add_argument("--compositor-device", choices=("CPU", "GPU"),
                        help="Override the checkpoint's compositor device for this render")


def apply_compositor_device(scene, device):
    render = scene.render
    if device is not None:
        if not hasattr(render, "compositor_device"):
            raise RuntimeError("This Blender version cannot select a compositor device")
        render.compositor_device = device
        if render.compositor_device != device:
            raise RuntimeError(f"Blender selected {render.compositor_device} instead of {device}")
    if hasattr(render, "compositor_device"):
        print(f"Compositor device setting: {render.compositor_device}", flush=True)


def remove_file_outputs():
    import bpy

    trees = [
        getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)
        for scene in bpy.data.scenes
    ]
    seen = set()
    while trees:
        tree = trees.pop()
        if tree is None or tree in seen:
            continue
        seen.add(tree)
        for node in list(tree.nodes):
            if node.bl_idname == "CompositorNodeOutputFile":
                tree.nodes.remove(node)
            elif node.type == "GROUP":
                trees.append(node.node_tree)


def check_frame_count(ffprobe, movie, expected):
    command = [ffprobe, "-v", "error", "-select_streams", "v:0"]
    for field, options in (("nb_frames", []), ("nb_read_frames", ["-count_frames"])):
        report = json.loads(subprocess.check_output([
            *command, *options, "-show_entries", f"stream={field}", "-of", "json", str(movie)
        ]))
        for stream in report["streams"]:
            count = stream.get(field)
            if count in (None, "N/A"):
                continue
            if int(count) != expected:
                raise RuntimeError(f"Expected {expected} video frames, found {count} in {movie.name}")
            return
    raise RuntimeError(f"Could not verify video frame count in {movie.name}")


def publish_movie(movie, destination):
    if os.name == "nt":
        os.rename(movie, destination)
        return
    try:
        os.link(movie, destination)
        return
    except OSError as error:
        if error.errno not in {errno.EOPNOTSUPP, errno.EPERM, errno.ENOSYS}:
            raise
    with destination.open("xb"):
        try:
            os.replace(movie, destination)
        except OSError:
            destination.unlink()
            raise


def main():
    import bpy

    parser = argparse.ArgumentParser(description="Render the checkpoint's FFmpeg movie in scratch")
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=int, help="First frame, inclusive")
    parser.add_argument("--end", type=int, help="Last frame, inclusive")
    add_compositor_device_argument(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    runtime = Path(__file__).resolve().parent
    destination = args.output.parent.resolve() / args.output.name
    if not destination.is_relative_to(runtime.parent):
        parser.error("Choose an output inside cinescratch")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not bpy.app.background or not bpy.data.filepath:
        parser.error("Open a saved checkpoint using blender -b")
    scene = bpy.context.scene
    apply_compositor_device(scene, args.compositor_device)
    render = scene.render
    if render.image_settings.file_format != "FFMPEG" or render.ffmpeg.codec == "NONE":
        parser.error("Choose FFmpeg Video, a video codec and the intended container in the checkpoint")
    if render.use_multiview and render.image_settings.views_format == "INDIVIDUAL":
        parser.error("Choose a single movie output for this render")
    start = scene.frame_start if args.start is None else args.start
    end = scene.frame_end if args.end is None else args.end
    if not scene.frame_start <= start <= end <= scene.frame_end:
        parser.error(f"Choose an inclusive range inside {scene.frame_start} through {scene.frame_end}")
    scene.frame_start, scene.frame_end, scene.frame_step = start, end, 1
    render.resolution_percentage = 100
    render.use_file_extension = True
    render.ffmpeg.use_autosplit = False
    if hasattr(render, "save_output"):
        render.save_output = True
    ffprobe = json.loads((runtime / "tools.json").read_bytes())["ffprobe"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as directory:
        movie = Path(directory) / ("movie" + destination.suffix.lower())
        render.filepath = str(movie)
        if Path(render.frame_path()) != movie:
            parser.error(f"Choose a filename extension for Blender's {render.ffmpeg.format} container")
        remove_file_outputs()
        if "FINISHED" not in bpy.ops.render.render(animation=True):
            raise RuntimeError("Blender did not finish the animation")
        check_frame_count(ffprobe, movie, end - start + 1)
        publish_movie(movie, destination)
    print(destination)


if __name__ == "__main__":
    main()
