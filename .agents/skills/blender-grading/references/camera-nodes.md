# Decode a camera plate in Blender

For a fresh checkpoint, use the [grading script](../scripts/grade.py) with the verified camera preset. For a shot with an existing compositor, call [add_camera_input](../scripts/camera_nodes.py) on the plate’s output. It creates editable native node groups and returns the working-space socket. The [coefficient table](../scripts/camera.py) is shared with the card probe.

```python
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(".agents/skills/blender-grading/scripts").resolve()))
from camera_nodes import add_camera_input

tree = bpy.context.scene.node_tree
plate = tree.nodes["Plate"]
plate.image.colorspace_settings.name = "Non-Color"
rgb = add_camera_input(tree, plate.outputs["Image"], "sony-slog3-cine")
```

The group unpremultiplies the encoded samples and separates red, green and blue. Each channel uses the selected inverse transfer’s toe below the cut point and its exponential segment above it. Three matrix rows convert the resulting camera primaries to linear ACES2065-1. Blender’s Convert Color Space node brings these channels into Linear Rec.709, after which the group reapplies the source alpha. Inspect the group to adjust an individual branch in a numbered revision.

Verify an 18% gray patch and a colored patch in the resulting linear EXR. For another OCIO configuration, confirm the scene-linear and interchange spaces and adapt the group's destination space. [Input names and output spaces](color-management.md)
