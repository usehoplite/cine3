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

**Not documented:** the specific grade settings, LUTs or printing choices. **All grade steps
and palettes below are approximations.** Never present them as the film's recipe.

**What post can and cannot do.** Post can emulate pushed 500T color, contrast, grain and
halation, warm/cool separation, and the scope frame. Post **cannot** create real anamorphic
optics (oval bokeh, breathing, edge falloff, natural flares), real smoke, long-lens
compression, period production design, or light from below that wasn't there. Assess and tell
the user honestly.

## Prepare the shot

Use the [Blender grading examples](../blender-grading/SKILL.md) with the measured camera transform and timeline rate. Review the card moments and preserve the key light's relation to daylight outside. The [Artificial look skill](../artificial-look-blender/SKILL.md) documents an explicit camera decode when a matrix tag is missing. Preserve timecode and source audio. For people, apply [natural skin tones](../natural-skin-tones/SKILL.md) to the global balance and any small tracked corrections before the shared look.

## Build MartyLook

Work shot by shot against a hero still for each lighting setup. Store the following native compositor nodes as a group and link that group across shots. Keep shot matching, cast repair and any soft face shaping outside it.

1. Balance in scene-linear Rec.709 with Exposure and Color Balance on the interior key. In the shop, preserve blue daylight beyond the windows. In the parlor keep darkness around the warm tables. The open daylight finale can carry less push and grain.
2. Convert Linear Rec.709 to AgX Log using Convert Color Space for the negative-style shaping. With RGB Curves, anchor the neutral middle grey near AgX Log 0.40. Steepen the mids gently, keep deep faces textured, and round bright windows into the shoulder. Expose curve factor as Push Strength. Shape warm mids and cool lower shadows with channel curves. Use Hue Saturation Value on the mids (start at 1.1–1.2 saturation). Taper the effect toward practicals and skin that tends orange, and retain clean window blue and rich reds.
3. Return to Linear Rec.709. Add the individual Halation stage from [Artificial 35](../artificial-look-blender/SKILL.md) and adjust Halation Mix and Radius on a lamp edge. For visibly smoky parlors only, add a broad second highlight blur at low factor to suggest scattered light. Keep face texture and black separation.
4. Use the Output Curve stage or a separately measured film shoulder. Look at the combined contrast after the push and output curves. With those stages use Rec.1886 / Standard for the final SDR display encoding.
5. For requested scope framing, translate and crop statically before grain. UHD 3840×2160 allows a 3840×1608 crop, HD 1920×1080 a 1920×804 crop. Check eye and head placement through the shot. Leave aspect ratio at the requested delivery size.
6. Add the Film Grain stage at final size. Increase its size or strength for pushed-stock texture in dark parlors and ease it in daylight. Inspect moving faces at 100% and retain intentional source texture. For substantial distracting colour speckle, consult [FX3 chroma noise](../fx3-chroma-noise/SKILL.md) before balancing.

## Check the sequence

Compare lit cheeks, unlit face detail, window blue, wardrobe reds, lamp edges and haze gradients in each scene against its hero frame. Check fronts of faces before warming a room further. Capture representative frames and stage-bypass measurements, then preflight ten frames of the requested encode with grain and smoke in motion. [Blender inspection](../blender-inspection/SKILL.md) · [Delivery](../ffmpeg-media/SKILL.md)

## Starting palette (approximation, display-referred Rec.709)

| World | Shadows | Skin | Highlights | Accent |
|---|---|---|---|---|
| Shop interior | #1A1410 | #C48C68 | #F0D6B0 | #5A7FA8 (blue window) |
| Smoky parlor | #0E0B09 | #B87A55 | #E8C08A | #8A3A2A (warm red) |
| Match hall | #17140F | #C29170 | #E6D8C2 | #2F5E46 (table green) |
| Night street | #0B0D10 | #B07D60 | #F2C780 | #3E5670 (cool ambient) |
| Daylight finale | #1E1E1C | #C9997C | #F3EEE4 | #3D6E9C (sky blue) |
