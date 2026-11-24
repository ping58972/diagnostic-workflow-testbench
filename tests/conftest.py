"""Fail the run when requirements are unmapped or mapped tests do not pass."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def pytest_addoption(parser):
    parser.addoption("--trace-report", default="reports/traceability.json",
                     help="Write executed test outcomes mapped to requirements.")


def pytest_configure(config):
    config.requirement_catalog = json.loads((ROOT / "requirements.json").read_text())
    config.requirement_cases = {}
    config.requirement_outcomes = {}


def pytest_collection_modifyitems(config, items):
    config.requirement_full_run = (
        not config.option.keyword and not config.option.markexpr
        and all(Path(arg.split("::")[0]).resolve() in {ROOT, ROOT / "tests"} for arg in config.args)
    )
    mapped = set()
    for item in items:
        ids = {identifier for marker in item.iter_markers("requirement") for identifier in marker.args}
        unknown = ids - config.requirement_catalog.keys()
        if unknown or not ids:
            raise pytest.UsageError(f"Invalid requirement mapping for {item.nodeid}: {sorted(unknown)}")
        config.requirement_cases[item.nodeid] = sorted(ids)
        mapped.update(ids)
    # Full-suite collection requires every declared requirement to have test evidence.
    if config.requirement_full_run:
        missing = config.requirement_catalog.keys() - mapped
        if missing:
            raise pytest.UsageError(f"Unmapped requirements: {sorted(missing)}")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    config = item.config
    current = config.requirement_outcomes.setdefault(item.nodeid, [])
    current.append({"phase": report.when, "outcome": report.outcome})


def pytest_sessionfinish(session, exitstatus):
    config = session.config
    report = {}
    for identifier, description in config.requirement_catalog.items():
        cases = []
        for node, ids in config.requirement_cases.items():
            if identifier in ids:
                phases = config.requirement_outcomes.get(node, [])
                passed = (any(p["phase"] == "call" and p["outcome"] == "passed" for p in phases)
                          and all(p["outcome"] == "passed" for p in phases))
                cases.append({"test": node, "passed": passed, "phases": phases})
        report[identifier] = {"description": description,
                              "passed": bool(cases) and all(c["passed"] for c in cases),
                              "cases": cases}
    target = Path(config.getoption("--trace-report"))
    if (getattr(config, "requirement_full_run", False) and int(exitstatus) == 0
            and any(not item["passed"] for item in report.values())):
        session.exitstatus = 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({
        "pytest_exit": int(session.exitstatus),
        "scope": "full" if getattr(config, "requirement_full_run", False) else "partial",
        "requirements": report,
    }, indent=2) + "\n")
