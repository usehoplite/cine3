# Scopes and numerical measurements

## Native histogram and statistics

Open a Histogram from a GUI pane's layout menu. Its context menu chooses the viewer, A or B input, full image, smoothing and RGB, alpha, luma or an individual color channel. Set the viewer to full resolution for repeatable comparisons, and record the pane settings with the capture. The [GUI recipe](gui.md) obtains an image of the actual panel. [Natron histogram implementation](https://github.com/NatronGitHub/Natron/blob/v2.5.0/Gui/Histogram.cpp)

For measurements at a specific graph point, start the native interpreter on the project and attach ImageStatistics. This example measures the current frame of the sample project's Balance node. In the GUI, select a different frame with the native Viewer's `seek(frame)`. For a background sequence, trigger `analyzeSequence` and read the results at the requested frame. Read its RGBA results one dimension at a time. The luminance section has its own analysis button and a selectable luminance formula. [ImageStatistics plug-in](https://natron.readthedocs.io/en/rb-2.5/plugins/net.sf.openfx.ImageStatistics.html)

```python
source = app.getNode("Balance")
stats = app.createNode("net.sf.openfx.ImageStatistics")
assert stats.connectInput(0, source)
print("analysis frame", app.timelineGetTime())
stats.getParam("restrictToRectangle").set(False)
stats.getParam("analyzeFrame").trigger()
for name in ("statMin", "statMax", "statMean", "statSDev"):
    print(name, [stats.getParam(name).getValue(i) for i in range(4)])
stats.getParam("analyzeFrameLuma").trigger()
print("brightest xy", stats.getParam("maxLumaPix").get())
print("brightest rgba", stats.getParam("maxLumaPixVal").get())
```

For a gray patch or skin sample, enable `restrictToRectangle`, set `bottomLeft` and `size`, then trigger analysis again. Confirm the rectangle's units and position in the plug-in overlay on the current format. `analyzeFrameHSVL` populates the HSVL family of parameters. `analyzeSequence` computes per-frame RGBA keys. Read an analyzed key with `getValueAtTime(frame, dimension)`.

For numeric histogram bins, render the selected node as a float EXR using the [frame recipe](graph-and-frames.md). With the initialized project's `python` (OpenImageIO and NumPy), count each channel over an explicit interval. This also reports values outside the interval and nonfinite samples. Adjust the range and edges for scene-linear highlights, log signals or a display code range. Select the desired part and mip level for a multipart EXR. [OpenImageIO image input](https://openimageio.readthedocs.io/en/stable/imageinput.html)

```python
import numpy as np
import OpenImageIO as oiio

reader = oiio.ImageInput.open("sample.0001.exr")
if reader is None:
    raise RuntimeError(oiio.geterror())
try:
    channels = tuple(reader.spec().channelnames)
    pixels = reader.read_image(format=oiio.FLOAT)
finally:
    reader.close()
edges = np.linspace(0.0, 1.0, 257)
for i, name in enumerate(channels):
    values = pixels[..., i]
    finite = values[np.isfinite(values)]
    bins, _ = np.histogram(finite, bins=edges)
    print(name, bins.tolist(), int((finite < edges[0]).sum()),
          int((finite > edges[-1]).sum()), values.size - finite.size)
```

## Render a native scope node

Use the live host to discover scope plug-ins. Installed bundles can add any OFX effect. G'MIC's Histogram Analysis and Fourier Analysis produce renderable images in installations that include them. Fourier Analysis operates on spatial frequencies in a picture. [Histogram Analysis](https://natron.readthedocs.io/en/rb-2.5/plugins/eu.gmic.HistogramAnalysis.html) · [Fourier Analysis](https://natron.readthedocs.io/en/rb-2.5/plugins/eu.gmic.FourierAnalysis.html)

```python
import os
import NatronEngine

ids = NatronEngine.natron.getPluginIDs()
terms = ("histogram", "scope", "waveform", "fourier", "spectr", "statistics")
print([p for p in ids if any(term in p.lower() for term in terms)])
```

For a discovered effect, connect the exact node to analyze, inspect its parameters, then render just that branch. Use any matching plug-in ID from the inventory. Change the writer format, output directory and frame as needed.

```python
scope = app.createNode("eu.gmic.HistogramAnalysis")
assert scope.connectInput(0, app.getNode("Balance"))
print([(p.getScriptName(), p.getHelp()) for p in scope.getParams()])
out = app.createWriter(os.path.abspath("histogram.####.png"))
out.getParam("formatType").setValue(0)
assert out.connectInput(0, scope)
app.render(out, 1, 1)
```

## Waveform, RGB parade and vectorscope

Natron 2.5 ships a native GUI histogram. Waveform and vectorscope panels are an upstream feature request. If the installed plug-ins lack a desired scope, export the frame at the point you need and call FFmpeg directly. Use the FFmpeg supplied by this project for diagnostic images. Run `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in PowerShell first. Keep the grade in Natron. Inspect filter options with `ffmpeg -h filter=waveform` or `ffmpeg -h filter=vectorscope`. [Upstream scope request](https://github.com/NatronGitHub/Natron/issues/79) · [FFmpeg waveform](https://ffmpeg.org/ffmpeg-filters.html#waveform) · [FFmpeg vectorscope](https://ffmpeg.org/ffmpeg-filters.html#vectorscope)

These examples assume a full-range RGB review frame already encoded for a BT.709 display. The YUV examples convert it to limited-range BT.709 Y′CbCr before analysis. Change the transfer upstream and the matrix and range here to match the requested delivery. On an already encoded movie, inspect its actual YUV samples directly to assess the delivered levels.

```sh
ffmpeg -i review.png -vf "scale=out_color_matrix=bt709:in_range=full:out_range=limited,format=yuv444p,waveform=components=1:graticule=green:scale=ire" -frames:v 1 luma-waveform.png
ffmpeg -i review.png -vf "format=gbrp,waveform=display=parade:components=7" -frames:v 1 rgb-parade.png
ffmpeg -i review.png -vf "scale=out_color_matrix=bt709:in_range=full:out_range=limited,format=yuv444p,vectorscope=x=1:y=2:graticule=color:colorspace=709" -frames:v 1 vectorscope.png
```

A waveform keeps horizontal position, making it possible to locate a clipped window or lifted foreground. A parade compares channel levels across the frame. A vectorscope plots chroma; isolate a patch first to distinguish a face from other colors in the shot. To inspect an EXR's negative and superwhite samples, read its floating-point values before converting to a display-referred signal.

## Audio spectrogram

To inspect the source audio, select the stream explicitly. This writes a frequency-over-time plot of the entire first audio stream. If the project is an image sequence, use its corresponding audio file or source movie. Use `showspectrum` for an animated visualization. The resulting PNG or video can also become a normal Natron Read node. [FFmpeg spectrogram](https://ffmpeg.org/ffmpeg-filters.html#showspectrumpic)

```sh
ffmpeg -i shot.mov -filter_complex "[0:a:0]showspectrumpic=s=1600x800:legend=1[plot]" -map "[plot]" -frames:v 1 spectrogram.png
```
