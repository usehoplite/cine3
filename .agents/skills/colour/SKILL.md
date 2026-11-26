---
name: colour
description: Realism-first white balance, colour accuracy AND natural skin tones for video, built entirely from Blender compositor nodes, using a Calibrite ColorChecker Passport (Video 2 or original Video). The user holds the white balance side for 2-5 seconds at the start of a scene, then the colour targets separately. Skin is handled in the truthful, film-like spirit of Christopher Nolan's photochemically timed films. Use whenever footage needs white balance, colour accuracy or skin work, and ALWAYS first, before any look skill (you-can-see-everything-look, artificial-look). Also defines the shared Blender project setup every look skill relies on.
---

# Colour (white balance, colour accuracy and skin, realism first, in Blender nodes)

## The result we're chasing

When this is right, nobody notices it. White reads as white under the key light, grey reads
as grey from highlight to shadow, skin looks like the person in the room, and a blue window
next to a tungsten lamp stays blue because that's what was there. Colourists describe this
baseline as "getting to neutral before getting creative": the look is only as good as the
truth underneath it. Judge the result by asking:
- Would someone who was on set say "yes, that's what it looked like"?
- Do the greys stay neutral from bright to dark, with no colour creeping into the shadows?
- Does skin look alive and real before any look is applied?
- Can a look now be pushed hard without anything breaking?

This skill never sets mood. The look skill does that, on top of this baseline.

## Shared Blender setup (every skill uses this)

Blender 5.x (5.0 added ACEScg working space and ACES workflows; compositor texture and vector
math nodes arrived in 4.5).

Render Properties > Color Management:
- **Working Space: ACEScg.** Choose it at the start of the project.
- **Display: Rec.1886** for Rec.709 video delivery (sRGB only for web stills).
- **View: Standard. Look: None. Exposure 0, Gamma 1, Curves off.** AgX, Filmic or ACES 2.0
  views add their own tone curve on top of the grade; don't use them for this pipeline.

Footage:
- Transcode camera files to **16-bit TIFF or half-float EXR image sequences** (S-Log3 untouched)
  and load with an **Image** node set to Image Sequence. Image sequences are frame-accurate and
  float; avoid relying on direct long-GOP movie decoding.
- Set the image's colour space to **Sony S-Log3 / S-Gamut3.Cine** (Blender's built-in config
  includes camera colour spaces in recent 5.x builds; if your build lacks it, use a custom OCIO
  config that has it). Blender then converts into ACEScg.

Grading space: use **Convert Colorspace** nodes ACEScg → **ACEScct** for curves, balance and
looks, and ACEScct → ACEScg before blur, glare, halation and grain.

Scopes: Image Editor showing the Viewer node, sidebar (N) > Scopes: **Waveform, Vectorscope,
Histogram, Sample Line**. Click-drag in the image to sample values.

Colour picker: Blender 5.x pickers have a **Linear/Perceptual** toggle. Every numeric gain or
colour entered in these skills is **Linear**.

Highlight rule: with the Standard view, linear values above 1.0 clip at the display. Every look
must roll highlights off below ACEScct ≈ 0.554 (linear 1.0) before output.

Make every stage a **node group** and mark reusable ones as assets.

## The master node tree

    Image (S-Log3 sequence → ACEScg)
      → [CHROMA_CLEAN]     optional, from fx3-chroma-noise if installed
      → [WB_GAINS]         this skill
      → [COLOUR_CHECK]     this skill (Passport colour targets)
      → [ADAPTATION]       this skill (optional)
      → Convert Colorspace ACEScg → ACEScct
      → [SKIN_PASS_1] → [SKIN_PASS_2]    this skill (Part B)
      → [LOOK]             look skill (ends by converting back to ACEScg)
      → [SKIN_CHECK]       this skill (Part B, viewer + scopes)
      → Transform / Crop   framing
      → [GRAIN]            look skill, last
      → Group Output / File Output

## The Passport

