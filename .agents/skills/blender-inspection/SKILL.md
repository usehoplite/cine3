---
name: blender-inspection
description: Inspect a Blender compositor checkpoint, compare a node with its bypass, measure RGB and skin patches, and capture a graph, waveform, parade or vectorscope.
---

# Inspect a Blender shot

Decide what evidence answers the shot question. Use visual playback for motion and cuts, scopes for distribution, or floating-point samples for a particular correction. In the Compositing workspace, open the checkpoint. Connect the output you want to a Viewer node and select Viewer Node in the Image Editor. For scopes, display the review frame in the Video Sequencer’s Preview and select Histogram, Luma Waveform, RGB Parade or Chroma Vectorscope. Use Window → Save Screenshot to keep the editor layout with the checkpoint. [Blender preview scopes](https://docs.blender.org/manual/en/4.5/editors/video_sequencer/preview/display/display_mode.html)

## Measure a node

Run the project measurement Python from the activated shell. Give the saved checkpoint, node name, timeline frame and a fresh output directory. Use slash-separated group instance names for internal nodes. The optional tap can be any downstream node, including a Composite output. Specify the output socket name for multi-output nodes.

```sh
python .agents/skills/blender-inspection/scripts/compare_node.py progress/look-v001.blend Balance 81 progress/balance-f81 --tap Delivery --crop 320 180 64 64
```

The probe opens a disposable Blender session, isolates the selected group instance, routes the tap to the render output and writes float EXRs with the stage enabled and muted. It saves per-channel means, RMS and maximum absolute differences in `comparison.json`. Check the node’s internal bypass wiring when it has multiple image inputs. For a source or generator with no passthrough, compare its downstream mix, or route before/after sockets to File Output in a disposable scene copy. For multiple views or passes, select the corresponding EXR channels separately. Choose a patch where the change should register, then check a protected patch such as skin. Record predicted direction, measured change and tap in `progress/status.md`.

## Measure a patch

Crop coordinates are file pixels from the upper left. Node probes use the checkpoint's render dimensions. For this meter, choose an opaque patch from a single-layer float EXR or high-depth RGB image and record the tap, working primaries and transfer. For a tracked, irregular or translucent region, use a Blender mask as weights and sample the intended channels with NumPy and OpenImageIO. For a different working space, derive luminance from its primaries or meter its actual display transform. OpenImageIO reads the stored sample precision. The following measures a neutral or skin patch in a display-encoded Rec.709-primary frame.

```sh
python .agents/skills/blender-inspection/scripts/patch_meter.py progress/grade.0081.tif --crop 320 180 64 64 --space encoded-rec709
```

The JSON gives stored RGB minima, means and maxima, HSV of the mean encoded signal (hue in degrees), mean luma Y′ and the Cb/Cr chroma angle measured from +Cb towards +Cr. Neutral chroma has no angle. HSV is undefined for a negative mean signal channel. For a post-look linear Rec.709 EXR, choose `linear-rec709-to-rec1886` for an ideal black BT.1886 display or `linear-rec709-to-bt709` for the BT.709 camera transfer. These numeric conversions omit creative display transforms. For an AgX view, measure the actual display-rendered frame.

## Export the graph

Use Blender’s installed executable and the project’s Graphviz. The diagram includes group contents, instance-qualified names and socket connections. For native pixel statistics use `oiiotool frame.exr --printstats`. For scope images see [FFmpeg scopes](references/scopes.md).

```sh
blender -b progress/look-v001.blend --python-exit-code 1 -P .agents/skills/blender-inspection/scripts/export_graph.py -- progress/look-v001.dot
dot -Tsvg progress/look-v001.dot -o progress/look-v001.svg
```

## Render a saved sequence in parallel

Time a representative section with one worker and again with the intended concurrency. Each process opens its own copy of the scene and uses its share of the available CPU threads. GPU memory, codec seeking and disk throughput can limit the useful worker count.

```sh
python .agents/skills/blender-inspection/scripts/render_chunks.py progress/look-v004.blend 1001 1100 progress/frames-v004 --workers 4
```

Give an inclusive scene range and a fresh directory. The command writes `frame.######` using the checkpoint’s image format, verifies every expected frame and exits with an error if a worker fails. Completed frames remain in the directory. Movie output, multiview and auxiliary File Output nodes work through Blender’s ordinary render command, such as `blender -b progress/look-v004.blend -a`. For a scene with simulations or other dependencies between frames, bake the state or render it sequentially.
