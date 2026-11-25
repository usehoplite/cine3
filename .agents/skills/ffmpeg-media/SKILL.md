---
name: ffmpeg-media
description: Use native ffprobe, ffmpeg and ffplay for stream inspection, frame extraction, diagnostic scopes, audio, playback, encoding and muxing around a Natron or Blender project.
---

# Native FFmpeg tools

Use FFmpeg for media operations. **Do not use FFmpeg for color grading.** Use Natron's grading graph or the Blender compositor for creative color changes. A waveform, vectorscope or spectrogram used to inspect a file is a diagnostic image. Keep the graded image and the diagnostic image as separate outputs.

In a POSIX shell, source `. ./.cine3/activate`. In PowerShell, use `. .\.cine3\activate.ps1`. You can also invoke each executable from `.cine3/tools.json` with an argument array. After activation these commands call the real tools. The working build's `ffmpeg -filters`, `-encoders`, `-decoders`, `-formats`, `-devices` and `-h full` give its complete inventory. For a particular component use, for example, `ffmpeg -h encoder=libx264` or `ffmpeg -h filter=showspectrumpic`. [FFmpeg manual](https://ffmpeg.org/ffmpeg.html)

## Inspect a source

```sh
ffprobe -v error -show_format -show_streams -show_chapters -of json source.mov
ffprobe -v error -select_streams v:0 -read_intervals "10%+1" -show_frames -show_entries frame=best_effort_timestamp_time,pict_type,color_range,color_space,color_transfer,color_primaries -of json source.mov
```

Match streams by index or type when the container contains several cameras, commentary tracks or attached artwork. Compare `time_base`, presentation timestamps, `avg_frame_rate` and `r_frame_rate` before choosing the timing of an extracted image sequence. Packet and decoded frame counts can differ. `-read_intervals` seeks to a nearby seek point. [FFprobe manual](https://ffmpeg.org/ffprobe.html)

## Extract, watch and measure

```sh
ffmpeg -i source.mov -ss 00:00:12.500 -map 0:v:0 -frames:v 1 progress/source-12s5.png
ffplay -ss 12.5 -t 3 -window_title "Shot review" source.mov
ffmpeg -i source.mov -filter_complex "[0:a:0]showspectrumpic=s=1600x800[plot]" -map "[plot]" -frames:v 1 progress/audio-spectrum.png
```

For frame-accurate editorial decisions, use source PTS or decoded presentation order. FFplay's SDL window needs a display; it accepts native playback, audio selection and seek options. For frame scopes and signal ranges see the [inspection guide](../natron-inspection/references/scopes.md). [FFplay manual](https://ffmpeg.org/ffplay.html) · [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html#showspectrumpic)

## Package a graded sequence

Use the actual timeline rate and starting frame. Natron uses `####` for padded frame paths; FFmpeg's image sequence demuxer uses `%04d`. This example encodes a delivery-ready sequence and muxes an optional audio stream from a second file.

```sh
ffmpeg -framerate 24000/1001 -start_number 1001 -i "progress/graded.%04d.png" -i source.mov -map 0:v:0 -map "1:a:0?" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -movflags +faststart progress/review.mp4
ffprobe -v error -show_entries stream=index,codec_type,codec_name,width,height,start_time,duration,avg_frame_rate,color_range,color_space,color_transfer,color_primaries -of json progress/review.mp4
```

Align audio start, trim and duration to the chosen timeline. A display transform needed for delivery belongs in the grading graph. Set output color tags from the actual signal and delivery specification. To remux compatible already-encoded streams, use `-c copy`. Capture the final command, frame range and output in `progress/status.md`. [Image sequence demuxer](https://ffmpeg.org/ffmpeg-formats.html#image2-1) · [Stream selection and copy](https://ffmpeg.org/ffmpeg.html#Stream-selection)
