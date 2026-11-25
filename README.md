# Cine3

Cine3 initializes a media project for Codex with Blender 4.5 LTS, FFmpeg and Python measurement tools. Give the agent source media, a reference or description of the picture, and the delivery you want. It can work in Blender’s GUI, author a graph with Python, edit an existing scene, or adapt the packaged examples. The saved `.blend` keeps the creative choices editable.

## Start a project

1. Create a directory for the project and open a terminal there. Install Node.js 22 or later and configure Git credentials for this private repository.
2. Initialize it from the default branch. To pin a version, substitute a full commit SHA for `main`.

   ```sh
   npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
   ```

3. Open the directory in Codex and describe the grade. For example, “Apply the Artificial look to this Sony clip, keep skin natural, and show me the editable Blender checkpoint, a face patch and a waveform before rendering.”

Use a fresh directory for each different project. Rerun the initializer to upgrade an existing project. It replaces stock skills, instructions and launchers, preserves progress and local edits, and moves customized retired skills to `progress/retired-skills-*/` outside agent discovery. Existing `.ntp` checkpoints remain on disk. To continue an old grade in Blender, rebuild it from the source media, reference frames and measurements, then save a numbered `.blend` checkpoint.

## Project files

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Project workflow, skill index and render preflight |
| `progress/status.md` | Current checkpoint, source paths, color settings, measurements and next action |
| `progress/` | Editable Blender scenes, review frames, node comparisons and scopes |
| `.cine3/tools.json` | Absolute native executable paths for subprocesses |
| `.cine3/activate` or `.cine3/activate.ps1` | Add the project toolchain to the current shell |
| `.agents/skills/` and `.claude/skills/` | Installed workflows and scripts for both agents |

## Grade and inspect

Activate the project shell with `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in Windows PowerShell. Arguments after the initializer’s Git URL also go directly to Blender. This example starts from an sRGB still and saves an editable checkpoint with a linear EXR output. Choose the actual input space and shot balance for your source.

```sh
blender -b --factory-startup --python-exit-code 1 -P .agents/skills/blender-grading/scripts/grade.py -- plate.png progress/balance-v001.blend --input-space sRGB --output "progress/linear/plate.####"
blender -b progress/balance-v001.blend -f 1
```

The grading examples show how to wire a compositor graph, assign an input transform and save the shot’s timeline and delivery settings. Blender’s stock color management supplies its scene-linear workspace and display views. Camera inputs such as Sony S-Log3 / S-Gamut3.Cine use editable transforms in the checkpoint. For Y′CbCr material, establish the decode matrix and range before measuring log RGB. [Blender grading](.agents/skills/blender-grading/SKILL.md) · [FFmpeg media](.agents/skills/ffmpeg-media/SKILL.md)

For a worked creative decision, the portrait example reduces the light and saturation around an astronaut while preserving the face. It shows how to branch from an existing grade, feather a mask, pack the source into a new checkpoint and render a side-by-side comparison pair. The Linux PR artifact includes the before and after frames and the editable scene. [Portrait example](.agents/skills/blender-grading/examples/portrait.py)

The Artificial examples show how to build print response, cream whites, halation and animated grain around the measured shot. Balance the shot and skin before applying the look. The Marty Supreme and You Can See Everything recipes cover pushed period film and observational documentary grades. [Artificial look](.agents/skills/artificial-look-blender/SKILL.md) · [Marty Supreme](.agents/skills/marty-supreme-look-blender/SKILL.md) · [You Can See Everything](.agents/skills/you-can-see-everything-look-blender/SKILL.md) · [Natural skin tones](.agents/skills/natural-skin-tones/SKILL.md)

Compare compositor stages against their bypass and measure representative skin, neutral and highlight patches before committing to a full render. The inspection tools export float EXRs, RGB/HSV and vectorscope measurements, graph diagrams and bounded parallel frame ranges. The FFmpeg workflow checks ten frames of the actual encode before final delivery. [Blender inspection](.agents/skills/blender-inspection/SKILL.md) · [Delivery preflight](.agents/skills/ffmpeg-media/SKILL.md#preflight-the-requested-delivery)

## Tool installation

Cine3 discovers Blender 4.5 LTS or provisions the pinned 4.5.17 distribution on macOS Intel and Apple silicon, Windows x64 and ARM64, or Linux x64. Set `CINE3_BLENDER_DIR` to select your own installed Blender, including on Linux ARM64. The worked examples and CI use the 4.5 compositor API. For a different release, inspect its node sockets and Python API when adapting examples. [Blender downloads](https://download.blender.org/release/Blender4.5/)

FFmpeg discovery requires `ffmpeg`, `ffprobe` and `ffplay`. Managed distributions cover macOS Intel and Apple silicon, Linux x64 and ARM64, and Windows x64 and ARM64. Set `CINE3_FFMPEG_DIR` to select an installation. Managed Linux installation uses curl, tar with XZ support and unzip. [FFmpeg downloads](https://ffmpeg.org/download.html)

Cine3 provisions Python with NumPy and OpenImageIO, `oiiotool` and Graphviz `dot` for patch measurements, scopes and graph export. Set `CINE3_MEASUREMENT_DIR` to select an existing compatible toolchain. Shared application downloads live in user storage. Project-local executable paths under `.cine3/` are ignored by Git.
