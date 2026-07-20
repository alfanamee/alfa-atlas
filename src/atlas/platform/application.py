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

An earlier implementation phase had `start()`/`stop()` track only
whether the Platform was running, with a note that full state-machine
semantics belonged to a later, separately-approved `Lifecycle` phase.
That phase is this one:
`Application` now delegates entirely to `self._context.lifecycle`
(Section 16 explicitly allows `Application -> Lifecycle`) rather than
tracking its own `_running` flag.
"""

from __future__ import annotations

from atlas.platform.context import ApplicationContext
from atlas.platform.lifecycle import LifecycleState


class Application:
    """Root orchestration object of the Platform.

    Coordinates platform services via its `ApplicationContext`; it does
    not create them (Section 17 — Construction Policy).
    """

    def __init__(self, context: ApplicationContext) -> None:
        self._context = context

    @property
    def context(self) -> ApplicationContext:
        """The Platform's shared, immutable runtime context."""
        return self._context

    @property
    def is_running(self) -> bool:
        """Whether the Platform's Lifecycle is currently READY."""
        return self._context.lifecycle.state is LifecycleState.READY

    def start(self) -> None:
        """Start the Platform by driving its Lifecycle to READY.

        Idempotent: starting an already-running Platform is a no-op,
        matching the pre-Lifecycle behavior, rather than raising the
        invalid-transition error `Lifecycle.start()` would raise if
        called a second time directly.
        """
        if self.is_running:
            return

        settings = self._context.settings
        self._context.logger.info(
            "{} v{} [{}] ready",
            settings.app_name,
            settings.version,
            settings.environment.value,
        )
        self._context.lifecycle.start()

    def stop(self) -> None:
        """Stop the Platform by driving its Lifecycle to STOPPED.

        Idempotent: stopping a Platform that isn't running is a no-op.
        """
        if not self.is_running:
            return

        self._context.lifecycle.stop()
        self._context.logger.info("Platform stopped")
