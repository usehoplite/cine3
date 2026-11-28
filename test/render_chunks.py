import hashlib
import subprocess
import sys


def exercise_chunks(scratch, fixture, checkpoint, tools, env, centers, raster_samples):
    output = fixture / "chunked grade.mp4"
    job = fixture / ".chunked grade.mp4.chunks"
    command = [sys.executable, scratch / ".cine3/render_chunks.py", checkpoint, output,
               "--compositor-device", "CPU", "--start", "12", "--end", "16"]
    options = ["--batch-frames", "2"]

    def run(*args, success=True):
        result = subprocess.run([*command, *args], env=env, capture_output=True, text=True, timeout=180)
        assert (result.returncode == 0) == success, (result.stdout, result.stderr)
        return result.stdout + result.stderr

    run(*options)
    reference = hashlib.sha256(output.read_bytes()).digest()
    run(*options, success=False)
    assert hashlib.sha256(output.read_bytes()).digest() == reference
    output.unlink()
    first_segment = job / "frames-12-13.mp4"
    last_segment = job / "frames-16-16.mp4"
    first_stamp = first_segment.stat().st_mtime_ns
    last_segment.write_bytes(b"incomplete segment")
    assert "Render inputs or settings changed" in run("--batch-frames", "3", success=False)
    assert not output.exists()
    messages = run(*options)
    assert "Reusing frames 12 through 13" in messages
    assert "Rendering frames 16 through 16" in messages
    assert first_segment.stat().st_mtime_ns == first_stamp
    samples = raster_samples(tools["ffmpeg"], output, 96, 64)
    assert len(samples) == 5
    assert all(abs(center - expected) <= 6 for (_, center, _), expected in zip(samples, centers[1:])), samples
