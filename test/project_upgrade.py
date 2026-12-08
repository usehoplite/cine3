import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


SKILLS = {
    "anti-regrading",
    "artificial-look", "music-supervision", "colour", "video-delivery", "you-can-see-everything-look",
    "export-twitter", "export-youtube", "export-instagram", "export-facebook",
    "export-reddit", "export-web", "export-cinema",
}
SOURCE_SKILLS = Path(__file__).resolve().parents[1] / ".agents/skills"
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


def initialize(project, tools):
    root = Path(__file__).resolve().parents[1]
    initializer = (root / "lib/project.mjs").as_uri()
    command = [
        "node", "--input-type=module", "-e",
        "const { prepareProject, initializeProject } = await import(process.argv[1]); "
        "const scratch = await prepareProject(process.cwd()); "
        "await initializeProject(scratch, JSON.parse(process.argv[2]), null, JSON.parse(process.argv[3]))",
        initializer, json.dumps(tools), json.dumps({"python": sys.executable, "addon": sys.executable}),
    ]
    subprocess.run(command, cwd=project, check=True)


def exercise_distribution(scratch):
    packaged = write(scratch, "check/tool", "sample tool")
    archive = scratch / "check/tool.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(packaged, arcname="tool")
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    tools = scratch / ".cine3/tools"
    build = {"tool": "sample", "name": archive.name, "url": archive.as_uri(), "sha256": sha}
    distribution = (Path(__file__).resolve().parents[1] / "lib/distribution.mjs").as_uri()
    installed = tools / "sample" / sha / "tool"
    script = """
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { delimiter, dirname, join } from 'node:path'
const { installDistribution, pathDirectories } = await import(process.argv[1])
const [tools, build, other] = process.argv.slice(2)
const discover = dir => existsSync(join(dir, 'tool')) && join(dir, 'tool')
const installed = await installDistribution(tools, JSON.parse(build), discover)
process.env.PATH = [dirname(installed), other].join(delimiter)
assert.deepEqual(pathDirectories(), [other])
process.stdout.write(installed)
"""
    command = ["node", "--input-type=module", "-e", script, distribution, str(tools), json.dumps(build), str(scratch)]
    subprocess.run(command, cwd=scratch, check=True, capture_output=True, text=True)
    assert installed.read_text() == "sample tool"
    archive.unlink()
    result = subprocess.run(command, cwd=scratch, check=True, capture_output=True, text=True)
    assert Path(result.stdout) == installed


