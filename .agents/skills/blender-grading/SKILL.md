---
name: blender-grading
description: Develop original grades, match shots or interpret a requested look in Blender 4.5 LTS. Keep the treatment editable in a compositor checkpoint.
---

# Grade in Blender

Watch the footage and the cut. What should the viewer notice first? If a bright doorway opens behind a speaker, a falling highlight curve could keep attention on the speaker. Letting the doorway flare could make their pause feel more exposed. The performance, reference and brief are grounds to choose either treatment or invent another. A direct correction can be the whole grade.

Inspect the source timing, framing and the transfer and gamut used to record it. In the opening 15 seconds, look for a Calibrite card or colour target and use the available reference for calibration. Follow the complexion under the actual light wherever people appear. [Camera inputs and delivery](references/color-management.md) · [Colour](../colour/SKILL.md) · [Natural skin tones](../natural-skin-tones/SKILL.md)

## Build the treatment

Work in the Blender interface, a Python console or a shot-specific script using `bpy`. Choose the structure the footage needs. An Image or Movie Clip node can feed a compositor grade, the sequencer can hold a cut with sound, and Render Layers can provide depth, lighting or object passes for a supplied scene. An existing checkpoint may already carry tracking, animation and useful colour decisions. [Native compositor and pixels](../blender-native/references/compositor.md) · [Sequencer](../blender-native/references/sequencer.md)

Choose the colour space in which each operation makes sense. Exposure by stops and measured white-balance gains belong in linear light. Gains fitted in ACEScg belong in ACEScg. A print curve or show LUT takes the signal specified by its author. If the window, subject or key light moves, use a native mask, track, animation curve or render pass where it serves the picture. Frame and size the delivery before judging grain or a halo measured in pixels. [Selective and animated corrections](references/selective.md)

When a look is specified, carry the reference's defining qualities through the footage. For an open brief, borrow individual techniques, combine them or build a new graph entirely. A frame around a cut, a movement through mixed light or a brief section at delivery size can tell you whether to refine the treatment, return to an earlier checkpoint or try another direction. [Artificial](../artificial-look-blender/SKILL.md) · [Marty Supreme](../marty-supreme-look-blender/SKILL.md) · [You Can See Everything](../you-can-see-everything-look-blender/SKILL.md)

## Render the selected grade

Save the editable scene in `progress/` and use Blender's native render controls. These examples render frame 1001 or an inclusive range with the settings saved in the checkpoint. Use the shot's frame numbers, output format, view and colour pipeline. A separate output prefix keeps working frames together.

```sh
blender -b progress/shot-v002.blend -o "//review-v002/shot.####" -f 1001
blender -b progress/shot-v002.blend -o "//master-v002/shot.####" -s 1001 -e 1048 -a
```

Watch the delivered picture at its intended size. Compare the decoded encode with the selected render where motion, texture or highlights matter. Record the checkpoint, source interpretation, view, range and delivery settings in `progress/status.md`. [Blender inspection](../blender-inspection/SKILL.md) · [FFmpeg media](../ffmpeg-media/SKILL.md)
