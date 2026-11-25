# Color management, LUTs and delivery

Trace the path from the source's primaries and transfer function to the intended master and viewing transform. Natron's Read converts file space to output space. Write converts input space to file space. A camera log clip can already have been linearized by the reader. Compare the selected controls against camera metadata or the supplied color pipeline. A filename extension alone cannot identify the encoding. [Read](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-read.html) · [Write](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-write.html)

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