def exercise_fresh(project, tools):
    initialize(project, tools)
    assert {p.name for p in project.iterdir()} == {
        ".agents", ".codex", ".mcp.json", "cinescratch", "raws", "output", "AGENTS.md", "CLAUDE.md",
    }
    scratch = project / "cinescratch"
    assert "cinescratch/AGENTS.md" in (project / "AGENTS.md").read_text(encoding="utf-8")
    guide = (scratch / "AGENTS.md").read_text(encoding="utf-8")
    assert guide.startswith("## Cine3 resource limits\n")
    assert "](../.agents/skills/colour/references/grading-judgement.md)" in guide
    assert "## Cine3 initializer development" not in guide
    assert "@cinescratch/AGENTS.md" in (project / "CLAUDE.md").read_text(encoding="utf-8")
    server = json.loads((project / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["cine3_blender"]
    assert server["command"] == sys.executable and server["args"][-1] == "serve"
    assert Path(server["args"][-2]).is_file()
    assert "[mcp_servers.cine3_blender]" in (project / ".codex/config.toml").read_text(encoding="utf-8")
    for instruction in ("../raws/", "../output/", "final_<number>.<format>"):
        assert instruction in guide, instruction
    for name in SKILLS:
        link = f"../.agents/skills/{name}/SKILL.md"
        assert f"]({link})" in guide
        for source in (SOURCE_SKILLS / name).rglob("*"):
            if source.is_file():
                relative = source.relative_to(SOURCE_SKILLS)
                for home in (project / ".agents/skills", scratch / ".claude/skills"):
                    assert (home / relative).read_bytes() == source.read_bytes()
    for name in ("camera_metadata.py", "dcp_project.py", "delivery_inspect.py", "patch_meter.py", "render_chunks.py", "render_qc.py", "render_stream.py"):
        assert (scratch / ".cine3" / name).read_bytes() == (SOURCE_SKILLS.parents[1] / "lib" / name).read_bytes()
    assert json.loads((scratch / ".cine3/tools.json").read_bytes()) == tools
    assert (scratch / ".cine3" / ("activate.ps1" if os.name == "nt" else "activate")).is_file()
    post = scratch / ".cine3/bin" / ("cine3-post.cmd" if os.name == "nt" else "cine3-post")
    actual = subprocess.check_output([str(post), "-c", "import sys; print(sys.argv[1])", "scene one"], text=True)
    assert actual.strip() == "scene one"
    assert (scratch / "progress/status.md").is_file()
    for name in ("raws", "output"):
        assert list((project / name).iterdir()) == []
    raw = write(project, "raws/camera.mov", "original footage")
    final = write(project, "output/final_3.mov", "approved delivery")
    status = write(scratch, "progress/status.md", "continue from checkpoint")
    codex = write(project, ".codex/config.toml", '[mcp_servers.local]\ncommand = "production-tool"\n')
    mcp = write(project, ".mcp.json", '{"mcpServers":{"local":{"command":"production-tool"}}}\n')
    for directory in (scratch, project):
        initialize(directory, tools)
        assert not (scratch / "cinescratch").exists()
        assert not (scratch / "raws").exists()
        assert not (scratch / "output").exists()
        assert not (scratch / ".agents/skills").exists()
        assert {p.name for p in (project / ".agents/skills").iterdir()} == SKILLS
        assert raw.read_text() == "original footage"
        assert final.read_text() == "approved delivery"
        assert status.read_text() == "continue from checkpoint"
        assert 'command = "production-tool"' in codex.read_text()
        assert json.loads(mcp.read_bytes())["mcpServers"]["local"]["command"] == "production-tool"
    exercise_distribution(scratch)


def exercise_upgrade(project, tools):
    scratch = project / "cinescratch"
    retired = {"Natron": sys.executable, "NatronRenderer": sys.executable}
    write(project, ".cine3/natron.json", json.dumps(retired))
    write(project, ".cine3/tools.json", json.dumps(tools))
    write(project, ".cine3/natron-env.json", "{}")
    wrapper = "NatronRenderer.cmd" if os.name == "nt" else "NatronRenderer"
    write(project, f".cine3/bin/{wrapper}", "old launcher")
    quoted = "'" + sys.executable.replace("'", "'\\''") + "'"
    write(project, ".cine3/bin/blender", "#!/bin/sh\nexec " + quoted + ' "$@"\n')
    write(project, ".cine3/bin/local-command", "production command")
    owners = {}
    home_names = (".agents/skills", ".claude/skills")
    old_skills = ("natron-cli", "natron-inspection", "natron-grading", "blender-native", "ffmpeg-media", "colour")
    contents = "installed skill file"
    for home in home_names:
        for name in old_skills:
            relative = f"{home}/{name}/SKILL.md"
            write(project, relative, contents)
            owners[relative] = hashlib.sha256(contents.encode()).hexdigest()
        write(project, f"{home}/natron-grading/SKILL.md", "edited grade notes")
        write(project, f"{home}/natron-grading/custom.md", "my measurements")
        write(project, f"{home}/colour/SKILL.md", "edited colour notes")
        for script in ("grade.py", "camera_nodes.py"):
            relative = f"{home}/blender-grading/scripts/{script}"
            write(project, relative, contents)
            owners[relative] = hashlib.sha256(contents.encode()).hexdigest()
        write(project, f"{home}/blender-grading/scripts/grade.py", "locally edited grade")
        write(project, f"{home}/blender-grading/scripts/local.py", "shot tool")
    write(project, ".cine3/skill-hashes.json", json.dumps(owners))
    prefix = "# Existing project\r\n\r\n"
    suffix = "\r\n\r\nKeep camera originals.\r\n"
    write(project, "AGENTS.md", prefix + FIVE_SKILL_GUIDE.replace("\n", "\r\n") + suffix)
    write(project, "progress/status.md", "approved grade")
    write(project, "progress/v001.ntp", "archived checkpoint")
    write(project, "progress/renders/plate.0001.tiff", "source frame")
    raw = write(project, "raws/card 01/camera.mov", "camera original")
    final = write(project, "output/final_1.mp4", "existing master")
    extras = [write(project, f"{home}/unrelated/SKILL.md", "local instructions") for home in home_names]
    initialize(project, tools)
    guide = scratch / "AGENTS.md"
    updated = guide.read_bytes()
    assert updated.startswith((prefix + "## Cine3 resource limits\r\n").encode()) and suffix.encode() in updated
    assert b"Natron" not in updated and b"Blender" in updated
    for skill in SKILLS:
        assert f"](../.agents/skills/{skill}/SKILL.md)".encode() in updated
    assert not (scratch / ".cine3/bin" / wrapper).exists()
    assert not (scratch / ".cine3/bin/blender").exists()
    launcher_archive, = (scratch / "progress").glob("retired-launchers-*")
    assert (launcher_archive / wrapper).read_text() == "old launcher"
    assert not (launcher_archive / "blender").exists()
    assert (scratch / ".cine3/bin/local-command").read_text() == "production command"
    assert not (scratch / ".cine3/natron-env.json").exists()
    assert not (scratch / ".cine3/natron.json").exists()
    assert not (project / ".cine3").exists()
    assert json.loads((scratch / ".cine3/tools.json").read_bytes()) == tools
    archive, = (scratch / "progress").glob("retired-skills-*")
    assert not (scratch / ".agents/skills").exists()
    assert {p.name for p in (project / ".agents/skills").iterdir()} == SKILLS | {"unrelated"}
    assert {p.name for p in (project / ".claude/skills").iterdir()} == {"unrelated"}
    assert {p.name for p in (scratch / ".claude/skills").iterdir()} == SKILLS
    for home in home_names:
        destination = project if home == ".agents/skills" else scratch
        for skill in SKILLS:
            source = SOURCE_SKILLS / skill / "SKILL.md"
            assert (destination / home / skill / "SKILL.md").read_bytes() == source.read_bytes()
        assert (archive / home / "natron-grading/SKILL.md").read_text() == "edited grade notes"
        assert (archive / home / "natron-grading/custom.md").read_text() == "my measurements"
        archived = archive / home / "blender-grading/scripts"
        assert (archived / "grade.py").read_text() == "locally edited grade"
        assert not (archived / "camera_nodes.py").exists()
        assert (archived / "local.py").read_text() == "shot tool"
        assert (archive / home / "colour/SKILL.md").read_text() == "edited colour notes"
    initialize(project, tools)
    assert updated == guide.read_bytes()
    status = (scratch / "progress/status.md").read_text(encoding="utf-8")
    assert "approved grade" in status and "progress/" in status
    assert (project / "progress/status.md").read_text() == "approved grade"
    assert (project / "progress/v001.ntp").read_text() == "archived checkpoint"
    assert (project / "progress/renders/plate.0001.tiff").read_text() == "source frame"
    assert raw.read_text() == "camera original"
    assert final.read_text() == "existing master"
    assert all(extra.read_text() == "local instructions" for extra in extras)


def exercise_scratch_skills_upgrade(project, tools):
    scratch = project / "cinescratch"
    write(scratch, ".cine3/root-guide-hashes.json", "{}")
    heading = "## Cine3 skill index"
    links = [f"- [{name}](.agents/skills/{name}/SKILL.md)" for name in sorted(SKILLS)]
    prior_index = heading + "\n\n" + "\n".join(links)
    write(scratch, "AGENTS.md", prior_index + "\n")
    write(scratch, ".cine3/guide-hashes.json", json.dumps({
        heading: [len(prior_index.splitlines()), hashlib.sha256(prior_index.encode()).hexdigest()],
    }))
    hashes = {}
    for home in (".agents/skills", ".claude/skills"):
        for name in SKILLS:
            content = (SOURCE_SKILLS / name / "SKILL.md").read_bytes()
            key = f"{home}/{name}/SKILL.md"
            target = scratch / key
            target.parent.mkdir(parents=True)
            target.write_bytes(content)
            hashes[key] = hashlib.sha256(content).hexdigest()
    write(scratch, ".cine3/skill-hashes.json", json.dumps(hashes))
    colour = ".agents/skills/colour/SKILL.md"
    look = ".agents/skills/artificial-look/SKILL.md"
    write(scratch, colour, "custom correction")
    write(scratch, look, "custom scratch look")
    write(project, look, "existing project look")
    extra = write(scratch, ".agents/skills/shot-tool/SKILL.md", "local shot tool")
    for directory in (scratch, project):
        initialize(directory, tools)
        guide = (scratch / "AGENTS.md").read_text(encoding="utf-8")
        assert "](.agents/skills/" not in guide
        assert (project / colour).read_text() == "custom correction"
        assert (project / look).read_text() == "existing project look"
        assert {p.name for p in (project / ".agents/skills").iterdir()} == SKILLS
        assert {p.name for p in (scratch / ".agents/skills").iterdir()} == {"shot-tool"}
        assert extra.read_text() == "local shot tool"
        archived = (scratch / "progress").rglob("SKILL.md")
        assert sum(p.read_bytes() == b"custom scratch look" for p in archived) == 1
        for name in SKILLS:
            assert f"](../.agents/skills/{name}/SKILL.md)" in guide
            source = (SOURCE_SKILLS / name / "SKILL.md").read_bytes()
            assert (scratch / ".claude/skills" / name / "SKILL.md").read_bytes() == source


if __name__ == "__main__":
    tools = dict.fromkeys(("blender", "ffmpeg", "ffprobe", "ffplay", "python", "oiiotool", "dot", "mediainfo", "dispcal", "iccdump", "postPython"), sys.executable)
    with tempfile.TemporaryDirectory(prefix="cine3 fresh ") as temporary:
        exercise_fresh(Path(temporary), tools)
    with tempfile.TemporaryDirectory(prefix="cine3 upgrade ") as temporary:
        exercise_upgrade(Path(temporary), tools)
    with tempfile.TemporaryDirectory(prefix="cine3 scratch skills ") as temporary:
        exercise_scratch_skills_upgrade(Path(temporary), tools)
