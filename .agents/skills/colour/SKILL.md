---
name: colour
description: Realism-first white balance, colour accuracy AND natural skin tones for video, built entirely from Blender compositor nodes (Blender 5.2 LTS or newer), using a Calibrite ColorChecker Passport (Video 2 or original Video). The user holds the white balance side for 2-5 seconds at the start of a scene, then the colour targets separately. Skin is handled in the truthful, film-like spirit of Christopher Nolan's photochemically timed films. Use whenever footage needs white balance, colour accuracy or skin work, and ALWAYS first, before any look skill (you-can-see-everything-look, artificial-look). Also defines the shared Blender project setup every look skill relies on.
---

# Colour (white balance, colour accuracy and skin, realism first, in Blender nodes)

The light on the person and the intent of the scene take priority over the suggested targets below. A face turning from a window towards a lamp may look right at two quite different balances. [Grading judgement field guide](references/grading-judgement.md)

## The result we're chasing

When this is right, nobody notices it. White reads as white under the key light, grey reads
as grey from highlight to shadow, skin looks like the person in the room, and a blue window
next to a tungsten lamp stays blue because that's what was there. The look is only as good
as the truth underneath it. Judge the result by asking:
- Would someone who was on set say "yes, that's what it looked like"?
- Do the greys stay neutral from bright to dark, with no colour creeping into the shadows?
- Does skin look alive and real before any look is applied?
- Can a look now be pushed hard without anything breaking?

This skill never sets mood. The look skill does that, on top of this baseline.

## Shared Blender setup (every skill uses this)

**Version: Blender 5.2 LTS or newer.** 5.0 added the ACEScg working space, the Convert
Colorspace node and Linear/Perceptual colour pickers, and replaced the Composite node with a
Group Output node. 5.2 added built-in input colour spaces for Sony cameras (and Apple, ARRI,
Blackmagic, Canon) and Min/Max outputs on the Levels node. Compositor texture nodes (Noise,
White Noise and others) have been available since 4.5.

Render Properties > Color Management:
- **Working Space: ACEScg.** Set it at the start of the project, before building anything.
  In a fresh Blender 5.2 scene, call
  `bpy.ops.wm.set_working_color_space(working_space="ACEScg", convert_colors=False)`
  and read back `bpy.data.colorspace.working_space`. For an existing grade, check its
  current space before changing how its colours are interpreted.
- **Display: Rec.1886** for Rec.709 video delivery.
- **View: Standard. Look: None. Exposure 0, Gamma 1, Curves off.** AgX, Filmic and the ACES
  views apply their own tone curve on top of the grade.
- Don't add a **Convert to Display** node as well; that applies a display transform twice.

**Footage.** Identify the recording gamma, primaries, Y′CbCr matrix and range for each camera.
For Sony XAVC, run this from the activated scratch shell. The same command accepts a matching
Sony XML sidecar in place of the MP4.

```sh
python .cine3/camera_metadata.py "../raws/clip.MP4"
```

`CaptureGammaEquation` and `CaptureColorPrimaries` describe the camera input to OCIO.
`CodingEquations` describes the Y′CbCr matrix. A clip can record S-Log3 / S-Gamut3.Cine
with a Rec.709 matrix. Check range separately. Empty lists mean the field or record was
absent. Where values are missing or disagree, check the camera settings or a known
reference and record the evidence in `progress/status.md`. [Verify the camera decode](references/camera-decode.md)

- Use a verified movie decode or load **16-bit TIFF or half-float EXR sequences** containing
  the original camera RGB encoding into an **Image** node set to Image Sequence.
- Assign the verified input space. For S-Log3 / S-Gamut3.Cine, select the matching Sony
  space from the active OCIO config. Blender then converts that input to the working space.
