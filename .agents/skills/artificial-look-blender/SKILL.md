---
name: artificial-look-blender
description: Interpret the Artificial 35mm print look in Blender when requested. Use cream office whites, soft highlight roll-off, red-orange halation and moving grain as visual references.
---

# Artificial 35 in Blender

The relationship between the room and the people sells this look. Glass and monitor whites can take on a little cream while a face keeps variation across cheeks, lips and beard. Let the strongest red or green belong to a particular object in the shot. Choose which qualities carry the reference in this light. [Natural skin tones](../natural-skin-tones/SKILL.md) · [Camera input and delivery](../blender-grading/references/color-management.md)

## Build the print response

Watch which surfaces reach the shoulder first. In a bright office, a white wall, a glazed reflection and a monitor can all approach white at different rates. Try RGB Curves for the density of the mids and the onset of the shoulder. Curves in a log domain give you room to shape highlights several stops above middle grey. Blender’s Convert Color Space node can move the signal into and out of that domain. Compare both the face and the glass after the curve. If faces pick up too much orange, moving the warmth higher in the curve can preserve separation in flesh and still warm the walls. [Blender RGB Curves](https://docs.blender.org/manual/en/4.5/compositing/types/color/adjust/rgb_curves.html)

A slim red-orange fringe can suggest halation along a practical or the edge of a bright screen. One approach is to take a key from the linear highlights before they roll off, blur it at delivery size and subtract the sharp core. Tint and add the remaining fringe to the picture. Judge the radius where light meets a dark edge, then watch the source move. If the shot is softly lit and has no such edge, the print curve and grain can carry the look on their own.

At the requested frame size, try noise driven by the Image Coordinates node and animated by Scene Time. A shared component in RGB gives the grain luminance structure. Smaller independent colour variation can break up smooth gradients. Shape the amplitude by density and watch a moving face and an area of smooth wall through the actual encode. The visible size, rhythm and strength are creative decisions. [Image coordinates](https://docs.blender.org/manual/en/4.5/compositing/types/input/image_coordinates.html) · [FFmpeg media](../ffmpeg-media/SKILL.md)

Save the treatment in the editable Blender scene. If the graph shapes its own display shoulder, select the matching display encoding. If a view transform supplies the shoulder, judge the highlights through that view. [Blender grading](../blender-grading/SKILL.md) · [Blender inspection](../blender-inspection/SKILL.md)

## Reference swatches

These display-referred Rec.709 examples show how colour roles can separate within the warm office palette. Choose the actual balance and the complexion from the reference, subject and light in the shot.

| Role | Example hex |
| --- | --- |
| Dense film black | #15120F |
| Warm shadow | #3A2F28 |
| Office mid-grey | #8C857C |
| Cream office white | #F1ECE2 |
| One face under warm light | #C9957A |
| Daylight highlight | #F6E3C2 |
| Vibrant accent | #C8452E |
| Plant green | #5C8A4A |
| Screen glow | #9BB8C9 |
