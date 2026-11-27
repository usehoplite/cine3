import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from uuid import uuid4

from session import current_session, exclusive, read_record, write_record


def start(scratch, runtime, addon, checkpoint):
    active = current_session(scratch)
    if active:
        if active["state"] != "running":
            raise RuntimeError("The Blender window has disconnected its listener. Stop the session and start it again.")
        if checkpoint and str(checkpoint) != active["blend"]:
            raise RuntimeError("A different checkpoint is already open. Save it and stop the session first.")
        return active
    if checkpoint and (checkpoint.suffix.lower() != ".blend" or not checkpoint.is_file()):
        raise ValueError(f"Expected an existing .blend checkpoint at {checkpoint}")
    if not addon.is_file():
        raise FileNotFoundError(f"Blender MCP add-on missing at {addon}")
    tools = read_record(scratch / ".cine3" / "tools.json")
    environment = os.environ.copy()
    settings = read_record(scratch / ".cine3" / "blender-env.json") or {}
    if not environment.get("OCIO") or environment.get("OCIO") == environment.get("CINE3_PROJECT_OCIO"):
        if settings.get("OCIO"):
            environment["OCIO"] = settings["OCIO"]
    environment["BLENDERMCP_NO_UPDATE_CHECK"] = "1"
    command = [tools["blender"], "--factory-startup"]
    if checkpoint:
        command.append(str(checkpoint))
    session_id = uuid4().hex
    command.extend(["--python-exit-code", "1", "--python", str(Path(__file__).with_name("host.py").resolve()),
                    "--", str(scratch), str(addon), session_id])
    if sys.platform.startswith("linux") and not (environment.get("DISPLAY") or environment.get("WAYLAND_DISPLAY")):
        xvfb = shutil.which("xvfb-run")
        if not xvfb:
            raise RuntimeError("Blender MCP needs a display. Set DISPLAY or install Xvfb and xauth for xvfb-run.")
        command[:0] = [xvfb, "-a"]
    log_path = runtime / "blender.log"
    ticket = runtime / "launch.json"
    write_record(ticket, session_id)
    try:
        with log_path.open("wb") as log:
            process = subprocess.Popen(command, cwd=scratch, env=environment, stdin=subprocess.DEVNULL,
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name != "nt",
                                       creationflags=subprocess.DETACHED_PROCESS if os.name == "nt" else 0)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            active = current_session(scratch)
            if active and active["session"] == session_id:
                return active
            if process.poll() is not None:
                raise RuntimeError(f"Blender exited with code {process.returncode}. See {log_path}")
            time.sleep(0.1)
        raise RuntimeError(f"Blender MCP did not start within 90 seconds. See {log_path}")
    finally:
        ticket.unlink(missing_ok=True)


def stop(scratch, runtime):
    active = current_session(scratch)
    if not active:
        (runtime / "launch.json").unlink(missing_ok=True)
        return stopped_state(runtime)
    request = read_record(runtime / "stop.json") or {}
    previous = read_record(runtime / "stop-result.json") or {}
    if request.get("session") != active["session"] or previous.get("error"):
        request = {"session": active["session"], "id": uuid4().hex}
        write_record(runtime / "stop.json", request)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        result = read_record(runtime / "stop-result.json")
        if result and result["id"] == request["id"] and result.get("error"):
            raise RuntimeError(f"Blender kept the scene open: {result['error']}")
        if not current_session(scratch):
            result = read_record(runtime / "stop-result.json") or {}
            if result.get("id") != request["id"]:
                raise RuntimeError("Blender exited before confirming shutdown. Inspect blender.log.")
            return stopped_state(runtime)
        time.sleep(0.1)
    raise RuntimeError("Shutdown is queued. Blender will stop after its current operation. Check status and blender.log.")


def stopped_state(runtime):
    result = read_record(runtime / "stop-result.json") or {}
    previous = read_record(runtime / "session.json") or {}
    state = {"state": "stopped"}
    if result.get("session") == previous.get("session") and result.get("recovery"):
        state["recovery"] = result["recovery"]
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cine3-mcp")
    parser.add_argument("--project", type=Path, required=True)
    subcommands = parser.add_subparsers(dest="action", required=True)
    launch = subcommands.add_parser("start")
    launch.add_argument("--addon", type=Path, required=True)
    launch.add_argument("checkpoint", type=Path, nargs="?")
    subcommands.add_parser("status")
    subcommands.add_parser("stop")
    args = parser.parse_args(argv)
    scratch = args.project.resolve()
    runtime = scratch / ".cine3" / "mcp"
    try:
        if not (scratch / ".cine3" / "tools.json").is_file():
            raise RuntimeError(f"Missing project toolchain in {scratch}. Run cine3-init first.")
        runtime.mkdir(exist_ok=True)
        if args.action == "status":
            result = current_session(scratch) or stopped_state(runtime)
        else:
            with exclusive(runtime / "control.lock", timeout=95):
                if args.action == "start":
                    checkpoint = args.checkpoint.resolve() if args.checkpoint else None
                    result = start(scratch, runtime, args.addon.resolve(), checkpoint)
                else:
                    result = stop(scratch, runtime)
        print(json.dumps(result))
        return 0
    except (OSError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
