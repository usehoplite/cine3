import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender_environment import blender_environment
from render_chunks import check_file_outputs
from render_settings import add_render_options, checked_frames, render_options


def benchmark_scene():
    import bpy

    mode, first, last, movie_node, result_path, options = sys.argv[sys.argv.index("--") + 1:]
    first, last = int(first), int(last)
    scene = bpy.context.scene
    tree = scene.node_tree
    if not scene.use_nodes or not tree or not scene.render.use_compositing:
        raise ValueError("The checkpoint needs an enabled compositor graph")
    if scene.render.use_sequencer and scene.sequence_editor and scene.sequence_editor.strips:
        raise ValueError("Choose a checkpoint that renders the compositor instead of the sequencer")
    check_file_outputs(scene)
    plate = tree.nodes.get(movie_node)
    if not plate or plate.type != "IMAGE" or not plate.image or plate.image.source != "MOVIE":
        raise ValueError(f"Choose a compositor Image node containing a movie with --movie-node: {movie_node}")
    source = Path(bpy.path.abspath(plate.image.filepath, library=plate.image.library)).resolve(strict=True)
    if not plate.frame_start <= first <= last < plate.frame_start + plate.frame_duration:
        raise ValueError("Choose a frame range within the movie node's active frames")
    composites = [node for node in tree.nodes if node.type == "COMPOSITE" and node.inputs["Image"].is_linked]
    if len(composites) != 1:
        raise ValueError("The benchmark needs one connected Composite output")
    scene.render.compositor_device = "GPU" if mode == "grade_gpu" else "CPU"
    if mode == "movie_read":
        tree.links.new(plate.outputs["Image"], composites[0].inputs["Image"])
    started = time.perf_counter()
    for frame in checked_frames(scene, first, last, json.loads(options)):
        if bpy.ops.render.render() != {"FINISHED"}:
            raise RuntimeError(f"Render failed at frame {frame}")
    elapsed = time.perf_counter() - started
    count = last - first + 1
    result = {
        "status": "completed", "blender_version": bpy.app.version_string, "source": str(source),
        "compositor_device": scene.render.compositor_device, "frames": count, "seconds": elapsed,
        "frames_per_second": count / elapsed,
        "width": scene.render.resolution_x * scene.render.resolution_percentage // 100,
        "height": scene.render.resolution_y * scene.render.resolution_percentage // 100,
    }
    if mode == "grade_gpu":
        import gpu

        result["gpu_execution"] = "unknown"
        try:
            result.update(gpu_backend=gpu.platform.backend_type_get(), gpu_renderer=gpu.platform.renderer_get(),
                          gpu_device_type=gpu.platform.device_type_get())
            if result["gpu_device_type"] == "SOFTWARE":
                result["gpu_execution"] = "software"
            elif result["gpu_device_type"] in {"APPLE", "NVIDIA", "AMD", "INTEL", "QUALCOMM"}:
                result["gpu_execution"] = "hardware"
        except (RuntimeError, SystemError) as error:
            result["gpu_info_error"] = str(error)
    Path(result_path).write_text(json.dumps(result), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("report", type=Path)
    parser.add_argument("--movie-node", default="Plate")
    parser.add_argument("--cpu-only", action="store_true")
    add_render_options(parser)
    args = parser.parse_args()
    if args.last < args.first:
        parser.error("Choose an inclusive frame range")
    if args.report.exists():
        raise FileExistsError(args.report)
    checkpoint = args.checkpoint.resolve(strict=True)
    project = Path.cwd()
    tools = json.loads((project / ".cine3/tools.json").read_text(encoding="utf-8"))
    environment = blender_environment(project)
    results = {}
    modes = ["movie_read", "grade_cpu"] if args.cpu_only else ["movie_read", "grade_cpu", "grade_gpu"]
    with tempfile.TemporaryDirectory() as temporary:
        for mode in modes:
            result_path = Path(temporary) / (mode + ".json")
            command = [
                tools["blender"], "-b", checkpoint, "--python-exit-code", "1", "-P", Path(__file__).resolve(),
                "--", mode, str(args.first), str(args.last), args.movie_node, result_path,
                json.dumps(render_options(args)),
            ]
            run = subprocess.run(command, cwd=project, env=environment, stdin=subprocess.DEVNULL)
            if run.returncode or not result_path.exists():
                results[mode] = {"status": "failed", "exit_code": run.returncode}
                break
            results[mode] = json.loads(result_path.read_text(encoding="utf-8"))
    report = {"checkpoint": str(checkpoint), "first": args.first, "last": args.last,
              "movie_node": args.movie_node, "render_settings": render_options(args), "runs": results}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(json.dumps(report, indent=2))
    if any(result["status"] == "failed" for result in results.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        benchmark_scene()
    else:
        main()
