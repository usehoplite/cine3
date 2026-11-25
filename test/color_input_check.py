import json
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