- **S-Log3 levels check (once per batch):** record a few frames with the lens cap on. In a test
  branch, set a copy of the Image node's colour space to **Non-Color** and read the cap frame
  with a **Levels** node (Mean). Sony's S-Log3 black sits at 10-bit code 95, i.e. ≈ 0.093. If you
  read ≈ 0.035 instead, the transcode expanded video range to full range and every value is
  off; redo the transcode or correct the range before going further.

Grading space: **Convert Colorspace** ACEScg → **ACEScct** for balance, curves and looks;
ACEScct → ACEScg before Glare, Blur, halation and grain.

Scopes: Image Editor showing the Viewer, sidebar > **Scopes**: Histogram, Waveform (Luma,
Parade, RGB, YCbCr), Vectorscope, Sample Line. Turn on **Full Sample** in Scope Samples or the
scopes only read part of the image.

Colour pickers: Blender 5.x pickers have a **Linear/Perceptual** toggle. Every colour value in
these skills is entered in **Linear**.

Highlight rule: with the Standard view, linear values above 1.0 clip at the display. Linear 1.0
is ACEScct (log2(1) + 9.72) / 17.52 ≈ **0.555**. Every look must roll highlights off below that.

Build every stage as a **node group**; mark reusable groups as assets.

## The master node tree

    Image (S-Log3 sequence → ACEScg)
      → [WB_GAINS]                         Part A
      → [COLOUR_CHECK]                     Part A
      → [ADAPTATION]                       Part A, optional
      → Convert Colorspace ACEScg → ACEScct
      → [SKIN_PASS_1] → [SKIN_PASS_2]      Part B
      → [LOOK]                             look skill (ends with ACEScct → ACEScg)
      → [SKIN_CHECK]                       Part B (Viewer + scopes)
      → Transform / Crop                   framing
      → [GRAIN]                            look skill, last
      → Group Output (and File Output if writing files)

## The Passport

**ColorChecker Passport Video 2 (CCPPV2):** 4 targets, 52 patches: Classic 24, Video colour
target, 3-step greyscale (white, "40 IRE" grey, high-gloss black) and a white balance card.
Target 109 × 63.5 mm; case 125 × 90 mm. **Original Passport Video:** video colour target,
white balance card, greyscale target, focus target; no Classic 24.

Each patch is about 1.5 cm, so hold the Passport close: every patch you measure should be at
least ~40 px across in the recording, ideally 100 px or more.

Calibrite's rules: same light as the subject (same position, source, angle), held flat to the
sensor, no glare, one reading per lighting setup and lens. Replace charts every 2-4 years
depending on light exposure; keep the Passport closed when not in use. Measurement labs want
illumination even across a chart to about ±5%.

# PART A: WHITE BALANCE AND COLOUR ACCURACY

## Step 1: Find both card moments

Expected order: **white balance card for 2-5 s**, then the **colour targets** held separately.
1. Scrub the first ~15 seconds of each clip in the Image Editor or Movie Clip Editor.
2. For each moment, pick the steadiest frame range (0.5-2 s): flat, still, sharp, unclipped,
   no glare. Skip frames where the card is rising, tilting or being swapped.
3. Missing card: check the end of the clip and other clips in the same lighting setup. Reuse a
   reading only for the same light, camera and lens. With no card at all, fall back to a
   matte real neutral (grey concrete, matte white wall) at lower confidence, or ask. Never
   invent a reading.

## Step 2: WB_GAINS (node group, measured and applied with nodes)

**Measuring branch (automatic):**
1. A second **Image** node holding a still frame from the steady card range (same colour space
   settings as the main Image node), so the measurement doesn't change as the timeline plays.
2. → **Crop** to the inside of the grey patch, leaving a margin from its edges (use a real
   crop, not Alpha Crop, so only patch pixels are measured).
3. → three **Levels** nodes set to **Red**, **Green** and **Blue**. Each gives **Mean**,
   **Standard Deviation**, **Min** and **Max** for that channel, in linear ACEScg.
