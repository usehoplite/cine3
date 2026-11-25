import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def render_chunk():
    import bpy

    first, last, directory = sys.argv[sys.argv.index("--") + 1:]
    scene = bpy.context.scene
    first, last = int(first), int(last)
    if not scene.frame_start <= first <= last <= scene.frame_end:
        raise ValueError(f"Range {first}–{last} is outside {scene.frame_start}–{scene.frame_end}")
    if scene.render.is_movie_format or scene.render.use_multiview:
        raise ValueError("Choose a single-view image sequence for parallel rendering")
    trees = [scene.node_tree] if scene.use_nodes else []
    seen = set()
    while trees:
        tree = trees.pop()
        if tree is None or tree in seen:
            continue
        seen.add(tree)
        if any(node.type == "OUTPUT_FILE" and not node.mute for node in tree.nodes):
            raise ValueError("Render checkpoints with active auxiliary File Output nodes directly in Blender")
        trees.extend(n.node_tree for n in tree.nodes if n.type == "GROUP" and not n.mute)
    scene.frame_start = first
    scene.frame_end = last
    scene.frame_step = 1
    scene.render.filepath = str(Path(directory) / "frame.######")
    scene.render.use_file_extension = True
    bpy.ops.render.render(animation=True)
    for frame in range(first, last + 1):
        output = Path(scene.render.frame_path(frame=frame))
        if not output.is_file() or output.stat().st_size == 0:
            raise RuntimeError(f"Missing render for frame {frame}: {output}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    frames = args.last - args.first + 1
    if args.workers < 1 or frames < 1:
        parser.error("Supply a positive worker count and an inclusive frame range")
    checkpoint = args.checkpoint.resolve(strict=True)
    project = Path.cwd()
    manifest = project / ".cine3/tools.json"
    tools = json.loads(manifest.read_text(encoding="utf-8"))
    workers = min(frames, args.workers, os.cpu_count() or 1)
    threads = max(1, (os.cpu_count() or 1) // workers)
    directory = args.directory.resolve()
    directory.mkdir(parents=True, exist_ok=False)
    active = {}
    try:
        for index in range(workers):
            first = args.first + frames * index // workers
            last = args.first + frames * (index + 1) // workers - 1
            command = [tools["blender"], "-b", checkpoint, "-t", str(threads), "--python-exit-code", "1",
                       "-P", Path(__file__).resolve(), "--", str(first), str(last), directory]
            process = subprocess.Popen(command, cwd=project, stdin=subprocess.DEVNULL)
            active[process] = first, last
        while active:
            for process, span in list(active.items()):
                code = process.poll()
                if code is not None:
                    del active[process]
                    if code:
                        raise RuntimeError(f"Blender exited with status {code} on frames {span}")
            if active:
                time.sleep(0.2)
    finally:
        for process in active:
            process.terminate()
        for process in active:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    if "bpy" in sys.modules:
        render_chunk()
    else:
        main()
