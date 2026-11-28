# From Blender render to delivery signal

## Read the three numbers

A MOV or MP4 video track can carry a `colr` box in its sample description. The three NCLC numbers describe, in order, **colour primaries**, **transfer characteristics** and **matrix coefficients**. Primaries locate the RGB colours and white. Transfer describes the relationship between signal and light. The matrix tells a decoder how to recover R′G′B′ from Y′CbCr. FFprobe calls these fields `color_primaries`, `color_transfer` and `color_space` respectively. [ITU-T H.273 code points](https://www.itu.int/rec/T-REC-H.273/en) · [Apple QuickTime colour parameter atom](https://developer.apple.com/documentation/quicktime-file-format/color_parameter_atom)

| Intended Y′CbCr signal | Primaries / transfer / matrix | FFmpeg values in the same order |
| --- | --- | --- |
| Conventional Rec.709 SDR video | 1 / 1 / 1 | `bt709` / `bt709` / `bt709` |
| BT.2100 PQ, BT.2020 non-constant luminance | 9 / 16 / 9 | `bt2020` / `smpte2084` / `bt2020nc` |
| BT.2100 HLG, BT.2020 non-constant luminance | 9 / 18 / 9 | `bt2020` / `arib-std-b67` / `bt2020nc` |

Read **range** separately. QuickTime `nclc` has three indices. MP4 `nclx` adds a full-range flag. The encoded AVC or HEVC stream can also declare colour and range in its video usability information (VUI). A MOV missing a container range bit is normal for `nclc`. A track may carry an ICC profile via `prof` or `rICC`; identify that explicitly when a numeric triplet is unavailable. A monitor ICC profile characterises one device and belongs in that display's playback path. [FFmpeg MOV/MP4 muxer](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/movenc.c) · [Apple playback colour management](https://developer.apple.com/documentation/avfoundation/evaluating-an-app-s-video-color)

Code 2 in the transfer position of `1-2-1` means *unspecified*. Transfer 13 denotes the sRGB family of transfer characteristics. Neither is a universal QuickTime brightness correction. Rec.709 primaries and sRGB primaries coincide, but the transfer and intended viewing conditions matter. BT.1886 describes an SDR reference display response. A 2.4 mastering display can be entirely appropriate for a conventional 1-1-1 video. [H.273](https://www.itu.int/rec/T-REC-H.273/en) · [ITU-R BT.1886](https://www.itu.int/rec/R-REC-BT.1886/en) · [Apple measured playback examples](https://developer.apple.com/documentation/avfoundation/evaluating-an-app-s-video-color-using-light-measurement-instruments)

## Establish what Blender wrote

In the checkpoint, record the source colour space, scene working space, compositor output, scene display and view, and any per-output override. Inspect the saved file. A scene-linear EXR may legitimately contain values greater than 1. To make the SDR web copy, render that scene through the approved SDR view exactly once. For a movie delivery, stream the rendered frames directly to the configured encoder. Save individual high-depth reference frames when comparing the proof. Blender's default sRGB still output, log camera frames, linear EXRs and PQ frames each need their own interpretation. Labelling any of those as 709 cannot create the missing output transform. [Blender colour management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

For a conventional dim-surround 709 master, verify the render against the approved Rec.709 / BT.1886 viewing path. Inspect the active OCIO config for the actual display/view names. For HDR, build and approve the PQ or HLG output in Blender from a suitable high-dynamic-range source. Check the mastering peak, diffuse white and highlight placement against the brief. Converting between HDR and SDR requires a rendering decision about highlights and gamut. Make the trim in the editable scene, then encode and inspect that version.

## Encode a ten-frame SDR proof

For a new movie, render the proof from the checkpoint with `.cine3/render_stream.py` as shown in the scratch workspace’s render preflight. Use the image-sequence recipe below when the approved master already exists as TIFFs.

This example assumes full-range, display-referred RGB TIFFs already rendered for the approved Rec.709 video master, even dimensions, square pixels and frame 81 as the first image. Set the rate to the actual edit rate. FFmpeg performs the RGB-to-Y′CbCr matrix, range scaling and chroma subsampling here. After that conversion, `setparams` labels each output frame with the approved primaries and transfer. FFmpeg 9.1 copies these frame fields into its encoder context. The output options declare the matching codec and muxer settings. `+faststart` moves the MP4 index to the front for progressive download. [FFmpeg scale and range conversion](https://ffmpeg.org/ffmpeg-filters.html#scale-1) · [FFmpeg setparams](https://ffmpeg.org/ffmpeg-filters.html#setparams) · [FFmpeg 9.1 encoder setup](https://github.com/FFmpeg/FFmpeg/blob/n9.1/fftools/ffmpeg_enc.c#L332-L340) · [FFmpeg MOV/MP4 muxer options](https://ffmpeg.org/ffmpeg-formats.html#mov_002c-mp4_002c-ismv)

When using a custom FFmpeg build, `ffmpeg -encoders` lists the available encoders and `ffmpeg -bsfs` lists bitstream filters. The example uses `libx264`. If the project selects a hardware encoder, confirm its supported pixel formats and inspect its output with the same proof.

```sh
ffmpeg -n -framerate 24000/1001 -start_number 81 -i "progress/master/frame.%04d.tif" -frames:v 10 -an -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709" -c:v libx264 -crf 17 -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart+write_colr progress/proof.mp4
python .cine3/delivery_inspect.py progress/proof.mp4 --expect rec709
```

If the actual master is already video-range Y′CbCr, establish its matrix and range and preserve or convert it once. Applying the full-to-limited conversion twice raises black and lowers white. For the full encode, set the exact approved frame count. If the mix is a separate aligned file, add it as a second input, map `-map 0:v:0 -map 1:a:0`, and use the delivery codec and rate (for example `-c:a aac -ar 48000` for web). Remove `-an` when including sound. Verify the first sync mark and the end of the cut, especially when the source rate is 24000/1001 or a phone source has variable frame timing.

For a playback-path control, generate a short clip with HD colour bars. Label the generator's known Y′CbCr matrix and range inside the input graph so the encode preserves its near-black steps and near-white ramp. Play the same file on both devices. Nominal black is 16. Above-black patches 20 and 25 should remain distinguishable under reference conditions. The below-black patch at 12 can legitimately disappear into black on a correctly set display. [FFmpeg HD bars generator](https://github.com/FFmpeg/FFmpeg/blob/n9.1/libavfilter/vsrc_testsrc.c#L1650-L1723)

```sh
ffmpeg -n -f lavfi -i "smptehdbars=size=1280x720:rate=24,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709" -t 3 -c:v libx264 -crf 12 -pix_fmt yuv420p -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +write_colr progress/control-709.mp4
```

## Compare actual samples

For the proof above, decoded picture 5 corresponds to source image 85. Decode to high-depth RGB with the known 709 matrix and video range, then compare both TIFFs in the same display-signal domain. In these commands `select` numbers decoded frames starting at zero. Substitute the coordinates of a smooth region within the actual image for the example patch.

```sh
ffmpeg -n -v error -i progress/proof.mp4 -vf "select=eq(n\,4),scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb48le" -frames:v 1 -update 1 progress/decoded-0085.tif
oiiotool progress/master/frame.0085.tif --ch R,G,B --crop 32x32+160+120 --printstats
oiiotool progress/decoded-0085.tif --ch R,G,B --crop 32x32+160+120 --printstats
ffmpeg -hide_banner -i progress/proof.mp4 -vf "signalstats,metadata=mode=print:file=progress/proof-levels.txt" -an -f null -
```

Check several neutral and coloured patches. Compare per-channel means on the same numeric scale. A consistent luma offset across neutral samples points toward levels. A hue shift on saturated patches points toward primaries or matrix. A curved error in midtones with matching endpoints points toward a transfer or view mismatch. Lossy compression and 4:2:0 can change edge pixels, especially coloured type. Inspect thin titles and gradients at delivery size. A shot containing no true black or white cannot establish range from its extrema alone. [OpenImageIO image statistics](https://openimageio.readthedocs.io/en/stable/oiiotool.html) · [FFmpeg signalstats](https://ffmpeg.org/ffmpeg-filters.html#signalstats)

For nominal video range, 8-bit Y′ black/white are 16/235, Cb/Cr span 16–240 and neutral chroma is 128. In 10-bit these become 64/940, 64–960 and 512. At full range the code span is 0–255 or 0–1023. Assess excursions against the delivery contract. A forced clamp can erase wanted detail. Code values are digital measurements. A meter on the panel measures emitted light. [ITU-R BT.709, quantization levels](https://www.itu.int/rec/R-REC-BT.709/en)

## Investigate missing or conflicting metadata

1. Read the inspector report for the selected picture track. FFprobe's ordinary stream view can combine evidence from the container and decoder. A single triplet there cannot establish that both layers agree. For another parser's view, inspect MediaInfo JSON for `colour_primaries`, `transfer_characteristics`, `matrix_coefficients`, `colour_range` and any reported source fields. Preserve the raw reports. [MediaInfo field definitions](https://mediaarea.net/en/MediaInfo/Support/Fields)
2. To inspect AVC/HEVC headers directly, use the command below. Identify `colour_primaries`, `transfer_characteristics`, `matrix_coefficients` and `video_full_range_flag` inside the SPS/VUI. Check presence flags too. A codec default and an explicit bit have different evidential value. For edits spliced from multiple encoded sources, inspect headers across the joins. [FFmpeg trace_headers](https://ffmpeg.org/ffmpeg-bitstream-filters.html#trace_005fheaders)

   ```sh
   ffmpeg -hide_banner -loglevel info -i progress/proof.mp4 -map 0:v:0 -c:v copy -bsf:v trace_headers -frames:v 1 -f null - 2> progress/proof-headers.txt
   ffprobe -v error -select_streams v:0 -read_intervals "%+#32" -show_streams -show_frames -of json progress/proof.mp4 > progress/proof-frames.json
   ```

3. For PQ/HLG inspect bit depth, pixel format and frame side data. HDR10 mastering-display metadata (ST 2086) identifies the mastering display and its luminance bounds. MaxCLL and MaxFALL describe the programme's maximum content light level and maximum frame-average light level. Use measured or supplied values for this master. A camera-original metadata block may no longer describe the grade, crop or cut. Dynamic metadata formats such as Dolby Vision and HDR10+ need their own validated workflow when requested. [YouTube HDR metadata guidance](https://support.google.com/youtube/answer/7126552) · [Vimeo HDR delivery](https://help.vimeo.com/hc/en-us/articles/12426058389649-Upload-HDR-HDR10-and-Dolby-Vision-videos)
4. If the intended picture matches the decoded samples and only the description is wrong, repair the signalling in a new scratch file. A container-only remux can leave an old VUI in place. Use the codec's metadata filter when appropriate, verify both layers and compare decoded samples again. If the samples themselves are wrong, return to the checkpoint or the RGB-to-Y′CbCr conversion. Keep the source and approved master available for the comparison. [FFmpeg AVC and HEVC metadata filters](https://ffmpeg.org/ffmpeg-bitstream-filters.html#h264_005fmetadata)

For example, these commands repair the first video track of an AVC MP4 **only after** reference frames and the master establish that its existing samples are limited-range Rec.709. They copy all tracks, update the first AVC header and describe that track to the muxer. Use a new destination and inspect the resulting file.

```sh
ffmpeg -n -i progress/mistagged.mp4 -map 0 -c copy -bsf:v:0 h264_metadata=video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1 -color_range:v:0 tv -color_primaries:v:0 bt709 -color_trc:v:0 bt709 -colorspace:v:0 bt709 -movflags +write_colr progress/repaired.mp4
python .cine3/delivery_inspect.py progress/repaired.mp4 --expect rec709
```

## Review stills and headless scopes

For a lossless review still from an opaque 16-bit display-referred RGB TIFF, keep the same precision and reopen the PNG. The second command compares every RGB sample. Check the exit status before publishing, and inspect the embedded profile for the intended viewer. For an intentional 16-to-8-bit round-to-nearest conversion of samples within 0–1, allow half an 8-bit code plus rounding tolerance with `--fail 0.00197 --warn 0.00197`.

```sh
oiiotool --no-clobber progress/master/frame.0085.tif -d uint16 -o progress/review.png
oiiotool --fail 0.000001 progress/master/frame.0085.tif --ch R,G,B progress/review.png --ch R,G,B --diff
```

To make scopes from that full-range, display-referred Rec.709 RGB still in a headless session, run the following command in scratch. The panels show the RGB histogram, parade and BT.709 vectorscope from left to right. If the image has baked-in bars, crop to the active picture before the split so the bars do not dominate the black count. For a scene-linear EXR, render a still through the intended display view first.

```sh
ffmpeg -n -v error -i progress/review.png -filter_complex "
[0:v]split=3[h][p][v];
[h]format=gbrp10le,histogram=display_mode=stack:components=7,scale=512:512,format=rgb24[hist];
[p]format=gbrp10le,waveform=display=parade:components=7:scale=digital,scale=512:512,format=rgb24[parade];
[v]scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv444p10le,vectorscope=mode=color3:graticule=color:colorspace=709,scale=512:512,format=rgb24[vector];
[hist][parade][vector]hstack=inputs=3" -frames:v 1 -update 1 progress/review-scopes.png
```

For a labelled comparison, use the same frame, crop and dimensions for both panels. OpenImageIO can draw the captions when the installed FFmpeg lacks `drawtext`. For example, `oiiotool --no-clobber progress/before.png --text:x=24:y=64:size=36 "RAW" progress/after.png --text:x=24:y=64:size=36 "GRADE" --mosaic 2x1 -o progress/comparison.png`. Use a viewable conversion of each panel when their encodings differ and label the camera-log view as such.
