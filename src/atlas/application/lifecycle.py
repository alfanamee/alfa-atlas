"""Application startup / shutdown lifecycle.

`Lifecycle` tracks the application's state and runs registered hooks on
startup and shutdown, in registration order for startup and reverse order
for shutdown (so the last thing started is the first thing torn down).

Kept separate from `Application` so lifecycle sequencing can be tested,
reused, and later extended (e.g. with async hooks) without touching how
the application composes its dependencies.
"""

from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum, auto

from loguru import logger

Hook = Callable[[], None]


class LifecycleState(StrEnum):
    """The states an `Application` moves through during its lifetime."""

    CREATED = auto()
    STARTING = auto()
    RUNNING = auto()
    STOPPING = auto()
    STOPPED = auto()


class Lifecycle:
    """Tracks application state and runs startup/shutdown hooks."""

    def __init__(self) -> None:
        self._state = LifecycleState.CREATED
        self._startup_hooks: list[Hook] = []
        self._shutdown_hooks: list[Hook] = []

    @property
    def state(self) -> LifecycleState:
        return self._state

    def on_startup(self, hook: Hook) -> None:
        """Register a hook to run, in order, during `start()`."""
        self._startup_hooks.append(hook)

    def on_shutdown(self, hook: Hook) -> None:
        """Register a hook to run, in reverse order, during `stop()`."""
        self._shutdown_hooks.append(hook)

    def start(self) -> None:
        """Transition CREATED -> STARTING -> RUNNING, running startup hooks."""
        self._state = LifecycleState.STARTING
        logger.debug("Lifecycle starting ({} hook(s))", len(self._startup_hooks))

        for hook in self._startup_hooks:
            hook()

        self._state = LifecycleState.RUNNING
        logger.debug("Lifecycle running")

    def stop(self) -> None:
        """Transition RUNNING -> STOPPING -> STOPPED, running shutdown hooks."""
        self._state = LifecycleState.STOPPING
        logger.debug("Lifecycle stopping ({} hook(s))", len(self._shutdown_hooks))

        for hook in reversed(self._shutdown_hooks):
            hook()

        self._state = LifecycleState.STOPPED
        logger.debug("Lifecycle stopped")
