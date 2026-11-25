---
name: you-can-see-everything-look-blender
description: Build a You Can See Everything inspired documentary finish in Blender, matching available light and skin across camera angles and composing a face-driven 4:3 frame.
---

# You Can See Everything in Blender

**About the film.** Documented (NYFF talk Sept 30 2026, Variety, IndieWire, CineD):
- DP David Bolen; tiny crew; 14-16 hour days in one house.
- **No lighting of any kind:** every shot used a single existing source, day or night.
- **Three cameras, two operators:** one wide camera covering the whole space, two
  **25-250mm zooms** going from wide to tight faces without lens changes.
- **Tripods**, repositioned and relocked in seconds; no handheld.
- **4:3 frame**, chosen so the face, not the room, fills the picture.
- Purely observational; shots held long after a moment seems finished.

**Not documented:** colorist, LUT, grade notes, camera bodies, zoom brand. **The grade below
is an approximation** built to fit the method. Never present it as the film's recipe.

**What post can and cannot do.** This look is mostly a *shooting method*. Post can deliver
the naturalistic color, seamless multicam matching and the 4:3 frame. Post **cannot** remove
added lighting, create long-lens compression, turn handheld into tripod work, or invent a
second angle. Assess and tell the user honestly what the footage allows.

## Match the cameras

Use the [Blender grading examples](../blender-grading/SKILL.md) with the measured timeline rate. Set the correct input transform for each body and profile. Preserve angle IDs, source timecode, frame counts and aligned audio. If decoding an RGB intermediate, establish matrix and range per camera. [Source decode example](../artificial-look-blender/SKILL.md)

For each room and lighting state, save a hero frame. Choose a moment when the wide and the two zoom angles see the same face and neutral surface. Set the hero angle's exposure on the face, preserve the direction and colour of the actual light, then compare the other angles under the same Blender view. Match exposure, neutral RGB balance, skin, and finally saturation. Save the per-camera correction as a node group outside the shared finish.

Use a feathered, tracked Mask and small Color Balance or Hue Correct adjustment for spill from a screen or painted wall. Do this after the global match and before the look. Measure the same cheek, forehead and nearby neutral on every angle. Check texture in the shadows and warmth under a lamp. Always follow [natural skin tones](../natural-skin-tones/SKILL.md).

## Build the shared finish

- Group the finish as SeeEverythingLook and use the same group on every angle. Add Convert Color Space to enter AgX Log from Linear Rec.709 for an RGB Curves node with a gentle contrast curve. Keep the lower slope open and round the bright lamp and window transitions. Add Hue Saturation Value with saturation around 0.90–0.95 and convert back to Linear Rec.709. Monitor highlights on the SDR view and adjust the shared shoulder to place them inside the output range.
- Use Rec.1886 / Standard for a gamma-2.4 SDR finish. When the result lands too grey, compare the natural curve, scene exposure and saturation against the hero angle before adding isolated face colour. Keep true skin variation in warmth and shadow.
- For a requested 4:3 frame crop UHD to 2880×2160 or HD to 1440×1080. Translate horizontally per shot to keep faces and action composed throughout. Use a fixed framing position per held shot. Pillarbox only for a required 16:9 container.
- Retain available-light camera texture. When different cameras need a little common grain, use the [Film Grain stage](../artificial-look-blender/SKILL.md) at delivery resolution with a low Grain Mix and a fine size. Check any [chroma cleanup](../fx3-chroma-noise/SKILL.md) on unlit skin and the dark walls.
- Render test frames across every cut and compare adjacent angles on waveform, vectorscope and in motion. Check open shadows, steady framing, clean windows, audio sync and count through the final encode. [Blender inspection](../blender-inspection/SKILL.md) · [Delivery](../ffmpeg-media/SKILL.md)

## Starting palette (approximation, display-referred Rec.709)

| Situation | Shadows | Skin | Highlights |
|---|---|---|---|
| Daylight interior (window) | #1E2226 | #C49A84 | #E9ECEE |
| Lamp-lit night interior | #140F0B | #B9805E | #F2CC94 |
| Overcast patio / exterior | #2A2D2F | #BE9886 | #DDE1E3 |
