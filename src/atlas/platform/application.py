"""The Platform `Application`: the root object of the Platform.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 11, `Application`
is responsible for orchestration only — it never implements business
logic, and it owns its `ApplicationContext`.

Construction is deliberately one-directional: Bootstrap builds the
`ApplicationContext` and constructs `Application` from it (Section 15 —
Bootstrap Sequence ends with "Return Application"), never the reverse
(Section 16 — Dependency Rules lists no `Application -> Bootstrap` edge).
Callers obtain an `Application` via `Bootstrap.run()`, not by importing
this module directly.

`start()`/`stop()` here track only whether the Platform is running.
Full state-machine semantics (CREATED/STARTING/READY/STOPPING/STOPPED)
belong to `Lifecycle`, which is a later, separately-approved phase
(Section 30). Once `Lifecycle` exists, `Application` will delegate to
`self._context.lifecycle` instead of tracking `_running` itself.
"""

from __future__ import annotations

from atlas.platform.context import ApplicationContext


class Application:
    """Root orchestration object of the Platform.

    Coordinates platform services via its `ApplicationContext`; it does
    not create them (Section 17 — Construction Policy).
    """

    def __init__(self, context: ApplicationContext) -> None:
        self._context = context
        self._running = False

    @property
    def context(self) -> ApplicationContext:
        """The Platform's shared, immutable runtime context."""
        return self._context

    @property
    def is_running(self) -> bool:
        """Whether the Platform has been started and not yet stopped."""
        return self._running

    def start(self) -> None:
        """Mark the Platform as running.

        Idempotent: starting an already-running Platform is a no-op,
        rather than an error, since no state machine governs transitions
        at this phase.
        """
        if self._running:
            return

        settings = self._context.settings
        self._context.logger.info(
            "{} v{} [{}] ready",
            settings.app_name,
            settings.version,
            settings.environment.value,
        )
        self._running = True

    def stop(self) -> None:
        """Mark the Platform as stopped.

        Idempotent: stopping a Platform that isn't running is a no-op.
        """
        if not self._running:
            return

        self._context.logger.info("Platform stopped")
        self._running = False
