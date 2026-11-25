---
name: marty-supreme-look-blender
description: Build a Marty Supreme inspired pushed 35mm period grade in the Blender compositor, with painterly faces, warm tungsten against blue windows, distinct scene palettes and animated grain.
---

# Marty Supreme in Blender

**About the film.** Documented (Kodak, American Cinematographer, Company 3, interviews):
- Set in 1952 New York; DP Darius Khondji's second film with Josh Safdie after Uncut Gems.
  Safdie wanted the "brash beauty" of Uncut Gems translated to 1952.
- Shot on **Kodak VISION3 500T 5219**, Arricam LT, mainly **Panavision C Series anamorphic**
  lenses, plus very long Panavision zooms (sometimes with a doubler).
- Khondji **pushed the negative slightly** for a texture he says digital can't give, and
  describes film as giving faces a painterly "skin" or "crust."
- Influences: 1950s photographers Ernst Haas and Helen Levitt, filmmaker Ken Jacobs, painters
  Honoré Daumier and George Bellows, including **warm light from below on faces** in places.
  The French Connection was a guiding reference.
- The opening shoe store: painterly skin and boxes, pushed film, **blue outside the window**
  with strong color separation against the interior.
- Ping-pong parlors: dark (windows closed), smoky, each with its own personality.
  London matches: three cameras, very long lenses, classical not "commercial" style.
- The Tokyo finale: outdoors in daylight, mostly natural light with some fill.
- Graded by **Yvan Lucas** at Company 3 (supervising color), with additional color by
  Diego Orkiz. Released in Dolby Vision.

The production references establish the stock, lenses and lighting approach. The palette and compositor choices below are interpretations for incoming footage. Lens geometry, smoke and the direction of the key light belong to the photographed scene.

## End result

Let each location have its own light. The shoe shop can carry a warm painterly face against a blue window. A dark parlor can hold warm tables, unusually deep corners, haze and stronger grain. Open daylight can feel cleaner and less pushed. Within a location, the face, wardrobe and key light should carry across cuts. Use [natural skin tones](../natural-skin-tones/SKILL.md) whenever people appear.

## Techniques to draw on

| Visual goal | Blender options and starting points |
| --- | --- |
| Warm interior against cool exterior | Exposure or Color Balance in scene-linear RGB can set the interior key while keeping daylight blue. A soft local adjustment can recover separation on a particular window or face. [Blender grading](../blender-grading/SKILL.md) |
| Pushed density with textured faces | One option is RGB Curves in AgX Log, with middle grey around 0.40, slightly steeper mids and a softer upper slope. A midtone saturation trial around 1.1–1.2 can deepen red wardrobe while preserving variation in cheeks. Return to linear after temporary log work. Compare the complete push and shoulder together on bright windows. |
| Warm practicals in haze | A narrow warm halo at an existing lamp edge, or a broader, low-strength blur on visible smoke, can suggest scattering while keeping separation between the room and the face. [Editable halation and shoulder examples](../artificial-look-blender/SKILL.md) |
| Scope framing | If scope is requested, 3840×1608 from UHD or 1920×804 from HD approximates 2.39:1. A fixed translation can keep eyes and headroom composed through the action. Use the requested delivery aspect. |
| Pushed-stock texture | Original noise can already supply character. An animated grain branch at final dimensions can deepen the texture in a dark parlor or ease it outdoors. Inspect moving cheeks and smooth haze in the delivered size. [Film grain](../artificial-look-blender/SKILL.md) · [Substantial unwanted chroma noise](../fx3-chroma-noise/SKILL.md) |

A reference still for each lighting setup can anchor the scene match. A shared group can carry a successful finish across a sequence while individual shots keep their own exposure and cast controls. A short rendered comparison is useful for assessing the hardest cut, the strongest practical and the most prominent face. [Blender inspection](../blender-inspection/SKILL.md) · [Delivery](../ffmpeg-media/SKILL.md)

## Reference swatches

These display-referred Rec.709 swatches illustrate how the worlds can differ. Choose the face, blacks and highlights from the light and the subject.

| World | Shadows | Skin | Highlights | Accent |
|---|---|---|---|---|
| Shop interior | #1A1410 | #C48C68 | #F0D6B0 | #5A7FA8 (blue window) |
| Smoky parlor | #0E0B09 | #B87A55 | #E8C08A | #8A3A2A (warm red) |
| Match hall | #17140F | #C29170 | #E6D8C2 | #2F5E46 (table green) |
| Night street | #0B0D10 | #B07D60 | #F2C780 | #3E5670 (cool ambient) |
| Daylight finale | #1E1E1C | #C9997C | #F3EEE4 | #3D6E9C (sky blue) |
