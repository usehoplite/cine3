import argparse
import math
import sys
from pathlib import Path

import bpy


def track_feature(scene, clip, track, start, end):
    window = next((w for w in bpy.context.window_manager.windows if w.scene == scene), None)
    if window is None or not window.screen.areas:
        raise RuntimeError("The checkpoint needs a saved Blender window and screen for clip tracking")
    area = max(window.screen.areas, key=lambda a: a.width * a.height)
    original_type = area.type
    original_end = scene.frame_end
    try:
        area.type = "CLIP_EDITOR"
        editor = area.spaces.active
        original_clip, original_mode, original_view = editor.clip, editor.mode, editor.view
        original_frame = editor.clip_user.frame_current
        try:
            editor.clip, editor.mode, editor.view = clip, "TRACKING", "CLIP"
            scene.frame_end = end
            scene.frame_set(start)
            editor.clip_user.frame_current = start
            region = next(r for r in area.regions if r.type == "WINDOW")
            with bpy.context.temp_override(window=window, area=area, region=region):
                if bpy.ops.clip.track_markers("EXEC_DEFAULT", sequence=True) != {"FINISHED"}:
                    raise RuntimeError(f"Blender could not start tracking at scene frame {start}")
        finally:
            editor.clip, editor.mode, editor.view = original_clip, original_mode, original_view
            editor.clip_user.frame_current = original_frame
    finally:
        scene.frame_end = original_end
        area.type = original_type
    for frame in range(start, end + 1):
        marker = track.markers.find_frame(frame - clip.frame_start + 1, exact=True)
        if marker is None or marker.mute:
            raise ValueError(f"Lost the face feature at scene frame {frame}. Choose a clearer seed or shorten the range.")


def make_mask(clip, name, box, feather):
    width, height = clip.size
    x, y, box_width, box_height = box
    if (min(x, y) < 0 or min(box_width, box_height) <= 0
            or x + box_width > width or y + box_height > height):
        raise ValueError(f"Face box {box} outside the {width} × {height} source")
    aspect_x, aspect_y = clip.display_aspect
    display_height = height * aspect_y / (aspect_x * clip.tracking.camera.pixel_aspect)
    longest = max(width, display_height)
    mask = bpy.data.masks.new(name)
    spline = mask.layers.new(name="Face").splines.new()
    spline.use_cyclic = True
    spline.use_fill = True
    spline.points.add(count=7)
    for index, point in enumerate(spline.points):
        angle = -math.tau * index / len(spline.points)
        u = (x + box_width * (1 + math.cos(angle)) / 2) / width
        v = 1 - (y + box_height * (1 - math.sin(angle)) / 2) / height
        point.co = (0.5 + (u - 0.5) * width / longest, 0.5 + (v - 0.5) * display_height / longest)
        point.handle_type = "AUTO"
        point.weight = feather / longest
    return mask


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", nargs=2, type=int, required=True, metavar=("X", "Y"))
    geometry = parser.add_mutually_exclusive_group(required=True)
    geometry.add_argument("--box", nargs=4, type=int, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    geometry.add_argument("--mask", help="existing mask datablock to attach to the track")
    parser.add_argument("--feather", type=float, default=8, help="new mask feather in horizontal source pixels")
    parser.add_argument("--name", default="Tracked skin")
    parser.add_argument("--clip-start", type=int, help="scene frame corresponding to movie frame 1")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = args.output.resolve()
    if output.suffix.lower() != ".blend" or output.exists():
        parser.error("Use a new .blend checkpoint filename")
    if not math.isfinite(args.feather) or args.feather < 0:
        parser.error("--feather must be a finite nonnegative distance")
    scene = bpy.context.scene
    if not scene.use_nodes or not scene.node_tree:
        parser.error("The checkpoint needs an active compositor node tree")
    if not scene.frame_start <= args.start < args.end <= scene.frame_end:
        parser.error("Choose at least two frames within the scene range")
    clip = bpy.data.movieclips.load(str(args.source.resolve(strict=True)), check_existing=False)
    width, height = clip.size
    sx, sy = args.seed
    if not (0 <= sx < width and 0 <= sy < height):
        parser.error(f"--seed lies outside the {width} × {height} source")
    clip.tracking.camera.pixel_aspect = scene.render.pixel_aspect_x / scene.render.pixel_aspect_y
    clip.frame_start = scene.frame_start if args.clip_start is None else args.clip_start
    if args.start < clip.frame_start or args.end >= clip.frame_start + clip.frame_duration:
        parser.error("Requested frames fall outside the movie at this --clip-start")
    clip.use_fake_user = True
    tracking_object = clip.tracking.objects.active
    first = args.start - clip.frame_start + 1
    track = tracking_object.tracks.new(name=args.name, frame=first)
    track.markers.find_frame(first).co = ((sx + 0.5) / width, 1 - (sy + 0.5) / height)
    track.select = True
    tracking_object.tracks.active = track
    current = scene.frame_current
    track_feature(scene, clip, track, args.start, args.end)
    scene.frame_set(args.start)
    mask = bpy.data.masks[args.mask] if args.mask else make_mask(clip, args.name, args.box, args.feather)
    points = [point for layer in mask.layers for spline in layer.splines for point in spline.points]
    if not points:
        parser.error(f"Mask {mask.name} has no spline points")
    for point in points:
        point.parent.id_type = "MOVIECLIP"
        point.parent.id = clip
        point.parent.parent = tracking_object.name
        point.parent.type = "POINT_TRACK"
        point.parent.sub_parent = track.name
    tree = scene.node_tree
    if not any(n.type == "MASK" and n.mask == mask for n in tree.nodes):
        node = tree.nodes.new("CompositorNodeMask")
        node.mask = mask
        node.name = mask.name
        node.location = (0, -450)
    scene.frame_set(current)
    output.parent.mkdir(parents=True, exist_ok=True)
    if bpy.ops.wm.save_as_mainfile(filepath=str(output)) != {"FINISHED"}:
        raise RuntimeError(f"Could not save tracked checkpoint {output}")
    print(f"{mask.name}: parented {len(points)} points to {track.name} for scene frames {args.start}–{args.end}")


if __name__ == "__main__":
    main()
