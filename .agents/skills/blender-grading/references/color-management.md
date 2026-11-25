# Camera input and delivery

The initialized project uses Blender’s installed OCIO config and LUTs with four additional camera inputs. The project launcher and activated shell select this config for GUI and background Blender. Its scene-linear role is Linear Rec.709. It includes AgX, Filmic, Khronos PBR Neutral and Blender’s standard views. Select the full camera name on the Image datablock or pass it to `grade.py --input-space`. OpenColorIO decodes the transfer, converts the gamut to ACES2065-1, and applies Blender’s existing transform to the reference space. [Blender configuration](https://github.com/blender/blender/blob/v4.5.17/release/datafiles/colormanagement/config.ocio) · [Sony transforms](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/SonyCameras.cpp) · [Panasonic transform](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/PanasonicCameras.cpp) · [ARRI transform](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/ArriCameras.cpp)

| Project OCIO input | Embedded camera group preset |
| --- | --- |
| `Sony S-Log3 S-Gamut3.Cine` | `sony-slog3-cine` |
| `Sony S-Log3 S-Gamut3` | `sony-slog3` |
| `Panasonic V-Log V-Gamut` | `panasonic-vlog` |
| `ARRI LogC3 EI800 AWG3` | `arri-logc3-ei800` |

For ACEScct, use the `ACEScct` embedded preset. Stock OCIO inputs include `ACEScg` (linear AP1), `ACES2065-1` (linear AP0), `Linear Rec.709`, `sRGB` and `Rec.1886` (gamma 2.4 display master). The [camera input group](camera-nodes.md) embeds the transfer and matrix in the checkpoint. Its Convert Color Space node takes AP0 to the working space.

To package the same config and LUTs for a separate Blender installation, generate a directory and set `OCIO` to its absolute config path before starting Blender. Keep the whole directory together when transferring the checkpoint. In PowerShell, use `$env:OCIO = (Resolve-Path progress/ocio/config.ocio).Path`.

```sh
blender -b --factory-startup --python-exit-code 1 -P .agents/skills/blender-grading/scripts/merge_ocio.py -- progress/ocio
export OCIO="$PWD/progress/ocio/config.ocio"
```

For embedded camera groups, the Image datablock reads normalized RGB codes as Non-Color, then the graph performs the inverse log curve and camera gamut conversion. Neutral S-Log3 code 420/1023 yields approximately 0.18 in each channel. Measure a saturated patch as well to distinguish the two Sony gamuts. For OCIO-native spaces including ACEScg and sRGB, the Image datablock performs the conversion. Place exposure and white balance in the resulting scene-linear RGB. [Sony transfer and primaries](https://www.sony.jp/ls-camera/knowledge/pdf/TechnicalSummary_for_S-Gamut3Cine_S-Gamut3_S-Log3_V1_00.pdf) · [ARRI LogC3](https://www.arri.com/resource/blob/31918/66f56e6abb6e5b6553929edf9aa7483e/2017-03-alexa-logc-curve-in-vfx-data.pdf) · [Panasonic V-Log](https://content.connect.panasonic.com/jp-ja/fai/file/73781) · [ACES matrix source](https://github.com/colour-science/OpenColorIO-Configs/blob/3af87f1d70ca3ea2a19cfd431b80de8014a00763/aces_1.2/config.ocio) · [Matrix license](../scripts/CAMERA-LICENSE.md)

For a verified scene-referred BT.709 camera transfer with Rec.709 primaries, use the matching input from the project's OCIO config. With stock Blender, load the original normalized RGB codes as Non-Color and create a per-channel compositor group. Use Math nodes to evaluate `V / 4.5` below `V = 0.081` and `((V + 0.099) / 1.099) ** (1 / 0.45)` above that cut. Recombine the linear channels with the original alpha. Use `Rec.1886` for gamma-2.4 *display-mastered* footage. Confirm the camera profile separately from a `bt709` container tag. [ITU-R BT.709](https://www.itu.int/rec/R-REC-BT.709)

## Decode an untagged camera movie

For an H.264 or HEVC camera log clip with a confirmed BT.709 Y′CbCr matrix, the [source tag check](../../ffmpeg-media/scripts/source_tags.py) probes the first video stream. When its matrix is missing, the script copies the compressed streams into a new file, writes the matrix and range in the video bitstream, sets transfer and primaries to unspecified, and probes the result. When a matrix is already present it reports the original path and tags. Use the returned `path` for the plate. For a full-range S-Log3 clip, run the following command from the initialized project.

```sh
python .agents/skills/ffmpeg-media/scripts/source_tags.py C0091.MP4 progress/C0091_709.mp4 --range full
```

Use `--range limited` for confirmed limited-range sources. `--video-only` selects just the first video stream, including for files whose vendor data tracks FFmpeg cannot write to the destination container. Use the original file for audio and source metadata with that option. Apply the matching log and gamut input space in Blender once the Y′CbCr decode is established. [FFmpeg bitstream filters](https://ffmpeg.org/ffmpeg-bitstream-filters.html#h264_005fmetadata)

Probe the source and confirm capture settings. The Y′CbCr matrix used to unpack video, the signal range, the log transfer and the camera primaries are separate choices. Blender reads the codec range and matrix and uses float RGB for sources above 8 bits per component. Check for missing Y′CbCr matrix or range before selecting a camera input. A direct Blender movie read, including the baseline script’s `--allow-untagged-movie` option, can show how the decoder interprets untagged media. Compare it to an authoritative decode or chart before relying on its levels and colour. To apply a known matrix and range explicitly, stage an RGB sequence. [Blender movie decoder](https://github.com/blender/blender/blob/v4.5.17/source/blender/imbuf/movie/intern/movie_read.cc#L403-L473) This example assumes BT.709 coefficients and a full-range Sony recording. Use the known source range and matrix for the actual clip. Stage the requested frame range and resolution, monitor storage, and keep the original movie for audio and timecode. [FFmpeg scale filter](https://ffmpeg.org/ffmpeg-filters.html#scale-1)

```sh
ffprobe -v error -select_streams v:0 -show_streams -of json C0001.MP4
mkdir -p plates
ffmpeg -n -i C0001.MP4 -map 0:v:0 -an -fps_mode passthrough \
  -vf 'scale=in_color_matrix=bt709:in_range=full:out_range=full,format=rgb48le' \
  -c:v tiff -compression_algo deflate -start_number 1001 'plates/log.%04d.tif'
```

For a requested 1920×1080 version of a 16:9 source, set `scale=w=1920:h=1080:in_color_matrix=bt709:in_range=full:out_range=full`. Check decoded log code values and image dimensions against a source reference. The RGB TIFFs retain the camera transfer and primaries for the Blender input group. Test available space and throughput on a short range before staging a full clip.

## Master and review

`--format OPEN_EXR` writes ZIP-compressed 32-bit float RGB and alpha from the Composite output in scene-linear Rec.709. A creative look can already include a print curve. For a pre-look master, connect Composite to the balanced scene-linear branch and save a dedicated checkpoint.

`--format TIFF` and `--format PNG` write 16-bit RGB and alpha through the scene display settings. The default Standard view on the Rec.1886 display applies gamma 2.4 for an SDR Rec.709 reference monitor. Select `--display sRGB` for an sRGB preview. Match video tags, range and matrix to the mastered signal and inspect decoded frames. Use the matching display input space if re-importing a display-rendered intermediate. Use floating-point EXRs for signed and over-range node comparisons. [Blender color management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

For a supplied OCIO pipeline, launch Blender with `OCIO` set to the absolute config path. For example, `OCIO=/absolute/show/config.ocio blender -b progress/shot.blend -f 81` uses the same config for background rendering as a GUI launched with that environment. In PowerShell set `$env:OCIO` before invoking Blender. Select its input, scene-linear role, display and view for the shot. The embedded camera groups assume Blender's stock Linear Rec.709 working space and ACES2065-1 interchange space. A show LUT belongs in the OCIO config with a FileTransform and its expected input and output spaces. Use Convert Color Space nodes to enter and leave that space, or select the show's display view when the LUT defines the output. Carry the config, LUTs and license with the project and record the chosen view in the checkpoint notes. [OCIO transforms](https://opencolorio.readthedocs.io/en/latest/guides/authoring/transforms.html)
