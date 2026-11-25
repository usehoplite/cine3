import sys
from pathlib import Path

import bpy


sys.path.insert(0, str(Path(".agents/skills/artificial-look-blender/scripts").resolve()))
from artificial import add_stage


scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 1
scene.cycles.device = "CPU"
scene.render.use_sequencer = False
scene.render.use_compositing = True
scene.render.resolution_percentage = 100
scene.render.resolution_x, scene.render.resolution_y = 384, 96
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
plate = tree.nodes.new("CompositorNodeImage")
plate.image = bpy.data.images.load(str(Path("look-plate.png").resolve()))
plate.image.colorspace_settings.name = "Linear Rec.709"
source = plate.outputs["Image"]
light = tree.nodes.new("CompositorNodeExposure")
tree.links.new(source, light.inputs["Image"])
light.inputs["Exposure"].default_value = 3.0
exposed = light.outputs["Image"]

outputs = tree.nodes.new("CompositorNodeOutputFile")
outputs.base_path = str(Path("progress/look validation").resolve())
outputs.format.file_format = "OPEN_EXR"
outputs.format.color_depth = "32"
outputs.format.color_mode = "RGBA"
outputs.file_slots.clear()


def probe(name, socket):
    destination = outputs.file_slots.new(name + ".")
    tree.links.new(socket, destination)


probe("source", source)
probe("scene", exposed)
for stage, name in (("Film Print", "print"), ("Halation", "halation"), ("Output Curve", "curve")):
    effect = add_stage(tree, exposed, stage, width=1920)
    probe(name, effect.outputs["Image"])
bypass = add_stage(tree, exposed, "Halation", width=1920)
bypass.inputs["Halation Mix"].default_value = 0
probe("bypass", bypass.outputs["Image"])
grain = add_stage(tree, source, "Film Grain", width=1920)
probe("grain", grain.outputs["Image"])
look = add_stage(tree, exposed, width=1920)
look.name = "Look"
look.inputs["Grain Mix"].default_value = 0
probe("complete", look.outputs["Image"])
without_halo = add_stage(tree, exposed, width=1920)
without_halo.node_tree = look.node_tree.copy()
without_halo.node_tree.nodes["Halation"].mute = True
without_halo.inputs["Grain Mix"].default_value = 0
probe("nested-bypass", without_halo.outputs["Image"])
output = tree.nodes.new("CompositorNodeComposite")
tree.links.new(look.outputs["Image"], output.inputs["Image"])
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "32"
scene.render.filepath = str(Path("progress/look validation/master.").resolve())
bpy.ops.wm.save_as_mainfile(filepath=str(Path("look-preset.blend").resolve()))
scene.frame_set(1)
bpy.ops.render.render()
