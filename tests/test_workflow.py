from dataclasses import FrozenInstanceError

from hypothesis import given, strategies as st
import pytest

from diagnostic_workflow import Analyzer, State, WorkflowError


def ready(capacity=3):
    clock = [100.0]
    analyzer = Analyzer(lambda: clock[0], capacity)
    analyzer.initialize()
    analyzer.load_cartridge(200.0)
    return analyzer, clock


@pytest.mark.requirement("REQ-BOOT", "REQ-ATOMIC")
def test_boot_and_cartridge_required():
    analyzer = Analyzer(lambda: 100)
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-A")
    assert analyzer.state is State.IDLE and analyzer.results == ()
    analyzer.initialize()
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-A")
    assert analyzer.state is State.READY and analyzer.results == ()


@pytest.mark.requirement("REQ-DOOR", "REQ-ATOMIC")
def test_door_interlock():
    analyzer, _ = ready()
    analyzer.set_door(False)
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-A")
    assert analyzer.state is State.READY and analyzer.results == ()


@pytest.mark.requirement("REQ-DOOR", "REQ-RECOVERY")
def test_open_door_interrupts_run():
    analyzer, _ = ready()
    analyzer.start("SIM-A")
    analyzer.set_door(False)
    assert analyzer.state is State.FAULT and analyzer.results == ()
    with pytest.raises(WorkflowError):
        analyzer.complete()
    with pytest.raises(WorkflowError):
        analyzer.reset_fault()
    analyzer.set_door(True)
    analyzer.reset_fault()
    assert analyzer.state is State.READY


@pytest.mark.requirement("REQ-EXPIRY", "REQ-ATOMIC")
@pytest.mark.parametrize("now", [200.0, 200.001, 1000.0])
def test_expiry_boundary(now):
    analyzer, clock = ready()
    clock[0] = now
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-A")
    assert analyzer.state is State.READY and analyzer.results == ()


@pytest.mark.requirement("REQ-EXPIRY")
def test_expiry_during_run():
    analyzer, clock = ready()
    analyzer.start("SIM-A")
    clock[0] = 200
    with pytest.raises(WorkflowError):
        analyzer.complete()
    assert analyzer.state is State.FAULT and analyzer.results == ()


@pytest.mark.requirement("REQ-EXPIRY")
@pytest.mark.parametrize("expiry", [100, 99, float("nan"), float("inf"), True, "tomorrow"])
def test_invalid_cartridges(expiry):
    analyzer = Analyzer(lambda: 100)
    analyzer.initialize()
    with pytest.raises(WorkflowError):
        analyzer.load_cartridge(expiry)


@pytest.mark.requirement("REQ-CAPACITY", "REQ-ATOMIC")
@pytest.mark.parametrize("capacity", [1, 2, 5])
def test_capacity_boundary(capacity):
    analyzer, _ = ready(capacity)
    for i in range(capacity):
        analyzer.start(f"SIM-{i}")
        analyzer.complete()
        analyzer.acknowledge()
    snapshot = analyzer.results
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-OVER")
    assert analyzer.state is State.READY and analyzer.results == snapshot


@pytest.mark.requirement("REQ-CAPACITY")
@pytest.mark.parametrize("capacity", [0, -1, True, 1.5])
def test_invalid_capacity(capacity):
    with pytest.raises(ValueError):
        Analyzer(lambda: 100, capacity)


@pytest.mark.requirement("REQ-ID", "REQ-ATOMIC")
@pytest.mark.parametrize("sample", ["", "John Smith", "SIM-", "SIM-a", "SIM-" + "A" * 17, 123, None])
def test_invalid_identifiers(sample):
    analyzer, _ = ready()
    with pytest.raises(WorkflowError):
        analyzer.start(sample)
    assert analyzer.state is State.READY and analyzer.results == ()


@pytest.mark.requirement("REQ-ID", "REQ-COMPLETE")
def test_completed_sample_cannot_repeat():
    analyzer, _ = ready()
    analyzer.start("SIM-ABC")
    analyzer.complete()
    analyzer.acknowledge()
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-ABC")
    assert len(analyzer.results) == 1


@pytest.mark.requirement("REQ-COMPLETE", "REQ-ATOMIC")
def test_completion_is_single_and_immutable():
    analyzer, _ = ready()
    analyzer.start("SIM-ABC")
    result = analyzer.complete()
    assert result.sample_id == "SIM-ABC" and result.synthetic_signal == 42.0
    with pytest.raises(FrozenInstanceError):
        result.sample_id = "SIM-OTHER"
    with pytest.raises(WorkflowError):
        analyzer.complete()
    assert analyzer.results == (result,)


@pytest.mark.requirement("REQ-DOOR", "REQ-ATOMIC")
def test_invalid_door_input_preserves_state():
    analyzer, _ = ready()
    with pytest.raises(WorkflowError):
        analyzer.set_door("closed")
    assert analyzer.door_closed is True and analyzer.state is State.READY


@pytest.mark.requirement("REQ-EXPIRY", "REQ-ATOMIC")
@pytest.mark.parametrize("timestamp", [float("nan"), float("inf"), True, "invalid"])
def test_invalid_clock(timestamp):
    analyzer, clock = ready()
    clock[0] = timestamp
    with pytest.raises(WorkflowError):
        analyzer.start("SIM-A")
    assert analyzer.state is State.READY


@pytest.mark.requirement("REQ-ID", "REQ-COMPLETE")
@given(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", min_size=1, max_size=16))
def test_valid_identifiers(suffix):
    analyzer, _ = ready()
    analyzer.start("SIM-" + suffix)
    assert analyzer.complete().sample_id == "SIM-" + suffix


@pytest.mark.requirement("REQ-BOOT", "REQ-COMPLETE")
def test_demo_output(capsys):
    import json
    import runpy
    runpy.run_module("diagnostic_workflow", run_name="__main__")
    output = json.loads(capsys.readouterr().out)
    assert output["state"] == "COMPLETE"
    assert output["sample_id"] == "SIM-DEMO"
