# Decoding a camera plate with a missing matrix tag

The camera's Y′CbCr matrix and range govern how a decoder recovers RGB code values. The camera input space in Blender then interprets those RGB values. On untagged H.264 material, Blender 4.5 and FFmpeg can fall back to BT.601 even on a UHD clip. A grey patch can look correct while a saturated patch shifts hue.

From the activated `cinescratch/` shell, probe the original. Check the recording settings, sidecar or a known reference when a field is missing. Frame size and a camera log profile alone cannot establish the matrix or range.

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,color_space,color_range,color_transfer,color_primaries -of json "../raws/clip.mp4"
```

For a **confirmed full-range BT.709 matrix** source, decode a reference still with explicit input settings. Replace 24 with the zero-based decoded frame number. This produces a 16-bit TIFF containing the camera's RGB signal. Use `in_range=tv` for confirmed limited-range input and the corresponding `in_color_matrix` for other matrices.

```sh
ffmpeg -n -v error -i "../raws/clip.mp4" -map 0:v:0 -vf "select=eq(n\,24),scale=in_color_matrix=bt709:in_range=pc:out_range=pc,format=rgb48le" -frames:v 1 -update 1 progress/camera-reference.tif
```

For an H.264 MP4 with the same confirmed matrix and range, a video-only working copy can avoid a full TIFF sequence. This copies the compressed pictures and writes the matrix and range into the AVC headers. Keep the original for audio, timecode and other tracks.

```sh
ffmpeg -n -v error -i "../raws/clip.mp4" -map 0:v:0 -c:v copy -bsf:v "h264_metadata=matrix_coefficients=1:video_full_range_flag=1" progress/camera-plate.mp4
```

Probe the working copy, then compare its decoded frame in Blender with the reference TIFF. For this check use Non-Color on both inputs and measure the same saturated and neutral patches before the view transform. Inspect the transfer and primaries too. S-Log3 and S-Gamut3.Cine must retain their camera interpretation even when the Y′CbCr matrix is BT.709. Once the frames agree, assign the verified camera input space to the grading plate. If the movie decode still differs, use the explicit FFmpeg decode for the required frame range as a high-depth RGB sequence.
