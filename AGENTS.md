## Cine3 project workflow

This directory belongs to one project. Run the Cine3 initializer once in a fresh, isolated project directory, open that directory in Codex, then describe the result you want. Start each different project in its own newly initialized directory.

Read `progress/status.md` when starting or resuming. As work proceeds, save editable checkpoints under `progress/`, including numbered Natron projects or Blender scenes when they change. Record the current checkpoint, source media paths, frame range, color settings, what was checked and the next action in `progress/status.md`. Keep useful review frames and scope or graph captures alongside the checkpoint. A later agent should be able to resume from the files in this project.

Natron's native graph and Python API are the default grading workspace. **Do not use FFmpeg for color grading.** Use the FFmpeg tools for probing, inspecting scopes, playback, audio, encoding and muxing. Blender exposes its full interface for scene work, animation, compositing and rendering.

Read `.cine3/tools.json` for absolute native executable paths. For a shell with the tools on PATH, run `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in PowerShell on Windows. Run their native commands and pass arbitrary arguments or scripts directly.

- [Natron CLI and Python](.agents/skills/natron-cli/SKILL.md)
- [Color grading](.agents/skills/natron-grading/SKILL.md)
- [Frames, scopes and node graph images](.agents/skills/natron-inspection/SKILL.md)
- [FFmpeg, FFprobe and FFplay](.agents/skills/ffmpeg-media/SKILL.md)
- [Blender](.agents/skills/blender-native/SKILL.md)