**Video 2 (CCPPV2):** 4 targets, 52 patches: Classic 24, Video colour target, 3-step greyscale
(white, "40 IRE" grey, glossy black) and a white balance card. Target 109 × 63.5 mm, case
125 × 90 mm. **Original Passport Video:** video target, white balance card, greyscale, focus
target, no Classic 24 (use the video target checks only).

The target is small: each patch should be at least ~40 px wide in the recording, ideally 100+.
Calibrite's own rules: same light as the subject, held flat to the sensor, no glare, one
reading per lighting setup and lens, replace charts every 2-4 years. Labs want light even
across the chart to about ±5%.

# PART A: WHITE BALANCE AND COLOUR ACCURACY

## Step 1: Find both card moments

Expected order: **white balance card 2-5 s**, then **colour targets** held separately.
1. Scrub the first ~15 seconds in Blender's Image Editor or Movie Clip Editor.
2. Mark the steadiest 0.5-2 s of each moment: flat, still, sharp, unclipped, glare-free.
3. Missing card: check the tail and other clips in the same lighting setup; reuse only for the
   same light, camera and lens. No card at all: fall back to a matte real neutral at lower
   confidence, or ask. Never invent a reading.

## Step 2: WB_GAINS (node group)

Measuring with nodes:
1. Image (card frame) → **Crop** to the inside of the grey patch (stay away from edges) →
   **Scale** (Absolute, 8 × 8 or smaller) → Viewer. Downscaling averages the patch. Sample the
   result; cross-check with several direct samples on different card frames.
2. Patch priority: greyscale mid grey first; the white card as cross-check if unclipped. R/G and
   B/G should agree within ~1-2%.

Gains (Linear):
- gR = G/R, gG = 1, gB = G/B
- keep brightness: k = (0.2722R + 0.6741G + 0.0537B) / (0.2722R·gR + 0.6741G + 0.0537B·gB)
- final = (gR·k, k, gB·k)

Group contents: **Mix (Color, Multiply, Factor 1)**, A = image, B = an RGB colour set to the
final gains in **Linear** picker mode. Expose the gains as group inputs. After the group, the grey
patch should read equal R, G, B within ~1%, and the vectorscope trace of the card should sit dead
centre.

Reject the reading if the patch clips, light across the card varies more than ~5%, there's
glare, the card wasn't in the subject's light, or values drift across the chosen frames.

## Step 3: COLOUR_CHECK (node group, from the colour target moment)

All checks are done with nodes, the Viewer and Blender's scopes, after WB_GAINS.

1. **Viewer branch:** Image (colour-target frame) → WB_GAINS → **Crop** to the target → Viewer.
   Open the Vectorscope and Waveform.
2. **Video colour target:** each chromatic chip should point along its own vectorscope direction,
   the skin chips should sit along the skin band, and the greys should sit in the centre.
3. **Classic 24 (Video 2):** the neutral row (white to black) must read neutral on samples and stay
   centred on the vectorscope from bright to dark. The two skin patches (dark skin, light skin) must
   sit in the skin band. Colour patches should look like the chart in your hand under the same light.
4. **Correct only what's clearly off, and only a little:** a **Hue Correct** node (hue and
   saturation curves) inside the group, with a Strength **Mix** against the input. Keep the moves
   small and global; if a fix needs to be large, the problem is the light, the white balance reading or
   the exposure, so go back.
5. If the light is low quality (cheap LEDs, fluorescents), greys can be neutral while colours and skin
   still look wrong. That can't be fully fixed in grading; flag it and hand skin to Part B.

## Step 4: ADAPTATION (node group, optional)

The card gives the physical truth, but people don't always fully adapt: firelight still feels
warm, deep dusk still feels blue. Default is full neutral (skip the group). For extreme sources,
**Mix (Multiply)** by (1/gain)^(1 − a) per channel, a = 0.7-0.9. Record the value. When unsure,
stay neutral and let the look decide warmth.

## How it works with the other skills

- This skill owns neutrality and accuracy, in linear, first.
- The skin passes (Part B) only trim exposure and tiny residuals afterwards.
- The look owns all intentional colour and adds it on top. Never bake style into WB_GAINS or
  COLOUR_CHECK; never let this skill remove colour a look adds on purpose.
