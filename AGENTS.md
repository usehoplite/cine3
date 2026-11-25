## Cine3 project workflow

Initialize a fresh directory for each project. Open that directory in Codex and describe the result you want. Read `progress/status.md` when starting or resuming.

Aim for the requested picture, a grade someone can reopen and edit, and a delivery that matches the intended frame range and color. Blender is the grading workspace because its compositor, sequencer, scenes and Python API keep creative decisions editable in a single checkpoint. Choose the workspace, nodes, engine, device and scripts that suit the shot. Start from a reference frame, an existing scene, a skill example or your own graph.

Use the full native tools. FFmpeg is particularly useful for media I/O, scopes, audio and encoding, FFprobe for stream and frame metadata, and FFplay for playback. OpenImageIO and NumPy can measure the actual pixel values, and Graphviz can show how a complex grade is wired. The bundled scripts are worked examples and shortcuts. Adapt them or call the underlying tools directly when the brief needs a different approach.

Work from the initialized project directory. Read `.cine3/tools.json` for absolute executable paths. Activate `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in Windows PowerShell. Pass media, scripts and numbered `.blend` checkpoints as paths. Keep checkpoints, review frames and graph or scope captures in `progress/`. Record source paths, frame range and rate, input space, view transform, output encoding, measurements and next action in `progress/status.md`.

## Cine3 render preflight

Probe each clip’s timing, color tags and source matrix/range. Confirm missing tags from the camera settings or a known reference. Render only the requested versions, resolutions and formats. Size the shot before adding delivery-resolution grain.

For a grade with its own display curve, use the [checked render runner](.agents/skills/blender-inspection/SKILL.md) for single frames and ranges. It checks Standard, no look, neutral exposure and gamma, disabled view curves, the display and sequencer spaces, and the timeline rate before each frame. Its default delivery uses Rec.1886, sRGB sequencer space and 24000/1001 fps. Pass the expected display, sequencer space and timing explicitly for other deliveries. The same skill includes a movie-read and compositor benchmark for sizing the render.

Before an expensive render, choose evidence that answers the shot’s main questions. For a new tone curve, compare highlight separation with the curve enabled and bypassed. For skin or a camera match, compare the same patch under the same view. For animated grain or a tracked mask, inspect motion. Blender’s RNA and manual explain unfamiliar controls. Float EXR retains scene-linear excursions and high-depth RGB TIFF retains display-signal precision. Record the checkpoint, frame, patch and what changed.

For an encoded delivery, ten representative frames with the actual settings make a quick first check. Choose a longer passage when a cut, motion or audio sync is the question. Compare the decoded picture with the intended master and check dimensions, timing, audio and color tags before the full encode.

## Cine3 skill index

Use the explicitly requested look. Follow the natural skin tones skill whenever people appear, including under a creative look. Use the chroma noise skill for substantial unwanted noise. Preserve texture that belongs to the shot.

| Skill | When to use it |
| --- | --- |
| [Blender native](.agents/skills/blender-native/SKILL.md) | Work with Blender’s CLI, GUI, scenes, sequencer or Python API. |
| [Blender grading](.agents/skills/blender-grading/SKILL.md) | Build an editable shot, select a camera transform and balance or animate the grade. |
| [Blender inspection](.agents/skills/blender-inspection/SKILL.md) | Compare node bypasses, meter a patch, inspect scopes and render a frame range. |
| [Natural skin tones](.agents/skills/natural-skin-tones/SKILL.md) | Preserve each complexion under the shot’s lighting. |
| [FX3 chroma noise](.agents/skills/fx3-chroma-noise/SKILL.md) | Diagnose colored speckle and selectively reduce distracting noise. |
| [Artificial look](.agents/skills/artificial-look-blender/SKILL.md) | Give sleek office or tech footage cream whites, print response, halation and grain. |
| [Marty Supreme look](.agents/skills/marty-supreme-look-blender/SKILL.md) | Build a pushed 35mm period grade with warm faces and cool windows. |
| [You Can See Everything look](.agents/skills/you-can-see-everything-look-blender/SKILL.md) | Match documentary cameras and faces under available light. |
| [FFmpeg media](.agents/skills/ffmpeg-media/SKILL.md) | Decode camera signal, inspect, play, encode and mux media. |
| [Colour](.agents/skills/colour/SKILL.md) | Measure Calibrite targets and calibrate the shot before applying a look. |

## Cine3 Calibrite reference

Inspect the first 15 seconds for a Calibrite ColorChecker Passport Video or Video 2. Look for the white balance card and the separately held colour target. If either appears, follow the [colour skill](.agents/skills/colour/SKILL.md) for the available targets before applying a look. Record which frames support the correction in `progress/status.md`.
