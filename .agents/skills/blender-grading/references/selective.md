# Selective and animated corrections

Use the global balance to decide where a secondary correction would help. For a secondary correction, branch from that balance, grade the branch and use a Mix Color node to blend it back with the unmodified input. Drive the factor from a feathered Mask node. View the matte on frames with the largest motion, an occlusion and a frame between tracking keys. A hue or luma qualifier multiplied by the spatial mask can refine the selection. For a face, check the secondary under the final look. A tracked planar mask can follow a window, while a Cryptomatte or object pass can isolate a subject in a rendered scene. Align each secondary to the angle or cut where its matte is valid. [Blender masks](https://docs.blender.org/manual/en/4.5/movie_clip/masking/introduction.html)

For a time-varying exposure, insert keys directly on the Exposure socket. Use scene-linear multipliers for white balance. Inspect interpolated frames for unexpected overshoot, and save a new numbered checkpoint after the change. [Blender keyframes](https://docs.blender.org/api/4.5/bpy.types.bpy_struct.html#bpy.types.bpy_struct.keyframe_insert)

```python
import bpy

scene = bpy.context.scene
exposure = scene.node_tree.nodes["Exposure"].inputs["Exposure"]
for frame, stops in [(1001, 0.0), (1025, 0.5), (1049, 0.3)]:
    exposure.default_value = stops
    exposure.keyframe_insert(data_path="default_value", frame=frame)
scene.frame_set(1025)
```

For a curve, add an RGB Curves node and shape its combined or individual channel curves. Unpremultiply before nonlinear operations on translucent color, preserve the original alpha and premultiply at the end. Check a feathered boundary against light and dark backgrounds. [Blender RGB Curves](https://docs.blender.org/manual/en/4.5/compositing/types/color/adjust/rgb_curves.html)
