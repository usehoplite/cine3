import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory


stop_signal = None


def request_stop(signum, frame):
    global stop_signal
    stop_signal = signum


def check_cancelled():
    if stop_signal is not None:
        raise SystemExit(128 + stop_signal)


def run_worker(command, *, env=None, capture=False):
    check_cancelled()
    with subprocess.Popen(command, env=env, stdout=subprocess.PIPE if capture else None) as process:
        try:
            while True:
                check_cancelled()
                try:
                    output, _ = process.communicate(timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        check_cancelled()
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)
        return output


def inspect_checkpoint(path):
    import bpy

    scene = bpy.context.scene
    encoder = scene.render.ffmpeg
    if (scene.render.image_settings.file_format != "FFMPEG" or
        encoder.format not in {"MPEG4", "QUICKTIME"} or
        encoder.codec not in {"H264", "H265", "HEVC", "PRORES"}):
        raise ValueError("Choose H.264, HEVC or ProRes video in an MP4 or QuickTime container")
    if encoder.audio_codec != "NONE":
        raise ValueError("Choose No Audio in a separate video checkpoint, then mux one continuous audio mix")
    sources = {p for p in bpy.utils.blend_paths(absolute=True, packed=True) if Path(p).is_file()}
    sequences = {bpy.path.abspath(image.filepath, library=image.library)
                 for image in bpy.data.images if image.source == "SEQUENCE" and not image.packed_file}
    for owner in bpy.data.scenes:
        editor = owner.sequence_editor
        if editor is None:
            continue
        strips = editor.strips_all if hasattr(editor, "strips_all") else editor.sequences_all
        for strip in strips:
            if strip.type == "IMAGE":
                directory = Path(bpy.path.abspath(strip.directory, library=owner.library))
                sources.update(str(directory / item.filename) for item in strip.elements)
    path.write_text(json.dumps({
        "sources": sorted(sources), "sequences": sorted(sequences), "start": scene.frame_start, "end": scene.frame_end,
        "container": encoder.format, "version": bpy.app.version_string,
    }))


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1048576), b""):
            check_cancelled()
            checksum.update(block)
    return checksum.hexdigest()


def sequence_files(seed):
    path = Path(seed)
    match = re.fullmatch(r"(.*?)([0-9]+|#+)", path.stem)
    if not match:
        raise ValueError(f"Cannot track this image sequence: {path}. Choose a numbered sequence for resumable rendering")
    prefix, digits = match.groups()
    frame_name = re.compile(re.escape(prefix) + r"[0-9]{" + str(len(digits)) + r",}" + re.escape(path.suffix))
    matches = [entry for entry in path.parent.iterdir() if frame_name.fullmatch(entry.name) and entry.is_file()]
    if not matches:
        raise ValueError(f"No frames found for sequence {path}")
    return matches


def fingerprints(paths, sequences):
    files = set(map(Path, paths))
    for seed in sequences:
        files.update(sequence_files(seed))
    result = {}
    for path in files:
        check_cancelled()
        stat = path.stat()
        result[str(path)] = [stat.st_size, stat.st_mtime_ns]
    return result


@contextmanager
def job_lock(path):
    with path.open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError(f"Cannot lock {path.parent}; another render may be running") from exc
        yield


def save_state(path, state):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state))
    temporary.replace(path)


