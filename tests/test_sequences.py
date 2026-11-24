from hypothesis import settings, strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule
import pytest

from diagnostic_workflow import Analyzer, State, WorkflowError


class WorkflowSequence(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.now = 100.0
        self.analyzer = Analyzer(lambda: self.now, capacity=3)
        self.counter = 0

    @rule(command=st.sampled_from(["init", "load", "start", "complete", "ack", "reset", "open", "close", "tick"]))
    def command(self, command):
        before = self.analyzer.results
        try:
            if command == "init":
                self.analyzer.initialize()
            elif command == "load":
                self.analyzer.load_cartridge(self.now + 5)
            elif command == "start":
                self.counter += 1
                self.analyzer.start(f"SIM-{self.counter}")
            elif command == "complete":
                self.analyzer.complete()
            elif command == "ack":
                self.analyzer.acknowledge()
            elif command == "reset":
                self.analyzer.reset_fault()
            elif command == "open":
                self.analyzer.set_door(False)
            elif command == "close":
                self.analyzer.set_door(True)
            else:
                self.now += 5
        except WorkflowError:
            assert self.analyzer.results == before

    @invariant()
    def result_and_interlock_invariants(self):
        assert len(self.analyzer.results) <= 3
        ids = [result.sample_id for result in self.analyzer.results]
        assert len(ids) == len(set(ids))
        if self.analyzer.state is State.RUNNING:
            assert self.analyzer.door_closed


TestWorkflowSequence = WorkflowSequence.TestCase
TestWorkflowSequence.settings = settings(max_examples=80, stateful_step_count=50, deadline=None)
TestWorkflowSequence.pytestmark = pytest.mark.requirement(
    "REQ-BOOT", "REQ-DOOR", "REQ-EXPIRY", "REQ-CAPACITY", "REQ-ID",
    "REQ-COMPLETE", "REQ-RECOVERY", "REQ-ATOMIC")
