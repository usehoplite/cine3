import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

from control import main as control


CLI = Path(__file__).resolve()
SCRATCH = CLI.parents[2]


def descriptor():
    return {"command": sys.executable, "args": ["-E", "-s", str(CLI), "serve"]}


async def execute(script):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    code = script.read_text(encoding="utf-8")
    server = StdioServerParameters(**descriptor(), env=dict(os.environ))
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            result = await client.call_tool("execute_blender_code", {"code": code})
    output = "\n".join(item.text for item in result.content if item.type == "text")
    success = not result.isError and output.startswith("Code executed successfully:")
    print(output, file=sys.stdout if success else sys.stderr)
    return 0 if success else 1


def main():
    parser = argparse.ArgumentParser(prog="cine3-mcp", description="Control this project's Blender MCP session")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("start", help="open a project Blender session").add_argument("checkpoint", nargs="?", type=Path)
    commands.add_parser("status", help="print the project session state as JSON")
    commands.add_parser("stop", help="close the project Blender session")
    commands.add_parser("config", help="print the stdio command and arguments for an MCP client")
    commands.add_parser("serve", help="serve Blender tools to an MCP client over stdio")
    commands.add_parser("exec", help="run a bpy script in the live session via MCP").add_argument("script", type=Path)
    args = parser.parse_args()
    if args.command == "config":
        print(json.dumps(descriptor(), indent=2))
        return 0
    if args.command == "serve":
        from serve import serve
        serve(SCRATCH)
        return 0
    if args.command == "exec":
        return asyncio.run(execute(args.script))
    lifecycle = ["--project", str(SCRATCH), args.command]
    if args.command == "start":
        settings = json.loads((CLI.parent / "settings.json").read_text(encoding="utf-8"))
        lifecycle.extend(["--addon", settings["addon"]])
        if args.checkpoint:
            lifecycle.append(str(args.checkpoint.resolve()))
    return control(lifecycle)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(str(exc))
