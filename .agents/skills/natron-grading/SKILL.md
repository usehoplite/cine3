---
name: natron-grading
description: Grade images, shots and sequences with Natron. Use for shot matching, exposure and color balance, selective or animated corrections, LUTs, OCIO workflows and delivery checks.
---

# Grade in Natron

Follow [Natural Skin Tones](../natural-skin-tones/SKILL.md) on every clip containing people, including when grading without a named look. If a shot has substantial unwanted noise, you can use [FX3 Chroma Noise](../fx3-chroma-noise/SKILL.md) for selective cleanup. Preserve noise or grain that belongs to the intended look.

Read the shot's capture encoding, intended display or master, and available visual reference before choosing a correction. For a match, compare frames under the same viewing transform. Pick shared features such as a gray object, a face in similar light and a highlight with texture. Balance exposure and neutral color first when the creative direction calls for those features to match.

## Start with an editable graph

The [balance example](scripts/balance.py) creates a Read, a Grade with independent RGB multipliers, and a Write that follows the input dimensions. To try it with a still, put `plate.png` in a fresh initialized project directory and run this from that directory. It writes `balance.ntp` and `grade.0001.png`. On Windows, invoke the recorded native renderer from `.cine3/tools.json` with the same arguments.

```sh
./.cine3/bin/NatronRenderer "$PWD/.agents/skills/natron-grading/scripts/balance.py" 1
```

For project work, copy and edit the example to suit your shot. Point its project save and review writer at versioned paths such as `progress/look-v001.ntp` and `progress/look-v001.####.png`. Record the selected look and next adjustment in `progress/status.md`. Natron selects the reader and writer from the file extensions. In a saved graph you can reuse named nodes with native `-i` and `-w` flags. Inspect the resulting project interactively with `NatronRenderer -t /absolute/path/balance.ntp` or visually in Natron. [Natron command line](https://natron.readthedocs.io/en/rb-2.5/devel/natronexecution.html)

## Check each node before rendering the sequence

Read `param.getHelp()` before changing a control. For choice parameters, read back `param.getOption(param.get())` after setting the option. Save the graph and use the [one-frame comparison](../natron-inspection/SKILL.md#compare-a-node-with-its-bypass) after adding or changing each node. Choose a frame and patch where the effect should act, then verify the measured difference against the intended result. Record the frame, tap, patch and result beside the checkpoint.

For halation, probe a bright edge and its darker neighbor after the merge. Look for a red-biased increase around the bright source and unchanged alpha. For grain, compare RMS differences on flat shadow, midtone and highlight patches at final resolution. SeGrain's intensity scales with pixel value. Tune its black level, intensity and luminance mask together until the measured grain is strongest in the intended range. For highlight roll-off, compare a bright textured patch through the creative curve, through the output transform and through both together. Retain separation between bright values before committing to the combined shoulder.

### Natron gotchas

| Control | What to check |
| --- | --- |
| HueCorrect | In version 2, `hue` curve 0 shifts hue and curve 1 changes saturation. Verify the installed help and probe skin and neutral patches after changing either. |
| Merge | Subtraction also affects alpha. When subtracting an edge key from its blur, keep B's alpha with `OutputChannelsA` off. Check the downstream tint's RGB and alpha. |
| Group | An ordinary new Group already connects Input1 to Output1. Inspect Output1 input 0, disconnect it, then check the return value when connecting the finished branch. |
| Color parameters | Read `getDimension()`. Set a three-component color one dimension at a time with `setValue(value, index)`. A four-component color accepts `set(r, g, b, a)`. |
| Movie Read | The FFmpeg reader can assume Rec.709 and linearize log footage. Check both OCIO menus against capture metadata before grading. Select the combined camera transfer and gamut, or use matching raw spaces and apply that transform once downstream. |
| PNG Write | The writer can encode scene-linear RGB for display by default. For already display-encoded pixels select matching input and file spaces, then inspect the decoded PNG. |

[HueCorrect controls](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.HueCorrect.html) · [Color management and camera input](references/color-management.md)

## Choose the correction

- For exposure in scene-linear RGB, multiply RGB by `2 ** stops` with alpha set to 1 in the multiplier. Use Grade's `blackPoint` and `whitePoint` for measured input anchors, `black` and `white` for desired output levels. Its `clampBlack` defaults on. Disable it where negative values should survive. [Grade controls](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.GradePlugin.html)
- For a cast confined to shadows or highlights, split the correction by tonal range with ColorCorrect. Inspect its `toneRanges` curves and set the luminance calculation for the working primaries. Use ColorLookup for custom RGB curves, or HueCorrect for hue-dependent saturation. Verify skin and neutral surfaces on both sides of a cut. [ColorCorrect controls](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.ColorCorrectPlugin.html) · [ColorLookup controls](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.ColorLookupPlugin.html)
- For a window, traveling matte, or time-varying grade, see [selective and animated corrections](references/selective.md). For a camera log plate, color chart, show LUT or separate scene-linear and review deliveries, see [color management](references/color-management.md).

Render a representative dark frame, bright frame and any transition under the target viewing transform. Compare RGB channels for clipping, neutral patches for unintended casts and the matte on motion and translucent edges. For a sequence, check the requested frame range, numbering, dimensions and pixel aspect. For a movie, check the actual encoded frame rate, tags and requested audio streams in the rendered file. Use [Natron inspection](../natron-inspection/SKILL.md) to examine image data, scopes, individual frames and the graph.
