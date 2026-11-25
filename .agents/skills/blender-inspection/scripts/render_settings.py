import argparse
import json
import math
import sys
from functools import cache


def add_render_options(parser):
    parser.add_argument("--display", default="Rec.1886")
    parser.add_argument("--sequencer-space", default="sRGB")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--fps-base", type=float, default=1.001)


def render_options(args):
    return {key: getattr(args, key) for key in ("display", "sequencer_space", "fps", "fps_base")}


@cache
def scene_linear_space():
    import bpy

    temporary = bpy.data.scenes.new("Cine3 OCIO role lookup")
    try:
        settings = temporary.render.image_settings
        settings.file_format = "OPEN_EXR"
        settings.color_management = "OVERRIDE"
        return settings.linear_colorspace_settings.name
    finally:
        bpy.data.scenes.remove(temporary)


def require_render_settings(scene, display="Rec.1886", sequencer_space="sRGB", fps=24, fps_base=1.001):
    checks = {
        "sequencer_colorspace_settings.name": (scene.sequencer_colorspace_settings.name, sequencer_space),
        "render.fps": (scene.render.fps, fps),
        "render.fps_base": (scene.render.fps_base, fps_base),
    }
    sources = [("", scene)]
    output = scene.render.image_settings
    if output.color_management == "OVERRIDE":
        sources.append(("render.image_settings.", output))
        if output.file_format in {"OPEN_EXR", "OPEN_EXR_MULTILAYER"}:
            checks["render.image_settings.linear_colorspace_settings.name"] = (
                output.linear_colorspace_settings.name, scene_linear_space(),
            )
    for prefix, settings in sources:
        checks[prefix + "display_settings.display_device"] = (settings.display_settings.display_device, display)
        for key, expected in (
            ("view_transform", "Standard"), ("look", "None"), ("exposure", 0.0),
            ("gamma", 1.0), ("use_curve_mapping", False),
        ):
            checks[prefix + "view_settings." + key] = (getattr(settings.view_settings, key), expected)
    differences = []
    for key, (actual, expected) in checks.items():
        matches = math.isclose(actual, expected, rel_tol=1e-7) if key == "render.fps_base" else actual == expected
        if not matches:
            differences.append(f"{key} = {actual!r}, expected {expected!r}")
    if differences:
        raise ValueError(f"Delivery settings mismatch at frame {scene.frame_current}: " + "; ".join(differences))
    return {key: actual for key, (actual, _) in checks.items()}


def checked_frames(scene, first, last, options):
    if not scene.frame_start <= first <= last <= scene.frame_end:
        raise ValueError(f"Range {first}–{last} is outside {scene.frame_start}–{scene.frame_end}")
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        require_render_settings(scene, **options)
        yield frame


def main():
    import bpy

    parser = argparse.ArgumentParser()
    parser.add_argument("--frame", type=int)
    add_render_options(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = bpy.context.scene
    if args.frame is not None:
        if not scene.frame_start <= args.frame <= scene.frame_end:
            parser.error("--frame is outside the checkpoint range")
        scene.frame_set(args.frame)
    print(json.dumps(require_render_settings(scene, **render_options(args)), indent=2))


if __name__ == "__main__":
    main()
