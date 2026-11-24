# Diagnostic Workflow Testbench

A Python verification project for a synthetic diagnostic-analyzer workflow. It combines a small state machine with requirements-linked tests, generated command sequences, coverage reports, and three deliberately seeded regression checks.

The engineering question is whether an analyzer can start, finish, or recover only when its preconditions hold. Tests exercise door interlocks, cartridge expiry, finite result storage, identifiers, state transitions, and immutable results.

## Role alignment

Werfen's Software Test Engineer I posting emphasizes automated/manual tests, software features, maintainability, quality practices, documentation, and multiple programming languages. This project demonstrates requirements-based test design in a diagnostics-inspired setting. [Role 2026-11400](https://careers-werfen.icims.com/jobs/11400/software-test-engineer-i/job)

| Requested skill | Evidence |
| --- | --- |
| Software features and architecture | Encapsulated analyzer state machine, immutable result objects, and an injected clock. |
| Automated testing frameworks | pytest fixtures, parametrization, custom requirement markers, and Hypothesis stateful testing. |
| Test coverage and quality | Line/branch coverage, JUnit XML, and executed-outcome traceability for eight requirements. |
| Defect identification and regression testing | Tests detect door-interlock, expiry-boundary, and capacity off-by-one mutants. |
| Test procedures and documentation | Manual procedures, risk priorities, expected outcomes, and defect evidence. |
| Version control and reproducibility | Git repository, pinned direct test dependencies, Python package metadata, and a Docker runner. |

Werfen develops specialized diagnostics and laboratory connectivity products. The simulated workflow provides a relevant context for demonstrating software verification. [Werfen North America](https://www.werfen.com/na/en)

## Setup and demo

Use Python 3.11+.

~~~sh
git clone https://github.com/ping58972/diagnostic-workflow-testbench.git
cd diagnostic-workflow-testbench
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python -m diagnostic_workflow
~~~

The demo prints a COMPLETE state for synthetic sample SIM-DEMO with a fixed synthetic signal of 42.0.

## Run verification

~~~sh
python -m pytest --junitxml=reports/junit.xml \
  --cov=diagnostic_workflow --cov-branch --cov-report=term-missing
python tools/check_mutants.py
python tools/check_reporting.py
~~~

The full suite writes `reports/traceability.json`, mapping every declared requirement to actual setup/call/teardown outcomes. A mapped case passes only when its call executes successfully and its phases pass. Full-suite runs fail for an unmapped requirement or incomplete evidence. Filtered runs report their partial scope for focused debugging.

The mutant checker copies the implementation and tests into a temporary workspace, changes one guarded condition, and runs the relevant tests. A mutant is counted as detected only when pytest reports test assertion failures. The tracked implementation retains the correct conditions.

The reporting checker also runs isolated negative cases to verify that unknown requirement IDs and skipped evidence cause a failing full-suite result.

### Docker

~~~sh
docker build -t diagnostic-workflow-testbench .
docker run --rm diagnostic-workflow-testbench
~~~

## Design and test reasoning

~~~text
IDLE -> READY -> RUNNING -> COMPLETE -> READY
                    |
              door/expiry fault
                    v
                  FAULT -> READY after closed-door reset
~~~

An injected clock allows exact expiry tests without wall-clock sleeps. Expiry time `e` must be greater than the current time `t` at both start and completion. Tests cover `t < e`, `t = e`, and `t > e`. With result capacity `C`, a new start is permitted only when saved result count `n < C`. Tests fill storage to its exact limit and try one additional run.

Hypothesis explores generated command sequences and checks that stored results stay within capacity, completed identifiers stay unique, and RUNNING implies a closed door. The profile allows up to 80 examples with up to 50 commands each. Actual generated counts and shrinking vary per run.

## Validation snapshot

Validated on 2026-11-24 using Python 3.12 on macOS ARM64 and Linux ARM64 Docker.

- 37 pytest cases passed, including the generated state-machine case.
- All eight requirements had passing executed evidence.
- Package line and branch coverage reached 100% for this small simulator and CLI.
- All three seeded mutants were detected.

Coverage describes the supplied Python implementation. The fixture's state machine, sample identifiers, signal values, expiry behavior, and storage limits are synthetic engineering requirements. Hardware and clinical validation require separate evidence.

## Source guide

- [Workflow implementation](src/diagnostic_workflow/analyzer.py)
- [Requirement catalog](requirements.json)
- [Boundary and generated-sequence tests](tests/)
- [Executed test-to-requirement reporting](tests/conftest.py)
- [Manual test plan](docs/test-plan.md)
- [Defect reports and regression evidence](docs/defects.md)

### Resume bullet

Developed a Python diagnostic-workflow testbench with pytest, Hypothesis stateful tests, requirements traceability, boundary testing, and mutation checks that detected three seeded regressions.

Created by [Ping](https://github.com/ping58972).
