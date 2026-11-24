"""Check that traceability fails for unknown requirements and skipped evidence."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def scenario(name):
    with tempfile.TemporaryDirectory(prefix="traceability-check-") as directory:
        work = Path(directory)
        for folder in ("src", "tests"):
            shutil.copytree(ROOT / folder, work / folder)
        for file in ("pyproject.toml", "requirements.json"):
            shutil.copy(ROOT / file, work / file)
        source = work / "tests/test_workflow.py"
        text = source.read_text()
        if name == "unknown-requirement":
            source.write_text(text.replace('"REQ-BOOT"', '"REQ-UNKNOWN"', 1))
        else:
            source.write_text(text + '\npytestmark = pytest.mark.skip(reason="seeded missing evidence")\n')
        result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=work,
                                env=dict(os.environ, PYTHONPATH=str(work / "src")),
                                capture_output=True, text=True, timeout=60)
        report = json.loads((work / "reports/traceability.json").read_text())
        if name == "unknown-requirement":
            assert result.returncode == 4 and "Invalid requirement mapping" in result.stderr
        else:
            assert result.returncode == 1
            assert report["scope"] == "full" and any(not r["passed"] for r in report["requirements"].values())
        print(f"PASS traceability gate: {name}")


if __name__ == "__main__":
    scenario("unknown-requirement")
    scenario("skipped-evidence")
