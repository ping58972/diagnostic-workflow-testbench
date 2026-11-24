"""Demonstrate three deliberately seeded regressions against the real test suite."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = [
    ("door_interlock_bypass", 'if not self.door_closed:\n            raise WorkflowError("Door interlock is open.")',
     'if False:\n            raise WorkflowError("Door interlock is open.")', "test_door_interlock"),
    ("expiry_equality", "self._expires_at <= self._now()", "self._expires_at < self._now()", "test_expiry_boundary"),
    ("storage_off_by_one", "len(self.results) >= self._capacity", "len(self.results) > self._capacity", "test_capacity_boundary"),
]


def main():
    results = []
    for name, original, replacement, selected in MUTANTS:
        with tempfile.TemporaryDirectory(prefix="workflow-mutant-") as directory:
            work = Path(directory)
            shutil.copytree(ROOT / "src", work / "src")
            shutil.copytree(ROOT / "tests", work / "tests")
            shutil.copy(ROOT / "requirements.json", work / "requirements.json")
            shutil.copy(ROOT / "pyproject.toml", work / "pyproject.toml")
            source = work / "src/diagnostic_workflow/analyzer.py"
            code = source.read_text()
            if code.count(original) != 1:
                raise RuntimeError(f"Mutation point is ambiguous: {name}")
            source.write_text(code.replace(original, replacement))
            environment = dict(os.environ, PYTHONPATH=str(work / "src"))
            report = work / "junit.xml"
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-k", selected, "--junitxml", str(report)],
                cwd=work, env=environment, capture_output=True, text=True, timeout=60)
            failures = [] if not report.exists() else [
                case for case in ET.parse(report).iter("testcase") if case.find("failure") is not None
            ]
            detected = result.returncode == 1 and len(failures) > 0
            results.append({"mutant": name, "detected": detected, "assertion_failures": len(failures)})
            if not detected:
                print(result.stdout + result.stderr, file=sys.stderr)
    print(json.dumps({"mutants": results, "detected": sum(r["detected"] for r in results)}, indent=2))
    return 0 if all(result["detected"] for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
