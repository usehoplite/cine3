import asyncio
import json
import subprocess
import tempfile
import tomllib
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    root = Path.cwd().parent
    server = json.loads((root / ".mcp.json").read_bytes())["mcpServers"]["fontpool"]
    assert tomllib.loads((root / ".codex/config.toml").read_text())["mcp_servers"]["fontpool"] == server
    tools = json.loads(Path(".cine3/tools.json").read_bytes())
    assert server == {"command": tools["node"], "args": [tools["fontpool"]]}
    async with stdio_client(StdioServerParameters(**server)) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            assert (await client.initialize()).serverInfo.name == "fontpool"
            assert {"list_fonts", "font_properties", "install_font"} <= {
                tool.name for tool in (await client.list_tools()).tools
            }
            with tempfile.TemporaryDirectory(dir=Path("progress").resolve()) as tmp:
                destination = Path(tmp)
                css = destination / "fonts.css"
                result = await client.call_tool("install_font", {
                    "family": "Fira Code", "targetDir": tmp, "cssPath": str(css),
                    "weights": ["400"], "subsets": ["latin"], "urlPrefix": ".",
                })
                assert not result.isError, result.content
                face = next(destination.glob("*.woff2"))
                assert face.name in css.read_text()
                subprocess.run(["woff2_decompress", face], check=True)
                assert face.with_suffix(".ttf").stat().st_size > 0


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=180))
