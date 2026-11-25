---
name: artificial-look-blender
description: Build the Artificial look in Blender when the user requests Artificial, 35mm print emulation on tech or office footage, cream whites, soft highlight roll-off, red-orange halation and animated film grain.
---

# Artificial 35 in Blender

For a requested Artificial finish, look for warm, textured faces against glass and cream office whites, rich accents, gentle roll-off on screens, a trace of red-orange around bright edges and grain that moves like film. The reference and the footage determine how visible each quality should be. The Blender groups below offer one editable interpretation.

## Source and colour references

Frame rate, pixel dimensions, camera transfer and primaries, Y′CbCr matrix and sample range establish the input to the look. The opening frames can carry a white balance card and a separate colour target. Follow [colour](../colour/SKILL.md) when a chart appears and [natural skin tones](../natural-skin-tones/SKILL.md) whenever people appear.

The [Blender grading examples](../blender-grading/SKILL.md) cover direct movie decoding and image sequences. For a missing or suspect matrix tag, verify the camera recording format and range from recording settings or a reference decode. If they establish **BT.709 Y′CbCr, full range**, this command makes a full-range RGB log working sequence. Set the matrix and range to match other verified recordings. Add the requested scale inside this filter if the working sequence should be smaller. Preserve presentation order, source timecode and audio mapping. Estimate storage from a short sample before decoding the whole clip.

```sh
mkdir -p progress/log
ffmpeg -n -i C0001.MP4 -map 0:v:0 -vf 'scale=in_color_matrix=bt709:in_range=full:out_range=full,format=rgb48le' -fps_mode passthrough progress/log/frame-%06d.tif
```

BT.709 in this decode describes the Y′CbCr coefficients. The resulting RGB samples retain the camera gamut and transfer. The `sony-slog3-cine` example converts S-Log3/S-Gamut3.Cine to linear. Chart, neutral and skin patches help distinguish a camera-input issue from deliberate print warmth. A tracked feathered mask can handle local screen spill. Delivery-size framing lets you judge halo and grain in output pixels. [Camera inputs](../blender-grading/SKILL.md)

## Optional compositor groups

Use the image socket after the camera transform, shot match and delivery framing as `image` in the examples below. It carries scene-linear Rec.709 in Blender’s premultiplied representation. Keep highlight excursions above 1 for the halation branch. Make the stage choices and strengths from the reference frames for this shot.

The [Blender Python example](scripts/artificial.py) creates editable compositor groups with the native nodes described below. Each group works on its own, or its internals can serve as a reference for a different graph. It accepts a premultiplied image socket, handles straight RGB and alpha internally, and returns a group with an Image output. Set width to the *actual* delivery width at 100% render scale.

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(".agents/skills/artificial-look-blender/scripts").resolve()))
from artificial import add_stage

width = scene.render.resolution_x
film_print = add_stage(tree, image, "Film Print", width=width)
film_print.inputs["Print Mix"].default_value = 0.45
halation = add_stage(tree, film_print.outputs["Image"], "Halation", width=width)
halation.inputs["Halation Mix"].default_value = 0.7
shoulder = add_stage(tree, halation.outputs["Image"], "Output Curve", width=width)
grain = add_stage(tree, shoulder.outputs["Image"], "Film Grain", width=width)
grain.inputs["Grain Mix"].default_value = 0.65
finished = grain.outputs["Image"]
```

For a shot that needs the complete response, `add_stage(tree, image, width=width)` builds those four groups together. In Blender, tab into the group to edit the negative density and curve response, warm edge, shoulder or grain distribution. The controls above are starting examples. Measure masks and effects on the shot and retain the stages that improve the target.

### Warm negative and film print

**Film Print** applies a mild 85-filter bias in scene-linear Rec.709, converts to AgX Log, adjusts negative saturation with Hue Saturation Value and applies channel-specific RGB Curves. The combined curve pivots near log code 0.40 (18% scene-linear grey). It returns through the inverse space conversion for halation. Compare the linear mid-grey, a face, office plants and saturated screens against their inputs. Lower Print Mix to ease the curves, or adjust the initial warmth and saturation separately if a face has become too orange. [Blender colour spaces](https://github.com/blender/blender/blob/v4.5.0/release/datafiles/colormanagement/config.ocio)

### Halation at a bright edge

**Halation** keys scene-linear brightness between 1.5 and 3.5, blurs the key, subtracts its sharp core and adds positive red-orange spill outside the core. The radius starts near 18 px at 1920 wide and 36 at 3840. Raise or lower Halation Radius to match a bright edge at delivery size. Compare pixels just outside a monitor or practical against a patch well away from it. Set Halation Mix to zero for the branch bypass.

### Print shoulder and cream whites

**Output Curve** maps positive scene-linear `x` to `0.94 * (x / (x + 0.94)) ** 1.20` and gradually warms upper whites. At 0.18 the starting shoulder gives about 0.105 display-linear, or 0.39 at gamma 2.4. Inspect the combined print and shoulder on a stepped ramp and the shot’s glass or practicals. Adjust the shoulder pivot, highlight onset or white tint to keep midtones stable and separation in bright office walls.

### Moving film grain

**Film Grain** enters gamma-2.4 print density, adds zero-centred 4D noise, and returns to linear for the Blender view. Image Coordinates → Pixel ties the size to the output and Scene Time → Frame changes the seed for every frame. Grain Frequency begins at 1 per pixel at 1920 wide and 0.5 at 3840 wide. Lower values make coarser grain. The stage mixes a common noise component with independent colour noise and reduces amplitude in bright areas. Compare the standard deviation of the grain residual in **display code** on dark and light patches. Check cheeks and walls in motion and adjust Grain Mix against the actual encode. [Image coordinates](https://docs.blender.org/manual/en/4.5/compositing/types/input/image_coordinates.html)

For gamma-2.4 SDR, Rec.1886 / Standard with look None, exposure 0 and gamma 1 encodes the example’s display-linear print. A float EXR retains linear channel values for comparison. The delivered image should preserve detail in glass and screens, believable complexions under the warm print and moving grain at the intended viewing size. Comparing a short encode to a Blender review frame helps reveal texture lost to compression. [Blender inspection](../blender-inspection/SKILL.md) · [Encode preflight](../ffmpeg-media/SKILL.md)

## Reference swatches

These display-referred Rec.709 examples illustrate separation between roles. Choose actual skin and white values from the subject and lighting.

| Role | Hex |
|---|---|
| Dense film black | #15120F |
| Warm shadow | #3A2F28 |
| Office mid-grey (warm) | #8C857C |
| Cream office white | #F1ECE2 |
| Healthy skin | #C9957A |
| Daylight highlight | #F6E3C2 |
| Vibrant accent | #C8452E |
| Plant / accent green | #5C8A4A |
| Screen glow (tamed) | #9BB8C9 |
