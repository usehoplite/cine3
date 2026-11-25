---
name: colour
description: Use when the opening frames of a clip show a Calibrite ColorChecker Passport Video or Video 2, or when asked to calibrate against one. Set white balance and check colour accuracy in linear light in Blender before applying a look.
---

# Colour (white balance + colour accuracy, realism first)

## The job

1. Find the **white balance card** moment (first 2-5 seconds) and the **colour target**
   moment (held separately right after).
2. From the white balance moment: measure a neutral patch in linear light and set gains so the
   scene's key light renders neutral.
3. From the colour moment: measure the 24-patch Classic target against official reference
   values and, only if it genuinely improves accuracy, apply a small white-preserving 3x3
   colour matrix.
4. Hand a **realistic, accurate baseline** to natural-skin-tones and the look skill.

This skill never decides mood. Everything stylistic belongs to the look skill and is applied
on top of this baseline.

## The Passport (specs)

**ColorChecker Passport Video 2 (CCPPV2), current model**
- 4 targets, **52 patches** total: Classic 24-patch target, Video colour target, 3-step
  greyscale, and a white balance card.
- **Target size: 109 x 63.5 mm. Case: 125 x 90 mm.** Humidity 85% or less, non-condensing.
- **Classic 24:** the 24-patch ColorChecker layout; the target Calibrite uses for camera
  profiles and that grading software can colour-match to.
- **Video colour target:** chromatic chips laid out to align with vectorscope axes, plus skin
  tones from light to dark, for in-camera or post scopes.
- **3-step greyscale:** white, "40 IRE" grey, and high-gloss black (a black trap when held
  without reflections).
- **White balance card:** spectrally neutral, to eliminate colour casts.

**ColorChecker Passport Video (original, discontinued)**
- Video colour target, white balance target, greyscale target (with high-gloss black) and a
  focus target. **No Classic 24**, so the matrix step isn't available; use the vectorscope
  checks instead.

On a Passport Video, a Classic 24 grid identifies the Video 2. If only a shared target is
visible, record the model as unconfirmed and use the procedure for the visible target.

**Size matters.** The whole target is only about 11 x 6 cm, so each patch is roughly 1.5 cm.
Calibrite says to get closer than you'd expect with a Passport. For reliable readings each
patch should be at least ~40 px wide in the recording (ideally 100+ px). A target filling
about a third of a UHD frame's width gives patches well over 100 px.

## What Calibrite and other chart makers say (the realism rules)

- The white balance card is spectrally neutral: it reflects evenly across the spectrum, so it
  stays a true neutral under different light types. Paper or shirts are poor substitutes
  (optical brighteners, pigments, clipping).
- **Shoot it in the same light as the subject** (Calibrite calls this the rule that matters
  most): same location, same light source, same angle of incidence.
- **Hold it flat**, parallel to the sensor. Angles add glare to some patches and shadow to
  others; glared patches read as overexposed and can't be used. Reposition the card or light.
- **One reference per lighting setup, per lens.** Change either and shoot the card again.
- **Replace charts every 2-4 years** depending on light exposure; a faded chart gives false
  confidence. Keep the Passport closed when not in use.
- Measurement labs want illumination across a chart even to about **±5%**.

## How this skill sits with the others

```
Camera input and optional chroma cleanup
  → camera transform to Linear Rec.709
  → Convert Color Space (Linear Rec.709 to ACEScg)
  → WB_Card, optional Colour_Matrix, optional Adaptation
  → Convert Color Space (ACEScg to Linear Rec.709)
  → exposure, shot match, minimal isolated corrections
  → look, framing and grain
  → view and final skin check
```

The chart scripts calculate gains and matrix coefficients in ACEScg. Bracket the calibration group with Blender's Convert Color Space nodes when the compositor works in Linear Rec.709. Measure raw pixel values at the output of the first conversion. For a numeric probe use a float EXR that stores the ACEScg channel values directly. Use Blender's stock OCIO to convert the resulting calibrated RGB back to the shot's working space. [Camera inputs and working space](../blender-grading/SKILL.md)

**Precedence and cooperation**
- This skill owns physical neutrality and colour accuracy of the baseline, in linear light.
- natural-skin-tones Pass 1 only trims exposure and tiny residuals; it doesn't re-do WB.
- The look skill owns intentional colour. Marty Supreme’s tungsten warmth and Artificial’s "85" warmth are added on top of this baseline. Never bake style into these nodes; never "correct away" colour the look
  adds on purpose.
- Motivated secondary sources stay true: with the card under the key light, windows, practicals
  and spill keep their real relative colour. That is realism.

| Look skill | Baseline this skill hands over |
|---|---|
| artificial-look-blender | Neutral, accurate key; look adds warmth |
| marty-supreme-look-blender | Neutral on the tungsten key; windows stay blue; look adds pushed-film colour |
| you-can-see-everything-look-blender | Neutral or partially adapted; look stays minimal |
| none | Neutral, accurate, adaptation as judged |

## Step 1: Find both card moments

Expected order at the start of each scene: **white balance card for 2-5 s**, then the **colour
targets held separately**.

