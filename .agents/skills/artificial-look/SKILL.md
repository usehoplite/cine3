---
name: artificial-look
description: >-
  Post-only approximation of the look of Artificial (2026, dir. Luca Guadagnino, DP Malik Hassan Sayeed) using Fotufilm for stock simulation and Blender for shot adjustments, on digital footage (typically Sony FX3/FX6 S-Log3) not shot for it. Use whenever the user wants warm, vibrant 35mm film on a cold glass-and-white tech world: creamy whites, soft roll-off, healthy skin, lively colour, visible grain. Always run after the colour skill (which includes the skin passes).
---

# Artificial Look (Blender nodes, post only)

The shot and brief take priority over this recipe. If warmth makes the skin and the white office walls the same colour, the useful part of the reference may be the separation between them. [Grading judgement field guide](../colour/references/grading-judgement.md)

## The result we're chasing

Analog warmth colliding with digital perfection. Sayeed shot on 35mm, with lively, playful
camerawork against gleaming, precisely recreated Big Tech offices; critics called the style vibrant,
closer in tone to a teen comedy than a prestige drama. The tech world should gleam, but film makes
it human.

When it's right:
- White walls and glass read cream, never clinical blue and never dirty yellow.
- Highlights roll off softly; mids are rich; colour pops naturally.
- Skin is warm and alive.
- It looks shot on film, cleanly exposed, not distressed.

Ask: does the office feel expensive and slightly absurd? Would you guess it was shot on film?

## What's known
Documented: 35mm, Sayeed, playful camera, vibrant style. On After the Hunt Sayeed used Kodak 200T/500T
and 85 filters rather than correcting in the DI; not confirmed for Artificial. Grade not published:
everything below is an approximation.

## What post can't fake
Clipped whites (only softened), real film optics, playful camera moves (only suggested with gentle
reframes). Report limits.

## Setup
Use the colour skill for camera interpretation and balance. Use Fotufilm for the stock, print response, grain and halation. Match its input encoding to the balanced plate. The Blender controls below describe adjustments for matching the reference. Bypass stages that Fotufilm already supplies.

## LOOK node group: ARTIFICIAL_LOOK (ACEScct in, ACEScg out)
Exposed inputs: Strength, Warmth, Vibrance, Halation. All numbers below are starting points
(approximations), not the film's settings.
1. **Color Balance** (Offset/Power/Slope), Offset only, in ACEScct: red about +0.005 to +0.015,
   blue about −0.005 to −0.015, green 0 (the "85 filter" warmth). Measure the result on a white
   wall: Crop → three **Levels** nodes on the display-referred Viewer image. Cream means R slightly
   above G and B a little below G (roughly R/G 1.01-1.04, B/G 0.90-0.96); if B/G drops further the
   white is going yellow.
2. **Hue Correct:** lower saturation and pull hue on cyan (screens, LED strips); leave greens and
   accent reds lively.
3. **RGB Curves** (combined): soft toe, rich mids, long shoulder landing the brightest wanted
   highlight below ACEScct ≈ 0.555 (linear 1.0).
4. Vibrance: **RGB to BW** (luminance) → **Color Ramp** (white through the mids, falling to black in
   the highlights) → Factor of a **Hue/Saturation/Value** node with Saturation 1.1-1.2. Mids gain
   colour, highlights stay clean.
5. **Mix Color** (Mix) between group input and result, Factor = Strength.
6. **Convert Colorspace** ACEScct → ACEScg.
7. Halation, in linear: **Glare** node, type **Bloom**, Threshold about 0.8-1.2 (only windows,
   practicals and the brightest edges), some Smoothness, **Tint** red-orange, Saturation up,
   **Strength** 0.1-0.25. Use its Image output (glare already added). Check the **Highlights**
   output to see exactly what is glowing.

## GRAIN: ARTIFICIAL_GRAIN (last)
Added last, after cropping, at output resolution:
1. **Convert Colorspace** ACEScg → ACEScct (grain added in log looks even from shadows to
   highlights; added in linear it swamps the shadows).
2. **Image Coordinates** (Pixel) → **White Noise Texture** (4D, W from **Scene Time** Frame, or a
   #frame driver) → **Blur** (Gaussian, about 1 px at UHD, for 35mm-sized grain rather than pixel
   noise) → **Map Range** to about ±0.01-0.02.
3. Weight it: **RGB to BW** → **Color Ramp** (more in shadows and mids, less in highlights) →
   **Math (Multiply)** with the grain.
4. **Mix Color** (Add) onto the image → **Convert Colorspace** ACEScct → ACEScg.

Optional playful reframes: **Transform** with eased keyframes, before grain. Delivering HD from UHD
leaves room up to about 200%; delivering UHD, every punch-in softens the image, so keep it small.
Framing: **Crop** to 1.85:1 (UHD 3840 × 2076, HD 1920 × 1038). 1.85:1 is an approximation; the
film's ratio isn't confirmed.

## Danger zones
1. Cream turning yellow; toggle Warmth often and check the white-wall Levels ratios.
2. Cyan screens tinting faces; fix in Hue Correct or SKIN_PASS_2.
3. Orange skin from stacked warmth; lower the look.
4. Banding on white walls; float sources, grain to dither.
5. Clipped whites; soften, add halation, flag.
6. Fake scratches or vintage damage; wrong film.
7. Grain before reframing, on chroma noise, added in linear, or static (W not changing per frame).
8. Glare threshold too low: everything glows. Check the Highlights output.
9. Presenting the approximation as the film's recipe.
10. Wrong view transform or picker mode (see colour skill setup).

## QC
- [ ] Whites cream; screens tamed; skin warm and healthy.
- [ ] Roll-off soft; colour vibrant not neon.
- [ ] Halation subtle; grain animated, last.