4. Checks from the same nodes:
   - **Max** well below the clip level, otherwise use a different patch or frame.
   - **Standard Deviation** small relative to Mean (noise and unevenness). A large value means
     glare, uneven light, edge pixels in the crop or a moving card.
   - Repeat on a second card frame; the R/G and B/G ratios should agree within ~1-2%.
5. Patch priority: the greyscale **mid grey** first (least likely to clip); the **white card**
   as a cross-check if its Max shows it isn't clipped. The two should agree within ~1-2%.

**Gain maths (Math nodes, from the three Means R, G, B):**
- gR = G / R, gG = 1, gB = G / B
- keep brightness with the ACEScg luminance weights (0.2722, 0.6741, 0.0537):
  k = (0.2722R + 0.6741G + 0.0537B) / (0.2722·R·gR + 0.6741·G + 0.0537·B·gB)
- final gains = (gR·k, k, gB·k) → **Combine Color** (RGB)

**Applying branch:** main image → **Color Balance** in **Offset/Power/Slope** mode, with
Offset 0 and Power 1, and the final gains linked into **Slope**. With those settings the ASC-CDL
formula out = (in × slope + offset)^power is a pure per-channel multiply, which is what white
balance is. It must run here, in linear ACEScg, before the ACEScct conversion.

**Verify:** run the corrected card frame through the same Crop + Levels: R, G and B Means should
match within ~1%, and the card should sit at the centre of the Vectorscope.

**Reject the reading** if the patch clips, Standard Deviation is high, the card wasn't in the
subject's light, or the frames disagree.

## Step 3: COLOUR_CHECK (node group, from the colour target moment)

After WB_GAINS, with the Viewer and scopes:
1. Viewer branch: colour-target frame → WB_GAINS → **Crop** to the target → Viewer;
   Vectorscope and Waveform open, Full Sample on.
2. **Video colour target:** each chromatic chip points along its own vectorscope direction;
   skin chips sit in the skin band; greys sit at the centre.
3. **Classic 24 (Video 2):** the neutral row (white to black) reads neutral, measured the same
   way as Step 2 (Crop + Levels per patch), and stays centred on the vectorscope from bright to
   dark. The two skin patches (dark skin, light skin) sit in the skin band. The colour patches
   look like the chart in your hand under the same light.
4. Correct only what is clearly off, and only a little: a **Hue Correct** node (hue and
   saturation curves) with the group's **Factor** as strength. If a fix needs to be large, the
   problem is the light, the white balance reading or the exposure; go back.
5. Low-quality light (low CRI/TLCI LEDs, some fluorescents) can leave greys neutral while
   colours and skin still look wrong. Grading can't fully fix that; flag it and hand skin to
   Part B.

## Step 4: ADAPTATION (node group, optional)

The card gives the physical truth of the light, but people don't always fully adapt to it:
firelight still feels warm, deep dusk still feels blue.
- Default: full neutral (skip this group).
- For extreme sources only: a second **Color Balance** (Offset/Power/Slope, Offset 0, Power 1)
  with Slope = (1/gain)^(1 − a) per channel, computed with Math nodes from the WB gains, where
  a is the adaptation amount (0.7-0.9). The result is gain^a overall.
- Record the amount. When unsure, stay neutral and let the look decide warmth.

## How Part A works with the look skills

- Part A owns neutrality and accuracy, in linear, first.
- Part B only trims exposure and tiny residuals afterwards.
- The look owns all intentional colour and adds it on top. Never bake style into WB_GAINS or
  COLOUR_CHECK; never remove colour a look adds on purpose.
- Secondary sources keep their real colour relative to the key (windows, practicals, spill).

## Part A danger zones (be extremely careful)

1. **Earlier Blender.** On managed 4.5, inspect the Sony input spaces supplied by the
   project OCIO config. Check the active working space and the available Levels outputs.
