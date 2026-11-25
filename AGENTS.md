## Cine3 project workflow

This directory belongs to one project. Run the Cine3 initializer once in a fresh, isolated project directory, open that directory in Codex, then describe the result you want. Start each different project in its own newly initialized directory.

Read `progress/status.md` when starting or resuming. As work proceeds, save editable checkpoints under `progress/`, including numbered Natron projects or Blender scenes when they change. Record the current checkpoint, source media paths, frame range, color settings, what was checked and the next action in `progress/status.md`. Keep useful review frames and scope or graph captures alongside the checkpoint. A later agent should be able to resume from the files in this project.

Natron's native graph and Python API are the default grading workspace. **Do not use FFmpeg for color grading.** Use the FFmpeg tools for probing, inspecting scopes, playback, audio, encoding and muxing. Blender exposes its full interface for scene work, animation, compositing and rendering.

Read `.cine3/tools.json` for absolute native executable paths. For a shell with the tools on PATH, run `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in PowerShell on Windows. Run their native commands and pass arbitrary arguments or scripts directly.

## Cine3 render preflight

Keep the initialized project as the working directory for every tool call. Pass its absolute path as the subprocess working directory and pass paths to scripts, media and checkpoints as arguments. Render only the requested resolutions, formats and versions. Offer additional deliveries before starting them.

Before a full render, read the help for each control you set. Measure a representative frame with each new or changed node enabled and bypassed, including group branches and the combined output curve. Record the checkpoint, frame, patch and expected versus measured change in `progress/status.md`. Before encoding the full delivery, encode ten frames with its actual settings and inspect the decoded stream and frames with FFprobe.

## Cine3 skill index

Every agent working with a clip that contains people must follow the natural skin tones skill, including when applying a look. Agents may use the FX3 chroma noise skill when a clip has substantial unwanted noise. Preserve noise or grain that belongs to the intended look.

| Skill | When to use it |
| --- | --- |
| [Natural skin tones](.agents/skills/natural-skin-tones/SKILL.md) | Work with people in frame and preserve each complexion under the shot's lighting. |
| [FX3 chroma noise](.agents/skills/fx3-chroma-noise/SKILL.md) | Diagnose colored speckle and blotchy shadows and selectively reduce distracting noise. |
| [Artificial look](.agents/skills/artificial-look-natron/SKILL.md) | Give sleek office or tech footage a 35mm film finish in Natron. |
| [Marty Supreme look](.agents/skills/marty-supreme-look-natron/SKILL.md) | Build a pushed 35mm period grade with warm faces and cool windows. |
| [You Can See Everything look](.agents/skills/you-can-see-everything-look-natron/SKILL.md) | Match documentary cameras and faces under available light. |
| [Natron CLI and Python](.agents/skills/natron-cli/SKILL.md) | Build or render a native node graph. |
| [Natron color grading](.agents/skills/natron-grading/SKILL.md) | Balance shots, manage color transforms and animate corrections. |
| [Natron inspection](.agents/skills/natron-inspection/SKILL.md) | Inspect frames, scopes and node graph images. |
| [FFmpeg, FFprobe and FFplay](.agents/skills/ffmpeg-media/SKILL.md) | Inspect, play, encode and mux media. |
| [Blender](.agents/skills/blender-native/SKILL.md) | Create, animate, composite and render scenes. |

## Cine3 Calibrite reference

Inspect the opening frames of each clip before grading. If they show a Calibrite ColorChecker Passport Video or Video 2, use the [colour skill](.agents/skills/colour/SKILL.md) before applying a look. Check the first 15 seconds for the white balance card and the separately held colour target. Record which frames support the correction in `progress/status.md`. If only one target appears, use the skill's procedure for that target.
