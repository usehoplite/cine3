import json
import os
import subprocess
from pathlib import Path

import numpy as np
import OpenImageIO as oiio


project = Path.cwd()
tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))
grade = project / ".agents/skills/blender-grading/scripts/grade.py"
builder = [tools["blender"], "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(grade), "--"]


def write_tiff(path, values):
    image = oiio.ImageOutput.create(str(path))
    spec = oiio.ImageSpec(values.shape[1], values.shape[0], 3, oiio.UINT16)
    assert image.open(str(path), spec), image.geterror()
    try:
        assert image.write_image(values), image.geterror()
    finally:
        image.close()


def read_samples(filename):
    image = oiio.ImageInput.open(filename)
    assert image, oiio.geterror()
    try:
        channels = list(image.spec().channelnames)
        frame = image.read_image(format=oiio.FLOAT)
    finally:
        image.close()
    assert frame.shape[:2] == (16, 16), frame.shape
    return frame[8, [4, 12]][:, [channels.index(channel) for channel in "RGB"]]


def xyz_matrix(primaries):
    xy = np.asarray(primaries)
    xyz = np.column_stack((xy, 1 - xy.sum(axis=1))).T
    white = np.array([0.3127, 0.329, 1 - 0.3127 - 0.329]) / 0.329
    return xyz @ np.diag(np.linalg.solve(xyz, white))


rec709 = xyz_matrix([(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)])
sony = xyz_matrix([(0.766, 0.275), (0.225, 0.8), (0.089, -0.087)])
to_rec709 = np.linalg.solve(rec709, sony)
codes = np.array([[420, 420, 420], [601, 97, 97]])
linear = np.where(codes < 171.2102946929,
                  (codes - 95) * 0.01125 / (171.2102946929 - 95),
                  0.19 * 10 ** ((codes - 420) / 261.5) - 0.01)
expected = linear @ to_rec709.T
stripe = np.repeat(np.rint(codes * (65535 / 1023)).astype(np.uint16), 8, axis=0)
frame = np.tile(stripe[None, :, :], (16, 1, 1))
first_plate = project / "log.1011.tif"
camera = project / "camera.blend"
write_tiff(first_plate, frame)
write_tiff(project / "log.1012.tif", frame[:, ::-1, :].copy())
subprocess.run([*builder, first_plate, camera, "--input-space", "sony-slog3-cine",
                "--sequence", "--frames", "2", "--start", "1001", "--fps", "24000/1001",
                "--output", project / "camera-linear.####", "--format", "OPEN_EXR"], check=True, timeout=120)
subprocess.run([tools["blender"], "-b", camera, "-a"], check=True, timeout=120)
for frame_number, reference in [(1001, expected), (1002, expected[::-1])]:
    samples = read_samples(f"camera-linear.{frame_number}.exr")
    np.testing.assert_allclose(samples, reference, atol=0.003, rtol=0)

ocio = json.loads((project / ".cine3/blender-env.json").read_text(encoding="utf-8"))["OCIO"]
merged_env = {**os.environ, "OCIO": ocio}
ocio_scene = project / "ocio-camera.blend"
subprocess.run([*builder, first_plate, ocio_scene, "--input-space", "Sony S-Log3 S-Gamut3.Cine",
                "--output", project / "ocio-camera.####"], check=True, env=merged_env, timeout=120)
subprocess.run([tools["blender"], "-b", ocio_scene, "-f", "1"], check=True, env=merged_env, timeout=120)
np.testing.assert_allclose(read_samples("ocio-camera.0001.exr"), expected, atol=0.003, rtol=0)

views = ["Standard", "AgX", "Filmic", "Khronos PBR Neutral"]
for prefix, env in [("stock", {k: v for k, v in os.environ.items() if k != "OCIO"}), ("merged", merged_env)]:
    script = f"""
import bpy
scene = bpy.context.scene
scene.display_settings.display_device = "sRGB"
image = bpy.data.images.load({str(first_plate)!r})
if {prefix!r} == "merged":
    for name in ["Sony S-Log3 S-Gamut3.Cine", "Sony S-Log3 S-Gamut3", "Panasonic V-Log V-Gamut", "ARRI LogC3 EI800 AWG3"]:
        image.colorspace_settings.name = name
        assert image.colorspace_settings.name == name
image.colorspace_settings.name = "sRGB"
for view in {views!r}:
    scene.view_settings.view_transform = view
    image.save_render({str(project / prefix)!r} + view + ".png", scene=scene)
"""
    subprocess.run([tools["blender"], "-b", "--factory-startup", "--python-exit-code", "1",
                    "--python-expr", script], check=True, env=env, timeout=120)
for view in views:
    np.testing.assert_array_equal(read_samples(f"stock{view}.png"), read_samples(f"merged{view}.png"))

movie_command = [tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                 "-video_size", "16x16", "-framerate", "24000/1001", "-i", "-",
                 "-frames:v", "2", "-c:v", "ffv1"]
one_frame = np.rint(frame / 257).astype(np.uint8)
clip = one_frame.tobytes() + one_frame[:, ::-1, :].tobytes()
movie_source = project / "log-rgb.mkv"
movie_scene = project / "camera-movie.blend"
subprocess.run([*movie_command, "-pix_fmt", "bgr0", movie_source], input=clip, check=True, timeout=60)
subprocess.run([*builder, movie_source, movie_scene, "--input-space", "sony-slog3-cine",
                "--output", project / "camera-movie.####"], check=True, timeout=120)
subprocess.run([tools["blender"], "-b", movie_scene, "-a"], check=True, timeout=120)
for frame_number, reference in [(1, expected), (2, expected[::-1])]:
    np.testing.assert_allclose(read_samples(f"camera-movie.{frame_number:04d}.exr"), reference, atol=0.025, rtol=0)

untagged_source = project / "log-untagged.mkv"
untagged_scene = project / "untagged.blend"
subprocess.run([*movie_command, "-pix_fmt", "yuv420p", untagged_source], input=clip, check=True, timeout=60)
rejected = subprocess.run([*builder, untagged_source, untagged_scene, "--input-space", "sony-slog3-cine",
                           "--output", project / "untagged.####"], capture_output=True, text=True, timeout=120)
assert rejected.returncode and "in_color_matrix" in rejected.stdout + rejected.stderr
assert not untagged_scene.exists()
subprocess.run([*builder, untagged_source, untagged_scene, "--input-space", "sony-slog3-cine",
                "--allow-untagged-movie", "--output", project / "untagged.####"], check=True, timeout=120)
assert untagged_scene.stat().st_size > 1024

avc_source = project / "missing-matrix.mp4"
subprocess.run([tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                "-video_size", "16x16", "-framerate", "24000/1001", "-i", "-",
                "-f", "lavfi", "-i", "sine=duration=0.09", "-map", "1:a", "-map", "0:v",
                "-c:a", "aac", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-colorspace", "unknown",
                "-bsf:v", "h264_metadata=matrix_coefficients=2", str(avc_source)],
               input=clip, check=True, timeout=60)
checker = [tools["python"], project / ".agents/skills/ffmpeg-media/scripts/source_tags.py"]
repaired = project / "repaired.mp4"
report = json.loads(subprocess.check_output([*checker, avc_source, repaired, "--range", "full"], timeout=60))
assert report["path"] == str(repaired) and report["status"] == "repaired", report
probe = [tools["ffprobe"], "-v", "error", "-of", "json"]
streams = json.loads(subprocess.check_output([*probe, "-count_frames", "-show_streams", repaired]))["streams"]
assert [s["codec_name"] for s in streams] == ["aac", "h264"], streams
assert streams[1]["nb_read_frames"] == "2" and streams[1]["avg_frame_rate"] == "24000/1001", streams
frames = json.loads(subprocess.check_output([*probe, "-select_streams", "V:0", "-show_frames", repaired]))["frames"]
for frame_info in frames:
    assert frame_info["color_space"] == "bt709" and frame_info["color_range"] == "pc", frame_info
    assert frame_info.get("color_transfer") in (None, "unknown", "unspecified"), frame_info
    assert frame_info.get("color_primaries") in (None, "unknown", "unspecified"), frame_info
decode = [tools["ffmpeg"], "-v", "error", "-i"]
for args in [
    ["-map", "0:v:0", "-c:v", "copy", "-bsf:v", "h264_mp4toannexb,filter_units=pass_types=1-5", "-f", "h264", "-"],
    ["-map", "0:a:0", "-c:a", "copy", "-f", "adts", "-"],
]:
    assert subprocess.check_output([*decode, str(avc_source), *args]) == subprocess.check_output([
        *decode, str(repaired), *args])
rgb_bytes = subprocess.check_output([*decode, str(avc_source), "-map", "0:v:0", "-frames:v", "1",
                                     "-vf", "scale=in_color_matrix=bt709:in_range=full:out_range=full",
                                     "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
reference = np.frombuffer(rgb_bytes, dtype=np.uint8).reshape(16, 16, 3)[8, [4, 12]] / 255.0
tag_scene = project / "repaired.blend"
subprocess.run([*builder, repaired, tag_scene, "--input-space", "Non-Color",
                "--output", project / "repaired.####"], check=True, timeout=120)
subprocess.run([tools["blender"], "-b", tag_scene, "-f", "1"], check=True, timeout=120)
np.testing.assert_allclose(read_samples("repaired.0001.exr"), reference, atol=3 / 255, rtol=0)
unused = project / "already-tagged.mp4"
report = json.loads(subprocess.check_output([*checker, repaired, unused, "--range", "full"], timeout=60))
assert report["path"] == str(repaired) and not unused.exists(), report
