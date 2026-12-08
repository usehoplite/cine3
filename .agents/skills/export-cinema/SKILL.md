---
name: export-cinema
description: Deliver a full-quality cinema master, festival screening file or theatrical digital cinema package.
---

# Cinema mastering and exhibition

Identify what the venue will ingest. For a full-quality preservation master, retain the approved native raster, cadence, aspect, colour encoding and sound channels. A lossless image sequence at the working precision plus discrete PCM WAVs preserves picture and sound for future versions. If the recipient wants a single mezzanine, agree the codec and bit depth. ProRes 4444 XQ with PCM is a high-quality option for a 4:4:4 finish. Label colour space, transfer, channel map and start timecode, then compare decoded frames and sync with the approved timeline.

## Theatrical render presets

Use the venue’s booking sheet to choose a container. These house presets prepare an editable, unencrypted, single-reel 2D SMPTE project for conventional SDR exhibition. They target JPEG 2000 at 230 Mbit/s, 12-bit X′Y′Z′ with full component resolution, and 24-bit 48 kHz PCM. Allow roughly 104 GB per hour for picture at the target rate, plus audio, source, working files and the delivery copy. [SMPTE digital cinema operational constraints](https://doc.smpte-doc.org/st429-2-private/main/) · [DCP-o-matic authoring manual](https://dcpomatic.com/manual/html/ch15.html)

| Preset | Render dimensions | Container | House edit rates |
| --- | --- | --- | --- |
| `2k-flat` | 1998 × 1080 | Flat 1.85 | 24 or 48 fps |
| `2k-scope` | 2048 × 858 | Scope 2.39 | 24 or 48 fps |
| `4k-flat` | 3996 × 2160 | Flat 1.85 | 24 fps |
| `4k-scope` | 4096 × 1716 | Scope 2.39 | 24 fps |

**Render the picture.** Set the checkpoint to the chosen raster at 100%, square pixels and progressive scan. Fit the approved composition inside the container and pad the unused area with black. Crop only to the approved framing. Compose titles and size the grain at the final raster. Match the edit rate exactly. For a 24000/1001 finish booked at 24, approve a conform of picture, mix and captions together. At one source frame per output frame the programme runs 0.1% faster. Check sync at the first and last marks.

**Choose the source signal.** For preservation, use losslessly compressed scene-linear OpenEXR (half float, or full float when required by the working precision) and retain the view transform and its dependencies. For DCP authoring, render an opaque, full-range 16-bit RGB TIFF through the approved theatrical view. Record primaries, white point and transfer. In the authoring preset `p3` means DCI-P3 with cinema white and gamma 2.6. Use `rec1886` for a Rec.709-primary BT.1886 display master or `srgb` for an actual sRGB finish. For P3-D65, an already encoded XYZ master, HDR or another signal, set the matching conversion in DCP-o-matic and proof it separately. Never feed scene-linear values into a display-referred input preset. [DCP-o-matic colour conversion](https://dcpomatic.com/manual/html/ch06s04.html)

**Prepare the master.** A native-raster opaque ProRes 4444 XQ master with a labelled 48 kHz 24-bit PCM stereo or 5.1 mix can go straight into the preset. For lossless RGB from an existing TIFF sequence, the following example uses contiguous frames beginning at 1001 and a mix covering exactly the same range. Supply a directory containing only the approved sequence, and confirm the frame count, picture and sound durations, range and channel labels in the result. The FFV1 intermediate retains the 16-bit RGB samples.

```sh
ffmpeg -n -framerate 24 -start_number 1001 -i progress/theatrical/frame.%06d.tif \
  -i progress/theatrical-mix.wav -map 0:v:0 -map 1:a:0 \
  -c:v ffv1 -level 3 -pix_fmt gbrp16le -color_range pc -c:a copy progress/theatrical.mkv
```

**Create and review the composition.** Install DCP-o-matic 2.18 or later. Run this example from the activated scratch shell. It uses a preconformed, display-referred 4K Scope master and creates a fresh authoring project. Use the booked title and content type. The mix occupies a six-channel DCP carrier. Open the project and audition each output, including LFE and surrounds. For a stereo mix check that only L and R are active. Import the approved closed-caption timed text for a captioned show and check its language, timing and track type in the CPL. Set the composition language, territory, accessibility assets, markers and reel boundaries required by the booking. For encrypted delivery, configure certificates, validity windows and KDMs for the booked servers.

```sh
python .cine3/dcp_project.py 4k-scope progress/theatrical.mkv progress/scope-project \
  --name "Example Short" --kind SHR --input-colour p3 --fps 24
```

**Make and verify the DCP.** Use **Jobs → Make DCP** in DCP-o-matic after reviewing the project. First proof a short composition through the same settings. Inspect near-black steps, highlight texture, saturated colours, gradients, grain, subtitle position and a sync event under the intended theatrical viewing conditions. For the full cut, run DCP-o-matic Verifier with picture detail and asset hash checks enabled. Compare the CPL edit rate, duration, reel joins, picture dimensions and sound layout against the booking. Inspect playback in DCP-o-matic Player and log any theatre ingest or projection check separately. Deliver the generated **package directory** as a unit, including ASSETMAP, VOLINDEX, CPL, PKL and all referenced MXFs. Preserve its internal names. Verify the copied package and retain the report beside the project. [DCP-o-matic manual](https://dcpomatic.com/manual/pdf/dcpomatic.pdf)

Use the [delivery proof and QC workflow](../video-delivery/SKILL.md) for the approved master and the requested export.