def probe_segment(ffprobe, movie, expected):
    fields = ("codec_name,codec_tag_string,profile,level,width,height,pix_fmt,sample_aspect_ratio,"
              "color_range,color_space,color_transfer,color_primaries,chroma_location,field_order,"
              "time_base,avg_frame_rate,extradata_hash,start_pts,duration_ts,nb_read_packets")
    report = json.loads(run_worker([
        ffprobe, "-v", "error", "-count_packets", "-show_data_hash", "sha256",
        "-show_entries", f"stream={fields}", "-of", "json", movie,
    ], capture=True))
    streams = report["streams"]
    if len(streams) != 1 or streams[0].get("codec_name") not in {"h264", "hevc", "prores"}:
        raise ValueError(f"Expected one video track in {movie}")
    stream = streams[0]
    frames = int(stream.pop("nb_read_packets"))
    duration = int(stream.pop("duration_ts")) * Fraction(stream["time_base"])
    if frames != expected or stream.pop("start_pts", None) != 0 or duration * Fraction(stream["avg_frame_rate"]) != frames:
        raise ValueError(f"Incorrect frame count or timing in {movie}")
    return stream


def verify_timestamps(ffprobe, movie, rate, time_base, expected):
    output = run_worker([
        ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts",
        "-of", "csv=p=0", movie,
    ], capture=True).decode("ascii")
    stamp = Fraction(1, 1) / (rate * time_base)
    if stamp.denominator != 1:
        raise ValueError("The movie timescale cannot represent the frame rate exactly")
    timestamps = sorted(int(row.split(",")[0]) for row in output.splitlines() if row)
    if len(timestamps) != expected or any(pts != i * stamp.numerator for i, pts in enumerate(timestamps)):
        raise ValueError("The joined movie contains missing, repeated or mistimed video frames")


def join_segments(tools, destination, work, signature, concat, total):
    from render_stream import publish_movie

    job = work.parent
    rate = Fraction(signature["avg_frame_rate"])
    playlist = job / "join.ffconcat"
    playlist.write_text("\n".join(concat) + "\n", encoding="ascii")
    joined = work / ("joined" + destination.suffix.lower())
    run_worker([
        tools["ffmpeg"], "-nostdin", "-n", "-v", "error", "-xerror", "-f", "concat",
        "-auto_convert", "0", "-i", playlist, "-map", "0:v:0", "-c:v", "copy",
        "-tag:v", signature["codec_tag_string"], "-video_track_timescale",
        str(Fraction(signature["time_base"]).denominator), joined,
    ])
    joined_stream = probe_segment(tools["ffprobe"], joined, total)
    if joined_stream != signature:
        raise ValueError("The joined movie changed the video format or frame rate")
    verify_timestamps(tools["ffprobe"], joined, rate, Fraction(joined_stream["time_base"]), total)
    check_cancelled()
    publish_movie(joined, destination)


