# Edit and inspect a timeline

Blender 4.5's Video Sequence Editor exposes the active timeline through `scene.sequence_editor`. Top-level strips are in `editor.strips`. Use `editor.strips_all` when inspecting a project that contains meta strips. The following creates a picture and separate audio strip from a movie that has audio. Run it in a fresh scene, match the project's frame rate to the source or editorial brief first and set the target resolution and pixel aspect. The example uses a 24 fps timeline. [4.5 sequencer source](https://github.com/blender/blender/blob/v4.5.17/source/blender/makesrna/intern/rna_sequencer_api.cc)

```python
from pathlib import Path
import bpy

scene = bpy.context.scene
scene.render.fps = 24
scene.render.fps_base = 1
scene.render.use_sequencer = True
editor = scene.sequence_editor_create()
path = str(Path("take.mov").resolve())
picture = editor.strips.new_movie("Picture", path, 2, 1001)
sound = editor.strips.new_sound("Production sound", path, 1, 1001)
scene.frame_start = int(picture.frame_final_start)
scene.frame_end = int(picture.frame_final_end) - 1
scene.frame_set(scene.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=str(Path("edit.blend").resolve()))
```

The strip end is exclusive. Use the scene's inclusive end for renders, and use `fps / fps_base` for time conversions. Check trim offsets, speed changes, muted channels and sound alignment across each cut. For a source sequence, use `editor.strips.new_image` for the first image and append remaining ordered basenames with `strip.elements.append(filename)`. For a pregraded shot, set the strip input color space and scene view so the output reproduces the intended appearance. Set output resolution explicitly when mixing clip sizes. [Video editing](https://docs.blender.org/manual/en/4.5/video_editing/index.html)

Open the edit in Blender's Video Editing workspace. In the Preview editor's Display Mode menu switch between Image, Luma Waveform, RGB Parade, Chroma Vectorscope and Histogram. Park on a labeled frame and compare the same frame across looks with the same display configuration. The waveform keeps horizontal screen position, the parade separates channel levels, and the vectorscope shows hue and chroma. A timeline sound strip's waveform shows audio amplitude over time. For an audio frequency spectrogram, see the [scope reference](../../blender-inspection/references/scopes.md). [Preview display modes](https://docs.blender.org/manual/en/4.5/editors/video_sequencer/preview/display/display_mode.html)

Render cut-adjacent inspection frames with the same saved scene and output settings. With `scene.render.use_sequencer` enabled, Blender renders the timeline. Check the encoded audio separately if delivering a movie.

```sh
./.cine3/bin/blender -b "$PWD/edit.blend" -o "$PWD/review.####" -F PNG -f 1001,1024,1025
```
