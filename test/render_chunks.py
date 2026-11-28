import hashlib
import os
import signal
import subprocess
import sys
import time


def exercise_cancellation(runtime, fixture):
    if os.name == "nt":
        return
    worker_script = """
import os
import sys
import time
from pathlib import Path

Path(sys.argv[1]).write_text(str(os.getpid()))
time.sleep(30)
"""
    supervisor_script = """
import signal
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import render_chunks

signal.signal(signal.SIGTERM, render_chunks.request_stop)
with render_chunks.job_lock(Path(sys.argv[2])):
    render_chunks.run_worker([sys.executable, "-c", sys.argv[3], sys.argv[4]])
"""
    pidfile = fixture / "worker.pid"
    with subprocess.Popen([
        sys.executable, "-c", supervisor_script, runtime, fixture / "cancel.lock", worker_script, pidfile,
    ]) as supervisor:
        deadline = time.monotonic() + 10
        while not (pidfile.exists() and pidfile.stat().st_size):
            assert supervisor.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
        supervisor.terminate()
        assert supervisor.wait(timeout=10) == 128 + signal.SIGTERM
    worker_pid = int(pidfile.read_text())
    try:
        os.kill(worker_pid, 0)
    except ProcessLookupError:
        return
    raise AssertionError(f"Worker {worker_pid} outlived its supervisor")


def exercise_chunks(scratch, fixture, checkpoint, tools, env, centers, raster_samples):
    exercise_cancellation(scratch / ".cine3", fixture)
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
    plate = fixture / "plate0003.png"
    original = plate.stat()
    os.utime(plate, ns=(original.st_atime_ns, original.st_mtime_ns + 2000000000))
    assert "Render inputs or settings changed" in run(*options, success=False)
    assert not output.exists()
    os.utime(plate, ns=(original.st_atime_ns, original.st_mtime_ns))
    messages = run(*options)
    assert "Reusing frames 12 through 13" in messages
    assert "Rendering frames 16 through 16" in messages
    assert first_segment.stat().st_mtime_ns == first_stamp
    samples = raster_samples(tools["ffmpeg"], output, 96, 64)
    assert len(samples) == 5
    assert all(abs(center - expected) <= 6 for (_, center, _), expected in zip(samples, centers[1:])), samples