1. Scan the source clip directly. For measurement, preserve the camera encoding and bit depth
   when extracting frames. Run the commands below from the initialized project with Cine3's
   shell activated so `python` resolves to its NumPy and OpenImageIO environment.
2. Scan the first ~15 seconds (to cover both moments):
   `python .agents/skills/colour/scripts/wb_card_probe.py scan CLIP.MP4 --seconds 15 --step 4 --out progress/card-scan`
   Add `--tail` to also check the end of the clip.
3. View `progress/card-scan/contact_sheet.jpg` and use `frames.json` in the same directory
   to locate the source moments. Use the previews for detection only. Identify:
   - **WB moment:** the large plain white card (and/or the 3-step greyscale).
   - **Colour moment:** the Classic 24 grid and/or the video colour target.
4. For each moment, choose the **steadiest stretch** (0.5-2 s) where the target is flat, still,
   sharp, unclipped and glare-free. Skip frames where it's being raised, tilted or swapped.
5. Record per clip: version, WB frame range, colour frame range, which patches are usable.

**If something's missing:** check the tail and other clips in the same scene and lighting setup;
reuse a reading only for the same light, camera and lens, and say so. With no WB card, fall back
to a trusted real neutral (matte white wall, grey concrete) at lower confidence, or ask. With no
colour target, skip the matrix. Never invent a reading.

## Step 2: White balance (from the WB moment)

**Patch priority:** (1) the greyscale's middle grey (least clipping risk), (2) the white
balance card (large area, best averaging) if not clipped. They should agree within ~1-2% in
R/G and B/G; if not, suspect glare, clipping, flare or a contaminated card. The "40 IRE" label
refers to Rec.709 monitoring; don't use it as an S-Log3 level target.

**Quick check with the script** (detection, quality, cross-check):
```
python .agents/skills/colour/scripts/wb_card_probe.py measure wb_frames/*.tif --rect X Y W H --patch passport-grey
python .agents/skills/colour/scripts/wb_card_probe.py measure wb_frames/*.tif --rect X Y W H --patch white
```
This cross-check assumes Sony S-Log3 / S-Gamut3.Cine. Pass `--legal` only when the stored
samples compress the log signal into nominal video range (10-bit codes 64–940). For other camera
encodings, use the matching input transform and measure the ACEScg output in Blender.
The probe reports gains and warns about clipping, uneven light or glare (>5%), drift across
frames and very dark patches. Also inspect the original recording for a flat-topped patch:
a sensor channel can clip below the file's maximum code value.

**Measure and apply in Blender (linear ACEScg):**
1. Name the Linear Rec.709 → ACEScg conversion `To ACEScg`. Connect a Multiply-mode Mix Color node named `WB_Card` immediately after it. Its factor is 1 and the initial RGB multipliers are (1, 1, 1).
2. Probe a grey rectangle on each steady frame with the [Blender inspection helper](../blender-inspection/SKILL.md). Supply the checkpoint, actual frame and crop. The RGB `mean_off` fields measure the uncorrected ACEScg samples and `mean_on` measures the applied gains. Average over the steady frame range.
   ```sh
   python .agents/skills/blender-inspection/scripts/compare_node.py progress/shot-v001.blend WB_Card 81 progress/card-f81 --crop 320 180 64 64
   ```
3. Gains: gR = G/R, gG = 1, gB = G/B. Keep brightness with ACEScg luminance weights
   (0.2722, 0.6741, 0.0537):
   k = (0.2722R + 0.6741G + 0.0537B) / (0.2722R·gR + 0.6741G + 0.0537B·gB)
   Final gains = (gR·k, k, gB·k) → set these RGB multipliers on a Mix Color node in Multiply mode, factor 1, named WB_Card.
4. Re-sample after the node: R, G, B within ~1%.

## Step 3: Colour accuracy (from the colour moment)

