"""Tests for Lifecycle: the Platform's runtime state machine (Section 19)."""

import pytest

from atlas.platform.errors import PlatformError
from atlas.platform.lifecycle import Lifecycle, LifecycleState


class _FakeLogger:
    """Minimal stand-in for the loguru Logger, mirroring test_plugins.py."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def info(self, message: str, *args: object) -> None:
        self.calls.append(("INFO", message.format(*args)))


# -- Initial state -----------------------------------------------------


def test_lifecycle_starts_in_created_state():
    lifecycle = Lifecycle(logger=_FakeLogger())

    assert lifecycle.state is LifecycleState.CREATED


# -- Valid transitions ---------------------------------------------------


def test_start_transitions_to_ready():
    lifecycle = Lifecycle(logger=_FakeLogger())

    lifecycle.start()

    assert lifecycle.state is LifecycleState.READY


def test_stop_after_start_transitions_to_stopped():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()

    lifecycle.stop()

    assert lifecycle.state is LifecycleState.STOPPED


def test_start_logs_each_transition():
    logger = _FakeLogger()
    lifecycle = Lifecycle(logger=logger)

    lifecycle.start()

    messages = [message for _level, message in logger.calls]
    assert any("CREATED -> STARTING" in message for message in messages)
    assert any("STARTING -> READY" in message for message in messages)


def test_stop_logs_each_transition():
    logger = _FakeLogger()
    lifecycle = Lifecycle(logger=logger)
    lifecycle.start()
    logger.calls.clear()

    lifecycle.stop()

    messages = [message for _level, message in logger.calls]
    assert any("READY -> STOPPING" in message for message in messages)
    assert any("STOPPING -> STOPPED" in message for message in messages)


# -- Invalid transitions ---------------------------------------------------


def test_start_from_ready_raises():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()

    with pytest.raises(PlatformError):
        lifecycle.start()


def test_start_from_stopped_raises():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()

    with pytest.raises(PlatformError):
        lifecycle.start()


def test_stop_from_created_raises():
    lifecycle = Lifecycle(logger=_FakeLogger())

    with pytest.raises(PlatformError):
        lifecycle.stop()


def test_stop_from_stopped_raises():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()

    with pytest.raises(PlatformError):
        lifecycle.stop()


def test_invalid_transition_does_not_change_state():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()

    with pytest.raises(PlatformError):
        lifecycle.start()

    assert lifecycle.state is LifecycleState.READY


def test_invalid_transition_raises_platform_error_not_a_subclass():
    """Section 21's Exception Hierarchy defines no Lifecycle-specific
    error, so invalid transitions raise `PlatformError` itself."""
    lifecycle = Lifecycle(logger=_FakeLogger())

    with pytest.raises(PlatformError) as exc_info:
        lifecycle.stop()

    assert type(exc_info.value) is PlatformError


# -- Shutdown --------------------------------------------------------------


def test_full_start_stop_cycle_ends_stopped():
    lifecycle = Lifecycle(logger=_FakeLogger())

    lifecycle.start()
    lifecycle.stop()

    assert lifecycle.state is LifecycleState.STOPPED


def test_stopped_lifecycle_can_never_restart():
    """Section 19 forbids STOPPED -> READY; this Lifecycle has no path
    back to READY once STOPPED, since start() requires CREATED."""
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()

    with pytest.raises(PlatformError):
        lifecycle.start()

    assert lifecycle.state is LifecycleState.STOPPED


# -- Two instances are independent -----------------------------------------


def test_two_lifecycles_are_independent():
    first = Lifecycle(logger=_FakeLogger())
    second = Lifecycle(logger=_FakeLogger())

    first.start()

    assert first.state is LifecycleState.READY
    assert second.state is LifecycleState.CREATED
