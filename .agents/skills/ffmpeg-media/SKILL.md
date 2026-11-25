---
name: ffmpeg-media
description: Use native ffprobe, ffmpeg and ffplay for stream inspection, frame extraction, diagnostic scopes, audio, playback, encoding and muxing around a Blender project.
---

# Native FFmpeg tools

Use FFmpeg to decode the source matrix and range, resize, convert pixel formats, dither, inspect, encode and tag. Apply camera gamut transforms, LUTs, tone curves and looks in Blender. A waveform, vectorscope or spectrogram used to inspect a file is a diagnostic image. Keep the graded image and the diagnostic image as separate outputs.

In a POSIX shell, source `. ./.cine3/activate`. In PowerShell, use `. .\.cine3\activate.ps1`. You can also invoke each executable from `.cine3/tools.json` with an argument array. After activation these commands call the real tools. The working build's `ffmpeg -filters`, `-encoders`, `-decoders`, `-formats`, `-devices` and `-h full` give its complete inventory. For a particular component use, for example, `ffmpeg -h encoder=libx264` or `ffmpeg -h filter=showspectrumpic`. [FFmpeg manual](https://ffmpeg.org/ffmpeg.html)

## Inspect a source

```sh
ffprobe -v error -show_format -show_streams -show_chapters -of json source.mov
ffprobe -v error -select_streams v:0 -read_intervals "10%+1" -show_frames -show_entries frame=best_effort_timestamp_time,pict_type,color_range,color_space,color_transfer,color_primaries -of json source.mov
```

Match streams by index or type when the container contains several cameras, commentary tracks or attached artwork. Compare `time_base`, presentation timestamps, `avg_frame_rate` and `r_frame_rate` before choosing the timing of an extracted image sequence. Packet and decoded frame counts can differ. `-read_intervals` seeks to a nearby seek point. [FFprobe manual](https://ffmpeg.org/ffprobe.html)

For log Y′CbCr inputs, establish the matrix and range from stream tags, camera settings or a verified reference. For Sony footage confirmed to use BT.709 matrix coefficients and full range, decode untouched log RGB as follows. Set `in_range=tv` for confirmed limited-range input. Record the evidence when a tag is missing. When using Cine3’s Blender camera group, load the decoded plates as Non-Color so the group receives the original log codes. [Camera inputs](../blender-grading/references/color-management.md)

```sh
ffmpeg -n -i source.mov -map 0:v:0 -an -vf "scale=in_color_matrix=bt709:in_range=full:out_range=full,format=rgb48le" -fps_mode passthrough -start_number 1 progress/log.%06d.tif
```

## Extract, watch and measure

```sh
ffmpeg -i source.mov -ss 00:00:12.500 -map 0:v:0 -frames:v 1 progress/source-12s5.png
ffplay -ss 12.5 -t 3 -window_title "Shot review" source.mov
ffmpeg -i source.mov -filter_complex "[0:a:0]showspectrumpic=s=1600x800[plot]" -map "[plot]" -frames:v 1 progress/audio-spectrum.png
```

For frame-accurate editorial decisions, use source PTS or decoded presentation order. FFplay's SDL window needs a display; it accepts native playback, audio selection and seek options. For frame scopes and signal ranges see the [inspection guide](../blender-inspection/references/scopes.md). [FFplay manual](https://ffmpeg.org/ffplay.html) · [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html#showspectrumpic)

## Preflight the requested delivery

Use the actual timeline rate, first frame, resolution and stream mapping. Grade in the Blender compositor and size the image before applying grain. For each requested output, encode ten representative frames (the whole clip when shorter) with the production encoder settings. Prefer a section with texture, a bright edge and grain. Compare the decoded test against the graded sequence and check its stream and frame metadata before starting the full encode.

This Bash example assumes full-range SDR RGB input mastered for a BT.1886 display with Rec.709 primaries at 24000/1001 fps and a limited-range H.264 delivery. It maps optional aligned audio from the source. Set the VBV maximum rate and buffer size for the actual delivery target. The values below illustrate a UHD web output. On Windows pass the same arguments as an array to the paths in `.cine3/tools.json`.

```bash
video=(
  -framerate 24000/1001 -start_number 1001 -i 'progress/graded.%04d.png'
  -i source.mov -map 0:v:0 -map '1:a:0?'
  -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709'
  -c:v libx264 -crf 18 -maxrate 100M -bufsize 200M
  -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709
  -c:a aac -movflags +faststart
)
ffmpeg -n "${video[@]}" -frames:v 10 -t 0.417083 progress/encode-test.mp4
ffprobe -v error -count_frames -show_streams -show_format -of json progress/encode-test.mp4
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=color_range,color_space,color_transfer,color_primaries -of json progress/encode-test.mp4
```

Check the decoded frame count, dimensions, frame rate, profile, pixel format, range, matrix, transfer, primaries and audio against the request. The scale filter can lose color labels, so the example sets them on the converted frames and on the output stream. Tags describe the signal provided by the graph. For ProRes 422 HQ, use `prores_ks -profile:v 3` with `yuv422p10le`, the matching matrix/range and a MOV container. Let the ProRes profile determine the coding budget. Check the reported bitrate and estimated full-delivery size for either codec. A short sample's average bitrate can differ from the VBV maximum over a buffer interval.

After accepting the test, reuse the same settings and set the duration for the requested frame range and aligned audio. For example, for 240 frames at 24000/1001 fps, run the following command.

```bash
ffmpeg -n "${video[@]}" -frames:v 240 -t 10.01 progress/review.mp4
ffprobe -v error -count_frames -show_format -show_streams -of json progress/review.mp4
```

Record the command, test results and final frame count in `progress/status.md`. Render extra sizes or codecs only when requested. [Image sequence input](https://ffmpeg.org/ffmpeg-formats.html#image2-1) · [FFmpeg codec options](https://ffmpeg.org/ffmpeg-codecs.html) · [FFprobe documentation](https://ffmpeg.org/ffprobe.html)