- Secondary sources keep their real colour relative to the key.

## Colour danger zones (be extremely careful)

1. **Wrong picker mode.** Gains entered in Perceptual instead of Linear are wrong.
2. **Wrong view transform.** AgX/Filmic/ACES views add contrast and colour on top of everything.
3. **Wrong image colour space** on the Image node; check first on every sequence.
4. **WB in log.** WB_GAINS belongs in linear ACEScg, before the ACEScct conversion.
5. **Measuring previews or proxies.**
6. **Clipped white card**; use the grey patch.
7. **Glare or tilt** on the handheld Passport; uneven light over ~5%.
8. **Card in the wrong light** or with colour bounce the subject didn't get.
9. **Patches too small** (under ~40 px).
10. **Motion frames** in the measurement.
11. **Big COLOUR_CHECK moves**: large hue corrections hide light or WB problems and push FX3
    chroma noise around. Keep them small.
12. **Low-CRI LEDs/fluorescents**: colour errors grading can't fully fix. Flag and hand skin onward.
13. **Reusing readings** after light, lens or camera change; separate readings per camera.
14. **Values above 1.0 clipping** at the Standard view if no look rolls them off.

## Colour QC
- [ ] Working Space ACEScg; Display Rec.1886; View Standard; Look None.
- [ ] Image colour space S-Log3 / S-Gamut3.Cine.
- [ ] Both card moments found or fallbacks documented.
- [ ] WB from the grey patch, white card agrees; grey neutral within ~1%; vectorscope centred.
- [ ] Colour target checks pass: chips on their vectorscope directions, neutral row centred, skin
      patches in the skin band; any Hue Correct fix small.
- [ ] Adaptation recorded; same groups on every clip in the setup.
- [ ] Look-skill colour untouched; secondary sources keep real colour.

# PART B: NATURAL SKIN TONES

## Skin: the result we're chasing

Faces that look like people, not like grading. In Nolan's films skin looks right because the
light, exposure and overall balance were right: they're timed photochemically with only red,
green and blue printer lights, no skin isolation, no beauty pass, and the digital versions are
matched to that print. Colourists talk about skin as the thing audiences notice first and forgive
last. The goal:
- The same person looks like the same person in every shot of a scene.
- Skin responds to the real light: warmer by a lamp, cooler by a window at dusk.
- Texture stays: pores, freckles, flush, beard shadow, the slight differences between forehead,
  cheeks, nose, neck and hands.
- Under any look, skin belongs to that world but never looks ill, orange, grey or plastic unless
  the look means it to.

Only the photochemical timing is documented about Nolan; the steps below translate that
philosophy into nodes. SKIN_PASS_1 and SKIN_PASS_2 run in ACEScct after the colour groups and
before the look; SKIN_CHECK runs after the look.

**Precedence:** the look decides the world; this skill decides whether skin is believable and
consistent inside it. If skin is wrong after the look, lower the look's strength or fix the balance
underneath; don't add a skin correction after the look that fights it.

| Look skill | What correct skin means there |
|---|---|
| artificial-look | warm, healthy, natural; never orange, never pink-beauty |
| you-can-see-everything-look | real and unflattering in a good way; true to the source light |
| none | truthful under the scene's light |

### Reading skin in Blender

