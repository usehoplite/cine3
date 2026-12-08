import hashlib
import json
import os
import struct
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from chunk_scenarios import exercise_chunks


def run_render(tools, env, *args, success=True):
    command = [tools["blender"], "-b", *args]
    result = subprocess.run(command, capture_output=True, text=True, env=env, timeout=180)
    assert (result.returncode == 0) == success, (command, result.stdout, result.stderr)
    return result.stdout


def raster_samples(ffmpeg, path, width, height):
    pixels = subprocess.run(
        [ffmpeg, "-v", "error", "-i", path, "-an", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"],
        check=True, capture_output=True, timeout=30,
    ).stdout
    size = width * height * 3
    assert len(pixels) % size == 0, (path, len(pixels))
    return [
        [pixels[start + (height // 2 * width + x) * 3] for x in (width // 8, width // 2, 7 * width // 8)]
        for start in range(0, len(pixels), size)
    ]


def check_chunk_codecs(scratch, fixture, tools, env, centers):
    command = [tools["python"], scratch / ".cine3/render_chunks.py"]
    options = ["--batch-frames", "2", "--start", "11", "--end", "13", "--compositor-device", "CPU"]
    audio_output = fixture / "audio.mp4"
    rejected = subprocess.run([*command, fixture / "audio.blend", audio_output, *options],
                              env=env, capture_output=True, text=True, timeout=60)
    assert rejected.returncode and "Choose No Audio" in rejected.stdout + rejected.stderr, rejected
    assert not audio_output.exists()
    for codec, suffix in (("hevc", ".mp4"), ("prores", ".mov")):
        checkpoint = fixture / f"{codec}.blend"
        if not checkpoint.exists():
            print(f"Blender's video codec enum omits {codec}", flush=True)
            continue
        movie = checkpoint.with_suffix(suffix)
        subprocess.run([*command, checkpoint, movie, *options], env=env, check=True, timeout=180)
        data = json.loads(subprocess.check_output([
            tools["ffprobe"], "-v", "error", "-show_entries",
            "stream=codec_name,width,height,time_base:frame=pts", "-of", "json", movie,
        ], timeout=30))
        stream, = data["streams"]
        assert (stream["codec_name"], stream["width"], stream["height"]) == (codec, 96, 64), stream
        times = [int(frame["pts"]) * Fraction(stream["time_base"]) for frame in data["frames"]]
        assert times == [i * Fraction(1001, 24000) for i in range(3)], times
        samples = raster_samples(tools["ffmpeg"], movie, 96, 64)
        assert len(samples) == 3, samples
        for (black, center, white), expected in zip(samples, centers):
            assert black < 15 and white > 240 and abs(center - expected) <= 8, (codec, samples)


def exercise(scratch, fixture, tools):
    env = dict(os.environ, OCIO=json.loads((scratch / ".cine3/blender-env.json").read_bytes())["OCIO"])
    checkpoint = fixture / "edit.blend"
    first_plate = fixture / "plate0001.png"
    output = fixture / "edit.mp4"
    frames = bytearray()
    centers = (50, 75, 100, 130, 165, 200)
    for center in centers:
        row = bytes(24 * 3) + bytes([center]) * (48 * 3) + bytes([255]) * (24 * 3)
        frames.extend(row * 64)
    subprocess.run([
        tools["ffmpeg"], "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "96x64",
        "-i", "pipe:0", fixture / "plate%04d.png",
    ], input=frames, check=True, timeout=30)
    setup = f"""
import bpy
from pathlib import Path
scene = bpy.context.scene
render = scene.render
render.engine = "CYCLES"
scene.cycles.samples = 1
render.resolution_x, render.resolution_y, render.resolution_percentage = 96, 64, 75
render.fps, render.fps_base = 24, 1.001
scene.frame_start, scene.frame_end, scene.frame_step = 11, 16, 3
scene.view_settings.view_transform = "Standard"
scene.display_settings.display_device = "sRGB"
if hasattr(render.image_settings, "media_type"):
    render.image_settings.media_type = "VIDEO"
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
render.ffmpeg.audio_codec = "NONE"
render.ffmpeg.constant_rate_factor = "HIGH"
render.filepath = "//original-movie"
if hasattr(scene, "compositing_node_group"):
    tree = bpy.data.node_groups.new("Edit", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    composite = tree.nodes.new("NodeGroupOutput")
else:
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    composite = tree.nodes.new("CompositorNodeComposite")
plate = tree.nodes.new("CompositorNodeImage")
plate.image = bpy.data.images.load({str(first_plate)!r})
plate.image.source = "SEQUENCE"
plate.frame_start, plate.frame_duration = 11, 6
tree.links.new(plate.outputs["Image"], composite.inputs["Image"])
side_output = tree.nodes.new("CompositorNodeOutputFile")
if hasattr(side_output, "directory"):
    side_output.directory = {str(fixture / "intermediates")!r}
    side_output.format.media_type = "IMAGE"
    side_output.file_output_items.new("RGBA", "Image")
else:
    side_output.base_path = {str(fixture / "intermediates")!r}
side_output.format.file_format = "TIFF"
tree.links.new(plate.outputs["Image"], side_output.inputs[0])
scene.frame_set(11)
bpy.ops.wm.save_as_mainfile(filepath={str(checkpoint)!r})
directory = Path(bpy.data.filepath).parent
encoder = render.ffmpeg
encoder.audio_codec = "AAC"
bpy.ops.wm.save_as_mainfile(filepath=str(directory / "audio.blend"), copy=True)
encoder.audio_codec = "NONE"
codecs = [item.identifier for item in encoder.bl_rna.properties["codec"].enum_items]
assert "H264" in codecs, codecs
for name, container, candidates in (("hevc", "MPEG4", ("H265", "HEVC")), ("prores", "QUICKTIME", ("PRORES",))):
    codec = next((item for item in candidates if item in codecs), None)
    if codec:
        encoder.format = container
        encoder.codec = codec
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(directory / (name + ".blend")), copy=True)
"""
    run_render(tools, env, "--factory-startup", "--python-exit-code", "1", "--python-expr", setup)
    checksum = hashlib.sha256(checkpoint.read_bytes()).digest()
    command = [checkpoint, "--python-exit-code", "1", "-P"]
    qc = scratch / ".cine3/render_qc.py"
    stream = scratch / ".cine3/render_stream.py"
    gpu_scene = [checkpoint, "--python-exit-code", "1", "--python-expr",
                 "import bpy; bpy.context.scene.render.compositor_device = 'GPU'", "-P"]
    cpu = ["--compositor-device", "CPU"]
    before = set((scratch / "progress").iterdir())
    qc_log = run_render(tools, env, *gpu_scene, qc, "--", *cpu, "11", "13", "16")
    assert "Compositor device setting: CPU" in qc_log, qc_log
    review_dir, = set((scratch / "progress").iterdir()) - before
    images = sorted(review_dir.glob("*.png"))
    assert len(images) == 3, images
    for image, expected in zip(images, (50, 100, 200)):
        assert struct.unpack(">II", image.read_bytes()[16:24]) == (48, 32)
        (black, center, white), = raster_samples(tools["ffmpeg"], image, 48, 32)
        assert black < 5 and white > 250 and abs(center - expected) <= 4, (image, black, center, white)

    flip_setup = """
import bpy
scene = bpy.context.scene
tree = getattr(scene, "compositing_node_group", None) or scene.node_tree
composite = next(node for node in tree.nodes if node.bl_idname in {"NodeGroupOutput", "CompositorNodeComposite"})
source = composite.inputs["Image"].links[0].from_socket
flip = tree.nodes.new("CompositorNodeFlip")
if "Flip X" in flip.inputs:
    flip.inputs["Flip X"].default_value = True
tree.links.new(source, flip.inputs["Image"])
tree.links.new(flip.outputs["Image"], composite.inputs["Image"])
"""
    scene_scale = """
scale = tree.nodes.new("CompositorNodeScale")
if "Type" in scale.inputs:
    scale.inputs["Type"].default_value = "Scene Size"
else:
    scale.space = "SCENE_SIZE"
tree.links.new(source, scale.inputs["Image"])
tree.links.new(scale.outputs["Image"], flip.inputs["Image"])
"""
    for graph, options in ((flip_setup, []), (flip_setup + scene_scale, ["--scene-scaled"])):
        before = set((scratch / "progress").iterdir())
        run_render(tools, env, checkpoint, "--python-exit-code", "1", "--python-expr", graph, "-P", qc, "--", *options, "13")
        spatial_review, = set((scratch / "progress").iterdir()) - before
        flipped, = spatial_review.glob("*.png")
        assert struct.unpack(">II", flipped.read_bytes()[16:24]) == (48, 32)
        (white, center, black), = raster_samples(tools["ffmpeg"], flipped, 48, 32)
        assert black < 5 and white > 250 and abs(center - 100) <= 4, (white, center, black)

    proof = fixture / "proof.mp4"
    proof_log = run_render(tools, env, *gpu_scene, stream, "--", proof, *cpu, "--start", "12", "--end", "14")
    assert "Compositor device setting: CPU" in proof_log, proof_log
    run_render(tools, env, *command, stream, "--", output)
    decoded = {}
    for movie, source_levels in ((proof, centers[1:4]), (output, centers)):
        metadata = subprocess.check_output([
            tools["ffprobe"], "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", movie,
        ], timeout=30)
        track, = json.loads(metadata)["streams"]
        assert (track["width"], track["height"], track["codec_name"]) == (96, 64, "h264"), track
        assert track["avg_frame_rate"] == "24000/1001" and int(track["nb_frames"]) == len(source_levels), track
        samples = raster_samples(tools["ffmpeg"], movie, 96, 64)
        assert len(samples) == len(source_levels), samples
        assert all(black < 12 and white > 243 for black, center, white in samples), samples
        for sample, expected in zip(samples, source_levels):
            assert abs(sample[1] - expected) <= 6, (movie, sample, expected)
        decoded[movie] = samples
    assert abs(decoded[proof][1][1] - decoded[output][2][1]) <= 4, decoded
    original = proof.read_bytes()
    run_render(tools, env, *command, stream, "--", proof, success=False)
    assert proof.read_bytes() == original
    assert hashlib.sha256(checkpoint.read_bytes()).digest() == checksum
    assert not list(fixture.rglob("*.tif*"))
    exercise_chunks(scratch, fixture, checkpoint, tools, env, centers, raster_samples)
    check_chunk_codecs(scratch, fixture, tools, env, centers)


if __name__ == "__main__":
    scratch = Path.cwd()
    tools = json.loads((scratch / ".cine3/tools.json").read_bytes())
    with tempfile.TemporaryDirectory(dir=scratch / "progress") as directory:
        exercise(scratch, Path(directory), tools)
