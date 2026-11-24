"""Synthetic engineering workflow with explicit preconditions and immutable results."""
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
import math
import re


class State(str, Enum):
    IDLE = "IDLE"
    READY = "READY"
    RUNNING = "RUNNING"
    COMPLETE = "COMPLETE"
    FAULT = "FAULT"


class WorkflowError(ValueError):
    pass


@dataclass(frozen=True)
class Result:
    sample_id: str
    synthetic_signal: float
    completed_at: float


class Analyzer:
    def __init__(self, clock: Callable[[], float], capacity: int = 3):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Capacity must be a positive integer.")
        self._clock = clock
        self._capacity = capacity
        self._state = State.IDLE
        self._door_closed = True
        self._expires_at: float | None = None
        self._sample_id: str | None = None
        self._results: list[Result] = []

    @property
    def state(self) -> State:
        return self._state

    @property
    def door_closed(self) -> bool:
        return self._door_closed

    @property
    def results(self) -> tuple[Result, ...]:
        return tuple(self._results)

    def _require_state(self, *allowed: State) -> None:
        if self._state not in allowed:
            raise WorkflowError("Command is invalid in the current state.")

    def _now(self) -> float:
        value = self._clock()
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
            raise WorkflowError("Clock must return a finite timestamp.")
        return value

    def initialize(self) -> None:
        self._require_state(State.IDLE)
        self._state = State.READY

    def load_cartridge(self, expires_at: float) -> None:
        self._require_state(State.READY)
        if (not isinstance(expires_at, (int, float)) or isinstance(expires_at, bool)
                or not math.isfinite(expires_at) or expires_at <= self._now()):
            raise WorkflowError("Cartridge must have a future expiry.")
        self._expires_at = expires_at

    def set_door(self, closed: bool) -> None:
        if type(closed) is not bool:
            raise WorkflowError("Door state must be Boolean.")
        self._door_closed = closed
        if not closed and self._state is State.RUNNING:
            self._state = State.FAULT
            self._sample_id = None

    def start(self, sample_id: str) -> None:
        self._require_state(State.READY)
        if not self.door_closed:
            raise WorkflowError("Door interlock is open.")
        if self._expires_at is None or self._expires_at <= self._now():
            raise WorkflowError("Cartridge is unavailable or expired.")
        if len(self.results) >= self._capacity:
            raise WorkflowError("Result storage is full.")
        if not isinstance(sample_id, str) or re.fullmatch(r"SIM-[A-Z0-9]{1,16}", sample_id) is None:
            raise WorkflowError("Expected a synthetic sample identifier.")
        if any(result.sample_id == sample_id for result in self._results):
            raise WorkflowError("Sample already has a result.")
        self._sample_id = sample_id
        self._state = State.RUNNING

    def complete(self) -> Result:
        self._require_state(State.RUNNING)
        now = self._now()
        if self._expires_at is None or self._expires_at <= now:
            self._sample_id = None
            self._state = State.FAULT
            raise WorkflowError("Cartridge expired during the synthetic run.")
        assert self._sample_id is not None
        result = Result(self._sample_id, 42.0, now)
        self._results.append(result)
        self._sample_id = None
        self._state = State.COMPLETE
        return result

    def acknowledge(self) -> None:
        self._require_state(State.COMPLETE)
        self._state = State.READY

    def reset_fault(self) -> None:
        self._require_state(State.FAULT)
        if not self.door_closed:
            raise WorkflowError("Close the door before resetting.")
        self._state = State.READY
