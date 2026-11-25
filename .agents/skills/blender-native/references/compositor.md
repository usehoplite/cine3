# Compositor, color and pixels

The following is a Blender 4.5 native script for a fresh scene. Use a directory containing `plate.png`; it writes `exposure.blend` and a scene-linear floating-point EXR. It relies on the startup scene's camera. In an existing project, connect to its active compositor output and keep the other branches. On machines with Blender 5.x, inspect the scene's compositor-group API for the installed version. [Blender 4.5 scene](https://docs.blender.org/api/4.5/bpy.types.Scene.html) · [Compositor system](https://docs.blender.org/manual/en/4.5/compositing/compositor_system.html)

```python
from pathlib import Path
import bpy

scene = bpy.context.scene
image = bpy.data.images.load(str(Path("plate.png").resolve()))
scene.render.resolution_x, scene.render.resolution_y = image.size
scene.render.resolution_percentage = 100
scene.render.use_sequencer = False
scene.render.use_compositing = True
scene.use_nodes = True
tree = scene.node_tree
tree.nodes.clear()
source = tree.nodes.new("CompositorNodeImage")
source.image = image
exposure = tree.nodes.new("CompositorNodeExposure")
exposure.inputs["Exposure"].default_value = 0.5
output = tree.nodes.new("CompositorNodeComposite")
tree.links.new(source.outputs["Image"], exposure.inputs["Image"])
tree.links.new(exposure.outputs["Image"], output.inputs["Image"])
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
scene.render.image_settings.file_format = "OPEN_EXR"
scene.render.image_settings.color_depth = "32"
scene.render.filepath = str(Path("exposure.exr").resolve())
bpy.ops.wm.save_as_mainfile(filepath=str(Path("exposure.blend").resolve()))
bpy.ops.render.render(write_still=True)
```

Save as `exposure.py` and run it directly through the installed Blender.

```sh
./.cine3/bin/blender --background --factory-startup --python-exit-code 1 --python "$PWD/exposure.py"
```

Inspect `image.colorspace_settings.name` and `image.alpha_mode` on input. Set the file's actual encoding when automatic selection is wrong. Exposure on a scene-linear RGB branch changes light by stops. Branch the graph before an explicit display transform when delivering a linear master. For a review PNG, choose the scene's display device, view transform and look for the brief, set `scene.render.image_settings.file_format = "PNG"`, change the output path and render the same frame. A view such as AgX and a Standard display transform can yield different highlights from the same scene-linear values. [Color management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

For a numeric sample, reload the rendered EXR as an image datablock and address its pixel buffer. Blender's image rows start at the bottom. Use the channel count of this decoded buffer and the named channels of the EXR when importing multi-pass files. `image.pixels.foreach_get(buffer)` transfers the entire flat buffer into a compatible preallocated float array for histograms or analysis. Saving a preview under a display transform can change those values. [Image API](https://docs.blender.org/api/4.5/bpy.types.Image.html)

```python
from pathlib import Path
import bpy

result = bpy.data.images.load(str(Path("exposure.exr").resolve()))
width, height = result.size
x, y = width // 2, height // 2
index = (y * width + x) * result.channels
print(tuple(result.pixels[index:index + result.channels]))
```

For a graph inventory, list node types, input sockets, links and node groups. Existing projects can contain repeated node names in different groups. Keep the enclosing tree name with any connection you report.

```python
for link in tree.links:
    print(tree.name, link.from_node.name, link.from_socket.name, link.to_node.name, link.to_socket.name)
```
