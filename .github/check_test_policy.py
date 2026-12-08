import re
import subprocess
from pathlib import Path


files = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
test_path = re.compile(r"(^|/)(__tests__|tests?|unit[_-]?tests?)(/|$)|(^|/)(test_|spec_)|[._-](test|spec)\.", re.I)
unit_path = re.compile(r"(^|[./_-])unit(?:[_-]?tests?)?([./_-]|$)", re.I)
unit_framework = re.compile(
    r"^\s*(?:from|import)\s+(?:unittest|pytest|mock)\b|"
    r"""(?:from\s+|(?:require|import)\(\s*)['"](?:node:test|jest|@jest/globals|vitest|mocha)['"]""",
    re.M,
)
violations = []
for filename in filter(None, files):
    path = Path(filename)
    if filename == ".github/check_test_policy.py":
        continue
    if unit_path.search(filename) or (test_path.search(filename) and not filename.startswith("test/e2e/")):
        violations.append(filename)
    elif path.suffix in {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx"} and unit_framework.search(path.read_text()):
        violations.append(filename)
if violations:
    raise SystemExit("Unit tests are prohibited. Put black-box scenarios in test/e2e/.\n" + "\n".join(violations))
