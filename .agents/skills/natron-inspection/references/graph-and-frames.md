# Inspect node outputs and graph structure

## Render an intermediate frame

Open the saved project with the native interpreter. The embedded Python API exposes each effect, its input slots, plug-in parameters and image bounds. For pixels, connect the effect to a temporary Write node in the same group. Interpreter mode renders exactly the writers passed to `app.render`. All sample files below use the current directory. Choose a fresh output directory when inspecting a new revision. [Project API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/App.html) · [Effect API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Effect.html)

Save the following as `inspect-frame.py`. Set `node_path` to an image-producing node's script path, such as `Balance` or `LookGroup.SkinBalance`. For a writer or viewer, inspect its connected input. For a Group's result, inspect the Group in its parent.

```python
import os

node_path = "Balance"
frame = 1
source = app.getNode(node_path)
if source is None:
    raise ValueError("Unknown node: " + node_path)
group_path = node_path.rpartition(".")[0]
owner = app.getNode(group_path) if group_path else app
print(app.getViewNames(), source.getRegionOfDefinition(frame, 0))
print(source.getOutputFormat(), source.getPixelAspectRatio(), source.getFrameRate())
print(source.getBitDepth(), source.getPremult())
print([(p.getLayerName(), list(p.getComponentsNames())) for p in source.getAvailableLayers(-1)])

probe = app.createWriter(os.path.abspath("sample.####.exr"), owner)
if not probe.connectInput(0, source):
    raise RuntimeError("Could not connect the inspection writer")
probe.getParam("formatType").setValue(0)
probe.getParam("bitDepth").set("32f")
input_space = probe.getParam("ocioInputSpaceIndex")
file_space = probe.getParam("ocioOutputSpaceIndex")
space_name = input_space.getOption(input_space.get())
file_space.set(space_name)
if file_space.getOption(file_space.get()) != space_name:
    raise ValueError("Could not select matching writer input and file spaces")
app.render(probe, frame, frame)
```

```sh
./.cine3/bin/NatronRenderer -t -l "$PWD/inspect-frame.py" "$PWD/balance.ntp" </dev/null
```

This produces `sample.0001.exr`. The writer selects the input format and requests 32-bit float with matching color spaces. Inspect its input premultiplication, output components and the encoded file's channel list when exact alpha or channel values matter. To inspect a specific AOV in a multilayer source, examine the writer's `outputChannels` menu after connecting it. For multiview output, use `%V` in the file name. Inspect the resulting EXR data and display windows, especially for cropped inputs. [WriteOIIO controls](https://natron.readthedocs.io/en/rb-2.5/plugins/fr.inria.openfx.WriteOIIO.html)

For an inclusive sequence or sparse sample, change the last call to `app.render(probe, 1001, 1101, 10)`. Frame selection addresses Natron timeline frames. Check the reader offset when matching source timecode.

For a viewable PNG, add a second writer. This example uses the PNG encoder's configured display space and prints it before rendering. For another target, select the intended file space from the writer's choice menu. If the shot includes a show display transform, connect the writer to that transform's output and match its input and file spaces to preserve the baked appearance. [Writer color conversion](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-image-write.html)

```python
preview = app.createWriter(os.path.abspath("preview.####.png"), owner)
if not preview.connectInput(0, source):
    raise RuntimeError("Could not connect the preview writer")
preview.getParam("formatType").setValue(0)
for name in ("ocioInputSpaceIndex", "ocioOutputSpaceIndex"):
    choice = preview.getParam(name)
    print(name, choice.getOption(choice.get()))
app.render(preview, frame, frame)
```

## Read pixels and metadata

`oiiotool` is a separate OpenImageIO executable. Use the path to it if available on the host. The first command inspects resolution, channel names and types, windows, parts and available metadata. The second reads per-channel statistics over one pixel at file coordinates (320, 180). The third measures a whole patch. Choose coordinates within the data window, and select the appropriate EXR part when writing multi-part files. File row coordinates can differ from the Natron Viewer's coordinate system. [OpenImageIO command reference](https://openimageio.readthedocs.io/en/stable/oiiotool.html)

```sh
oiiotool --info -v -a sample.0001.exr
oiiotool sample.0001.exr --crop 1x1+320+180 --printstats
oiiotool sample.0001.exr --crop 32x32+320+180 --printstats
```

To inspect movie timing or identify the decoder's source streams, run the bundled `ffprobe` executable. This prints container and stream metadata including codec, color tags, pixel format, rational frame rates and duration when present. Use the temporary writer approach to sample the actual values decoded by Natron. [FFprobe documentation](https://ffmpeg.org/ffprobe.html)

```sh
ffprobe -v error -show_format -show_streams -of json shot.mov
```

## Make a graph image headlessly

Save the following as `export-graph.py`. It walks each group recursively, qualifies node names with their parent path, and labels each image connection by its destination input. Group-internal nodes appear under their own paths. This represents image wiring. Parameter expressions, animation and links are separate properties of each effect. [Group API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Group.html) · [Effect API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Effect.html)

```python
import json

lines = ["digraph Natron {", "rankdir=LR", "node [shape=box]"]

def visit(group, prefix):
    for node in group.getChildren():
        path = prefix + node.getScriptName()
        label = path + "\n" + node.getPluginID()
        lines.append("{} [label={}]".format(json.dumps(path), json.dumps(label)))
        for slot in range(node.getMaxInputCount()):
            upstream = node.getInput(slot)
            if upstream is not None:
                origin = prefix + upstream.getScriptName()
                label = str(slot) + " " + node.getInputLabel(slot)
                lines.append("{} -> {} [label={}]".format(
                    json.dumps(origin), json.dumps(path), json.dumps(label)
                ))
        visit(node, path + ".")

visit(app, "")
with open("graph.dot", "w") as graph_file:
    graph_file.write("\n".join(lines + ["}"]) + "\n")
```

```sh
./.cine3/bin/NatronRenderer -t -l "$PWD/export-graph.py" "$PWD/balance.ntp" </dev/null
dot -Tsvg graph.dot -o graph.svg
dot -Tpng graph.dot -o graph.png
```

Graphviz's external `dot` program lays out this diagram. Natron 2.5 reports zero node positions in background mode. To capture the artist's saved layout, viewer controls or the visible histogram panel as rendered on screen, follow [GUI captures](gui.md). [Graphviz command line](https://graphviz.org/doc/info/command.html)
