---
name: blender-grading
description: Grade footage and match shots in Blender 4.5 LTS. Build editable compositor checkpoints with camera transforms, white balance, exposure, tracked corrections and film looks.
---

# Grade in Blender

Choose a Blender workflow that fits the footage and the requested result. An Image node makes a good starting point for a single plate. A sequencer timeline can carry edits, angles and sound. Render Layers, tracking, masks, custom node groups and Python can all contribute to the same shot. Inspect the source and reference before choosing controls. Check the opening 15 seconds for a Calibrite target and use [colour](../colour/SKILL.md) when one appears. Use [natural skin tones](../natural-skin-tones/SKILL.md) when people appear and [FX3 chroma noise](../fx3-chroma-noise/SKILL.md) for substantial unwanted noise.

## Create a numbered checkpoint

The [baseline script](scripts/grade.py) builds an editable graph in a fresh Blender scene. Supply the verified input encoding, source, new checkpoint and output sequence prefix. It starts at neutral balance and zero exposure. Use it as supplied, import its camera or balance helpers into a shot script, or build directly in your own scene with `bpy` or the UI.

Activate the project shell and run from the initialized directory. This example takes two numbered TIFFs starting at `log.1011.tif` and assigns them to scene frames 1001 and 1002. Adjust the count, frame rate and input space to the actual plates.

```sh
blender -b --factory-startup --python-exit-code 1 -P .agents/skills/blender-grading/scripts/grade.py -- plates/log.1011.tif progress/shot-v001.blend --input-space sony-slog3-cine --sequence --frames 2 --start 1001 --fps 24000/1001 --output progress/linear/shot.#### --format OPEN_EXR
```

For a still, omit `--sequence` and supply its OCIO input space, such as `sRGB`. For a movie, the script uses FFprobe for its rate, matrix, range and pixel aspect. Inspect timestamps and choose a constant-rate timeline for variable-frame-rate footage. For a Y′CbCr movie with missing tags, `--allow-untagged-movie` lets you evaluate Blender’s native decode. Compare with a source reference for levels and saturated colours. An [explicit RGB decode](references/color-management.md#decode-an-untagged-camera-movie) accepts verified matrix and range settings. Check framing and aspect on a representative output frame.

The script puts the camera input, Balance and Exposure before the Delivery output. Use `--gains R G B` and `--stops N` for measured working-space adjustments. The example defaults to a CPU compositor and Standard view. Change `--device`, `--display` and `--view` to match the host and delivery, or set `scene.render` and `scene.view_settings` directly on the checkpoint. For a chart measured in ACEScg, apply its gains in the ACEScg calibration branch. See the [camera inputs and delivery](references/color-management.md) and [building camera nodes](references/camera-nodes.md).

## Extend the shot

The [portrait example](examples/portrait.py) starts with a different creative question. How can a bright flag and suit draw less attention while the face keeps its original light and texture? It adds a darker, less saturated branch and mixes the original back through a feathered ellipse. The mask position is specific to the NASA astronaut portrait used in CI. Adapt the shape to your composition or track it for a moving subject. Run it on the neutral sRGB checkpoint to compare the baseline and grade and inspect the editable nodes.

```sh
blender -b progress/portrait-v001.blend --python-exit-code 1 -P .agents/skills/blender-grading/examples/portrait.py -- progress/portrait-study --display sRGB
```

In the baseline example, branch from its scene-linear Exposure output. In a custom graph, select the socket carrying the image you intend to adjust. For example, size a 16:9 plate for a requested 1920×1080 delivery before grain. A different aspect ratio needs a deliberate framing choice. FIT preserves the plate's proportions. A revision-specific output directory makes comparisons easy.

```python
from pathlib import Path

import bpy

scene = bpy.context.scene
tree = scene.node_tree
rgb = tree.nodes["Exposure"].outputs["Image"]
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scale = tree.nodes.new("CompositorNodeScale")
scale.name = "Delivery size"
scale.space = "RENDER_SIZE"
scale.frame_method = "FIT"
scale.location = (970, 0)
tree.links.new(rgb, scale.inputs["Image"])
rgb = scale.outputs["Image"]
```

Use [selective and animated corrections](references/selective.md) for a feathered mask or changing illumination. Placing face corrections upstream of the look preserves its response to each complexion. Build the creative stages for the requested look using the [Artificial](../artificial-look-blender/SKILL.md), [Marty Supreme](../marty-supreme-look-blender/SKILL.md) or [You Can See Everything](../you-can-see-everything-look-blender/SKILL.md) skill.

Set the running `rgb` socket to the last selected stage. Keep a separate pre-look checkpoint if the requested master needs an ungraded branch. This example saves a new 16-bit SDR review sequence.

```python
delivery = tree.nodes["Delivery"]
delivery.location = (rgb.node.location.x + 235, rgb.node.location.y)
tree.links.new(rgb, delivery.inputs["Image"])
scene.display_settings.display_device = "Rec.1886"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.render.image_settings.file_format = "TIFF"
scene.render.image_settings.color_depth = "16"
scene.render.image_settings.tiff_codec = "DEFLATE"
scene.render.filepath = str(Path("progress/review-v002/shot.####").resolve())
checkpoint = Path("progress/shot-v002.blend").resolve()
if checkpoint.exists():
    raise FileExistsError(checkpoint)
bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint))
```

Run the shot-specific script against the saved baseline. Check the new scene with [Blender inspection](../blender-inspection/SKILL.md). Record the source interpretation, checkpoint and measurements that establish whether the revision meets the brief in `progress/status.md`.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P progress/shot-v002.py
python .agents/skills/blender-inspection/scripts/render_chunks.py progress/shot-v002.blend 1001 1001 progress/check-v002
```

Render the requested range with the same command, using the shot's first and last frames and a fresh output directory. The delivery defaults are Standard on Rec.1886, an sRGB sequencer and 24000/1001 fps. Specify the expected display, sequencer space and rate for another delivery. A short encode and decoded-frame comparison catches changes in timing, transfer, levels or audio before full delivery. [Checked renders and benchmarks](../blender-inspection/SKILL.md#check-settings-and-render-a-saved-sequence) · [FFmpeg media](../ffmpeg-media/SKILL.md)
