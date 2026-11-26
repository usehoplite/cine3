---
name: you-can-see-everything-look
description: Post-only finish in the style of You Can See Everything (2026, A24, dirs. Nathan Fielder and Lance Oppenheim, DP David Bolen) built entirely from Blender compositor nodes, on digital footage (often multicam Sony FX3/FX6) not shot for it. Use whenever the user wants an observational, available-light documentary that plays like a narrative film: invisible naturalistic grade, seamless camera matching, 4:3 face-driven frame. Always run after the colour skill (which includes the skin passes).
---

# You Can See Everything Look (Blender nodes, post only)

## The result we're chasing

You forget there's a camera. The filmmakers used no lighting at all, only the single source already
in each room, and chose camera positions by where the light was. Bolen aimed to be purely
observational and let the audience make the emotional decisions; Oppenheim framed 4:3 because "the
face was the ultimate landscape." The grade's job is to disappear.

When it's right:
- Every room looks like that room at that time of day: lamps warm, windows neutral to cool.
- Cuts between the wide and the two zooms are invisible.
- Faces fill the frame and look real, flaws and all.
- Nothing feels styled.

Ask: does any cut jump? Does any shot look "graded"?

## Known facts
Three cameras, two operators: one wide covering the house, two 25-250mm zooms. No added light.
Tripods repositioned in seconds. 4:3. Grade, colourist and cameras not documented, so every grade
setting here is an approximation; never present it as the film's recipe.

## What post can't fake
Removing added light, long-lens compression, turning handheld into tripod work, a missing angle.
Report these per shot.

## Setup
Colour skill's shared setup and master tree. Here the colour skill does most of the work. This skill
supplies [CAM_MATCH] (before the look) and a very light [LOOK].

## CAM_MATCH node group (in ACEScct, before LOOK)
One per camera. **Color Balance (Offset/Power/Slope)** plus exposure Offset, exposed as inputs.
1. Pick a hero angle per scene; save a Render Slot or still of it.
2. For each other angle, compare in the Image Editor (A/B with render slots) and on the vectorscope
   and waveform: match exposure, then the neutral, then skin (colour skill, Part B), then saturation.
3. Reuse each camera's group values for every shot in the same light.
Separate colour-skill readings per camera come first; CAM_MATCH only cleans up what's left.

## LOOK node group: YCSE_LOOK (ACEScct in, ACEScg out)
1. **RGB Curves:** gentle S, open shadows (unlit sides of faces keep detail), soft shoulder for
   windows and lamps, highlights below ACEScct ≈ 0.554.
2. **Hue/Saturation/Value:** saturation 0.90-0.95.
3. **Mix** with input (Strength).
4. **Convert Colorspace ACEScct → ACEScg.**
No hue shifts, no split toning, no print emulation.

## Adaptation
Lamp-lit nights can use the colour skill's ADAPTATION (a = 0.8-0.9) so they feel as warm as the room
did. Daylight stays full neutral.

## GRAIN (optional)
Only to unify mismatched cameras: very fine **White Noise Texture** (W = #frame), tiny amplitude, last.

Framing: **Crop** to 4:3 (UHD 3840 × 2160 → 2880 × 2160; HD → 1440 × 1080). **Transform** for
static repositioning only; no animated push-ins.

## Danger zones
1. Mismatched angles: the most damaging error here.
2. Neutralising warm lamp-lit rooms into daylight.
3. Stylising (teal-orange, heavy contrast, film looks).
4. Faking camera moves.
5. 4:3 crops cutting faces or action; check whole shots.
6. Crushed shadows in single-source scenes; clipped windows (soften, flag).
7. Plastic skin from denoise.
8. Altering what happened: colour and framing only.
9. Wrong view transform or picker mode.

## QC
- [ ] Per-camera colour readings, then CAM_MATCH; cuts invisible.
- [ ] Source light truthful; adaptation recorded.
- [ ] Shadows open, highlights roll off; skin real.
- [ ] 4:3, static framing; grain only if needed.
