# Verification plan and manual procedures

## Scope and priorities

The system under test is an educational analyzer workflow. Its observable interface comprises state, door state, immutable results, and command outcomes. Requirements reside in [requirements.json](../requirements.json).

| Priority | Risk | Verification |
| --- | --- | --- |
| High | Running with an open door | Start interlock plus door-open interruption during RUNNING. |
| High | Accepting an expired cartridge | Equality and post-expiry boundaries at start and completion. |
| High | Result storage overflow | Fill capacity exactly and reject another start. |
| Medium | Duplicate or ambiguous result | Identifier validation, unique completed sample IDs, and single completion. |
| Medium | Recovery in an invalid state | Fault reset requires closed door; invalid commands preserve results. |

## Manual procedures

Start an interactive Python session after installation.

~~~python
from diagnostic_workflow import Analyzer, WorkflowError
now = [100.0]
analyzer = Analyzer(lambda: now[0], capacity=1)
analyzer.initialize()
analyzer.load_cartridge(200.0)
~~~

| Procedure | Steps | Expected result |
| --- | --- | --- |
| Closed-door cycle | Start SIM-A, complete, inspect results. | COMPLETE with one immutable result. |
| Door-start interlock | Use a fresh initialized analyzer, open door, start SIM-A. | WorkflowError, READY state, empty results. |
| Door interruption | Close door, start SIM-A, open door. | FAULT with no recorded result. |
| Fault recovery | Attempt reset while open, close door, reset again. | First reset rejects; second restores READY. |
| Expiry equality | Use a fresh analyzer, load expiry 200 at time 100, then set time to 200 and start. | Start rejects without changing results. |
| Storage capacity | Complete one run with capacity 1, acknowledge, attempt SIM-B. | Start rejects and the first result remains intact. |
| Duplicate sample | Complete SIM-A with capacity 3, acknowledge, start SIM-A again. | Duplicate rejects and one result remains. |

For each manual execution, record the implementation commit, commands, observed outcome, and pass/fail decision. Automated tests provide reproducible evidence for the same acceptance criteria.

## Automated evidence and release checks

The main command runs all tests and exports JUnit XML, coverage, and a requirement report. Review each requirement's mapped cases and phase outcomes. A filtered run is useful during investigation and carries a partial-scope label.

Run the mutant check separately. Expected output reports three detected mutations. Review the defect cards for the corresponding rejected behavior.

## Maintenance backlog

- Extend fake-clock tests to model backward clock movement explicitly.
- Introduce a pluggable transport adapter for a separate instrument simulator.
- Add cancellation and power-cycle requirements with their own test cases.
- Review each new requirement for risk, acceptance criteria, deterministic fixtures, and regression evidence.