2. **Video/full range mismatch** in the transcode; do the lens-cap Levels check.
3. **Wrong view transform** (AgX/Filmic/ACES) or a Convert to Display node on top of it.
4. **Wrong image colour space** on either Image node.
5. **White balance in log.** WB_GAINS belongs in linear ACEScg.
6. **Perceptual picker mode** for typed colour values.
7. **Scopes without Full Sample** giving partial readings.
8. **Crop including patch edges** or border pixels; watch Standard Deviation and Min/Max.
9. **Clipped white card**; use the grey patch.
10. **Glare, tilt or uneven light** over ~5% on the handheld Passport.
11. **Card in the wrong light** or catching colour bounce the subject didn't.
12. **Patches too small** (under ~40 px).
13. **Motion frames** used for measuring.
14. **Big Hue Correct moves** in COLOUR_CHECK hiding a light or WB problem.
15. **Reusing readings** after a light, lens or camera change; one reading per camera.
16. **Values above linear 1.0** clipping at the Standard view if no look rolls them off.

## Part A QC

- [ ] Blender 5.2+; Working Space ACEScg; Display Rec.1886; View Standard; Look None.
- [ ] Image colour space matches the recording gamma and gamut. For S-Log3, lens-cap
      black ≈ 0.093 in Non-Color.
- [ ] Both card moments found or fallbacks documented.
- [ ] WB from the grey patch with Levels; Max unclipped; Std Dev low; frames agree; white card
      agrees.
- [ ] After WB_GAINS: card R, G, B Means within ~1%; vectorscope centred.
- [ ] Colour target checks pass; any Hue Correct move small.
- [ ] Adaptation recorded; same groups on every clip of the setup.

# PART B: NATURAL SKIN TONES

## Skin: the result we're chasing

Faces that look like people, not like grading. In Nolan's films skin looks right because the
light, exposure and overall balance were right: they are timed photochemically with only red,
green and blue printer lights, with no skin isolation and no beauty pass, and the digital
versions are matched to that print. The goal:
- The same person looks like the same person in every shot of a scene.
- Skin responds to the real light: warmer by a lamp, cooler by a window at dusk.
- Texture stays: pores, freckles, flush, beard shadow, and the slight differences between
  forehead, cheeks, nose, neck and hands.
- Under any look, skin belongs to that world but never looks ill, orange, grey or plastic unless
  the look means it to.

Only the photochemical timing is documented about Nolan; the steps below translate that
philosophy into nodes. SKIN_PASS_1 and SKIN_PASS_2 run in ACEScct after Part A and before the
look; SKIN_CHECK runs after the look.

**Precedence:** the look decides the world; Part B decides whether skin is believable and
consistent inside it. If skin is wrong after the look, lower the look's strength or fix the
balance underneath; don't add a skin correction after the look that fights it.

| Look skill | What correct skin means there |
|---|---|
| artificial-look | warm, healthy, natural; never orange, never pink-beauty |
| you-can-see-everything-look | real and unflattering in a good way; true to the source light |
| none | truthful under the scene's light |

### Reading skin in Blender

Image Editor (Viewer) > Scopes, Full Sample on.
- **Vectorscope:** skin of every complexion clusters in a narrow band between the red and yellow
  directions. Complexions differ mostly in brightness and saturation, not hue. Put a **Crop**
  before the Viewer so only the face plots.
  - drifting toward yellow/green: sallow, sick, fluorescent cast
  - drifting toward magenta/red: flushed, sunburnt, LED cast
  - collapsed to the centre: grey, lifeless
  - stretched far out: orange, fake
- **Waveform (Parade):** lit side not clipped, shadow side not buried.
- **Numbers:** Crop to the lit cheek or forehead (no makeup, lips or speculars) → three
  **Levels** nodes (Red, Green, Blue) on the display-referred Viewer image. Under neutral
  light: R > G > B, with G roughly between them. G close to R = yellow/green; G close to B =
  magenta; B close to G = grey; R far above G = orange or red. These are relationships, not
  targets; never force a fixed level.