### Option A: Classic 24 matrix (Passport Video 2)
1. Save float EXRs from the WB_Card output on the steady colour frames, before any subsequent nodes. The inspection probe above writes `on.exr` with the native, white-balanced ACEScg channel values. Use these files as inputs to the fit. Record the stored primaries with the measurements.
2. Get the official Classic 24 reference file for your chart's formulation. Export its
   D50 CIELAB values to a CSV with the header `patch,L,a,b` and patch numbers 1–24
   (row 1 dark skin to bluish green, row 4 white to black). If you cannot verify the
   reference, skip the matrix. [Manufacturer reference files](https://www.xrite.com/en/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts)
3. Find the pixel centres of patches 1 (dark skin), 6 (bluish green), 19 (white) and 24 (black)
   in the exported frame, measured from the top left, and run:
   ```
   python .agents/skills/colour/scripts/chart_fit.py colour_frames/*.exr \
     --corners X1 Y1 X6 Y6 X19 Y19 X24 Y24 --ref classic24_ref.csv
   ```
   It samples each patch centre, normalises exposure on the middle greys and fits a
   **white-preserving** 3x3 matrix (rows sum to 1, so neutrals stay neutral after WB).
   The two skin patches are held out of the fit. The report gives CIEDE2000 before
   and after for all patches, the neutral row and both skin patches. The exposure
   scale is for comparing chart readings with the reference.
4. **Accept the matrix only if** the report sets `accepted` to true, mean dE2000 clearly drops, the neutrals stay low, the skin patches
   improve or hold, and no warnings fire. Otherwise don't apply it.
5. In a Blender node group named Colour_Matrix, use Separate Color (RGB), three Math Multiply operations per output row and Math Add to sum each row. Feed the three results and the input alpha into Combine Color. Place the group after WB_Card while the RGB values are ACEScg. To evaluate partial strength, rerun the fit with `--strength` between 0.5 and 0.8 and apply the reported matrix once. Compare the resulting patch EXR with the predicted values.

Guidance for dE2000: under about 2 is very close; 2-4 is good for video; consistently above 4
after fitting means a light-quality, glare or reading problem. Flag it rather than forcing it.

### Option B: Video colour target (both versions)
Use for checks, not for fitting:
- Chromatic chips should point along their vectorscope directions after WB (check with pickers
  or an external scope).
- Skin chips should sit near the skin-tone line (hand off to natural-skin-tones).
- Greys stay neutral from light to dark.

## Step 4: Adaptation (realism, not style)

The neutral card is the physical truth of the light, but perception doesn't always adapt fully:
a very warm candle-lit room still feels warm; deep dusk still feels blue.
- **Default: full neutral** (100%) for daylight, overcast and normal interiors.
- **Partial** (e.g. 70-90%) only for extreme sources (firelight, sunset, deep dusk) when the
  user wants it to feel as it did in the room. Build as a Mix Color node in Multiply mode named Adaptation after the matrix with
  multiply = (1/gain)^(1 - a) per channel, where a is the adaptation amount.
- Record the amount. When unsure, use full neutral and let the look decide warmth.

## Step 5: Apply across the scene

- Share WB_Card, Colour_Matrix and Adaptation (or a shared per-setup node group) across every clip in
  the same lighting setup.
- Multi-camera: separate readings per camera; never reuse one camera's gains or matrix on
  another.
- Light changing during a take: check neutrals over time; animate WB gains with small, smooth
  keyframes only toward a measured reference. Don't animate the matrix.

## Danger zones (be extremely careful)

1. **Measuring previews.** JPEGs, proxies or anything with a LUT give wrong values.
2. **WB or matrix in log/display space.** Both only work correctly in linear (ACEScg), in this
   order: WB_Card, then Colour_Matrix.
3. **Clipped white card or white patch.** Prefer the grey patch; the script warns.
4. **Glare and tilt on a handheld Passport.** Use frames where it's flat and even.
5. **Card in the wrong light** (shade vs sun, a different lamp, a different position).
6. **Colour bounce** onto the card from nearby surfaces where the subject isn't.
7. **Patches too small** (under ~40 px): noise dominates. Hold it closer next time.
8. **Motion frames** in the average (raising, tilting, swapping targets).
9. **Wrong reference data** (wrong formulation, wrong order, wrong illuminant). Worse than no
   matrix.
10. **Over-fitting.** Large or negative matrix coefficients amplify noise (especially FX3 chroma
    noise) and can wreck colours that weren't on the chart. Reject them; use partial strength.
11. **Low-quality light (low CRI/TLCI LEDs, fluorescents).** A spiky spectrum causes metameric
    errors a 3x3 matrix can't fix. Flag it; hand skin to natural-skin-tones; don't distort the
    matrix chasing it.
12. **Mixed lighting.** The card only measures the light hitting it; other sources keep their
    real colour.
13. **Confusing a look's cast with an error,** or baking style into the gains or matrix.
14. **Reusing readings after light, lens or camera change.**
15. **Faded or dirty Passport** (2-4 year replacement window). Ask about age if readings look odd.
16. **Uncalibrated monitor.** Trust the numbers first, then confirm on a calibrated display.

## QC checklist (per scene)
- [ ] Both moments found (or fallbacks documented); Passport version identified.
- [ ] WB from untouched data; grey patch primary, white card agrees; no clipping, glare,
      uneven light (>5%) or drift.
- [ ] WB_Card applied in linear ACEScg; grey neutral within ~1% afterwards.
- [ ] Matrix (if used) improves mean dE2000, keeps neutrals and skin good, no warnings;
      applied after WB_Card, in linear.
- [ ] Video target checks pass: chips on their vectorscope directions, skin chips near the
      skin line, greys neutral.
- [ ] Adaptation recorded (default full neutral).
- [ ] Same nodes on every clip of the setup; separate readings per camera.
- [ ] Secondary sources keep real colour; look-skill casts untouched.
- [ ] natural-skin-tones passes after; light-quality issues flagged, not hidden.

## Scripts
- `scripts/wb_card_probe.py`: `scan` (contact sheet of the clip start/end for finding both
  moments) and `measure` (WB patch reading, gains and quality warnings on untouched S-Log3).
- `scripts/chart_fit.py`: Classic 24 measurement on linear ACEScg frames, white-preserving
  3x3 matrix fit, CIEDE2000 before/after and over-fit warnings. Needs official reference CSV.
