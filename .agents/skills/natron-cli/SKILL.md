---
name: natron-cli
description: Build, inspect, modify and render native Natron projects and Python node graphs. Use for headless rendering, reader and writer overrides, plug-in discovery and diagnosing missing or incorrect frames.
---

# Native Natron CLI

Set the tool call's working directory to the absolute initialized project path. Run the executable directly and pass absolute project and script paths on each call. The examples use POSIX shell syntax. In PowerShell, run `. .\.cine3\activate.ps1` and then `NatronRenderer --help`, or invoke the absolute executable path in `.cine3/tools.json`. The native programs accept their full command lines. [Natron command line](https://natron.readthedocs.io/en/rb-2.5/devel/natronexecution.html)

```sh
./.cine3/bin/NatronRenderer --help
./.cine3/bin/Natron "$PWD/balance.ntp"
./.cine3/bin/NatronRenderer -t "$PWD/balance.ntp"
```

The first command prints this installation's flags. The second opens the project in the GUI. The third opens Natron's Python interpreter with the graph loaded. At that prompt, `app` is the project. For a live inventory of nodes, plug-in IDs, controls and input slots, enter the following lines individually. Replace `Balance` with a script name returned by the inventory. For a nested group, enumerate its own `getChildren()`. [Group API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Group.html) · [Effect API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Effect.html)

```python
import NatronEngine
print(NatronEngine.natron.getPluginIDs("color"))
print([(node.getScriptName(), node.getPluginID()) for node in app.getChildren()])
node = app.getNode("Balance")
print([(p.getScriptName(), p.getTypeName()) for p in node.getParams()])
print([(i, node.getInputLabel(i)) for i in range(node.getMaxInputCount())])
```

Use the ID returned by Natron with `app.createNode(id)`. Use the parameter's script name with `node.getParam(name)`. Inspect `p.getHelp()` for units and `p.getOptions()` for a choice control's current option IDs. Pass one of these strings to `p.set()` and read it back with `p.getOption(p.get())`. An unmatched ID can leave the previous choice selected. The installed plug-ins and active OCIO config determine these menus. For per-frame or per-pixel expressions, channel planes, compiled effects and render buffers, read [native APIs and extensions](references/native-apis.md). [Choice implementation](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Engine/PyParameter.cpp)

For a searchable manual of the plug-ins in this installation, export their documentation to a fresh directory. Natron 2.5's background argument parser expects a project or script filename even for this operation. Upstream uses an empty project file. [Upstream documentation generator](https://github.com/NatronGitHub/Natron/blob/v2.5.0/tools/genStaticDocs.sh)

```sh
docs_dir="$(mktemp -d)"
touch "$docs_dir/dummy.ntp"
./.cine3/bin/NatronRenderer --export-docs "$docs_dir" "$docs_dir/dummy.ntp"
rg -il 'premult|maskInvert' "$docs_dir"
```

The project launchers and PowerShell activation expose the bundled Artificial 35 PyPlug. When launching the native binary directly, pass the project settings in `.cine3/natron-env.json`. Append additional shot PyPlug directories to `NATRON_PLUGIN_PATH`. Natron delimits this particular list with semicolons even on Linux. Compiled OpenFX bundles use the host's OpenFX search paths. Reopen a renderer process and inspect `getPluginIDs()` to confirm discovery. [Natron plug-in paths](https://natron.readthedocs.io/en/rb-2.5/devel/natronpath.html)

## Render a project or script

```sh
./.cine3/bin/NatronRenderer -w Delivery "$PWD/balance.ntp" 1
./.cine3/bin/NatronRenderer -i Plate "$PWD/shot.####.exr" -w Delivery "$PWD/review.####.png" "$PWD/balance.ntp" 1001-1050
```

`Plate` and `Delivery` are node script names. Quote absolute sequence paths so the shell preserves spaces and hash marks. Frame ranges are inclusive. To sample an image sequence, pass `1001,1016,1032` or `1001-1101:10` after the project. Repeat `-w` for additional writers. Omitting it renders all writers.

Pass a graph-building `.py` in the project's place to construct and render arbitrary nodes. Natron runs `-c` Python statements before loading a project or script. Use `-l /absolute/path/edit.py` for changes to an existing graph after it loads. In regular background mode the renderer starts the writers itself. In `-t` mode, request frames explicitly, e.g. `app.render(app.getNode("Delivery"), 1, 1)`. Persist intended graph edits with `app.saveProjectAs(absolute_filename)`. [Project API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/App.html)

## Diagnose a render

In Natron 2.5, a Python exception can still leave a successful process exit and a partially built graph. Check the process output for tracebacks and decode a freshly written frame at the requested location. A rerun into an existing sequence can leave old frames in gaps. If a render has the wrong input or dimensions, inspect the reader's file and frame range, connections, and the writer's format settings. For slow image sequences, add `--render-stats` for per-node timing beside each frame. [Upstream error behavior](https://github.com/NatronGitHub/Natron/issues/1276) · [Renderer options](https://natron.readthedocs.io/en/rb-2.5/devel/natronexecution.html)
