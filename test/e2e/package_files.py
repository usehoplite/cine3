import json
import sys
from pathlib import Path


if __name__ == "__main__":
    inventory = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    packed = {entry["path"] for entry in inventory[0]["files"]}
    assert {"ACKNOWLEDGMENTS.md", "AGENTS.md", "lib/argyll.mjs", "lib/delivery_inspect.py"} <= packed
    assert {"lib/dcp_project.py", "lib/render_qc.py", "lib/render_stream.py"} <= packed
    assert {"lib/camera_metadata.py", "lib/patch_meter.py", "lib/render_chunks.py"} <= packed
    assert {"lib/mcp-install.mjs", "lib/mcp/cli.py", "lib/mcp/control.py", "lib/mcp/host.py",
            "lib/mcp/serve.py", "lib/mcp/session.py"} <= packed
    skills = {file for file in packed if file.startswith(".agents/skills/")}
    assert skills == {
        ".agents/skills/anti-regrading/SKILL.md",
        ".agents/skills/anti-regrading/references/blender-methods.md",
        ".agents/skills/anti-regrading/references/literature.md",
        ".agents/skills/anti-regrading/references/original-report.txt",
        ".agents/skills/anti-regrading/references/quality-and-regrade-trials.md",
        ".agents/skills/anti-regrading/references/report-guide.md",
        ".agents/skills/beat-synced-video-editing/SKILL.md",
        ".agents/skills/music-supervision/SKILL.md",
        ".agents/skills/kinema/SKILL.md",
        ".agents/skills/artificial-look/SKILL.md",
        ".agents/skills/colour/SKILL.md",
        ".agents/skills/colour/references/camera-decode.md",
        ".agents/skills/colour/references/grading-casebook.md",
        ".agents/skills/colour/references/grading-judgement.md",
        ".agents/skills/export-twitter/SKILL.md",
        ".agents/skills/export-youtube/SKILL.md",
        ".agents/skills/export-instagram/SKILL.md",
        ".agents/skills/export-facebook/SKILL.md",
        ".agents/skills/export-reddit/SKILL.md",
        ".agents/skills/export-web/SKILL.md",
        ".agents/skills/export-cinema/SKILL.md",
        ".agents/skills/video-delivery/SKILL.md",
        ".agents/skills/video-delivery/references/destinations-and-displays.md",
        ".agents/skills/video-delivery/references/signal-and-encode.md",
        ".agents/skills/you-can-see-everything-look/SKILL.md",
    }, skills
