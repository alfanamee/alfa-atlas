"""Lifecycle: owns and coordinates the Platform's runtime state.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 19, `Lifecycle`
coordinates application execution and owns the runtime state of the
Platform. Its responsibilities are intentionally narrow:

    Lifecycle shall: start services / stop services / coordinate plugins
    / expose current state.

    Lifecycle shall not: execute business logic / own configuration /
    resolve dependencies.

Scope note (Lifecycle vs. Runtime Integration)
------------------------------------------------
Section 19 lists "coordinate plugins" as a Lifecycle responsibility, but
wiring live collaborators such as `atlas.platform.plugins.PluginLoader`
into the startup sequence is future Runtime Integration work (mirroring
the same scope line `plugins.py` already draws for itself). This module
therefore implements only the state machine and the public API defined
in Section 23 — it takes no `PluginLoader` (or any other
orchestration-target) dependency. Actual plugin coordination is added
when that dependency is introduced as part of Runtime Integration.

The only dependency `Lifecycle` accepts is a logger, because Section 22
requires every state transition to be logged, and Section 22 also
forbids a component creating its own logger instance — it must be
injected (Section 17 — Construction Policy).
"""

from __future__ import annotations

from enum import Enum, auto
from typing import TYPE_CHECKING

from atlas.platform.errors import PlatformError

if TYPE_CHECKING:  # pragma: no cover
    from loguru import Logger


class LifecycleState(Enum):
    """The Platform's runtime state (Section 19 — Lifecycle States)."""

    CREATED = auto()
    STARTING = auto()
    READY = auto()
    STOPPING = auto()
    STOPPED = auto()


class Lifecycle:
    """Owns the Platform's runtime state machine.

    Per Section 19, only two transition sequences are allowed, and each
    is driven by a single public call:

        start(): CREATED  -> STARTING -> READY
        stop():  READY    -> STOPPING -> STOPPED

    Every other transition — including calling `start()` or `stop()`
    again from a state that isn't its expected starting point — is
    forbidden. Section 19 explicitly calls out `READY -> CREATED` and
    `STOPPED -> READY` as forbidden; this implementation generalizes
    that rule to reject *any* call that doesn't begin from the expected
    state, since "every transition shall be deterministic" (Section 19)
    and the Platform "must never continue in an invalid state"
    (Section 26 — Fail Fast).

    No new exception type is introduced for invalid transitions: Section
    21's Exception Hierarchy does not list a Lifecycle-specific error, so
    invalid transitions raise `PlatformError` directly.
    """

    def __init__(self, logger: Logger) -> None:
        self._logger = logger
        self._state = LifecycleState.CREATED

    @property
    def state(self) -> LifecycleState:
        """The Platform's current runtime state."""
        return self._state

    def start(self) -> None:
        """Transition CREATED -> STARTING -> READY.

        Raises:
            PlatformError: if the Lifecycle is not currently CREATED.
        """
        if self._state is not LifecycleState.CREATED:
            raise PlatformError(
                f"Lifecycle cannot start from state {self._state.name}; expected CREATED"
            )
        self._transition(LifecycleState.STARTING)
        self._transition(LifecycleState.READY)

    def stop(self) -> None:
        """Transition READY -> STOPPING -> STOPPED.

        Raises:
            PlatformError: if the Lifecycle is not currently READY.
        """
        if self._state is not LifecycleState.READY:
            raise PlatformError(
                f"Lifecycle cannot stop from state {self._state.name}; expected READY"
            )
        self._transition(LifecycleState.STOPPING)
        self._transition(LifecycleState.STOPPED)

    def _transition(self, new_state: LifecycleState) -> None:
        """Move to `new_state`, logging the transition (Section 22)."""
        previous_state = self._state
        self._state = new_state
        self._logger.info(
            "Lifecycle transitioned: {} -> {}",
            previous_state.name,
            new_state.name,
        )
