import json
import os
import subprocess
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


project = Path.cwd()
if (project / "cinescratch/.cine3/tools.json").is_file():
    project /= "cinescratch"
tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))


def write_tiff(path, values):
    image = oiio.ImageOutput.create(str(path))
    spec = oiio.ImageSpec(values.shape[1], values.shape[0], 3, oiio.UINT16)
    assert image.open(str(path), spec), image.geterror()
    try:
        assert image.write_image(values), image.geterror()
    finally:
        image.close()


def read_samples(filename):
    image = oiio.ImageInput.open(str(filename))
    assert image, oiio.geterror()
    try:
        channels = list(image.spec().channelnames)
        frame = image.read_image(format=oiio.FLOAT)
    finally:
        image.close()
    assert frame.shape[:2] == (16, 16), frame.shape
    return frame[8, [4, 12]][:, [channels.index(channel) for channel in "RGB"]]


def xyz_matrix(primaries):
    xy = np.asarray(primaries)
    xyz = np.column_stack((xy, 1 - xy.sum(axis=1))).T
    white = np.array([0.3127, 0.329, 1 - 0.3127 - 0.329]) / 0.329
    return xyz @ np.diag(np.linalg.solve(xyz, white))


rec709 = xyz_matrix([(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)])
sony = xyz_matrix([(0.766, 0.275), (0.225, 0.8), (0.089, -0.087)])
to_rec709 = np.linalg.solve(rec709, sony)
codes = np.array([[420, 420, 420], [601, 97, 97]])
linear = np.where(codes < 171.2102946929,
                  (codes - 95) * 0.01125 / (171.2102946929 - 95),
                  0.19 * 10 ** ((codes - 420) / 261.5) - 0.01)
expected = linear @ to_rec709.T
stripe = np.repeat(np.rint(codes * (65535 / 1023)).astype(np.uint16), 8, axis=0)
frame = np.tile(stripe[None, :, :], (16, 1, 1))
first_plate = project / "camera-source.tif"
write_tiff(first_plate, frame)
ocio = json.loads((project / ".cine3/blender-env.json").read_text(encoding="utf-8"))["OCIO"]
merged_env = {**os.environ, "OCIO": ocio}
checkpoint = project / "progress/ocio-camera.blend"
setup = f"""
import bpy
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 1
scene.render.resolution_x = 16
scene.render.resolution_y = 16
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "32"
scene.render.filepath = "//ocio-camera.####"
scene.render.use_compositing = True
if hasattr(scene, "compositing_node_group"):
    tree = bpy.data.node_groups.new("Camera Input", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    composite = tree.nodes.new("NodeGroupOutput")
else:
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    composite = tree.nodes.new("CompositorNodeComposite")
plate = tree.nodes.new("CompositorNodeImage")
plate.image = bpy.data.images.load({str(first_plate)!r})
plate.image.colorspace_settings.name = "Sony S-Log3 S-Gamut3.Cine"
plate.image.pack()
tree.links.new(plate.outputs["Image"], composite.inputs["Image"])
bpy.ops.wm.save_as_mainfile(filepath={str(checkpoint)!r}, relative_remap=False)
"""
subprocess.run([tools["blender"], "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr", setup],
               cwd=project, check=True, env=merged_env, timeout=120)
subprocess.run([tools["blender"], "-b", checkpoint, "-f", "1"], cwd=project, check=True, env=merged_env, timeout=120)
np.testing.assert_allclose(read_samples(project / "progress/ocio-camera.0001.exr"), expected, atol=0.003, rtol=0)

views = ["Standard", "AgX", "Filmic", "Khronos PBR Neutral"]
for prefix, env in [("stock", {k: v for k, v in os.environ.items() if k != "OCIO"}), ("merged", merged_env)]:
    script = f"""
import bpy
scene = bpy.context.scene
scene.display_settings.display_device = "sRGB"
image = bpy.data.images.load({str(first_plate)!r})
if {prefix!r} == "merged":
    for name in ["Sony S-Log3 S-Gamut3.Cine", "Sony S-Log3 S-Gamut3", "Panasonic V-Log V-Gamut", "ARRI LogC3 EI800 AWG3", "ACEScct"]:
        image.colorspace_settings.name = name
        assert image.colorspace_settings.name == name
image.colorspace_settings.name = "sRGB"
for view in {views!r}:
    scene.view_settings.view_transform = view
    image.save_render({str(project / prefix)!r} + view + ".png", scene=scene)
"""
    subprocess.run([tools["blender"], "-b", "--factory-startup", "--python-exit-code", "1",
                    "--python-expr", script], cwd=project, check=True, env=env, timeout=120)
for view in views:
    np.testing.assert_array_equal(
        read_samples(project / f"stock{view}.png"), read_samples(project / f"merged{view}.png")
    )
