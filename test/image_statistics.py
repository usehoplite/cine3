import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


def check_face_tracking(checkpoint, scripts, tools):
    plate = np.random.default_rng(420).integers(0, 256, (256, 256), dtype=np.uint8)
    frames = np.stack([plate, np.roll(plate, 3, axis=1)])
    clip = Path("progress/moving-feature.avi").resolve()
    subprocess.run([tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "gray",
                    "-video_size", "256x256", "-framerate", "24", "-i", "pipe:0", "-c:v", "ffv1", clip],
                   input=frames.tobytes(), check=True)
    tracked = Path("progress/tracked-face.blend").resolve()
    tracker = scripts.parents[1] / "natural-skin-tones/scripts/track_face.py"
    subprocess.run([tools["blender"], "-b", checkpoint, "--python-exit-code", "1", "-P", tracker, "--",
                    clip, "1", "2", tracked, "--seed", "128", "128", "--box", "108", "98", "40", "60",
                    "--feather", "6"], check=True)
    centers = []
    for frame in (1, 2):
        probe = Path(f"progress/tracked-matte-{frame}")
        subprocess.run([sys.executable, scripts / "inspect_node.py", tracked, "Tracked skin", str(frame),
                        probe, "--space", "encoded-rec709"], check=True)
        rendered = oiio.ImageBuf(str(probe / "tap.exr")).get_pixels(oiio.FLOAT)[:, :, 0]
        edge = 148 + 3 * (frame - 1)
        row = rendered[rendered.shape[0] // 2]
        inner, feather, outer = [row[x * rendered.shape[1] // 256] for x in (edge - 3, edge + 3, edge + 8)]
        assert inner > 0.99 and 0.15 < feather < 0.85 and outer < 0.01, (frame, inner, feather, outer)
        ys, xs = np.nonzero(rendered > 0.5)
        centers.append([xs.mean() / rendered.shape[1], ys.mean() / rendered.shape[0]])
    np.testing.assert_allclose(centers[0], [0.5, 0.5], atol=1 / 256)
    np.testing.assert_allclose(np.subtract(centers[1], centers[0]), [3 / 256, 0], atol=1 / 256)


if __name__ == "__main__":
    checkpoint = Path(sys.argv[1]).resolve(strict=True)
    scripts = Path(".agents/skills/blender-inspection/scripts").resolve()
    tools = json.loads(Path(".cine3/tools.json").read_text(encoding="utf-8"))
    frame = Path("progress/measurement sample.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0.125,0.25,0.75",
                    "4x2", "3", "-d", "float", "-o", frame], check=True)
    scope = Path("progress/patch-vectorscope.png")
    command = [sys.executable, scripts / "patch_meter.py", frame, "--space", "encoded-rec709",
               "--crop", "1", "0", "2", "1", "--vectorscope", scope]
    report = json.loads(subprocess.check_output(command))
    np.testing.assert_allclose(report["mean_rgb"], [0.125, 0.25, 0.75])
    np.testing.assert_allclose(report["hsv_of_mean_signal"], [228, 5 / 6, 0.75])
    assert 270 < report["vectorscope_degrees"] < 360, report
    assert abs(report["mean_luma_prime"] - 0.259525) < 1e-6, report
    assert report["vectorscope"]["plotted_samples"] == 2, report
    scope_pixels = oiio.ImageBuf(str(scope)).get_pixels(oiio.UINT8)
    assert scope_pixels.shape == (513, 513, 3)
    x, y = round((0.5 + report["cb"]) * 512), round((0.5 - report["cr"]) * 512)
    assert np.all(scope_pixels[y, x] == 255), (x, y)
    inspection = Path("progress/inspect-delivery")
    subprocess.run([sys.executable, scripts / "inspect_node.py", checkpoint, "Delivery", "1", inspection,
                    "--space", "linear-rec709-to-rec1886", "--crop", "0", "0", "24", "24"], check=True)
    measured = json.loads((inspection / "measurement.json").read_text())
    assert (inspection / "tap.exr").is_file() and (inspection / "vectorscope.png").is_file()
    assert measured["tap"] == "Delivery" and measured["vectorscope"]["plotted_samples"] == 576
    assert measured["mean_rgb"][0] > measured["mean_rgb"][1] > measured["mean_rgb"][2]
    check_face_tracking(checkpoint, scripts, tools)
    signed = Path("progress/signed.exr")
    subprocess.run([tools["oiiotool"], "--pattern", "constant:color=0,-0.01,-0.02", "2x2", "3",
                    "-d", "float", "-o", signed], check=True)
    extended = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py", signed,
                                                   "--space", "linear-rec709-to-bt709"]))
    assert extended["hsv_of_mean_signal"] is None and extended["min_rgb"][2] < 0, extended
    graph = Path("progress/grade.dot").resolve()
    subprocess.run([tools["blender"], "-b", checkpoint, "--python-exit-code", "1",
                    "-P", scripts / "export_graph.py", "--", graph], check=True)
    assert "Balance" in graph.read_text(encoding="utf-8")
    subprocess.run([tools["dot"], "-Tsvg", graph, "-o", graph.with_suffix(".svg")], check=True)
    frames = Path("progress/chunk render")
    subprocess.run([sys.executable, scripts / "render_chunks.py", checkpoint, "1", "2", frames,
                    "--workers", "2"], check=True)
    outputs = sorted(frames.glob("frame.*.png"))
    assert [output.name for output in outputs] == ["frame.000001.png", "frame.000002.png"], outputs
    first = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py", outputs[0],
                                               "--space", "encoded-rec709", "--crop", "0", "0", "24", "24"]))
    original = json.loads(subprocess.check_output([sys.executable, scripts / "patch_meter.py",
                                                  "grade.0001.png", "--space", "encoded-rec709",
                                                  "--crop", "0", "0", "24", "24"]))
    np.testing.assert_allclose(first["mean_rgb"], original["mean_rgb"], atol=1 / 65535)

    checked = [tools["blender"], "-b", checkpoint, "--python-exit-code", "1"]
    rejected = subprocess.run([
        *checked, "--python-expr", """
import bpy
scene = bpy.context.scene
scene.render.fps_base = 1
scene.view_settings.view_transform = 'AgX'
scene.view_settings.gamma = 1.2
scene.view_settings.use_curve_mapping = True
scene.render.image_settings.color_management = 'OVERRIDE'
scene.render.image_settings.view_settings.exposure = 1
""", "-P", scripts / "render_settings.py", "--", "--display", "sRGB", "--sequencer-space", "Non-Color",
    ], capture_output=True, text=True, timeout=60)
    errors = rejected.stdout + rejected.stderr
    assert rejected.returncode and all(name in errors for name in (
        "display_settings.display_device", "view_settings.view_transform", "view_settings.gamma",
        "view_settings.use_curve_mapping", "sequencer_colorspace_settings.name", "render.fps_base",
        "render.image_settings.view_settings.exposure",
    )), errors

    exr_override = """
import bpy
settings = bpy.context.scene.render.image_settings
settings.file_format = 'OPEN_EXR'
settings.color_management = 'OVERRIDE'
"""
    subprocess.run([*checked, "--python-expr", exr_override, "-P", scripts / "render_settings.py"],
                   check=True, timeout=60)
    wrong_gamut = subprocess.run([
        *checked, "--python-expr", exr_override + "settings.linear_colorspace_settings.name = 'ACEScg'",
        "-P", scripts / "render_settings.py",
    ], capture_output=True, text=True, timeout=60)
    errors = wrong_gamut.stdout + wrong_gamut.stderr
    assert wrong_gamut.returncode and "linear_colorspace_settings.name" in errors and "ACEScg" in errors, errors

    invalid = Path("progress/animated-view.blend").resolve()
    subprocess.run([*checked, "--python-expr", """
import bpy
import sys
scene = bpy.context.scene
scene.view_settings.keyframe_insert(data_path='exposure', frame=1)
scene.view_settings.exposure = 1
scene.view_settings.keyframe_insert(data_path='exposure', frame=2)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
""", "--", invalid], check=True, timeout=60)
    partial = Path("progress/partial render")
    rejected = subprocess.run([sys.executable, scripts / "render_chunks.py", invalid, "1", "2", partial],
                              capture_output=True, text=True, timeout=60)
    assert rejected.returncode and "view_settings.exposure" in rejected.stdout + rejected.stderr, rejected
    assert sorted(path.name for path in partial.iterdir()) == ["frame.000001.png"]

    timings = Path("progress/movie-benchmark.json")
    command = [sys.executable, scripts / "benchmark_render.py", "camera-movie.blend", "1", "2", timings]
    if sys.platform != "linux":
        command.append("--cpu-only")
    subprocess.run(command, check=True, timeout=180)
    runs = json.loads(timings.read_text(encoding="utf-8"))["runs"]
    assert "movie_read" in runs and "grade_cpu" in runs
    if sys.platform == "linux":
        assert runs["grade_gpu"]["compositor_device"] == "GPU", runs
        assert runs["grade_gpu"]["gpu_execution"] in {"hardware", "software", "unknown"}, runs
    for run in runs.values():
        assert run["status"] == "completed" and run["frames"] == 2 and run["frames_per_second"] > 0, run
