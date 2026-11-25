## Cine3 project workflow

Initialize a fresh directory for each project. Open that directory in Codex and describe the result you want. Read `progress/status.md` when starting or resuming.

Use the skill examples to build an original Blender compositor graph for the shot. Create nodes and checkpoints as the requested work needs them. Inspect the source and reference frames before choosing controls or parameter values. Use Blender for camera transforms, color-gamut changes, looks, LUTs, tone curves, grain, masks and animation. FFmpeg may decode with the source matrix and range, resize, convert pixel formats, dither, tag, encode and mux. Use FFprobe and FFplay for stream inspection and playback.

Work from the initialized project directory. Read `.cine3/tools.json` for absolute executable paths. Activate `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in Windows PowerShell. Pass media, scripts and numbered `.blend` checkpoints as paths. Keep checkpoints, review frames and graph or scope captures in `progress/`. Record source paths, frame range and rate, input space, view transform, output encoding, measurements and next action in `progress/status.md`.

## Cine3 render preflight

Probe each clip’s timing, color tags and source matrix/range. Confirm missing tags from the camera settings or a known reference. Render only the requested versions, resolutions and formats. Size the shot before adding delivery-resolution grain.

Before a full render, inspect Blender’s RNA or manual for the controls you change. Save a checkpoint and measure a representative frame with each changed stage enabled and bypassed, including group branches and the final curve. Record the node, frame, patch and expected versus measured change. Use float EXR for scene-linear measurements and high-depth RGB TIFF for display-signal measurements. Inspect an early and a late frame for animated effects.

Encode ten representative frames using the actual delivery settings, or the whole clip if shorter. Check the decoded picture, frame count, dimensions, timing, audio, range, matrix, transfer and primaries before the full encode.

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
