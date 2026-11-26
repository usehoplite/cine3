---
name: ffmpeg-media
description: Use native ffprobe, ffmpeg and ffplay for stream inspection, frame extraction, diagnostic scopes, audio, playback, encoding and muxing around a Blender project.
---

# Native FFmpeg tools

FFmpeg complements the editable Blender grade with source decoding, scopes, audio, playback and encoding. Choose native filters, codecs or stream mappings for the material and delivery. Keep the creative transform visible in the Blender checkpoint and retain the settings needed to reproduce any media conversion you use.

In a POSIX shell, source `. ./.cine3/activate`. In PowerShell, use `. .\.cine3\activate.ps1`. You can also invoke each executable from `.cine3/tools.json` with an argument array. After activation these commands call the real tools. The working build's `ffmpeg -filters`, `-encoders`, `-decoders`, `-formats`, `-devices` and `-h full` give its complete inventory. For a particular component use, for example, `ffmpeg -h encoder=libx264` or `ffmpeg -h filter=showspectrumpic`. [FFmpeg manual](https://ffmpeg.org/ffmpeg.html)

## Inspect a source

```sh
ffprobe -v error -show_format -show_streams -show_chapters -of json source.mov
ffprobe -v error -select_streams v:0 -read_intervals "10%+1" -show_frames -show_entries frame=best_effort_timestamp_time,pict_type,color_range,color_space,color_transfer,color_primaries -of json source.mov
```

Match streams by index or type when the container contains several cameras, commentary tracks or attached artwork. Compare `time_base`, presentation timestamps, `avg_frame_rate` and `r_frame_rate` before choosing the timing of an extracted image sequence. Packet and decoded frame counts can differ. `-read_intervals` seeks to a nearby seek point. [FFprobe manual](https://ffmpeg.org/ffprobe.html)

For a log recording with a missing matrix tag, confirm the encoding from the camera settings or a reference decode. This example copies a single H.264 video and its audio after confirming full-range BT.709 Y′CbCr coefficients. It sets the matrix and range in the bitstream. For HEVC, the corresponding filter is `hevc_metadata`. Probe the new file for its actual stream tags before using it in Blender. [Camera inputs](../blender-grading/references/color-management.md) · [FFmpeg bitstream filters](https://ffmpeg.org/ffmpeg-bitstream-filters.html)

```sh
ffmpeg -n -i C0091.MP4 -map 0:v:0 -map "0:a?" -c copy -bsf:v h264_metadata=matrix_coefficients=1:video_full_range_flag=1 -colorspace:v bt709 -color_range:v pc progress/C0091_709.mp4
ffprobe -v error -show_streams -of json progress/C0091_709.mp4
```

For an explicit RGB decode of Sony footage confirmed to use BT.709 matrix coefficients and full range, use the example below. Set `in_range=tv` for confirmed limited-range input. Record the evidence when a tag is missing. In Blender, assign the camera's log transfer and gamut to the decoded RGB plates. [Camera inputs](../blender-grading/references/color-management.md)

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

Use the actual timeline rate, first frame, resolution and stream mapping. Grade in the Blender compositor and size the image before applying grain. For each requested output, encode a representative sample with the production encoder settings. Ten frames can reveal losses in texture or bright edges. Choose a longer passage when the decision turns on a moving mask, a cut or sound sync. Compare the decoded sample against the graded sequence and check its stream and frame metadata before starting the full encode.

This native FFmpeg example encodes a ten-frame sample from a full-range, display-encoded RGB sequence mastered for Rec.709. It converts to 12-bit 4:4:4 Y′CbCr, then uses Floyd–Steinberg error diffusion for limited-range 8-bit 4:2:0. Set the input rate, start number, transfer and colour tags to match the actual frames. [FFmpeg colorspace filter](https://ffmpeg.org/ffmpeg-filters.html#colorspace)

```sh
ffmpeg -n -framerate 24000/1001 -start_number 1001 -i "progress/graded.%04d.png" -frames:v 10 -filter_threads 1 -vf "scale=in_range=full:out_range=full:out_color_matrix=bt709,format=yuv444p12le,colorspace=iall=bt709:all=bt709:irange=pc:range=tv:format=yuv420p:dither=fsb" -c:v libx264 -crf 18 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv progress/sample.mp4
ffprobe -v error -count_frames -show_streams -of json progress/sample.mp4
```

Compare the decoded sample with the graded frames. For a delivery with sound, add the aligned source audio as another input and explicitly map the intended stream. For example, `-map 0:v:0 -map 1:a:0 -c:a aac` uses the first audio stream from the second input. Set the duration to the requested range and check sync across a cut. Reuse the accepted settings for the full range and verify the final stream metadata and frame count.

For ProRes 422 HQ, use native FFmpeg with `prores_ks -profile:v 3`, `yuv422p10le`, the matching matrix/range and a MOV container. Let the ProRes profile determine the coding budget. Record the encode settings, test results and final frame count in `progress/status.md`. [Image sequence input](https://ffmpeg.org/ffmpeg-formats.html#image2-1) · [FFmpeg codec options](https://ffmpeg.org/ffmpeg-codecs.html) · [FFprobe documentation](https://ffmpeg.org/ffprobe.html)