For a repeatable measurement from a rendered still, run
`python .cine3/patch_meter.py progress/frame.tif X Y WIDTH HEIGHT` on the same patch in
both versions. Add `--rec709-signal` for display-referred Rec.709 RGB samples to report
luma and chroma angle alongside the RGB statistics.

### SKIN_PASS_1 (node group, whole frame, printer-light thinking)

A **Color Balance** node in Offset/Power/Slope with tiny moves only.
1. Exposure for the face: under-exposed skin goes muddy and noisy, over-exposed skin goes pasty.
2. Small whole-frame RGB moves, like a timer's printer lights; check skin after each.
3. Part A already set neutral. If skin still feels off, it's usually exposure or a tiny
   residual, not a reason to isolate.
4. Respect the light: tungsten skin stays warm, window daylight neutral to cool.

Most shots need nothing more.

### SKIN_PASS_2 (node group, minimal isolation)

Only for mixed-light casts (fluorescent green, screen cyan, LED magenta, coloured bounce), one
person mismatched, or distracting blotchiness.

Mask, built from nodes:
- Qualifier: **Separate Color (HSV)** → hue, saturation and value ranges with **Map Range** or
  **Math (Greater Than / Less Than)** → **Math (Multiply)** to combine → **Blur** to soften.
- Restrict it with a **Mask** node (drawn and tracked to the face in the Movie Clip Editor) or an
  **Ellipse Mask** / **Box Mask**, multiplied with the qualifier.
Correction: **Hue Correct** or **Color Balance** with that mask in its **Factor**, moving the cast
back toward the skin band. Never squeeze all skin into one hue. Keep moves small; if they're large,
go back to Part A or SKIN_PASS_1.

### SKIN_CHECK (after the look)

- Re-check the vectorscope and Levels numbers for every face against the table above.
- Wrong? Lower the look's Strength input or adjust the balance before the look. A post-look skin
  fix is a last resort and must be gentle.
- Compare every shot of a scene side by side (Render Slots in the Image Editor).

### Every complexion

- The same hue band applies to everyone: darker skin isn't "more orange" and lighter skin isn't
  "more pink".
- **Darker skin:** don't let it go grey or ashy through desaturation or crushed shadows; keep the
  highlights, sheen and red, gold or blue undertones that give it shape. If a scene buries a face,
  lift only the face with a soft, tracked mask.
- **Lighter skin:** avoid magenta, pasty clipped highlights and fake-tan warmth.
- **Several people:** each right relative to the shared light; never homogenise them.

### Texture

No smoothing, no glow on faces, no sharpening. Denoise only for noise, checking faces at 200%.
Grain from a look sits on skin naturally unless the look places it deliberately.

### Skin danger zones (be extremely careful)

1. Isolating skin to fix what's really a white-balance problem.
2. Collapsing skin to one hue (tight qualifier + strong hue move = mask-like faces).
3. Hard mask edges: halos, chatter in motion, hair catching the fix. Blur masks; play in motion.
4. The qualifier catching wood, brick, sand or warm walls; restrict with tracked masks.
5. A post-look skin fix undoing the look's intended skin colour.
6. Orange skin from stacked warmth in a look; lower the look, not the skin.
7. Grey or ashy darker skin.
8. Pink lighter skin from over-correcting green.
9. Inconsistency across a scene; check side by side.
10. Wrong view transform or picker mode skewing everything.
11. Plastic skin from denoise or smoothing.
12. Correcting away real flush the performance needs.
13. Clipped foreheads and noses: they can't be restored, only softened.
14. Neutralising sunset or tungsten skin into daylight.

### Skin QC

- [ ] Part A done first; SKIN_PASS_1 only small whole-frame moves.
- [ ] Faces sit in the skin band on the vectorscope; Levels numbers R > G > B with G between.
- [ ] Masked fixes small, soft, tracked and checked in motion.
- [ ] Skin matches the look's intent; the same person matches across shots.
- [ ] Every complexion rich and correct; texture intact.
