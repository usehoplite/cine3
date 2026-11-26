---
name: artificial-look
description: Post-only approximation of the look of Artificial (2026, dir. Luca Guadagnino, DP Malik Hassan Sayeed) built entirely from Blender compositor nodes, on digital footage (typically Sony FX3/FX6 S-Log3) not shot for it. Use whenever the user wants warm, vibrant 35mm film on a cold glass-and-white tech world: creamy whites, soft roll-off, healthy skin, lively colour, visible grain. Always run after the colour skill (which includes the skin passes).
---

# Artificial Look (Blender nodes, post only)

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
Colour skill's shared setup and master tree. This skill supplies [LOOK] and [GRAIN].

## LOOK node group: ARTIFICIAL_LOOK (ACEScct in, ACEScg out)
Exposed inputs: Strength, Warmth, Vibrance, Halation.
1. **Color Balance (Offset/Power/Slope):** gentle warm offset (the "85" feel). Target: whites cream.
2. **Hue Correct:** tame cyan from screens and LEDs; keep greens and accent reds lively.
3. **RGB Curves:** soft toe, rich mids, long shoulder; highlights below ACEScct ≈ 0.554.
4. **Hue/Saturation/Value:** saturation 1.1-1.2 in mids (use a luminance **Color Ramp** mask so
   highlights stay calmer).
5. **Mix** with input (Strength).
6. **Convert Colorspace ACEScct → ACEScg.**
7. **Halation:** **Glare** (Bloom, high threshold) → **Mix (Multiply)** red-orange → **Mix (Add)**
   0.1-0.2.

## GRAIN: ARTIFICIAL_GRAIN (last)
**White Noise Texture** (W = #frame) → small amplitude → slightly stronger in shadows via luminance
**Color Ramp** → **Mix (Overlay/Add)**. Fine-medium 35mm.

Optional playful reframes: **Transform** with eased keyframes, under ~120-130% on 4K, before grain.
Framing: **Crop** 1.85:1 (approximation).

## Danger zones
1. Cream turning yellow; toggle Warmth often, check whites on samples.
2. Cyan screens tinting faces; fix in Hue Correct or SKIN_PASS_2.
3. Orange skin from stacked warmth; lower the look.
4. Banding on white walls; float sources, grain to dither.
5. Clipped whites; soften, add halation, flag.
6. Fake scratches or vintage damage; wrong film.
7. Grain before reframing or on chroma noise.
8. Presenting the approximation as the film's recipe.

## QC
- [ ] Whites cream; screens tamed; skin warm and healthy.
- [ ] Roll-off soft; colour vibrant not neon.
- [ ] Halation subtle; grain animated, last.
