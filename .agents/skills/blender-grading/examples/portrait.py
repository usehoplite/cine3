import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender-inspection/scripts"))
from render_settings import add_render_options, render_options, require_render_settings


def grade_portrait(scene):
    tree = scene.node_tree
    composite = next(n for n in tree.nodes if n.type == "COMPOSITE" and n.inputs["Image"].is_linked)
    plate = composite.inputs["Image"].links[0].from_socket
    x, y = plate.node.location

    surroundings = tree.nodes.new("CompositorNodeExposure")
    surroundings.label = "Lower the surrounding light"
    surroundings.location = (x + 240, y)
    surroundings.inputs["Exposure"].default_value = -0.7
    tree.links.new(plate, surroundings.inputs["Image"])

    color = tree.nodes.new("CompositorNodeHueSat")
    color.label = "Quiet the flag and suit"
    color.location = (x + 480, y)
    color.inputs["Saturation"].default_value = 0.83
    tree.links.new(surroundings.outputs["Image"], color.inputs["Image"])

    face = tree.nodes.new("CompositorNodeEllipseMask")
    face.label = "Preserve the original face light"
    face.location = (x + 240, y + 340)
    face.inputs["Position"].default_value = (0.44, 0.76)
    face.inputs["Size"].default_value = (0.53, 0.68)
    feather = tree.nodes.new("CompositorNodeBlur")
    feather.label = "Feather around head and shoulders"
    feather.location = (x + 480, y + 340)
    feather.filter_type = "GAUSS"
    radius = 0.095 * scene.render.resolution_x * scene.render.resolution_percentage / 100
    feather.inputs["Size"].default_value = (radius, radius)
    tree.links.new(face.outputs["Mask"], feather.inputs["Image"])

    mix = tree.nodes.new("CompositorNodeMixRGB")
    mix.label = "Restore the face through the feather"
    mix.location = (x + 720, y)
    tree.links.new(feather.outputs["Image"], mix.inputs[0])
    tree.links.new(color.outputs["Image"], mix.inputs[1])
    tree.links.new(plate, mix.inputs[2])
    tree.links.new(mix.outputs["Image"], composite.inputs["Image"])
    composite.location = (x + 960, y)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    add_render_options(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    destination = args.destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    checkpoint = destination / "portrait-v002.blend"
    outputs = [destination / name for name in ("balanced.png", "graded.png")]
    if any(path.exists() for path in [checkpoint, *outputs]):
        raise FileExistsError("Choose a new directory for this version of the portrait")

    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"
    scene.render.filepath = str(outputs[0])
    require_render_settings(scene, **render_options(args))
    bpy.ops.render.render(write_still=True)
    grade_portrait(scene)
    for node in scene.node_tree.nodes:
        if node.type == "IMAGE" and node.image and node.image.source == "FILE":
            node.image.pack()
    scene.render.filepath = "//graded.png"
    bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint), relative_remap=False)
    require_render_settings(scene, **render_options(args))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
