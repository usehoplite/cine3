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

The available-light setup, observational coverage and face-driven composition are production references. The curve, saturation and palette suggestions below interpret them for new footage.

## End result

An edit from a wide view to a tight face should feel like a change of angle within the same moment. The window, lamp or overcast sky should still explain the exposure and colour of the room. Retain the texture of dim interiors and the natural variation in each face. Follow [natural skin tones](../natural-skin-tones/SKILL.md) whenever people appear.

## Resources for matching and finishing

- **Camera match.** Source transfer, primaries, matrix, range and presentation rate identify the starting point for each angle. A frame where both cameras see the same neutral and the same face makes differences in exposure, tint, skin and saturation easier to separate. Compare the angles under the same Blender view. Timecode, IDs and audio help maintain sync through a conform. [Blender grading](../blender-grading/SKILL.md) · [Camera decode example](../ffmpeg-media/SKILL.md#inspect-a-source)
- **Available light.** A small exposure or balance move can match an angle while retaining the fall-off from a window or lamp. A feathered Movie Clip Editor mask or Hue Correct adjustment offers local control over an isolated screen or wall reflection. A cheek, a nearby neutral and the same stretch of wall through a cut are useful references.
- **Quiet contrast.** A modest RGB Curves adjustment in AgX Log can keep shadow texture visible and round the transition into a bright window. A saturation trial around 0.90–0.95 may ease over-coloured interiors. With this approach, convert back to linear and choose the view for the actual delivery. Rec.1886 / Standard is one option for gamma-2.4 SDR.
- **Framing.** If 4:3 is requested, UHD cropped to 2880×2160 or HD to 1440×1080 gives a full-height frame. Horizontal placement can set the face in relation to nearby hands or other people and preserve a held composition. Pillarboxing suits a required 16:9 container.
- **Texture.** Available-light camera noise can belong to this look. Where neighbouring cameras cut poorly together, selective chroma cleanup or a small common grain layer at delivery resolution may help. Check unlit skin, dark walls and real movement as well as the still. [Chroma cleanup](../fx3-chroma-noise/SKILL.md) · [Grain example](../artificial-look-blender/SKILL.md)
- **Continuity.** Adjacent frames across a cut reveal a shifting complexion, a disappearing shadow or a tight shot that suddenly feels graded. Scopes, side-by-side stills and playback with audio are complementary ways to judge the delivered sequence. [Blender inspection](../blender-inspection/SKILL.md) · [Delivery](../ffmpeg-media/SKILL.md)

## Reference swatches

These display-referred Rec.709 examples show plausible lighting relationships. Let the actual room and the people photographed determine the grade.

| Situation | Shadows | Skin | Highlights |
|---|---|---|---|
| Daylight interior (window) | #1E2226 | #C49A84 | #E9ECEE |
| Lamp-lit night interior | #140F0B | #B9805E | #F2CC94 |
| Overcast patio / exterior | #2A2D2F | #BE9886 | #DDE1E3 |
