# Native APIs and extensions

## Query the running engine

In `NatronRenderer -t project.ntp`, inspect the embedded Python version and concrete binding when a manual and an installation differ. Use `NatronRenderer --version` to match the host's build to source. Natron 2.5 publishes its binding declarations in `Engine/PyNode.h`, `PyParameter.h` and `PyAppInstance.h`. Shiboken's `Engine/typesystem_engine.xml` records Python-specific adaptations. [Engine sources at 2.5.0](https://github.com/NatronGitHub/Natron/tree/v2.5.0/Engine) · [Binding definitions](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Engine/typesystem_engine.xml)

```python
import sys
import NatronEngine
print(sys.version, NatronEngine.natron.getNatronVersionString())
node = app.getNode("Balance")
print(dir(node))
help(type(node).getAvailableLayers)
for knob in node.getParams():
    print(knob.getScriptName(), knob.getTypeName(), knob.getNumDimensions(), knob.getHelp())
```

## Keyframes, expressions and reusable controls

Read a scalar or a single color component at a chosen time with `knob.getValueAtTime(frame)` or `knob.getValueAtTime(frame, dimension)` on the corresponding numeric parameter class. A parameter expression evaluates when Natron requests its value. For example, on a Grade's `mix` control, this produces a 24-frame linear fade. To preserve a keyed animation while changing its behavior, use `curve(frame, dimension)` in an expression on that dimension. Choose the actual dimension index on scalar controls. [Expressions](https://natron.readthedocs.io/en/rb-2.5/devel/paramExpressions.html)

```python
mix = node.getParam("mix")
if not mix.setExpression("min(1.0, max(0.0, (frame - 1001.0) / 24.0))", False, 0):
    raise ValueError("Invalid mix expression")
print(mix.getValueAtTime(1013))
```

Use a Group and native user parameters for controls shared by multiple effects. On a fresh Group, expose exposure in stops with the following calls. Inside that Group, an expression on each RGB dimension of a Grade's multiply knob can use `2 ** thisGroup.exposureStops.get()`. Export a reusable Group as a PyPlug when another shot needs the same inner graph. [Groups and PyPlugs](https://natron.readthedocs.io/en/rb-2.5/devel/groups.html) · [User parameter API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/UserParamHolder.html)

```python
group = app.createNode("fr.inria.built-in.Group")
control = group.createDoubleParam("exposureStops", "Exposure (stops)")
group.getUserPageParam().addParam(control)
group.refreshUserParamsGUI()
```

## Inspect and route image planes

On the 2.5.0 engine and the 2.6 alpha used on Apple Silicon, pass an input number to `getAvailableLayers`. Use `-1` for the node's output, or a connected input's zero-based slot for its incoming planes. The binding returns a sequence of `ImageLayer` objects. It queries the current timeline frame and view zero. A declared or passed-through plane may contain empty channels. Verify contents on the frame and view you intend to deliver. [2.5 binding](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Engine/PyNode.cpp) · [2.6 alpha binding](https://github.com/NatronGitHub/Natron/blob/dc73d01/Engine/PyNode.h)

```python
for plane in node.getAvailableLayers(-1):
    print(plane.getLayerName(), list(plane.getComponentsNames()), plane.isColorPlane())
```

To grade one pass, select its actual plane in the effect's plane menu or use a Shuffle to map the desired components into RGBA. Inspect the writer's plane menu after connecting the effect. Use the layer and part metadata of the rendered EXR to confirm surviving channel names. `node.addUserPlane(name, channel_names)` declares a custom plane of one to four channels. A graph operation or plug-in must populate it with the desired values. [Layer descriptors](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/ImageLayer.html) · [Inspect rendered pixels](../../natron-inspection/references/graph-and-frames.md)

## Compute on pixels inside Natron

For an expression that operates on each pixel, check the native plug-in inventory for SeExpr or SeExprSimple. The latter exposes separate string parameters for R, G, B and A. This example multiplies the red channel by a gain that increases across the image. The other values pass through the fresh node. Attach a writer to the expression node to inspect its result. [SeExprSimple controls](https://natron.readthedocs.io/en/rb-2.5/plugins/fr.inria.openfx.SeExprSimple.html)

```python
pixel = app.createNode("fr.inria.openfx.SeExprSimple")
first = next(i for i in range(pixel.getMaxInputCount()) if pixel.getInputLabel(i) == "1")
if not pixel.connectInput(first, node):
    raise RuntimeError("Could not connect the source to SeExprSimple")
pixel.getParam("rExpr").set("r * (1 + 0.15 * u)")
```

SeExpr's `cpixel(1, frame, x, y)` and `apixel` sample source pixels, including adjacent positions or frames. Input numbers in these expressions start at one. For GLSL on an OpenGL-capable render host, check for the Shadertoy plug-in and its supported shader inputs. For numerical analysis in an external Python process, render float EXR and open it with OpenImageIO or OpenEXR. Natron 2.5's Python Effect binding exposes graph operations and image descriptors. Access to live image memory belongs to the native render action. [Shadertoy](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.Shadertoy.html) · [Effect binding surface](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Engine/PyNode.h)

## Implement a compiled OpenFX effect

Follow the host release's `libs/OpenFX` submodule pointer to its exact headers. For Natron 2.5.0 this includes `ofxCore.h` for host and plug-in entry points, `ofxImageEffect.h` for clips and render actions, `ofxParam.h` for native controls, `ofxNatron.h` for Natron extensions and the optional Foundry multiplane suites under `include/nuke`. That release advertises OpenFX 1.4. Query the host's properties and suite versions when using optional extensions. [Pinned headers](https://github.com/NatronGitHub/openfx/tree/d5db5d0483faab6a85c104b436f7460897a90aa8/include) · [Host descriptor](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Engine/OfxHost.cpp)

Start from the SDK's Invert example for a CPU effect, or inspect the production Grade plug-in to see channel selection, masks, premultiplication and tiled rendering. During `kOfxImageEffectActionRender`, obtain the host's requested time and render window, fetch the input and output with `clipGetImage` and inspect each image's bounds, depth, components, data pointer and signed row stride. Read and write only the relevant coordinates, allow for nonzero data-window origins and negative strides, and release each acquired image with `clipReleaseImage` before returning from the action. Those buffers have action-scoped lifetimes. [Minimal native example](https://github.com/NatronGitHub/openfx/blob/d5db5d0483faab6a85c104b436f7460897a90aa8/Examples/Invert/invert.cpp) · [Grade source](https://github.com/NatronGitHub/openfx-misc/blob/Natron-2.5.0/Grade/Grade.cpp) · [Image suite](https://openfx.readthedocs.io/en/main/Reference/ofxImageClip.html)

Build the `.ofx.bundle` for the CPU and OS of the Natron process. Point `OFX_PLUGIN_PATH` at its parent directory and start a new process. In the resulting interpreter, look up your own registered ID with `NatronEngine.natron.getPluginIDs()`, instantiate it and inspect its controls. This POSIX shell example uses a single project-local directory.

```sh
OFX_PLUGIN_PATH="$PWD/ofx" ./.cine3/bin/NatronRenderer -t
```

Use the native `--clear-openfx-cache` flag if a rebuilt plug-in's descriptor stays stale. [OpenFX discovery preferences](https://natron.readthedocs.io/en/rb-2.5/_prefs.html)
