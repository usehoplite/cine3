import argparse
import json
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy


RUNTIME = Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from render_stream import add_compositor_device_argument, apply_compositor_device, remove_file_outputs


PLATES = {"CompositorNodeImage", "CompositorNodeMovieClip"}
LOOK_NODES = {
    "CompositorNodeBrightContrast", "CompositorNodeColorBalance", "CompositorNodeComposite",
    "CompositorNodeConvertColorSpace", "CompositorNodeCurveRGB", "CompositorNodeExposure",
    "CompositorNodeHueCorrect", "CompositorNodeHueSat", "CompositorNodeMath", "CompositorNodeMixRGB",
    "CompositorNodeRGB", "CompositorNodeRLayers", "CompositorNodeValue", "CompositorNodeViewer",
    "NodeFrame", "NodeGroupInput", "NodeGroupOutput", "NodeReroute", "ShaderNodeMath",
}


def prepare_half_resolution(scene):
    tree = getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)
    trees = [tree] if scene.render.use_compositing and tree else []
    seen = set()
    feeds = []
    while trees:
        tree = trees.pop()
        if tree in seen:
            continue
        seen.add(tree)
        for node in tree.nodes:
            if node.type == "GROUP" and node.node_tree:
                trees.append(node.node_tree)
            elif node.bl_idname in PLATES:
                for socket in node.outputs:
                    if not socket.is_linked:
                        continue
                    if socket.name not in {"Image", "Alpha"} or not tree.is_editable:
                        return False
                    feeds.append((tree, socket))
            elif node.bl_idname not in LOOK_NODES:
                return False
            elif node.bl_idname == "CompositorNodeRLayers" and node.scene not in {None, scene}:
                return False
    for tree, socket in feeds:
        targets = [link.to_socket for link in socket.links]
        scale = tree.nodes.new("CompositorNodeScale")
        scale.inputs["X"].default_value = scale.inputs["Y"].default_value = 0.5
        tree.links.new(socket, scale.inputs["Image"])
        for target in targets:
            tree.links.new(scale.outputs["Image"], target)
    return True


def render_frames(scene, frames, directory, scene_scaled):
    render = scene.render
    remove_file_outputs()
    half = scene_scaled or prepare_half_resolution(scene)
    if not half:
        print("Keeping native compositor framing for the selected stills and resizing each for QC", flush=True)
        oiiotool = json.loads((RUNTIME / "tools.json").read_bytes())["oiiotool"]
    settings = render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "IMAGE"
    settings.file_format = "PNG"
    settings.color_depth = "16"
    render.use_file_extension = False
    with tempfile.TemporaryDirectory(dir=directory) as temporary:
        for frame in frames:
            scene.frame_set(frame)
            render.resolution_percentage = 50 if half else 100
            destination = directory / f"frame-{frame:06d}.png"
            source = destination if half else Path(temporary) / "native.png"
            render.filepath = str(source)
            if "FINISHED" not in bpy.ops.render.render(write_still=True) or not source.is_file():
                raise RuntimeError(f"Blender did not write {source}")
            if not half:
                with source.open("rb") as image:
                    width, height = struct.unpack(">II", image.read(24)[16:24])
                size = f"{max(1, width // 2)}x{max(1, height // 2)}"
                subprocess.run([oiiotool, str(source), "--resize", size, "-d", "uint16", "-o", str(destination)], check=True)
                source.unlink()
            print(destination, flush=True)


def main():
    parser = argparse.ArgumentParser(description="Render selected timeline frames at half resolution for look review")
    parser.add_argument("frames", type=int, nargs="+")
    parser.add_argument("--scene-scaled", action="store_true",
                        help="Use native 50%% rendering for graphs authored to follow the scene resolution")
    add_compositor_device_argument(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if not bpy.app.background or not bpy.data.filepath:
        parser.error("Open a saved checkpoint using blender -b")
    scene = bpy.context.scene
    apply_compositor_device(scene, args.compositor_device)
    if scene.render.use_multiview:
        parser.error("Select a single view for the QC render")
    if any(not scene.frame_start <= frame <= scene.frame_end for frame in args.frames):
        parser.error(f"Choose frames inside {scene.frame_start} through {scene.frame_end}")
    progress = (RUNTIME.parent / "progress").resolve()
    if not progress.is_relative_to(RUNTIME.parent):
        parser.error("Choose a progress directory inside cinescratch")
    directory = Path(tempfile.mkdtemp(prefix="qc-", dir=progress))
    try:
        render_frames(scene, dict.fromkeys(args.frames), directory, args.scene_scaled)
    except BaseException:
        shutil.rmtree(directory)
        raise


if __name__ == "__main__":
    main()
