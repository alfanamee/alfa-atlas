"""Tests for HealthService (Section 20, including the NOT_STARTED amendment)."""

from atlas.platform.health import HealthService, HealthStatus
from atlas.platform.lifecycle import Lifecycle


class _FakeLogger:
    def info(self, message: str, *args: object) -> None:
        pass


# -- NOT_STARTED (LifecycleState.CREATED) -----------------------------------


def test_status_is_not_started_when_lifecycle_is_created():
    lifecycle = Lifecycle(logger=_FakeLogger())
    health = HealthService(lifecycle=lifecycle)

    assert health.status() is HealthStatus.NOT_STARTED


def test_is_ready_false_when_not_started():
    lifecycle = Lifecycle(logger=_FakeLogger())
    health = HealthService(lifecycle=lifecycle)

    assert health.is_ready() is False


def test_is_running_false_when_not_started():
    lifecycle = Lifecycle(logger=_FakeLogger())
    health = HealthService(lifecycle=lifecycle)

    assert health.is_running() is False


def test_status_does_not_raise_when_lifecycle_is_created():
    """Per the Section 20 amendment, NOT_STARTED is not an error
    condition — status()/is_ready()/is_running() must never raise for
    LifecycleState.CREATED."""
    lifecycle = Lifecycle(logger=_FakeLogger())
    health = HealthService(lifecycle=lifecycle)

    health.status()
    health.is_ready()
    health.is_running()


# -- status() for the remaining reachable states -----------------------


def test_status_is_ready_when_lifecycle_is_ready():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    health = HealthService(lifecycle=lifecycle)

    assert health.status() is HealthStatus.READY


def test_status_is_stopped_when_lifecycle_is_stopped():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()
    health = HealthService(lifecycle=lifecycle)

    assert health.status() is HealthStatus.STOPPED


def test_status_reflects_lifecycle_live_state_not_a_snapshot():
    """HealthService holds a reference to Lifecycle, not a copy of its
    state at construction time — status() must reflect later changes."""
    lifecycle = Lifecycle(logger=_FakeLogger())
    health = HealthService(lifecycle=lifecycle)

    assert health.status() is HealthStatus.NOT_STARTED

    lifecycle.start()

    assert health.status() is HealthStatus.READY


# -- is_ready() --------------------------------------------------------


def test_is_ready_true_when_lifecycle_ready():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    health = HealthService(lifecycle=lifecycle)

    assert health.is_ready() is True


def test_is_ready_false_when_stopped():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()
    health = HealthService(lifecycle=lifecycle)

    assert health.is_ready() is False


# -- is_running() --------------------------------------------------------


def test_is_running_true_when_ready():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    health = HealthService(lifecycle=lifecycle)

    assert health.is_running() is True


def test_is_running_false_when_stopped():
    lifecycle = Lifecycle(logger=_FakeLogger())
    lifecycle.start()
    lifecycle.stop()
    health = HealthService(lifecycle=lifecycle)

    assert health.is_running() is False


# -- Independence -----------------------------------------------------------


def test_two_health_services_are_independent_when_lifecycles_differ():
    first_lifecycle = Lifecycle(logger=_FakeLogger())
    second_lifecycle = Lifecycle(logger=_FakeLogger())
    first_health = HealthService(lifecycle=first_lifecycle)
    second_health = HealthService(lifecycle=second_lifecycle)

    first_lifecycle.start()

    assert first_health.status() is HealthStatus.READY
    assert second_health.status() is HealthStatus.NOT_STARTED
