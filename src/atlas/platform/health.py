"""HealthService: reports the operational state of the Platform.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 20, the Health
Service "monitors the Platform itself" — not infrastructure — and its
Health Rules define the meaning of each `HealthStatus` value:

    NOT_STARTED means: Lifecycle has not yet been started
    (LifecycleState.CREATED). Not an error condition.
    While NOT_STARTED: is_ready() is False, is_running() is False.

    READY means: configuration loaded / container initialized /
    lifecycle started / plugins loaded.

    FAILED means: Platform initialization could not complete.

`HealthStatus` has a direct, total 1:1 correspondence with every
`LifecycleState` value except the reverse direction of `FAILED` (which
has no `LifecycleState` counterpart).

Dependency scope
------------------
Section 20 does not specify `HealthService`'s constructor. Rather than
inventing parameters to satisfy the full READY rule (which references
plugins loaded — a concept not wired in here; see `lifecycle.py`'s scope
note), this implementation takes the one dependency it actually needs:
`Lifecycle`. All five `LifecycleState` values have an explicit, specified
`HealthStatus` counterpart (Section 20 Health Rules), so `Lifecycle`
alone is sufficient to implement `status()`, `is_ready()`, and
`is_running()` as total functions — no exception path is required or
introduced.
"""

from __future__ import annotations

from enum import Enum

from atlas.platform.lifecycle import Lifecycle, LifecycleState


class HealthStatus(Enum):
    """The Platform's reported health (Section 20 — Health States)."""

    NOT_STARTED = "not_started"
    STARTING = "starting"
    READY = "ready"
    STOPPING = "stopping"
    STOPPED = "stopped"
    FAILED = "failed"


# Total mapping over every LifecycleState value, per Section 20 Health
# Rules.
_LIFECYCLE_STATE_TO_HEALTH_STATUS: dict[LifecycleState, HealthStatus] = {
    LifecycleState.CREATED: HealthStatus.NOT_STARTED,
    LifecycleState.STARTING: HealthStatus.STARTING,
    LifecycleState.READY: HealthStatus.READY,
    LifecycleState.STOPPING: HealthStatus.STOPPING,
    LifecycleState.STOPPED: HealthStatus.STOPPED,
}

_RUNNING_STATUSES = frozenset({HealthStatus.STARTING, HealthStatus.READY, HealthStatus.STOPPING})


class HealthService:
    """Reports the Platform's operational state, derived from `Lifecycle`.

    Per Construction Policy (Section 17), `HealthService` never creates
    its own `Lifecycle` — it receives one explicitly.
    """

    def __init__(self, lifecycle: Lifecycle) -> None:
        self._lifecycle = lifecycle

    def status(self) -> HealthStatus:
        """Return the Platform's current health status.

        Total over every `LifecycleState` value per Section 20's Health
        Rules; never raises.
        """
        return _LIFECYCLE_STATE_TO_HEALTH_STATUS[self._lifecycle.state]

    def is_ready(self) -> bool:
        """Whether the Platform is fully started and ready to serve."""
        return self.status() is HealthStatus.READY

    def is_running(self) -> bool:
        """Whether the Platform is active (started, ready, or stopping).

        `NOT_STARTED` and `STOPPED` are not "running"; neither is a
        hypothetical `FAILED` status (Section 20).
        """
        return self.status() in _RUNNING_STATUSES
