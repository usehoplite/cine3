# Camera input and delivery

The initialized project extends Blender’s installed OCIO config with camera input spaces. Assign the verified recording space in the Image datablock’s Color Space field, or through `image.colorspace_settings.name` in `bpy`. Blender decodes the transfer and converts the primaries into the scene’s Linear Rec.709 working space. Stock inputs include `ACEScg` (linear AP1), `ACES2065-1` (linear AP0), `sRGB` and `Rec.1886` for gamma-2.4 display masters. [Blender configuration](https://github.com/blender/blender/blob/v4.5.17/release/datafiles/colormanagement/config.ocio)

| Recorded transfer and gamut | Project OCIO input |
| --- | --- |
| Sony S-Log3, S-Gamut3.Cine | `Sony S-Log3 S-Gamut3.Cine` |
| Sony S-Log3, S-Gamut3 | `Sony S-Log3 S-Gamut3` |
| Panasonic V-Log, V-Gamut | `Panasonic V-Log V-Gamut` |
| ARRI LogC3 at EI 800, ALEXA Wide Gamut 3 | `ARRI LogC3 EI800 AWG3` |
| ACEScct, AP1 primaries | `ACEScct` |

The project uses OpenColorIO’s named transforms into ACES2065-1, then Blender’s interchange transform into its scene reference. Their implementations document the inverse camera curves and gamut conversions. [Sony transforms](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/SonyCameras.cpp) · [Panasonic transform](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/PanasonicCameras.cpp) · [ARRI transform](https://github.com/AcademySoftwareFoundation/OpenColorIO/blob/v2.4.2/src/OpenColorIO/transforms/builtins/ArriCameras.cpp)

For S-Log3, a neutral patch near code 420 on the 10-bit scale decodes to approximately 0.18 in linear RGB. Check a coloured patch to distinguish S-Gamut3 from S-Gamut3.Cine. Individual channels may fall above 1 or below 0 after conversion. Preserve those values when measuring highlights or comparing transforms. [Sony transfer and primaries](https://www.sony.jp/ls-camera/knowledge/pdf/TechnicalSummary_for_S-Gamut3Cine_S-Gamut3_S-Log3_V1_00.pdf) · [ARRI LogC3](https://www.arri.com/resource/blob/31918/66f56e6abb6e5b6553929edf9aa7483e/2017-03-alexa-logc-curve-in-vfx-data.pdf) · [Panasonic V-Log](https://content.connect.panasonic.com/jp-ja/fai/file/73781)

ACEScct uses a linear toe below code 0.155251 and a base-2 log curve above it. Its decoded values use AP1 primaries, also used by linear ACEScg. Choose the matching space when importing an intermediate or applying a calibration derived in ACEScg. [ACEScct specification](https://docs.acescentral.com/encodings/acescct/)

For scene-referred BT.709 with Rec.709 primaries, the inverse camera transfer on normalized signal `V` is `V / 4.5` below 0.081 and `((V + 0.099) / 1.099) ** (1 / 0.45)` above it. A verified BT.709 camera input in the active OCIO config can perform this conversion directly. A `bt709` container tag alone leaves the recording profile uncertain. [ITU-R BT.709](https://www.itu.int/rec/R-REC-BT.709)

## Decode an untagged camera movie

The Y′CbCr matrix and range tell the decoder how to recover RGB samples from video. The camera gamut and transfer tell Blender what those RGB samples represent. Confirm missing tags from capture settings or a trusted reference decode. Blender can read the movie directly. If you need an explicit decoding choice, stage an RGB plate sequence with FFmpeg and assign its camera space in Blender. [Blender movie decoder](https://github.com/blender/blender/blob/v4.5.17/source/blender/imbuf/movie/intern/movie_read.cc#L403-L473) · [FFmpeg scale filter](https://ffmpeg.org/ffmpeg-filters.html#scale-1)

This example stages ten high-depth frames from a source confirmed to use BT.709 coefficients and full range. Substitute the actual matrix, range and frame count. These TIFFs still carry the camera’s transfer and primaries. Check their levels and framing, and retain the original movie for audio, timestamps and timecode.

```sh
ffprobe -v error -select_streams v:0 -show_streams -of json C0001.MP4
mkdir -p plates
ffmpeg -n -i C0001.MP4 -map 0:v:0 -an -fps_mode passthrough -frames:v 10 \
  -vf 'scale=in_color_matrix=bt709:in_range=full:out_range=full,format=rgb48le' \
  -c:v tiff -compression_algo deflate -start_number 1001 'plates/log.%04d.tif'
```

## Master and review

Choose the display, view and look in Blender’s Color Management settings. AgX, Filmic and Standard produce different highlight responses. If the compositor already maps the picture into display-linear values for a gamma-2.4 SDR master, Standard on Rec.1886 applies the matching display encoding. An sRGB review can use the sRGB display. For a finish defined by a show LUT, use its specified input space, output space and display. [Blender colour management](https://docs.blender.org/manual/en/4.5/render/color_management.html) · [OCIO transforms](https://opencolorio.readthedocs.io/en/latest/guides/authoring/transforms.html)

A float OpenEXR from a scene-linear branch retains signed channels and over-range highlights. A 16-bit TIFF or PNG following the scene view preserves the display-rendered signal for comparison with a decoded delivery. Save the checkpoint with its chosen output settings and record which branch, space and view produced each requested master. [Blender inspection](../../blender-inspection/SKILL.md)

For a supplied OCIO pipeline, set `OCIO` to the absolute config path before launching Blender. For example, `OCIO=/absolute/show/config.ocio blender -b progress/shot.blend -f 81` uses the supplied config for that render. In PowerShell set `$env:OCIO` before launch. Carry the config, referenced LUTs and their licenses when transferring a checkpoint to another installation. [Blender colour management](https://docs.blender.org/manual/en/4.5/render/color_management.html)