def render(args, destination, work, runtime):
    tools = json.loads((runtime / "tools.json").read_bytes())
    checkpoint = args.checkpoint.resolve(strict=True)
    checkpoint_stamp = fingerprints([checkpoint], [])
    checkpoint_digest = digest(checkpoint)
    command = [tools["blender"], "-b", checkpoint, "--python-exit-code", "1", "-P"]
    env = os.environ.copy()
    settings = runtime / "blender-env.json"
    if not env.get("OCIO") and settings.is_file():
        env["OCIO"] = json.loads(settings.read_bytes())["OCIO"]
    scene_path = work / "scene.json"
    run_worker([*command, __file__, "--", "--inspect", scene_path], env=env)
    scene = json.loads(scene_path.read_bytes())
    start = scene["start"] if args.start is None else args.start
    end = scene["end"] if args.end is None else args.end
    if not scene["start"] <= start <= end <= scene["end"]:
        raise ValueError(f"Choose frames inside {scene['start']} through {scene['end']}")
    if destination.suffix.lower() != {"MPEG4": ".mp4", "QUICKTIME": ".mov"}[scene["container"]]:
        raise ValueError("Choose the output extension for the checkpoint's movie container")
    paths = [checkpoint, *scene["sources"], tools["blender"], tools["ffmpeg"], tools["ffprobe"]]
    ocio = env.get("OCIO", "")
    if Path(ocio).is_file():
        paths.append(ocio)
    files = fingerprints(paths, scene["sequences"])
    if files[str(checkpoint)] != checkpoint_stamp[str(checkpoint)]:
        raise ValueError("Checkpoint changed during inspection. Restart from a saved checkpoint")
    identity = {
        "checkpoint": str(checkpoint), "sha256": checkpoint_digest, "files": files,
        "ocio": ocio, "version": scene["version"], "start": start, "end": end,
        "batch_frames": args.batch_frames, "device": args.compositor_device,
        "scripts": [digest(Path(__file__)), digest(runtime / "render_stream.py")],
    }
    def check_inputs():
        if fingerprints(paths, scene["sequences"]) != identity["files"]:
            raise ValueError("Inputs changed during rendering. Start again with a fresh output name")

    job = work.parent
    manifest = job / "manifest.json"
    if manifest.exists():
        state = json.loads(manifest.read_bytes())
        if state["identity"] != identity:
            raise ValueError(f"Render inputs or settings changed. Choose a fresh output name or move {job}")
    else:
        state = {"identity": identity, "completed": {}}
        save_state(manifest, state)
    completed = state["completed"]
    device = ["--compositor-device", args.compositor_device] if args.compositor_device else []
    signature = None
    concat = []
    for first in range(start, end + 1, args.batch_frames):
        last = min(first + args.batch_frames - 1, end)
        segment = job / f"frames-{first}-{last}{destination.suffix.lower()}"
        count = last - first + 1
        if segment.name in completed and segment.is_file() and digest(segment) == completed[segment.name]:
            print(f"Reusing frames {first} through {last}", flush=True)
            stream = probe_segment(tools["ffprobe"], segment, count)
        else:
            print(f"Rendering frames {first} through {last}", flush=True)
            pending = work / segment.name
            check_inputs()
            run_worker([
                *command, runtime / "render_stream.py", "--", pending, "--start", str(first),
                "--end", str(last), *device,
            ], env=env)
            stream = probe_segment(tools["ffprobe"], pending, count)
            checksum = digest(pending)
            check_inputs()
            pending.replace(segment)
            completed[segment.name] = checksum
            save_state(manifest, state)
        if signature is None:
            signature = stream
            rate = Fraction(stream["avg_frame_rate"])
        elif stream != signature:
            raise ValueError(f"Incompatible video encoding or timing in {segment}")
        begin_us = round((first - start) * 1000000 / rate)
        end_us = round((last - start + 1) * 1000000 / rate)
        concat.extend([f"file '{segment.name}'", f"duration {end_us - begin_us}us"])
    check_inputs()
    if digest(checkpoint) != identity["sha256"]:
        raise ValueError("Inputs changed during rendering. Start again with a fresh output name")
    join_segments(tools, destination, work, signature, concat, end - start + 1)
    print(destination)


def main():
    from render_stream import add_compositor_device_argument

    parser = argparse.ArgumentParser(description="Render and resume a video-only movie in bounded Blender processes")
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--batch-frames", type=int, default=48)
    add_compositor_device_argument(parser)
    args = parser.parse_args()
    runtime = Path(__file__).resolve().parent
    destination = args.output.parent.resolve() / args.output.name
    if not destination.is_relative_to(runtime.parent) or destination.suffix.lower() not in {".mp4", ".mov"}:
        parser.error("Choose an MP4 or MOV output inside cinescratch")
    if args.batch_frames < 1:
        parser.error("--batch-frames must be positive")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    job = destination.with_name("." + destination.name + ".chunks")
    if job.is_symlink():
        raise ValueError(f"Choose a cache directory inside scratch: {job}")
    job.mkdir(parents=True, exist_ok=True)
    with job_lock(job / "lock"), TemporaryDirectory(dir=job) as work:
        render(args, destination, Path(work), runtime)


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:-1] == ["--inspect"]:
        inspect_checkpoint(Path(sys.argv[-1]))
    else:
        for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            if hasattr(signal, name):
                signal.signal(getattr(signal, name), request_stop)
        main()
