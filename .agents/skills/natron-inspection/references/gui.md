# Capture Natron’s node graph, Viewer and Histogram

Open a saved project in a dedicated Natron GUI session. The example uses Natron’s `--onload` script hook, its embedded Qt binding, and the installed OpenFX plug-ins. The output contains the real graph panel, the Viewer’s OpenGL canvas and the native Histogram for input A.

From the initialized project directory, choose a fresh output directory and the script name of the node you want to see. For the balance example:

```sh
CINE3_CAPTURE_NODE=Balance CINE3_CAPTURE_FRAME=1 CINE3_CAPTURE_DIR="$PWD/inspection/frame-1" CINE3_CAPTURE_QUIT=1 \
  ./.cine3/bin/Natron --onload "$PWD/.agents/skills/natron-inspection/scripts/capture_panels.py" "$PWD/balance.ntp"
```

On Windows, set those same environment variables in PowerShell and start the native executable:

```powershell
$env:CINE3_CAPTURE_NODE = "Balance"
$env:CINE3_CAPTURE_FRAME = "1"
$env:CINE3_CAPTURE_DIR = "$PWD/inspection/frame-1"
$env:CINE3_CAPTURE_QUIT = "1"
. .\.cine3\activate.ps1
$script = "$PWD/.agents/skills/natron-inspection/scripts/capture_panels.py"
Start-Process -Wait -FilePath (Get-Command Natron.exe).Source -ArgumentList @("--onload", "`"$script`"", "`"$PWD/balance.ntp`"")
```

The script fits the complete graph to its panel before taking the screenshot. If every node occupies the same position, as can happen in a headless-generated project, it lays them out by upstream connection from left to right in this session. Positioned graphs keep their layout. The script then creates a session-only Viewer connected to the named project-level node, selects its input A, seeks to the requested frame and opens a native Histogram. When the project already contains a single connected project-level Viewer, omit `CINE3_CAPTURE_NODE` to inspect its current input A. Omit `CINE3_CAPTURE_FRAME` to retain the project frame. A dedicated session avoids altering an artist’s open view or saving these inspection edits.

The script waits for the Viewer’s native image-update signal and for the Histogram to change from its empty display. It uses the bundled Qt 4 or Qt 5 framebuffer capture method when available. The screen-capture fallback needs an unobscured window. Allow extra time for expensive frames by setting `CINE3_CAPTURE_TIMEOUT` in seconds. It defaults to 60 seconds from the first refresh.

Read `capture.json` and check for `"status": "ok"`. It records the source, Viewer, timeline frame and pixel dimensions. The `graph_bounds` entries give each node’s left, top, width and height in the graph PNG’s pixel coordinates. Open `node-graph.png`, `viewer.png` and `histogram.png` together. A manifest with `error` includes the Python traceback. A missing manifest or one still marked `running` means the script did not finish. Inspect Natron’s startup dialogs, input paths, display, and OpenGL driver. On macOS, grant screen recording access if your Qt build uses desktop capture.

For an existing GUI session, leave `CINE3_CAPTURE_QUIT` unset and use Natron’s Script Editor:

```python
import os
from pathlib import Path

os.environ["CINE3_CAPTURE_DIR"] = "/absolute/path/to/fresh-inspection"
os.environ["CINE3_CAPTURE_NODE"] = "Balance"
script = Path("/absolute/path/to/.agents/skills/natron-inspection/scripts/capture_panels.py")
exec(compile(script.read_text(), str(script), "exec"))
```

## Linux without a physical display

Provide Xvfb, xauth, GLX, Mesa llvmpipe and the host’s Natron X11 libraries. On a fresh build worker, preseed the first-run update preference in a disposable QSettings directory. Natron asks about it before running `--onload`.

```sh
export XDG_CONFIG_HOME="$(mktemp -d)"
mkdir -p "$XDG_CONFIG_HOME/INRIA"
printf '%s\n' '[General]' 'checkForUpdates=false' 'appearanceVersion=1' \
  'NATRON_SHORTCUTS_DEFAULT_VERSION=8' 'startupCheckOCIO=false' > "$XDG_CONFIG_HOME/INRIA/Natron.conf"
export CINE3_CAPTURE_DIR="$PWD/inspection/linux"
export CINE3_CAPTURE_NODE=Balance CINE3_CAPTURE_FRAME=1 CINE3_CAPTURE_QUIT=1
LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s '-screen 0 1600x1000x24 +extension GLX' \
  ./.cine3/bin/Natron --onload "$PWD/.agents/skills/natron-inspection/scripts/capture_panels.py" "$PWD/balance.ntp"
```

Native references include [Natron’s command-line options](https://natron.readthedocs.io/en/rb-2.5/devel/natronexecution.html), [Viewer control](https://natron.readthedocs.io/en/rb-2.5/devel/viewersInteraction.html), the [pane’s histogram action](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Gui/TabWidget.cpp), the [Viewer update signal](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Gui/ViewerGL.h) and the [Histogram’s target selection and drawing code](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Gui/Histogram.cpp)
