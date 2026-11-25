## Waveform, RGB parade and vectorscope

Use Blender's Video Sequencer Preview scopes or export a display-rendered frame for FFmpeg. Activate the initialized project in your shell. Inspect filter options with `ffmpeg -h filter=waveform` or `ffmpeg -h filter=vectorscope`. [FFmpeg waveform](https://ffmpeg.org/ffmpeg-filters.html#waveform) · [FFmpeg vectorscope](https://ffmpeg.org/ffmpeg-filters.html#vectorscope)

These examples assume a full-range RGB review frame already encoded for a BT.709 display. The YUV examples convert it to limited-range BT.709 Y′CbCr before analysis. Change the transfer upstream and the matrix and range here to match the requested delivery. On an already encoded movie, inspect its actual YUV samples directly to assess the delivered levels.

```sh
ffmpeg -i review.png -vf "scale=out_color_matrix=bt709:in_range=full:out_range=limited,format=yuv444p,waveform=components=1:graticule=green:scale=ire" -frames:v 1 luma-waveform.png
ffmpeg -i review.png -vf "format=gbrp,waveform=display=parade:components=7" -frames:v 1 rgb-parade.png
ffmpeg -i review.png -vf "scale=out_color_matrix=bt709:in_range=full:out_range=limited,format=yuv444p,vectorscope=x=1:y=2:graticule=color:colorspace=709" -frames:v 1 vectorscope.png
```

A waveform keeps horizontal position, making it possible to locate a clipped window or lifted foreground. A parade compares channel levels across the frame. A vectorscope plots chroma; isolate a patch first to distinguish a face from other colors in the shot. To inspect an EXR's negative and superwhite samples, read its floating-point values before converting to a display-referred signal.

## Audio spectrogram

To inspect the source audio, select the stream explicitly. This writes a frequency-over-time plot of the entire first audio stream. If the project is an image sequence, use its corresponding audio file or source movie. Use `showspectrum` for an animated visualization. [FFmpeg spectrogram](https://ffmpeg.org/ffmpeg-filters.html#showspectrumpic)

```sh
ffmpeg -i shot.mov -filter_complex "[0:a:0]showspectrumpic=s=1600x800:legend=1[plot]" -map "[plot]" -frames:v 1 spectrogram.png
```
