---
name: colour
description: Calibrate footage in Blender when a Calibrite ColorChecker Passport Video or Video 2 appears. Use the available targets to establish white balance and check colour accuracy before a creative look.
---

# Calibrite reference in Blender

Use the target to establish how the camera saw the subject’s light. Preserve the intended relationship between the key light, windows, practicals and spill when choosing the grade. A neutral baseline gives the [skin](../natural-skin-tones/SKILL.md) and creative look stages a reproducible starting point.

## Identify the available targets

Inspect the opening 15 seconds. The large neutral white balance card and the colour target may be held up separately. Either can support a correction on its own. Watch the opening in Blender or FFplay. A contact sheet sampled once per second can help locate a longer hold.

```sh
ffplay -t 15 CLIP.MP4
ffmpeg -n -t 15 -i CLIP.MP4 -vf "fps=1,scale=320:-2,tile=5x3" -frames:v 1 progress/cards.jpg
```

Select steady source frames with sharp, evenly lit patch interiors. Sample the patch away from edges, glare, deep shadow and clipping. Several samples across the hold reveal drift or movement.

| Visible target | What it supports |
| --- | --- |
| White balance card or three-step greyscale | Neutral balance and exposure checks. The middle grey is useful when the white approaches clipping. The “40 IRE” label refers to Rec.709 monitoring. |
| Video colour target | Hue directions on the vectorscope, relative rendering of skin chips, and neutral tracking. Both Passport Video versions include this target. |
| Classic 24 grid | A fit against reference values for the chart’s formulation. The Passport Video 2 includes the Classic grid. The original Passport Video includes a focus target in its place. |

A shared target can leave the Passport version uncertain. Record what is visible, which frames support the reading, and whether the target shared the subject’s light. For a missing white card, a neutral patch on the colour target or another clip from the same setup can supply a reference. For a missing colour target, the white card still supports balance.

## Establish neutral balance

Assign the verified camera space to the source in Blender and take a scene-linear reading upstream of the creative look. A File Output node writing float EXR gives OpenImageIO the actual channel values. This example prints statistics for a 64-pixel square whose upper-left corner is at (320, 180). [Camera input and delivery](../blender-grading/references/color-management.md)

```sh
oiiotool progress/card.0081.exr --crop 64x64+320+180 --printstats
```

Measure the linear mean `(R,G,B)` of the neutral patch. To keep its luminance `Y` while neutralizing it, multiply each channel by `(Y/R, Y/G, Y/B)`. Calculate `Y` using the luminance weights of that working space. For Linear Rec.709 they are approximately `(0.2126, 0.7152, 0.0722)`. For ACEScg they are approximately `(0.272229, 0.674082, 0.053689)`. Apply gains in the space in which they were measured.

For example, apply the gains with a Mix Color node in Multiply mode at factor 1. Sample the same region with the node enabled and muted. A neutral within roughly 1% across channels is a useful aim on a clean reference. [Blender inspection and scopes](../blender-inspection/SKILL.md)

## Check colour accuracy

For the video target, inspect the chromatic chips under the intended view. Use the vectorscope to check hue direction and the RGB parade for neutrality. Compare skin chips at different luminances and inspect actual faces in the shot.

For a Classic 24, the [chart fitter](scripts/chart_fit.py) accepts white-balanced float ACEScg EXRs or 32-bit float TIFFs. Select ACEScg as the file's output space when exporting the white-balanced branch for this measurement. Use manufacturer reference data for the chart’s formulation and preserve its patch order. The CSV header is `patch,L,a,b`, with D50 CIELAB values for patches 1–24. Run the fitter with the interpreter in the project's tools manifest. [Manufacturer reference files](https://www.xrite.com/en/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts)

```sh
measurement_python=$(node -p "require('./.cine3/tools.json').python")
"$measurement_python" .agents/skills/colour/scripts/chart_fit.py colour_frames/*.exr --corners X1 Y1 X6 Y6 X19 Y19 X24 Y24 --ref classic24_ref.csv
```

In PowerShell, load `$tools = Get-Content -Raw .cine3/tools.json | ConvertFrom-Json` and invoke the fitter with `& $tools.python`.

Supply the pixel centres of patches 1, 6, 19 and 24, measured from the top left. The fitter samples the grid, normalizes exposure on its middle greys, and fits a white-preserving 3×3 matrix with each row summing to one. The two skin chips are held out of the fit. Compare mean CIEDE2000, the neutral row and the held-out skin patches before and after. The report’s `accepted` flag and warnings describe the fitted result. Inspect actual shot colours and noise before adopting it. Small patches, chart wear, an incorrect reference or a spiky light spectrum can all explain residual error.

Apply the selected matrix in ACEScg after white balance. In Blender, Separate Color provides RGB, Math nodes evaluate each matrix row, and Combine Color reassembles RGB with the original alpha. A custom group or facility transform that performs the same operation in the same space also works. `--strength` evaluates a partial fit. Measure a resulting patch against the prediction.

## Match the scene

The card describes the light at its own position. For a very warm interior or deep dusk, partial adaptation can preserve the appearance requested in the brief. When full gains `g` are already applied, a downstream factor of `g ** (a - 1)` per channel leaves the effective gains at `g ** a` for a diagonal white balance. If a colour matrix lies between the gain stages, evaluate the combined result on the chart and subject.

Reuse a calibrated group across matching shots when the camera, lens and illumination agree. Compare cameras, angles or changing key lights against their own references. Record the chosen frames, colour space, gains, any fitted matrix and visible limitations in the checkpoint notes.
