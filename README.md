# Cine3

Cine3 initializes a media project for Codex with Blender 4.5 LTS, FFmpeg and Python measurement tools. Give the agent source media, a reference or description of the picture, and the delivery you want. It works directly in Blender’s GUI, CLI and Python API. The saved `.blend` keeps the creative choices editable.

## Start a project

1. Create a directory for the project and open a terminal there. Install Node.js 22 or later and configure Git credentials for this private repository.
2. Initialize it from the default branch. To pin a version, substitute a full commit SHA for `main`.

   ```sh
   npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
   ```

3. Open the directory in Codex and describe what you want the viewer to feel. For example, “Make this empty station feel expectant right up to the moment the train arrives. Keep the cut and sound. Give me a 1080p master and the editable grade.” You can also name a look or a precise correction when you already have one in mind.

Use a fresh directory for each different project. Rerun the initializer to upgrade an existing project. It updates stock skills and instructions, retires obsolete scripts and preserves local edits and checkpoints. To continue an old Natron grade in Blender, rebuild it from the source media, reference frames and measurements.

## Project files

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Project workflow, skill index and render preflight |
| `progress/status.md` | Chosen checkpoint, creative decisions, source paths, color settings and next action |
| `progress/` | Editable Blender scenes, review frames, node comparisons and scopes |
| `.cine3/tools.json` | Absolute native executable paths for subprocesses |
| `.cine3/blender-env.json` | Project OCIO config path for launching the native Blender executable directly |
| `.cine3/activate` or `.cine3/activate.ps1` | Add the project toolchain to the current shell |
| `.agents/skills/` and `.claude/skills/` | Grading references and numerical measurements for both agents |

## Grade and inspect

An open brief gives the agent room to direct the grade. It can try an idea on a frame or a cut, see where the eye goes, and change course before rendering. The strongest version stays editable in Blender. [Creative direction](AGENTS.md#cine3-creative-direction)

Activate the project shell with `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in Windows PowerShell. Use the exact executable paths in `.cine3/tools.json` when a command has a different spelling or another installation shares its name. Open the source or an existing scene in Blender. An agent can author a compositor graph or an entire scene with native `bpy` and save it as a checkpoint. To render frame 81 or an inclusive passage from that checkpoint, use Blender directly.

```sh
blender -b progress/shot-v001.blend -o //review/frame.#### -F PNG -f 81
blender -b progress/shot-v001.blend -o //master/frame.#### -s 81 -e 144 -a
```

Cine3 provisions a project OCIO config that combines Blender’s views with Sony S-Log3, Panasonic V-Log and ARRI LogC3 camera inputs. The project shell selects it when you activate. An explicit `OCIO` setting takes precedence. Assign the source space directly in Blender. For Y′CbCr sources, check the matrix and range before assigning the input space. [Camera inputs](.agents/skills/blender-grading/references/color-management.md) · [FFmpeg source check](.agents/skills/ffmpeg-media/SKILL.md#inspect-a-source)

For a named look, the guides describe its light, colour relationships and texture. For an original direction, work from the shot and build the controls it needs. [Artificial look](.agents/skills/artificial-look-blender/SKILL.md) · [Marty Supreme](.agents/skills/marty-supreme-look-blender/SKILL.md) · [You Can See Everything](.agents/skills/you-can-see-everything-look-blender/SKILL.md) · [Natural skin tones](.agents/skills/natural-skin-tones/SKILL.md)

Use a Viewer or File Output node to inspect the graph at the point where the picture changes. Watch a representative passage through the intended view and use a short FFmpeg encode to judge the delivered picture and sound. [Blender inspection](.agents/skills/blender-inspection/SKILL.md) · [FFmpeg delivery](.agents/skills/ffmpeg-media/SKILL.md#preflight-the-requested-delivery)

## Tool installation

Cine3 discovers Blender 4.5 LTS or provisions the pinned 4.5.17 distribution on macOS Intel and Apple silicon, Windows x64 and ARM64, or Linux x64. Set `CINE3_BLENDER_DIR` to select your own installed Blender, including on Linux ARM64. The worked examples and CI use the 4.5 compositor API. For a different release, inspect its node sockets and Python API when adapting examples. [Blender downloads](https://download.blender.org/release/Blender4.5/)

FFmpeg discovery requires `ffmpeg`, `ffprobe` and `ffplay`. Managed distributions cover macOS Intel and Apple silicon, Linux x64 and ARM64, and Windows x64 and ARM64. Set `CINE3_FFMPEG_DIR` to select an installation. Managed Linux installation uses curl, tar with XZ support and unzip. [FFmpeg downloads](https://ffmpeg.org/download.html)

Cine3 provisions Python with NumPy and OpenImageIO, `oiiotool` and Graphviz `dot` for patch measurements, scopes and graph export. Set `CINE3_MEASUREMENT_DIR` to select an existing compatible toolchain. Shared application downloads live in user storage. Project-local executable paths under `.cine3/` are ignored by Git.
