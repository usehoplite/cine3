# Cine3

Cine3 initializes a media project for Codex with Blender 4.5 LTS, FFmpeg and Python measurement tools. Give the agent source media, a reference or description of the picture, and the delivery you want. It works directly in Blender’s GUI, CLI and Python API. The saved `.blend` keeps the creative choices editable.

## Start a project

1. Create a directory for the project and open a terminal there. Install Node.js 22 or later and configure Git credentials for this private repository.
2. Initialize it from the default branch. To pin a version, substitute a full commit SHA for `main`.

   ```sh
   npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
   ```

3. Drop your source footage in `raws/`. Open the project root in Codex and describe what you want the viewer to feel. The agent works inside `cinescratch/`. For example, “Make this empty station feel expectant right up to the moment the train arrives. Keep the cut and sound. Give me a 1080p master and the editable grade.”
4. Pick up the finished render in `output/`. Finals are named `final_<number>.<format>`, starting at `final_1.mov` for a MOV delivery. Each new delivery takes the next number across all formats. The editable grade stays in `cinescratch/progress/`.

Use a fresh directory for each different project. Rerun the initializer from the project root or its initialized `cinescratch/` to upgrade. On an older project, it keeps the original `progress/` directory in place so existing scenes can still find their footage. To resume, follow `cinescratch/progress/status.md`, open the original checkpoint in Blender and use Save As with relative paths remapped to save it under `cinescratch/progress/`. To continue an old Natron grade in Blender, rebuild it from the source media, reference frames and measurements.

## Project files

| Path | Purpose |
| --- | --- |
| `raws/` | Camera originals supplied by you |
| `output/` | Completed, numbered final renders |
| `AGENTS.md` | Points agents opening the project root to the workspace instructions |
| `cinescratch/` | Working directory for all project tools, scripts and intermediate files |
| `cinescratch/AGENTS.md` | Project workflow, skill index and render preflight |
| `cinescratch/progress/status.md` | Chosen checkpoint, source and final paths, creative decisions, color settings and next action |
| `cinescratch/progress/` | Editable Blender scenes, review frames, node comparisons and scopes |
| `cinescratch/.cine3/tools.json` | Absolute native executable paths for subprocesses |
| `cinescratch/.cine3/blender-env.json` | Project OCIO config path for launching the native Blender executable directly |
| `cinescratch/.cine3/activate` or `cinescratch/.cine3/activate.ps1` | Add the project toolchain to the current shell |
| `.agents/skills/` | Cine3 skills discovered by Codex from the project root |
| `cinescratch/.claude/skills/` | Cine3 skills for Claude in the working directory |

## Grade and inspect

An open brief gives the agent room to direct the grade. It can try an idea on a frame or a cut, see where the eye goes, and change course before rendering. The strongest version stays editable in Blender. [Creative direction](AGENTS.md#cine3-creative-direction)

From the project root, run `cd cinescratch`. Activate the project shell with `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in Windows PowerShell. Use the exact executable paths in `.cine3/tools.json` when a command has a different spelling or another installation shares its name. Open footage from `../raws/` or an existing scene in Blender. An agent can author a compositor graph or an entire scene with native `bpy` and save it as a checkpoint. To render frame 81 or an inclusive passage from that checkpoint, use Blender directly.

```sh
blender -b progress/shot-v001.blend -o //review/frame.#### -F PNG -f 81
blender -b progress/shot-v001.blend -o //master/frame.#### -s 81 -e 144 -a
```

Cine3 provisions a project OCIO config that combines Blender’s views with Sony S-Log3, Panasonic V-Log and ARRI LogC3 camera inputs. The project shell selects it when you activate. An explicit `OCIO` setting takes precedence.

## Skills

- [artificial-look](.agents/skills/artificial-look/SKILL.md)
- [colour](.agents/skills/colour/SKILL.md)
- [you-can-see-everything-look](.agents/skills/you-can-see-everything-look/SKILL.md)

## Tool installation

Cine3 discovers Blender 4.5 LTS or provisions the pinned 4.5.17 distribution on macOS Intel and Apple silicon, Windows x64 and ARM64, or Linux x64. Set `CINE3_BLENDER_DIR` to select your own installed Blender, including on Linux ARM64. [Blender downloads](https://download.blender.org/release/Blender4.5/)

FFmpeg discovery requires `ffmpeg`, `ffprobe` and `ffplay`. Managed distributions cover macOS Intel and Apple silicon, Linux x64 and ARM64, and Windows x64 and ARM64. Set `CINE3_FFMPEG_DIR` to select an installation. Managed Linux installation uses curl, tar with XZ support and unzip. [FFmpeg downloads](https://ffmpeg.org/download.html)

Cine3 provisions Python with NumPy and OpenImageIO, `oiiotool` and Graphviz `dot` for patch measurements, scopes and graph export. Set `CINE3_MEASUREMENT_DIR` to select an existing compatible toolchain. Managed tool downloads and installations live in `cinescratch/.cine3/tools/`. Git ignores the project runtime directory.
