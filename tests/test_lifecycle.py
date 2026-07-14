"""Tests for the application startup/shutdown lifecycle."""

from atlas.application.lifecycle import Lifecycle, LifecycleState


def test_lifecycle_starts_in_created_state():
    lifecycle = Lifecycle()

    assert lifecycle.state == LifecycleState.CREATED


def test_start_transitions_to_running():
    lifecycle = Lifecycle()

    lifecycle.start()

    assert lifecycle.state == LifecycleState.RUNNING


def test_stop_transitions_to_stopped():
    lifecycle = Lifecycle()
    lifecycle.start()

    lifecycle.stop()

    assert lifecycle.state == LifecycleState.STOPPED


def test_startup_hooks_run_in_registration_order():
    calls: list[str] = []
    lifecycle = Lifecycle()
    lifecycle.on_startup(lambda: calls.append("first"))
    lifecycle.on_startup(lambda: calls.append("second"))

    lifecycle.start()

    assert calls == ["first", "second"]


def test_shutdown_hooks_run_in_reverse_registration_order():
    calls: list[str] = []
    lifecycle = Lifecycle()
    lifecycle.on_shutdown(lambda: calls.append("first"))
    lifecycle.on_shutdown(lambda: calls.append("second"))
    lifecycle.start()

    lifecycle.stop()

    assert calls == ["second", "first"]
