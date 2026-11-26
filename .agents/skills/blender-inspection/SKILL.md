---
name: blender-inspection
description: Inspect a Blender scene and its renders using the compositor, native rendering, scopes and pixel measurements.
---

# Inspect a Blender shot

Choose evidence for the decision you are making. A still can show whether a face holds your attention against a bright window. Play the cut to see whether that relationship survives a camera change. For animated texture, compare a moving passage at delivery size. Keep the frame or timecode and the checkpoint with the observation.

## Compare an edit in Blender

In the Compositing workspace, connect the socket you want to inspect to a Viewer node. Select Viewer Node in the Image Editor. Mute a stage with M to see its native bypass. For a node with several inputs, inspect its bypass socket or reconnect the branch you intend to compare. To examine an intermediate result headlessly, connect it to Composite or a File Output node in a copy of the scene, then render with Blender. A float EXR retains scene-linear samples, including negatives and highlights above one. A display-rendered TIFF or PNG captures the chosen view and look for visual comparison. [Blender compositor](../blender-native/references/compositor.md)

Open the saved scene to inspect the graph or capture its layout with Window → Save Screenshot. In Blender's Python Console, `bpy.context.scene.node_tree.links` exposes the actual connections. A node group's `node_tree` exposes its contents. Use the graph and labels from the shot.

## Render a frame or a passage

Blender renders with the saved scene's engine, compositor, timing and colour settings. The first example renders scene frame 81 to a PNG using the checkpoint's output colour settings. The second renders the inclusive range 81–104 using its saved format. Paths starting with `//` are relative to the checkpoint. Choose your own frame range, destination and format. [Blender command-line rendering](https://docs.blender.org/manual/en/4.5/advanced/command_line/render.html)

```sh
blender -b progress/look-v004.blend -o //preview/frame.#### -F PNG -f 81
blender -b progress/look-v004.blend -o //passage/frame.#### -s 81 -e 104 -a
```

For a display-rendered frame, inspect the scene's display, view, look and the output's colour-management override in Blender. If a custom compositor curve already supplies the finish, check whether the display view adds a second shoulder. If the finish comes from OCIO, judge the picture through that view. For a timing question, play the rendered passage with its intended audio.

## Read scopes and pixels

In the Video Sequencer’s Preview, select Histogram, Luma Waveform, RGB Parade or Chroma Vectorscope. Use FFmpeg’s corresponding filters for scope images of an encoded frame. Comparing the same region under the same view can reveal a cast or a discontinuity across a cut. [Blender preview scopes](https://docs.blender.org/manual/en/4.5/editors/video_sequencer/preview/display/display_mode.html) · [FFmpeg scope examples](references/scopes.md)

OpenImageIO can report stored channel values for a rectangular patch. This example takes a 64 × 64 region beginning at file coordinates (320, 180).

```sh
oiiotool progress/balance.0081.exr --crop 64x64+320+180 --printstats
```

For a Rec.709-primary display frame, the optional patch meter computes stored RGB extrema and means, signal luma, Cb/Cr angle and a chroma density plot. Choose an opaque patch in a single-layer RGB image. Crop coordinates start at the upper left. For a different working space or a tracked region, OpenImageIO and NumPy give access to the original channels and mask weights. Use the Python executable recorded in `.cine3/tools.json` to load those modules.

```sh
measurement_python=$(node -p "require('./.cine3/tools.json').python")
"$measurement_python" .agents/skills/blender-inspection/scripts/patch_meter.py progress/grade.0081.tif --crop 320 180 64 64 --space encoded-rec709 --vectorscope progress/grade.0081-scope.png
```

In PowerShell, read the same executable path directly.

```powershell
$tools = Get-Content -Raw .cine3/tools.json | ConvertFrom-Json
& $tools.python .agents/skills/blender-inspection/scripts/patch_meter.py progress/grade.0081.tif --crop 320 180 64 64 --space encoded-rec709 --vectorscope progress/grade.0081-scope.png
```

On a linear Rec.709 EXR, `linear-rec709-to-rec1886` approximates an ideal black gamma-2.4 display and `linear-rec709-to-bt709` applies the BT.709 camera transfer. For an AgX finish, take the measurement from the actual display-rendered picture.
