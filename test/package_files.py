import json
import sys
from pathlib import Path


def skill_files(skills):
    for group in sorted(skills.iterdir()):
        if group.is_dir() and group.name != "standard-pr-practice":
            yield from (path for path in group.rglob("*") if path.is_file())


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    inventory = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    packed = {entry["path"] for entry in inventory[0]["files"]}
    expected = {"AGENTS.md"}
    expected.update(path.relative_to(root).as_posix() for path in skill_files(root / ".agents/skills"))
    missing = sorted(expected - packed)
    assert not missing, f"Missing from npm tarball: {missing}"