Image Editor (Viewer) > sidebar > Scopes.
- **Vectorscope:** skin of every complexion clusters in a narrow band between red and yellow
  (the classic "skin line" direction, roughly 10-11 o'clock on a standard vectorscope).
  Complexions differ mostly in **brightness and saturation, not hue**. Crop the viewer to the face
  (a Crop node before the Viewer) so only skin plots.
  - toward yellow/green: sallow, sick, fluorescent cast
  - toward magenta/red: flushed, sunburnt, cheap-LED cast
  - collapsed to centre: grey, lifeless
  - stretched far out: orange, fake
- **Waveform:** lit side not clipped, shadow side not buried.
- **Samples** (display values, lit cheek or forehead, avoiding makeup, lips, speculars):
  R > G > B, with G roughly between. G near R = yellow/green; G near B = magenta; B near G = grey;
  R far above G = orange or red. Relationships, not targets; never force a fixed level.

### SKIN_PASS_1 (node group, whole frame, printer-light thinking)

Contents: **Color Balance (Offset/Power/Slope)** with tiny moves only, plus an exposure Offset.
1. Exposure for the face: under-exposed skin goes muddy and noisy, over-exposed goes pasty.
2. Small whole-frame RGB moves like a timer's printer lights; check skin after each.
3. Part A already set neutral. If skin still feels off, it's usually exposure or a tiny
   residual, not a reason to isolate.
4. Respect the light: tungsten skin stays warm, window daylight neutral-cool.

Most shots need nothing more.

### SKIN_PASS_2 (node group, minimal isolation)

Only for: mixed-light casts (fluorescent green, screen cyan, LED magenta, coloured bounce), one
person mismatched, distracting blotchiness.

Mask building (node-based):
- Skin qualifier: **Separate Color (HSV)** → hue range with two **Math (Greater Than / Less
  Than)** or **Map Range** nodes → **Math (Multiply)** with saturation and value ranges → **Blur**
  (soften) → mask.
- Restrict with a **Mask** node (draw in the Movie Clip / Image editor, track it to the face) or
  **Ellipse/Box Mask** nodes, multiplied with the qualifier.
Correction: **Hue Correct** or **Color Balance** driven by that mask (Factor), moving the cast back
toward the skin direction. Never squeeze all skin into one hue. Small moves; if large, go back
to Part A or SKIN_PASS_1.

### SKIN_CHECK (viewer group + scopes, after the look)

- Re-check vectorscope and samples for every face against the look-intent table.
- Wrong? Lower the look's Strength input or adjust balance before the look. A post-look skin fix is
  a last resort, very gentle.
- Compare every shot of the scene side by side (several Viewer snapshots / Render Slots).

### Every complexion

- Same hue band for everyone: darker skin isn't "more orange", lighter skin isn't "more pink".
- **Darker skin:** don't let it go grey or ashy from desaturation or crushed shadows; keep the
  highlights, sheen and red, gold or blue undertones that give shape. Lift only the face with a soft,
  tracked mask if the scene buries it.
- **Lighter skin:** avoid magenta, pasty clipped highlights and fake-tan warmth.
- **Several people:** each right relative to the shared light; never homogenise.

### Texture

No smoothing, no glow on faces, no sharpening. Denoise only for noise (check faces at 200%). Grain
from a look should sit on skin naturally unless the look places it deliberately.

### Skin danger zones (be extremely careful)

1. Isolating skin to fix what's really a white-balance problem.
2. Collapsing skin to one hue (tight qualifier + strong hue move = mask-like faces).
3. Hard mask edges: halos, chatter in motion, hair catching the fix. Blur masks, play in motion.
4. Qualifier catching wood, brick, sand or warm walls; restrict with tracked masks.
5. A post-look skin fix undoing the look's intended skin colour.
6. Orange skin from stacked warmth in looks; lower the look, not skin.
7. Grey or ashy darker skin.
8. Pink lighter skin from over-correcting green.
9. Inconsistency across a scene; check side by side.
10. Wrong view transform or picker mode (see shared setup) skewing everything.
11. Plastic skin from denoise or smoothing.
12. Over-correcting real flush the performance needs.
13. Clipped foreheads and noses; can't be restored, only softened.
14. Neutralising sunset or tungsten skin to daylight.

### Skin QC
- [ ] Part A done first; SKIN_PASS_1 only small whole-frame moves.
- [ ] Faces sit in the skin band on the vectorscope; samples R > G > B, G between.
- [ ] Masked fixes small, soft, tracked, checked in motion.
- [ ] Skin matches the look's intent; same person matches across shots.
- [ ] Every complexion rich and correct; texture intact.
