# Cine3

Install Natron in a grading workspace and give agents its native renderer, GUI, embedded Python environment and OpenFX plug-ins. Projects are ordinary editable `.ntp` files.

## Initialize a project

From the directory containing your shot, run this with Node 22+ and Git authenticated for this private repository. The bootstrap lives on GitHub and has zero npm package dependencies.

```sh
npx --yes --allow-git=root "git+https://github.com/odinglyn0/cine3.git#feat/natron-bootstrap"
```

The ref selects the implementation on the open feature branch. Substitute a full commit SHA to pin a project. For GitHub CLI authentication, `gh auth login` followed by `gh auth setup-git` makes private HTTPS clones available to npm. The download on a fresh machine is approximately 150–200 MB. The initializer detects an existing Natron installation or installs an upstream build under your user account. [npm exec](https://docs.npmjs.com/cli/v11/commands/npm-exec/) · [Natron downloads](https://natrongithub.github.io/#download)

## Use Natron directly

```sh
./.cine3/bin/NatronRenderer --help
./.cine3/bin/NatronRenderer -t
./.cine3/bin/NatronRenderer -w Delivery 1001-1050 "$PWD/shot.ntp"
./.cine3/bin/Natron "$PWD/shot.ntp"
```

On Windows, run `.\.cine3\bin\NatronRenderer.exe` or `.\.cine3\bin\Natron.exe`. For programmatic access on any OS, `.cine3/natron.json` contains absolute paths to the installed programs. Pass a native argument vector directly, including arbitrary Python, unfamiliar flags, expressions and plug-ins. For a single invocation, arguments following the Git package URL go straight to NatronRenderer.

```python
import json
import subprocess
from pathlib import Path

native = json.loads(Path(".cine3/natron.json").read_text(encoding="utf-8"))
subprocess.run([native["NatronRenderer"], "-t"], check=True)
```

The initializer installs the following skills into both `.agents/skills` and `.claude/skills` in the working directory. A new agent session can discover them there. Rerun the same command to restore missing files or update unmodified skills. Locally edited skill files are preserved. The machine-specific paths stay under the self-ignored `.cine3` directory.

| Skill | What agents can do |
| --- | --- |
| [Native CLI and scripting](.agents/skills/natron-cli/SKILL.md) | Run arbitrary Natron Python, inspect live objects and installed plug-ins, change parameters, open projects and render selected writers or frames. |
| [Color grading](.agents/skills/natron-grading/SKILL.md) | Build and save an editable grade, manage color spaces, use curves and LUTs, animate selective corrections and deliver sequences. Includes a runnable example. |
| [Visual and numerical inspection](.agents/skills/natron-inspection/SKILL.md) | Inspect full-precision intermediate frames, measure pixel values, capture native histogram, viewer and graph panels, and produce scope images. Includes a GUI capture example and direct commands for external scopes. |

## Platform selection

| Platform | Managed upstream build |
| --- | --- |
| Linux x86-64 with glibc | Natron 2.5.0 portable. The GUI requires an X display and OpenGL. For unattended GUI capture, a virtual X server with Mesa works. |
| Windows x64, or Windows 11 ARM64 with x64 emulation | Natron 2.5.0 portable. Uses the system `curl.exe` and `tar.exe`. |
| macOS Intel | Natron 2.5.0, with the appropriate Intel disk image for the macOS version. |
| macOS 12+ Apple silicon | Upstream's native 2.6.0-alpha1. Use an existing Intel stable installation with Rosetta if preferred. |

Set `CINE3_NATRON_DIR` to choose an existing installation, application bundle or native binary directory. The executable pair must be named `Natron` and `NatronRenderer` (with `.exe` on Windows). This route also works on architectures with a separately installed build. Each managed download is pinned by SHA-256 and installed once per user under the operating system's user data directory. Linux downloads require `curl`, `tar` and XZ support. [Upstream releases](https://github.com/NatronGitHub/Natron/releases)

Natron's Histogram and OpenFX measurement nodes are available through their native interfaces. Some scopes depend on installed plug-ins. The inspection skill also shows FFmpeg commands for a luma waveform, RGB parade, vectorscope and audio spectrogram. Those examples require a separate FFmpeg executable. [Natron scope feature request](https://github.com/NatronGitHub/Natron/issues/79) · [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)
