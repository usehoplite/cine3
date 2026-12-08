import atexit
import importlib.util
import os
import sys
import traceback
from pathlib import Path
from uuid import uuid4

import bpy
from bpy.app.handlers import persistent

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eevee import select_eevee
from session import exclusive, read_record, write_record


def run():
    project, addon_path, session_id = sys.argv[sys.argv.index("--") + 1:]
    scratch = Path(project)
    runtime = scratch / ".cine3" / "mcp"
    lifetime = exclusive(runtime / "blender.lock", timeout=2)
    lifetime.__enter__()
    atexit.register(lifetime.__exit__, None, None, None)
    if read_record(runtime / "launch.json") != session_id:
        raise RuntimeError("This Blender MCP launch was cancelled")
    if not bpy.data.filepath:
        select_eevee(bpy.context.scene)
    spec = importlib.util.spec_from_file_location("cine3_blender_addon", addon_path)
    addon = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = addon
    spec.loader.exec_module(addon)
    addon.register()
    addon._blendermcp_unregister_auto_start()

    class ProjectServer(addon.BlenderMCPServer):
        needs_checkpoint = False

        def get_addon_info(self):
            return {**super().get_addon_info(), "cine3_session": session_id}

        def execute_command(self, command):
            kind = command.get("type", "")
            if not kind.startswith(("get_", "list_", "search_", "describe_", "pick_", "poll_")) and kind not in {
                "ping", "bpy_api_lookup", "drain_human_activity"
            }:
                self.needs_checkpoint = True
            return super().execute_command(command)

    server = ProjectServer(host="127.0.0.1", port=0)
    bpy.types.blendermcp_server = server
    server.start()
    if not server.running:
        raise RuntimeError("Could not open the Blender MCP listener")
    port = server.socket.getsockname()[1]
    server.port = port
    bpy.context.scene.blendermcp_server_running = True
    record = {"state": "running", "project": project, "session": session_id,
              "host": server.host, "port": port, "pid": os.getpid(), "blend": bpy.data.filepath or None}

    @persistent
    def track_checkpoint(_):
        server.needs_checkpoint = False
        record["blend"] = bpy.data.filepath or None
        write_record(runtime / "session.json", record)

    bpy.app.handlers.save_post.append(track_checkpoint)

    @persistent
    def scene_loaded(filepath):
        bpy.context.scene.blendermcp_server_running = server.running
        track_checkpoint(filepath)

    bpy.app.handlers.load_post.append(scene_loaded)
    handled = None
    published = False

    def poll_control():
        nonlocal handled, published
        if not published:
            if read_record(runtime / "launch.json") != session_id:
                server.stop()
                bpy.ops.wm.quit_blender()
                return None
            write_record(runtime / "session.json", record)
            published = True
        if not server.running and record["state"] != "disconnected":
            record["state"] = "disconnected"
            write_record(runtime / "session.json", record)
        request = read_record(runtime / "stop.json") or {}
        if request.get("session") != session_id or request.get("id") == handled:
            return 0.25
        handled = request["id"]
        recovery = None
        try:
            if bpy.data.is_dirty or server.needs_checkpoint:
                recovery = scratch / "progress" / f"mcp-recovery-{uuid4().hex}.blend"
                result = bpy.ops.wm.save_as_mainfile(filepath=str(recovery), copy=True, relative_remap=True)
                if "FINISHED" not in result:
                    raise RuntimeError(f"Could not save {recovery}")
            server.stop()
            write_record(runtime / "stop-result.json", {**request, "recovery": str(recovery) if recovery else None})
            bpy.ops.wm.quit_blender()
            return None
        except Exception as error:
            traceback.print_exc()
            write_record(runtime / "stop-result.json", {**request, "error": str(error)})
            return 0.25

    bpy.app.timers.register(poll_control, first_interval=0.05, persistent=True)


run()
