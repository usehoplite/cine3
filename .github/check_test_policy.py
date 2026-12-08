import ast
import re
import subprocess
from pathlib import Path


paths = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
test_name = re.compile(r"(^|/)(__tests__|tests?|specs?)(/|$)|(^|/)(test_|spec_)|[._-](test|spec)\.", re.I)
unit_name = re.compile(r"(^|[./_-])unit[_-]?tests?([./_-]|$)|(^|/)(tests?|specs?)/unit(/|$)", re.I)
framework = re.compile(r"""^\s*(?:from|import)\s+(?:unittest|pytest)\b|["'](?:node:test|vitest|@jest/globals|mocha)["']""", re.M)
production_modules = {path.stem for path in Path("lib").rglob("*.py")}
production_modules.update({"lib", "bin"})
violations = []

for name in filter(None, paths):
    path = Path(name)
    in_suite = name.startswith("test/e2e/")
    if (in_suite and "unit" in path.parts) or unit_name.search(name) or (test_name.search(name) and not in_suite):
        violations.append(name)
        continue
    if not in_suite and path.suffix in {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx"}:
        if framework.search(path.read_text()):
            violations.append(name)
    if in_suite and path.suffix == ".py":
        for node in ast.walk(ast.parse(path.read_bytes(), filename=name)):
            if isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            elif isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            else:
                continue
            for module in modules:
                if module.partition(".")[0] in production_modules or module == "unittest.mock":
                    violations.append(f"{name}:{node.lineno} imports {module}")

if violations:
    raise SystemExit("Use black-box scenarios in test/e2e/.\n" + "\n".join(violations))
