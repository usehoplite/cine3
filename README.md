# Cine3

Give Codex an isolated workspace for a media project with native Natron, FFmpeg and Blender. Natron provides the grading graph, GUI, Python interpreter and OpenFX host. FFmpeg, FFprobe and FFplay handle media inspection, playback, audio and delivery. Blender provides its GUI, Python API, scene tools, compositor, sequencer and render engines.

## Start one project

1. Create a **fresh directory for this project** and open a terminal there.
2. Run this command **once**. It requires Node.js 22+ and Git credentials for this private GitHub repository.

   ```sh
   npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#main"
   ```

3. Open **that directory** in Codex. Tell it where the media is and what to do. For example, “Match the interview shots to the reference still, save an editable grade, and show me a frame, waveform and node graph before rendering the sequence.”

**Use a new directory for every different project.** Media, skills, instructions, checkpoints and outputs belong to the individual project. The installed applications are shared across projects on the same machine. A repeat initialization in the *same* directory can repair the tool paths or restore bundled skills while retaining existing progress.

The command fetches the package directly from the private repository. Nothing is published to npm. To pin a revision, replace `main` with a full commit SHA. If you use GitHub CLI for authentication, run `gh auth login` and `gh auth setup-git` once for the account. [npm exec](https://docs.npmjs.com/cli/v11/commands/npm-exec/)

## What Codex gets

| Project path | Purpose |
| --- | --- |
| `AGENTS.md` | Project workflow and [skill index](AGENTS.md#cine3-skill-index), including guidance for clips with people or substantial noise. The initializer carries existing instructions forward. |
| `progress/status.md` | The current checkpoint, decisions and next action. Codex saves editable `.ntp` / `.blend` files, review frames and scope captures under `progress/` as work proceeds. |
| `.cine3/tools.json` | Absolute paths to the actual installed executables for direct subprocess use. |
| `.cine3/natron-env.json` | Project-local PyPlug search directory and default OCIO config for native Natron subprocesses. |
| `.cine3/activate` or `.cine3/activate.ps1` | Make the native programs available by name in the current shell. |
| `.agents/skills/` and `.claude/skills/` | Native tool workflows, Calibrite Passport calibration, skin tones, chroma noise reduction and three Natron look recipes. Local edits to installed skill files survive reinitialization. |

The [Natron scripting skill](.agents/skills/natron-cli/SKILL.md) covers live API and plug-in discovery, expressions, OpenFX and render arguments. The [grading skill](.agents/skills/natron-grading/SKILL.md) includes an editable example, OCIO/LUT workflows, curves, selective corrections and animation. The [inspection skill](.agents/skills/natron-inspection/SKILL.md) shows how to export arbitrary frames, inspect float pixels, measure scopes and capture the actual Natron Viewer, Histogram and node graph.

The [FFmpeg skill](.agents/skills/ffmpeg-media/SKILL.md) covers media inspection, diagnostic waveforms and spectrograms, playback, audio and final packaging. The [Blender skill](.agents/skills/blender-native/SKILL.md) covers scene access, `bpy`, scripting and rendering with the installed release.

## Native commands

In a POSIX shell:

```sh
. ./.cine3/activate
NatronRenderer -t
ffprobe -v error -show_format -show_streams -of json source.mov
blender --background --factory-startup --python-expr "import bpy; print(bpy.app.version_string)"
```

In PowerShell on Windows:

```powershell
. .\.cine3\activate.ps1
NatronRenderer -t
ffprobe -v error -show_format -show_streams -of json source.mov
blender --background --factory-startup --python-expr "import bpy; print(bpy.app.version_string)"
```

For direct Natron subprocesses, load the project environment alongside the executable paths. The POSIX Natron launchers, PowerShell activation and initializer-forwarded commands already set these values.

```python
import json
import os
import subprocess
from pathlib import Path

project = Path.cwd()
runtime = project / ".cine3"
tools = json.loads((runtime / "tools.json").read_text(encoding="utf-8"))
settings = json.loads((runtime / "natron-env.json").read_text(encoding="utf-8"))
env = os.environ.copy()
if settings.get("OCIO") and not env.get("OCIO"):
    env["OCIO"] = settings["OCIO"]
env["NATRON_PLUGIN_PATH"] = ";".join(filter(None, (settings["NATRON_PLUGIN_PATH"], env.get("NATRON_PLUGIN_PATH"))))
subprocess.run([tools["NatronRenderer"], "-t"], env=env, cwd=project, check=True)
```

On POSIX, project-local `.cine3/bin/<name>` launchers also forward the argument vector unchanged. Arguments following the initializer's Git URL go to the native NatronRenderer. For ongoing work, invoke the installed programs directly. The executables retain upstream flags, scripts, plug-ins, streams and file formats.

## Grading and delivery

Fresh projects load a camera-aware OCIO config. The Sony S-Log3 / S-Gamut3.Cine input applies both the transfer function and the primaries conversion. Select it on the reader for matching footage. Cine3 honors an explicit `OCIO` setting. Projects initialized with an older Cine3 keep their previous Natron config on upgrade. To opt into the new one, set `OCIO` to the installed `.agents/skills/natron-grading/ocio/config.ocio` before launching Natron.

The [Artificial 35 look](.agents/skills/artificial-look-natron/SKILL.md) supplies an editable Natron PyPlug for print emulation, halation, output tone mapping and shadow-weighted grain. The [inspection skill](.agents/skills/natron-inspection/SKILL.md) compares enabled and bypassed nodes numerically on one frame, including nodes inside groups. The [FFmpeg skill](.agents/skills/ffmpeg-media/SKILL.md) walks through a ten-frame encode and decoded color-tag check before delivery.

## Installation

Cine3 reuses complete tool installations on the machine or acquires pinned distributions in user storage. Set `CINE3_NATRON_DIR`, `CINE3_FFMPEG_DIR` or `CINE3_BLENDER_DIR` to use a particular installation. FFmpeg discovery requires the three programs `ffmpeg`, `ffprobe` and `ffplay`. An existing installation can supply tools on architectures without a managed download. The paths in `.cine3/` are machine-specific and ignored by Git.

Natron's managed builds use upstream 2.5.0 on Linux x86-64, Intel macOS and Windows x64, including x64 emulation on Windows 11 ARM64. Apple silicon macOS 12+ uses upstream's native 2.6.0-alpha1 build. A machine using the GUI needs a display with OpenGL; the Linux GUI example includes Xvfb and Mesa for unattended capture. [Natron downloads](https://natrongithub.github.io/#download)

Cine3 also provisions Python with NumPy and OpenImageIO, the OpenImageIO command-line tool `oiiotool`, and Graphviz `dot`. Access them through `.cine3/bin`, the activated project shell or `.cine3/tools.json`. Set `CINE3_MEASUREMENT_DIR` to use a compatible installation.

The standard Natron GUI includes a histogram. Installed OpenFX effects can provide additional measurements and renderable scope images. The inspection skill also uses the bundled FFmpeg tools to generate luma waveforms, RGB parades, vectorscopes and audio spectrograms. [Natron scope discussion](https://github.com/NatronGitHub/Natron/issues/79) · [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)

Blender's managed distribution is 4.5.17 LTS for macOS Intel and Apple silicon, Windows x64 and ARM64, and Linux x64. Downloads use Blender's published checksums. [Blender release directory](https://download.blender.org/release/Blender4.5/)

FFmpeg's managed distributions include all three native tools. macOS 12+ (Intel and Apple silicon) and Linux x64 use Martin Riedl's 9.1 builds, Windows x64 uses Gyan's 9.1 build, and Windows/Linux ARM64 use a pinned 9.0-series GPL build. Managed Linux installation uses curl, tar with XZ support and unzip. Natron or Blender on Linux ARM64 requires a separately available installation. [FFmpeg binary downloads](https://ffmpeg.org/download.html) · [Martin Riedl builds](https://ffmpeg.martin-riedl.de/) · [Gyan builds](https://github.com/GyanD/codexffmpeg/releases/tag/9.1) · [ARM64 builds](https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/tag/autobuild-2026-10-31-12-59)
