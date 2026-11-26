---
name: natural-skin-tones
description: Preserve each person’s complexion, natural texture and continuity under the scene’s lighting and the requested look. Use whenever a clip contains people.
---

# Natural skin tones

The goal is for each person to look like themselves under the light in the scene. Preserve the variation between cheeks, lips, forehead, neck, hands and beard shadow, and between different people in the same frame. The photochemical reference here is the use of printer lights for global balance in Christopher Nolan’s film work. A shot that already reads naturally can pass through the grade with its skin untouched.

## Skin under the requested look

| Reference | What to look for in a face |
| --- | --- |
| [Artificial](../artificial-look-blender/SKILL.md) | Warm, natural variation under cream office whites, with room between flesh and stronger orange accents. |
| [Marty Supreme](../marty-supreme-look-blender/SKILL.md) | Painterly warmth under interior practicals, distinct from a blue window, with texture through the pushed contrast. |
| [You Can See Everything](../you-can-see-everything-look-blender/SKILL.md) | A face holds its character under the actual light when the cut changes camera angle. |
| Other looks | Relate skin to the user’s reference and the light source. A tungsten lamp, a screen and a cloudy window can all give the same person different colour. |

## Choose a reference and a measurement

A representative frame of the same person under comparable light is a useful anchor. Compare through the intended display transform. For a repeatable patch, sample lit cheek or forehead, excluding specular sheen, lips, beard and makeup unless one of those is the feature under investigation. Wider frame context helps distinguish a face cast from a cast in the entire room. [Blender inspection and scopes](../blender-inspection/SKILL.md)

- A vectorscope isolates hue tendencies when a loose region around the face excludes similarly coloured wood, sand or clothing. In neutral light, the red–yellow skin indicator can reveal a shift between matched shots. Coloured lighting and real undertones can legitimately put a face elsewhere.
- In display-referred Rec.709, a neutrally lit cheek often has R > G > B. A green channel moving toward red or blue relative to that person's reference can indicate a yellow/green or magenta drift. Different complexions and story lighting need their own reference values.
- A waveform helps locate detail lost in a bright forehead or buried in shadow. On darker skin, inspect sheen, undertone and lit/shaded separation. On lighter skin, inspect texture through the brightest values and abrupt shifts to pink. Viewing the shot in motion exposes mask chatter and changes in light.

## Methods that fit different problems

A shared shift across faces and nearby neutrals often responds to a small whole-shot exposure or channel-balance adjustment. A chart, neutral object, practical light and matched neighbouring angle help establish how much of the colour belongs to the scene. [Camera transforms and balancing](../blender-grading/SKILL.md) · [Calibrite charts](../colour/SKILL.md)

Where a cyan screen spill or reflected wardrobe colour affects one cheek, a feathered tracked mask, hue curve or blend into the balanced plate can address that region. Check the turn of the head, the hairline and warm background objects for spill beyond the intended area. Keep signs of exertion, cold, makeup and performance when they belong in the shot. [Selective corrections](../blender-grading/references/selective.md)

## Follow a face in motion

For a travelling patch of screen spill, place a tracking marker on a textured feature of the same cheek in Blender’s Movie Clip Editor. Track it across the affected frames and parent the points of a feathered mask to that track. Use the native Mask node as the factor for the correction. A point track follows translation. When the face turns, keyframe the mask shape or use additional tracks where the cheek changes shape. Apply the same fit, crop or repositioning to the matte and the source. [Blender tracking](https://docs.blender.org/manual/en/4.5/movie_clip/tracking/introduction.html) · [Blender masks](https://docs.blender.org/manual/en/4.5/movie_clip/masking/introduction.html)

Align the clip’s first frame and trim with the scene timeline. Scrub through the largest head turn and any occlusion in the compositor Viewer. A patch that crosses a lip or background edge can reveal the correction during motion even if it looked clean at the tracking key. Native clip operators and the mask data API are available to shot-specific Python work. [Blender tracking API](https://docs.blender.org/api/4.5/bpy.ops.clip.html#bpy.ops.clip.track_markers)

## Check the result

If a warm face turns orange only when the print curve engages, a stage bypass can identify the combined effect of warmth, density and saturation. Adjust the responsible stage, its input or a local correction where appropriate. Judge the completed shot through its actual output transform and across the cut.

Pores, freckles, lines and highlights carry identity. If distracting coloured noise obscures them, compare cleaned and original faces at native resolution and through the delivery encode. A moving face reveals waxy denoise, halos and sharpening more readily than a small still. [FX3 chroma noise](../fx3-chroma-noise/SKILL.md)
