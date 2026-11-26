import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


FIVE_SKILL_GUIDE = r"""## Cine3 project workflow

This directory belongs to one project. Run the Cine3 initializer once in a fresh, isolated project directory, open that directory in Codex, then describe the result you want. Start each different project in its own newly initialized directory.

Read `progress/status.md` when starting or resuming. As work proceeds, save editable checkpoints under `progress/`, including numbered Natron projects or Blender scenes when they change. Record the current checkpoint, source media paths, frame range, color settings, what was checked and the next action in `progress/status.md`. Keep useful review frames and scope or graph captures alongside the checkpoint. A later agent should be able to resume from the files in this project.

Natron's native graph and Python API are the default grading workspace. **Do not use FFmpeg for color grading.** Use the FFmpeg tools for probing, inspecting scopes, playback, audio, encoding and muxing. Blender exposes its full interface for scene work, animation, compositing and rendering.

Read `.cine3/tools.json` for absolute native executable paths. For a shell with the tools on PATH, run `. ./.cine3/activate` on POSIX or `. .\.cine3\activate.ps1` in PowerShell on Windows. Run their native commands and pass arbitrary arguments or scripts directly.

- [Natron CLI and Python](.agents/skills/natron-cli/SKILL.md)
- [Color grading](.agents/skills/natron-grading/SKILL.md)
- [Frames, scopes and node graph images](.agents/skills/natron-inspection/SKILL.md)
- [FFmpeg, FFprobe and FFplay](.agents/skills/ffmpeg-media/SKILL.md)
- [Blender](.agents/skills/blender-native/SKILL.md)"""


def write(project, relative, content):
    path = project / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode())
    return path


def exercise_upgrade(project):
    initializer = (Path(__file__).resolve().parents[1] / "lib/project.mjs").as_uri()
    tools = dict.fromkeys(("blender", "ffmpeg", "ffprobe", "ffplay", "python", "oiiotool", "dot"), sys.executable)
    retired = {"Natron": sys.executable, "NatronRenderer": sys.executable}
    write(project, ".cine3/natron.json", json.dumps(retired))
    write(project, ".cine3/tools.json", json.dumps(tools))
    write(project, ".cine3/natron-env.json", "{}")
    wrapper = "NatronRenderer.cmd" if os.name == "nt" else "NatronRenderer"
    launcher = write(project, f".cine3/bin/{wrapper}", "old launcher")
    quoted = "'" + sys.executable.replace("'", "'\\''") + "'"
    stock_launcher = write(project, ".cine3/bin/blender", "#!/bin/sh\nexec " + quoted + ' "$@"\n')
    local_command = write(project, ".cine3/bin/local-command", "production command")
    owners = {}
    home_names = (".agents/skills", ".claude/skills")
    old_skills = ("natron-cli", "natron-inspection", "natron-grading", "blender-native", "ffmpeg-media")
    contents = "installed skill file"
    for home in home_names:
        for name in old_skills:
            relative = f"{home}/{name}/SKILL.md"
            write(project, relative, contents)
            owners[relative] = hashlib.sha256(contents.encode()).hexdigest()
        write(project, f"{home}/natron-grading/SKILL.md", "edited grade notes")
        write(project, f"{home}/natron-grading/custom.md", "my measurements")
        for script in ("grade.py", "camera_nodes.py"):
            relative = f"{home}/blender-grading/scripts/{script}"
            write(project, relative, contents)
            owners[relative] = hashlib.sha256(contents.encode()).hexdigest()
        write(project, f"{home}/blender-grading/scripts/grade.py", "locally edited grade")
        write(project, f"{home}/blender-grading/scripts/local.py", "shot tool")
    write(project, ".cine3/skill-hashes.json", json.dumps(owners))
    prefix = "# Existing project\r\n\r\n"
    suffix = "\r\n\r\nKeep camera originals.\r\n"
    guide = write(project, "AGENTS.md", prefix + FIVE_SKILL_GUIDE.replace("\n", "\r\n") + suffix)
    status = write(project, "progress/status.md", "approved grade")
    checkpoint = write(project, "progress/v001.ntp", "archived checkpoint")
    frame = write(project, "progress/renders/plate.0001.tiff", "source frame")
    command = [
        "node", "--input-type=module", "-e",
        "const { initializeProject } = await import(process.argv[1]); "
        "await initializeProject(process.cwd(), JSON.parse(process.argv[2]))",
        initializer, json.dumps(tools),
    ]
    subprocess.run(command, cwd=project, check=True)
    updated = guide.read_bytes()
    assert updated.startswith(prefix.encode()) and suffix.encode() in updated
    assert b"Natron" not in updated and b"Blender" in updated
    assert b"blender-grading/SKILL.md" in updated
    assert not launcher.exists()
    assert not stock_launcher.exists()
    launcher_archive, = (project / "progress").glob("retired-launchers-*")
    assert (launcher_archive / wrapper).read_text() == "old launcher"
    assert not (launcher_archive / "blender").exists()
    assert local_command.read_text() == "production command"
    assert not (project / ".cine3/natron-env.json").exists()
    assert not (project / ".cine3/natron.json").exists()
    assert json.loads((project / ".cine3/tools.json").read_bytes()) == tools
    archive, = (project / "progress").glob("retired-skills-*")
    for home in home_names:
        assert not (project / home / "natron-cli").exists()
        assert not (project / home / "natron-inspection").exists()
        assert not (project / home / "natron-grading").exists()
        assert (archive / home / "natron-grading/SKILL.md").read_text() == "edited grade notes"
        assert (archive / home / "natron-grading/custom.md").read_text() == "my measurements"
        scripts = project / home / "blender-grading/scripts"
        assert not (scripts / "grade.py").exists()
        assert not (scripts / "camera_nodes.py").exists()
        assert (scripts / "local.py").read_text() == "shot tool"
        archived = archive / home / "blender-grading/scripts"
        assert (archived / "grade.py").read_text() == "locally edited grade"
        assert not (archived / "camera_nodes.py").exists()
        for skill in ("blender-native", "ffmpeg-media", "blender-grading", "artificial-look-blender"):
            assert (project / home / skill / "SKILL.md").read_text(encoding="utf-8") != contents
    subprocess.run(command, cwd=project, check=True)
    assert updated == guide.read_bytes()
    assert status.read_text() == "approved grade"
    assert checkpoint.read_text() == "archived checkpoint"
    assert frame.read_text() == "source frame"


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="cine3 upgrade ") as temporary:
        exercise_upgrade(Path(temporary))
