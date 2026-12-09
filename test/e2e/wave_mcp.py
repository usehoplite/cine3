import asyncio
import json
import os
import subprocess
import tempfile
import tomllib
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def connect(server, env):
    async with stdio_client(StdioServerParameters(**server, env=env)) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            result = await client.initialize()
            assert result.serverInfo.name == "wave"
            catalog = await client.list_tools()
            expected = {
                "list_projects", "open_project", "start_session", "finish_session", "save_project",
                "transcribe_media", "edit_video", "generate_captions", "apply_commands", "render_frames",
            }
            assert expected <= {tool.name for tool in catalog.tools}


async def main():
    root = Path.cwd().parent
    server = json.loads((root / ".mcp.json").read_bytes())["mcpServers"]["wave"]
    assert tomllib.loads((root / ".codex/config.toml").read_text())["mcp_servers"]["wave"] == server
    assert server["command"] == json.loads(Path(".cine3/tools.json").read_bytes())["wave"]
    with tempfile.TemporaryDirectory() as profile:
        env = dict(os.environ, WAVE_USER_DATA=profile)
        host = subprocess.Popen([server["command"]], env=env)
        try:
            async with asyncio.timeout(90):
                while not (Path(profile) / "mcp/connection.json").is_file():
                    assert host.poll() is None, host.returncode
                    await asyncio.sleep(0.25)
                await connect(server, env)
        finally:
            host.terminate()
            try:
                host.wait(timeout=10)
            except subprocess.TimeoutExpired:
                host.kill()
                host.wait()


if __name__ == "__main__":
    asyncio.run(main())
