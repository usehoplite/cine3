# Selective and animated corrections

Use a spatial window when the subject occupies a predictable region. Use a hue or luma key when its distinguishing feature is color or brightness. A roto window combined with a color key can isolate a moving face from similar hues in the background. Inspect the matte by temporarily routing its alpha channel to a preview writer. White admits the correction, black protects the original and gray blends them. Inspect the matte at neighboring frames for edge chatter. [Roto](https://natron.readthedocs.io/en/rb-2.5/guide/thenodes-draw-roto.html)

## A feathered window

To warm only a region in the balance example, insert this after connecting `Balance` and before saving the project. The center and diameter here assume a 1920 × 1080 frame. Choose coordinates from the actual source. The Roto has no background input so its alpha represents the window.

```python
window = app.createNode("fr.inria.built-in.Roto")
window.setScriptName("FaceWindow")
shape = window.getRotoContext().createEllipse(960, 540, 320, True, 1)
shape.setFeatherDistance(45, 1)
mask_input = next(i for i in range(balance.getMaxInputCount()) if balance.getInputLabel(i) == "Mask")
if not balance.connectInput(mask_input, window):
    raise RuntimeError("Could not connect FaceWindow to the Grade mask")
```

`maskInvert` switches to the outside of the window. For motion, animate the shape points or use a tracked transform upstream of the mask connection. Check edge position at the widest motion, a partial occlusion and a frame between keys. To refine color selection, use HSVTool's hue-key mode and inspect its matte separately before combining it with a roto mask. [Roto API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Roto.html) · [Bezier API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/BezierCurve.html)

## An animated correction

On a sequence numbered 1001–1049, this fades the warm correction from zero to full strength, then backs off. Place it after creating the Grade and before saving. Render the endpoints and at least one intermediate frame to inspect interpolation. A four-channel color control can be keyed with `.set(r, g, b, a, frame)` as well. [Color parameters](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/ColorParam.html)

```python
mix = balance.getParam("mix")
mix.setValueAtTime(0.0, 1001)
mix.setValueAtTime(1.0, 1025)
mix.setValueAtTime(0.6, 1049)
```

## Shape the tonal curve

To lift mids without shifting the endpoints, add a control point to the ColorLookup master curve. The key here is an input **pixel value**, unlike an animation key's frame number. Connect the lookup after your balance node. Choose the master curve mode using a real patch or skin-tone comparison since it affects channel relationships. [ColorLookup](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.ColorLookupPlugin.html) · [Parametric curve API](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/ParametricParam.html)

```python
lookup = app.createNode("net.sf.openfx.ColorLookupPlugin")
lookup.getParam("lookupTable").addControlPoint(0, 0.18, 0.22)
if not lookup.connectInput(0, balance):
    raise RuntimeError("Could not connect Balance to ColorLookup")
```

Connect the writer to `lookup` when creating it. To insert this curve into an existing graph, call `delivery.disconnectInput(0)` before connecting the new input. [Effect connections](https://natron.readthedocs.io/en/rb-2.5/devel/PythonReference/NatronEngine/Effect.html)
