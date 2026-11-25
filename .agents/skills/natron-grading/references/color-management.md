# Color management, LUTs and delivery

Trace the path from the source's primaries and transfer function to the intended master and viewing transform. Natron's Read converts file space to output space. Write converts input space to file space. A camera log clip can already have been linearized by the reader. Compare the selected controls against camera metadata or the supplied color pipeline. A filename extension alone cannot identify the encoding. [Read](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-read.html) · [Write](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-write.html)

## Read a camera log plate

Fresh Cine3 Natron launches use the bundled camera config unless the caller supplies `OCIO`. Existing initialized projects retain their prior default on upgrade. To select the new config for an existing project, set `OCIO` to the absolute path of `.agents/skills/natron-grading/ocio/config.ocio` before launching Natron. To change it for an individual node, set `ocioConfigFile` to that path on each Read, transform and Write in the color-managed path. Record the path and working space with the editable checkpoint. [Bundled spaces and source](../ocio/README.md)

Natron's FFmpeg reader generally assumes a Rec.709 file space and converts to scene-linear RGB. Its Y′CbCr matrix, range and OCIO input controls serve separate purposes. Confirm the camera profile, matrix and range from the shoot settings and source tags. For a Sony FX3 recorded as S-Log3/S-Gamut3.Cine, set the Read's input space to `Input - Sony - S-Log3 - S-Gamut3.Cine` and its output to `ACES - ACEScg`. This decodes both the log transfer and the camera primaries. Use the S-Gamut3 entry for footage shot in that distinct gamut. [Natron FFmpeg reader](https://github.com/NatronGitHub/openfx-io/blob/master/FFmpeg/ReadFFmpeg.cpp) · [Sony S-Log3 and gamut specification](https://pro.sony/s3/cms-static-content/uploadfile/06/1237494271406.pdf)

Some Natron builds prefix menu entries with a family path. Select the full option ID returned by the node and verify it before rendering.

```python
def select_space(node, parameter, name):
    choice = node.getParam(parameter)
    option, = (item for item in choice.getOptions() if item.rsplit("/", 1)[-1] == name)
    choice.set(option)
    if choice.getOption(choice.get()) != option:
        raise ValueError("Could not select " + option)


select_space(plate, "ocioInputSpaceIndex", "Input - Sony - S-Log3 - S-Gamut3.Cine")
select_space(plate, "ocioOutputSpaceIndex", "ACES - ACEScg")
```

For processing that needs encoded camera values, select the same space on both sides of Read, process the log signal, then use one OCIOColorSpace node from camera space to ACEScg. A ten-bit full-range neutral S-Log3 patch with R′ = G′ = B′ = 420 should measure approximately 0.18 in each ACEScg channel. Check a colored chart patch as well. Neutral RGB alone cannot reveal use of the wrong gamut. Sample before the look and display transform. [Sony S-Log3 specification](https://pro.sony/s3/cms-static-content/uploadfile/06/1237494271406.pdf)

`Output - Rec.709` includes the ACES rendering transform and highlight roll-off. For a look that produces tone-mapped linear ACEScg, use `Utility - Rec.709 - Display` for primaries and display encoding. When the look already returns gamma-2.4 Rec.709, use identical input and file spaces on the writer to carry those display values through. Check a bright patch after both the look and the writer. [Bundled output transforms](../ocio/README.md)

## Apply a show LUT

An OCIOFileTransform applies the LUT to the values at its input. Establish the LUT's expected encoding and output space from its documentation. For a log-in/log-out LUT applied to a scene-linear graph, convert working space to that log space, apply the LUT, then convert its output back to working space. For a log-to-display LUT, route the result to the review writer with matching input/file spaces. This lets the display transform occur once. A working-space EXR master can branch from before the display transform. [OCIOFileTransform](https://natron.readthedocs.io/en/rb-2.5/plugins/fr.inria.openfx.OCIOFileTransform.html)

Query the active color spaces on a native transform using the embedded interpreter.

```python
space = app.createNode("fr.inria.openfx.OCIOColorSpace")
input_space = space.getParam("ocioInputSpaceIndex")
output_space = space.getParam("ocioOutputSpaceIndex")
print(input_space.getOptions())
print(output_space.getOptions())
```

If the job supplies a particular OCIO config, set `space.getParam("ocioConfigFile").set(config_path)` before inspecting the menus. Choose labels from that config, call `.set(label)` on each choice and read back the selected labels, e.g. `output_space.getOption(output_space.get())`. Record which config and LUT the shot uses so the render host can resolve the same files. [OCIOColorSpace](https://natron.readthedocs.io/en/rb-2.5/plugins/fr.inria.openfx.OCIOColorSpace.html)

```python
import os

lut = app.createNode("fr.inria.openfx.OCIOFileTransform")
lut.getParam("file").set(os.path.abspath("show.cube"))
if not lut.connectInput(0, space):
    raise RuntimeError("Could not connect the LUT input transform")
```

Feed the `space` node from the preceding shot operation. Connect the LUT's output to the next transform or writer appropriate for its documented output. For ASC CDL interchange, OCIOCDLTransform accepts slope, offset, power and saturation directly, as well as a `.cc` or a correction ID in a `.ccc`. [OCIOCDLTransform](https://natron.readthedocs.io/en/rb-2.5/plugins/fr.inria.openfx.OCIOCDLTransform.html)

## Alpha and delivery

Check whether RGB is straight or premultiplied at the correction. Nonlinear corrections and additive offsets on premultiplied color can leave a fringe in semitransparent areas. Use the node's `premult` control to divide by alpha during processing and multiply afterward when the source is premultiplied. Check a translucent edge composited over light and dark backgrounds. [Grade](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.GradePlugin.html)

For multiple deliveries, connect separate writers to the appropriate branches and give each a stable script name. Select the intended writer with `-w`. Check a decoded movie or still with its intended display transform. Compare an ungraded plate and graded output in the same space when measuring a correction. For floating-point masters, inspect out-of-range values before the display conversion or an integer encode clips them. [Writer settings](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-write.html)
