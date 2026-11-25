---
name: natron-inspection
description: Inspect Natron frames, arbitrary node outputs, native histograms and pixel statistics. Capture viewer and node graph images or generate waveform, RGB parade, vectorscope and spectrogram images.
---

# Inspect a Natron shot

Choose the node, frame, view and color encoding before comparing two measurements. A histogram of a linear EXR and a histogram of its display transform answer different questions. Use the same tap point, transform and crop when matching shots.

| Desired evidence | Direct access |
| --- | --- |
| Pixels, alpha, layers, single frames or a sequence from any node | Attach a native Write to that node and render the chosen frames. Inspect float EXR for numerical comparisons and an explicitly transformed PNG for visual review. See [frames and graph topology](references/graph-and-frames.md). |
| The node graph exactly as Natron displays it, the Viewer with overlays, or the live Histogram pane | Use Natron's GUI, its embedded Python interpreter and the actual Qt widgets. See [GUI capture](references/gui.md). |
| Graph topology on a render machine | Traverse project and group children, inspect each input and save a diagram. See [headless graph export](references/graph-and-frames.md). |
| RGBA/HSVL channel statistics or brightest/darkest pixel coordinates | Connect the native ImageStatistics effect and trigger its analysis button. See [scopes and statistics](references/scopes.md). |
| A histogram rendered as an image, spatial-frequency content, luma waveform, RGB parade, vectorscope or audio spectrogram | Inventory installed OpenFX effects first. See [scope nodes and direct external filters](references/scopes.md) for runnable examples. |

## Compare a node with its bypass

Run the bundled Python after activating this project. Supply the saved checkpoint, qualified node path, timeline frame and a new output directory. A crop uses file coordinates and limits the reported statistics. To measure a branch's contribution to the final image, pass its downstream merge or group as `--tap`.

```sh
python .agents/skills/natron-inspection/scripts/compare_node.py progress/look-v001.ntp Look.Halation 81 progress/halation-f81 --tap Look --crop 320 180 64 64
```

The helper opens the checkpoint in a separate renderer for each state, attaches float EXR writers in the tap's own group and records both frames and per-channel mean, maximum absolute change and RMS difference in `comparison.json`. On Windows the probe exits the renderer immediately after its synchronous frame write to avoid a Natron 2.5 shutdown hang. The measurement process reopens both EXRs and checks their geometry, channels and samples. Inspect the direction and size of the change where the effect should act. For a zero difference, check the mask, selected channels and tap before rendering the shot.

The GUI script editor exposes `app1` for the first project. Headless Python exposes `app` and the full NatronEngine object tree. Run `dir(object)` or `help(object)` in the interpreter to see the installed bindings. The [native CLI skill](../natron-cli/SKILL.md) covers stdin, on-load scripts, plug-in IDs, controls, custom plug-ins and rendering.
