import asyncio
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory


def cli(scratch, *args):
    command = scratch / ".cine3" / "commands" / ("cine3-mcp.cmd" if os.name == "nt" else "cine3-mcp")
    result = subprocess.run([command, *args], cwd=scratch, text=True, stdout=subprocess.PIPE, timeout=120, check=True)
    return result.stdout


def initialize_peer(scratch, peer, server):
    project_module = (Path(__file__).resolve().parents[1] / "lib/project.mjs").as_uri()
    native = (scratch / ".cine3/tools.json").read_text(encoding="utf-8")
    settings = json.loads((scratch / ".cine3/mcp/settings.json").read_text(encoding="utf-8"))
    settings["python"] = server["command"]
    ocio = json.loads((scratch / ".cine3/blender-env.json").read_text(encoding="utf-8"))["OCIO"]
    setup = (
        "const { prepareProject, initializeProject } = await import(process.argv[1]); "
        "const scratch = await prepareProject(process.cwd()); "
        "await initializeProject(scratch, JSON.parse(process.argv[2]), process.argv[3], JSON.parse(process.argv[4]))"
    )
    subprocess.run(["node", "--input-type=module", "-e", setup, project_module, native, ocio, json.dumps(settings)],
                   cwd=peer, check=True)
    return peer / "cinescratch"


async def run_client(scratch, peer, server):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    checkpoint = scratch / "progress" / "grade through mcp.blend"
    assert not checkpoint.exists()
    assert json.loads(cli(scratch, "status"))["state"] == "stopped"
    assert json.loads(cli(peer, "status"))["state"] == "stopped"
    assert json.loads(cli(scratch, "config")) == server
    stdio = StdioServerParameters(**server, env=dict(os.environ))
    async with stdio_client(stdio) as (reader, writer), ClientSession(reader, writer) as client:
        await client.initialize()
        catalog = {item.name for item in (await client.list_tools()).tools}
        assert {"get_scene_info", "execute_blender_code"} <= catalog

        async def call(tool, args):
            result = await client.call_tool(tool, args)
            return "\n".join(item.text for item in result.content if item.type == "text")

        try:
            stopped = await call("get_scene_info", {})
            assert "cine3-mcp start" in stopped, stopped
            with ThreadPoolExecutor(max_workers=2) as workers:
                starts = [workers.submit(cli, scratch, "start") for _ in range(2)]
                active, repeated = [json.loads(start.result()) for start in starts]
            assert active["state"] == "running" and active["host"] == "127.0.0.1" and active["port"] > 0
            assert repeated["session"] == active["session"]
            scene = await call("get_scene_info", {})
            assert "Cube" in scene, scene

            graph = """
import bpy
scene = bpy.context.scene
assert scene.blendermcp_server_running and bpy.types.blendermcp_server.port > 0
if hasattr(scene, "compositing_node_group"):
    tree = bpy.data.node_groups.new("Grade", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    output = tree.nodes.new("NodeGroupOutput")
else:
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("CompositorNodeComposite")
source = tree.nodes.new("CompositorNodeRLayers")
exposure = tree.nodes.new("CompositorNodeExposure")
exposure.name = "Window exposure"
exposure.inputs["Exposure"].default_value = 0.5
tree.links.new(source.outputs["Image"], exposure.inputs["Image"])
tree.links.new(exposure.outputs["Image"], output.inputs["Image"])
"""
            graph += f"bpy.ops.wm.save_as_mainfile(filepath={str(checkpoint)!r})\nprint('saved compositor')"
            saved = await call("execute_blender_code", {"code": graph})
            assert "saved compositor" in saved and checkpoint.is_file(), saved
            assert Path(json.loads(cli(scratch, "status"))["blend"]) == checkpoint
            script = scratch / "read graph.py"
            script.write_text(
                'import bpy\nscene = bpy.context.scene\n'
                'tree = getattr(scene, "compositing_node_group", None) or scene.node_tree\n'
                'node = tree.nodes["Window exposure"]\n'
                'print("exposure", node.inputs["Exposure"].default_value, "links", len(tree.links))\n',
                encoding="utf-8",
            )
            assert "exposure 0.5 links 2" in cli(scratch, "exec", str(script))
            peer_session = json.loads(cli(peer, "start"))
            assert peer_session["port"] != active["port"] and peer_session["session"] != active["session"]
            assert json.loads(cli(peer, "stop"))["state"] == "stopped"
            assert json.loads(cli(scratch, "status"))["session"] == active["session"]

            edit = script.read_text(encoding="utf-8") + 'node.inputs["Exposure"].default_value = 1.25\n'
            edited = await call("execute_blender_code", {"code": edit})
            assert "Code executed successfully:" in edited, edited
            close = json.loads(cli(scratch, "stop"))
            assert close["state"] == "stopped"
            recovery = Path(close["recovery"])
            assert recovery.parent == checkpoint.parent and recovery != checkpoint and recovery.is_file()
            assert json.loads(cli(scratch, "stop"))["state"] == "stopped"
            assert "cine3-mcp start" in await call("get_scene_info", {})
            resumed = json.loads(cli(scratch, "start", str(checkpoint)))
            assert Path(resumed["blend"]) == checkpoint and resumed["session"] != active["session"]
            probe = {"code": script.read_text(encoding="utf-8")}
            reopened = await call("execute_blender_code", probe)
            assert "exposure 0.5 links 2" in reopened, reopened
            cli(scratch, "stop")
            cli(scratch, "start", str(recovery))
            recovered = await call("execute_blender_code", probe)
            assert "exposure 1.25 links 2" in recovered, recovered
        finally:
            cli(peer, "stop")
            cli(scratch, "stop")


if __name__ == "__main__":
    root = Path.cwd().resolve()
    scratch = root / "cinescratch"
    server = json.loads((root / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["cine3_blender"]
    if sys.argv[1:] == ["--client"]:
        with TemporaryDirectory(prefix="cine3 peer ") as directory:
            peer = initialize_peer(scratch, Path(directory), server)
            asyncio.run(run_client(scratch, peer, server))
    else:
        subprocess.run([server["command"], "-I", str(Path(__file__).resolve()), "--client"], check=True, timeout=600)
