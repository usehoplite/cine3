---
name: blender-native
description: Use Blender's full native CLI, Python API and interface for scene creation, rendering, compositing, color management, video editing and image inspection. Use when a shot includes a .blend, requires 3D passes, or needs Blender's compositor or sequencer.
---

# Blender

For direct subprocess calls, set `cwd` to the initialized project and resolve checkpoint, script and output paths to absolute paths. Blender can resolve relative CLI filenames using the inherited `PWD` on Linux.

Use arbitrary Blender CLI arguments, Python scripts and installed add-ons. Build new assets, adapt a supplied scene, or combine the compositor, sequencer and 3D tools. Cine3 installs the full 4.5 LTS distribution or discovers a compatible 4.5 LTS installation. Use the real executable from `.cine3/tools.json`. The examples use the Unix project launcher. On Windows, run `. .\.cine3\activate.ps1` in PowerShell and invoke `blender` with the native arguments. Inspect `--version` when working with a pre-existing installation, and choose the API documentation for that version. [Blender 4.5 LTS](https://www.blender.org/releases/4-5/)

```sh
./.cine3/bin/blender --version
./.cine3/bin/blender --help
./.cine3/bin/blender "$PWD/shot.blend"
./.cine3/bin/blender -b "$PWD/shot.blend" --python-console
./.cine3/bin/blender -b "$PWD/shot.blend" --python-exit-code 1 -P "$PWD/inspect.py"
./.cine3/bin/blender -b "$PWD/shot.blend" -o "$PWD/render.####" -F PNG -f 1001
```

Arguments execute in order. Load the blend before overriding its settings and place the render action last. `-f` accepts single frames and ranges, while `-s 1001 -e 1010 -a` renders an inclusive animation range. Use `-E CYCLES` to override the render engine. `--` terminates Blender flags for script-specific arguments, which are available in `sys.argv`. An interactive GUI launch, a background Python console and a batch render all use the same executable. [CLI reference](https://docs.blender.org/manual/en/4.5/advanced/command_line/arguments.html)

## Inspect and edit

In `bpy`, inspect `bpy.data.scenes`, `bpy.data.objects`, `bpy.data.images`, `bpy.data.node_groups` and material node trees for the actual shot. RNA exposes the live properties of each item, including installed add-ons. Prefer data API calls for scripts that need to work headlessly. UI operators can require a window, editor area, region, selection or active object. Capture the artist's layout by opening the blend in the GUI, switching to the desired workspace and using Window → Save Screenshot. Screenshots capture the display. Use a rendered file for scene-linear measurements. [Python API](https://docs.blender.org/api/4.5/) · [Operators and context](https://docs.blender.org/api/4.5/info_gotchas_operators.html)

```python
import bpy

scene = bpy.context.scene
print(bpy.app.version_string, scene.name, scene.render.engine)
print(scene.render.fps, scene.render.fps_base, scene.frame_start, scene.frame_end)
print(scene.display_settings.display_device, scene.view_settings.view_transform)
print([layer.name for layer in scene.view_layers])
print([(obj.name, obj.type) for obj in scene.objects])
print(list(scene.render.bl_rna.properties.keys()))
```

Choose the compositor backend with `scene.render.compositor_device` (`CPU` or `GPU`). Compare representative frames and wall time on the actual host. The 3D render engine and its compute device are separate settings. For camera renders and passes, enable the required passes on the active view layer. Render Layers exposes their sockets in the compositor. Connect File Output nodes for linear EXRs, use a Viewer in the GUI to inspect intermediate results and the Composite output for the primary render. Inspect a material's node tree for lighting or shader changes, and evaluate animation at the requested frame with `scene.frame_set(n)`. [Render passes](https://docs.blender.org/manual/en/4.5/render/layers/passes.html)

- For direct image grading, scene-linear output, source color space and numeric pixel access, use [compositor and pixels](references/compositor.md).
- For assembling timelines, managing sound, checking cuts and using Blender's built-in scopes, use [sequencer and scopes](references/sequencer.md).
- For camera inputs, an editable shot checkpoint and scene-linear or display output, use [Blender grading](../blender-grading/SKILL.md). Inspect taps and pixel measurements with [Blender inspection](../blender-inspection/SKILL.md).
