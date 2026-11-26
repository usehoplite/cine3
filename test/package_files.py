import json
import sys
from pathlib import Path


if __name__ == "__main__":
    inventory = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    packed = {entry["path"] for entry in inventory[0]["files"]}
    assert "AGENTS.md" in packed
    skills = {file for file in packed if file.startswith(".agents/skills/")}
    assert skills == {
        ".agents/skills/artificial-look/SKILL.md",
        ".agents/skills/colour/SKILL.md",
        ".agents/skills/you-can-see-everything-look/SKILL.md",
    }, skills
