---
name: fx3-chroma-noise
description: Diagnose substantial unwanted colour speckle or shadow blotches in Sony FX3, FX6 or A7S III footage. Use Blender to clean chroma selectively while preserving luma, skin detail and intentional texture.
---

# FX3 chroma noise in Blender

The goal is to reduce distracting colour variation while keeping the detail and camera texture that belong to the shot. At native resolution, a moving face, a dark wall and a saturated edge can distinguish chroma speckle from useful surface detail. Coloured dots that dance or blotches that wander may respond to selective cleanup. Grey speckle can supply useful texture. A stable magenta shadow needs balance, stepped gradients need gentle handling and square motion-dependent blocks point to compression. Under tungsten, inspect the blue channel independently before choosing a filter radius.

## Preserve the original camera signal

Keep the source and use the [Blender grading skill](../blender-grading/SKILL.md) to establish matrix, range, transfer and primaries. For an opaque log plate, the example below works between the Non-Color Image node and the camera transform, before exposure and saturation can amplify noise. On a linear source, a named reversible log space offers a similar working domain. An intra-frame sequence can simplify seeking or allow an explicit matrix decode.

Keeping access to the original makes A/B comparisons easy. Judge the original and cleaned branches through a common transform and view. A sampled shadow and midtone in the branch’s actual encoding can guide a luma key.

## Example spatial filter

This native compositor approach leaves luma connected directly while reducing spatial variation in chroma. Adapt the channels, mask and filter to the evidence in the shot.

1. Add matching **Separate Color** and **Combine Color** compositor nodes. Set both to YCbCr and ITU 709. This pair separates camera RGB codes for filtering. Wire the four sockets in order through unchanged first and compare the difference against the original. The pair's Y output includes its own scale and offset. Sample that socket directly when setting shadow thresholds.
2. Keep Y and alpha connected directly. Route Cb and Cr through separate Gaussian Blur nodes, beginning around 2–6 pixels at UHD, smaller at HD. If blur spreads colour across a distinct edge, use Bilateral Blur on the affected chroma channel with the untouched Y as its Determinator. Set its Size and Threshold from the patch and edge preview. Give Cb a larger radius than Cr only when the blue channel warrants it.
3. Feed the two filtered chroma outputs into their original positions on Combine Color. Use a Map Range with clamping and smooth interpolation on Y for the shadow mask. Set its low/high bounds from a shadow and a midtone in the same shot, mapping to 1 in the shadows and 0 in the lit areas. Multiply by a feathered Mask where a moving edge or face needs protection.
4. Use the mask as the Mix Color factor between the original plate and the recombined plate. Start at low overall strength, then increase it until colour speckle stops drawing attention. Examine lips, hair, wardrobe edges, blue highlights and dark skin for colour bleeding or lost variation. Connect the accepted branch to the camera transform once. For transparent footage, filter straight RGB and restore the source alpha before premultiplication.

This Blender 4.5 example wires the untouched Y and alpha and filters Cb and Cr. Use `camera_codes` from the shot's source and connect the recombined output to the masked Mix above. Leave the original branch accessible for preflight.

```python
split = tree.nodes.new("CompositorNodeSeparateColor")
combine = tree.nodes.new("CompositorNodeCombineColor")
for item in (split, combine):
    item.mode = "YCC"
    item.ycc_mode = "ITUBT709"
tree.links.new(camera_codes, split.inputs[0])
tree.links.new(split.outputs[0], combine.inputs[0])
tree.links.new(split.outputs[3], combine.inputs[3])

for index, label, radius in ((1, "Cb", 3), (2, "Cr", 2)):
    blur = tree.nodes.new("CompositorNodeBlur")
    blur.label = f"{label} cleanup"
    blur.filter_type = "GAUSS"
    blur.inputs["Size"].default_value = (radius, radius)
    tree.links.new(split.outputs[index], blur.inputs["Image"])
    tree.links.new(blur.outputs["Image"], combine.inputs[index])

clean = combine.outputs["Image"]
```

## Handle temporal noise and casts

For a locked-off wall with no motion, adjacent frames can reduce remaining low-frequency blotches. Duplicate the Image node with the same source and frame mapping. Offset the duplicates by one source frame on either side, average only their chroma with the current chroma, and mask to the static wall. Bypass this branch at cuts, at the first/last source frame, on moving hair or faces, and anywhere a difference preview reveals motion. Spatial cleanup is sufficient for many shots.

For a persistent broad cast, a balance correction can be more effective than a blur. Color Balance on a feathered shadow branch is one way to control it while monitoring the surrounding neutral and skin. Check every processed face against the [natural skin tones skill](../natural-skin-tones/SKILL.md). Preserve pore detail, sheen and intentional shadow colour.

## Match texture to the look

| Look | Starting texture |
| --- | --- |
| [Artificial](../artificial-look-blender/SKILL.md) | Suppress distracting chroma and check fine, animated grain against the post-encode shadow residual. |
| [Marty Supreme](../marty-supreme-look-blender/SKILL.md) | Keep organic luma variation and vary the pushed grain with each lighting setup. |
| [You Can See Everything](../you-can-see-everything-look-blender/SKILL.md) | Preserve available-light texture and match distracting chroma differences across cameras. |
| Other looks | Preserve requested source texture. If adding grain, place it at the requested delivery resolution after crop or reframe. |

A successful cleanup reduces chroma variation on a flat patch with little change in its average colour or luma texture. Playback across a cut can reveal mask chatter, ghosting, banding or inconsistent texture. An encode sample shows whether skin and gradients keep their character at delivery quality. [Blender inspection](../blender-inspection/SKILL.md)
