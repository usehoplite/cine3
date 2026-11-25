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

For an H.264 or HEVC source with a missing matrix, use the [source tag check](scripts/source_tags.py). For the confirmed full-range Sony example, the command below copies the compressed streams and sets the BT.709 matrix and full-range flag. It leaves unspecified transfer and primaries untagged. Use the returned source path when loading the plate in Blender. [Camera inputs](../blender-grading/references/color-management.md)

```sh
python .agents/skills/ffmpeg-media/scripts/source_tags.py C0091.MP4 progress/C0091_709.mp4 --range full
```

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

Use the [FFmpeg encode script](scripts/encode_h264.py) from the project directory for a display-encoded, full-range RGB PNG or TIFF sequence. The frame numbers are inclusive. The default produces limited-range H.264 at 24000/1001 with Rec.709 primaries, matrix and transfer tags. FFmpeg converts to 12-bit 4:4:4 Y′CbCr, then applies Floyd–Steinberg error diffusion during the conversion to 8-bit 4:2:0. Use `--dither none` for rounded quantization. The example maps the first audio stream of the camera source, aligned to frame 1001. For a later section, set `--audio-offset` in seconds. Omit `--audio` for silent delivery. [FFmpeg colorspace filter](https://ffmpeg.org/ffmpeg-filters.html#colorspace)

```sh
python .agents/skills/ffmpeg-media/scripts/encode_h264.py "progress/graded.%04d.png" 1001 1010 progress/encode-test.mp4 --audio source.mov
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=color_range,color_space,color_transfer,color_primaries -of json progress/encode-test.mp4
```

Compare the decoded test with the graded frames. Check dimensions, timing, sync and the tags reported for the H.264 stream. Use `--dither`, `--range`, `--transfer`, `--fps`, `--crf`, `--maxrate` and `--bufsize` to match the delivery. The transfer tag describes the supplied display signal. The encoder checks the stream tags, frame rate and count before publishing the MP4. Reuse the accepted settings for the full range.

```sh
python .agents/skills/ffmpeg-media/scripts/encode_h264.py "progress/graded.%04d.png" 1001 1240 progress/review.mp4 --audio source.mov
```

For ProRes 422 HQ, use native FFmpeg with `prores_ks -profile:v 3`, `yuv422p10le`, the matching matrix/range and a MOV container. Let the ProRes profile determine the coding budget. Record the encode settings, test results and final frame count in `progress/status.md`. [Image sequence input](https://ffmpeg.org/ffmpeg-formats.html#image2-1) · [FFmpeg codec options](https://ffmpeg.org/ffmpeg-codecs.html) · [FFprobe documentation](https://ffmpeg.org/ffprobe.html)
