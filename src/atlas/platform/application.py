"""The Platform `Application`: the root object of the Platform.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 11, `Application`
is the Platform's **runtime orchestrator**: it drives `start()`/`stop()`
over an already-constructed object graph. It never constructs Platform
services itself — that is `Bootstrap`'s responsibility (Section 15,
Section 17) — and it never implements business logic.

Construction is deliberately one-directional: Bootstrap builds the
`ApplicationContext` and constructs `Application` from it (Section 15 —
Bootstrap Sequence ends with "Return Application"), never the reverse
(Section 16 — Dependency Rules lists no `Application -> Bootstrap` edge).
Callers obtain an `Application` via `Bootstrap.run()`, not by importing
this module directly.

Runtime Integration (PR #8, Section 30a) makes `Application` responsible
for driving `PluginLoader` alongside `Lifecycle`: plugins are started, in
discovery order, before `Lifecycle` reaches READY, and stopped, in
reverse discovery order, before `Lifecycle` reaches STOPPED. `Lifecycle`
itself takes no dependency on `PluginLoader` and is never given one
(Section 19; D-009 in 050_DECISION_LOG.md) — `Application` is the only
component that knows about both.
"""

from __future__ import annotations

from atlas.platform.context import ApplicationContext
from atlas.platform.lifecycle import LifecycleState


class Application:
    """Root runtime-orchestration object of the Platform.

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
        """Start the Platform: start plugins, then drive Lifecycle to READY.

        Idempotent: starting an already-running Platform is a no-op, so
        plugins are never started twice and `Lifecycle.start()` is never
        called a second time.

        Per Section 30a, every loaded plugin is started, in discovery
        order, before `Lifecycle.start()` is called. If any plugin's
        `start()` raises, the resulting `PluginError` propagates to the
        caller unwrapped, and `Lifecycle.start()` is never reached —
        `Lifecycle.state` stays `CREATED`, so `HealthService` continues
        to report `NOT_STARTED` rather than a misleading status
        (Section 21 — Startup Abort Rules).
        """
        if self.is_running:
            return

        self._start_plugins()

        settings = self._context.settings
        self._context.logger.info(
            "{} v{} [{}] ready",
            settings.app_name,
            settings.version,
            settings.environment.value,
        )
        self._context.lifecycle.start()

    def stop(self) -> None:
        """Stop the Platform: stop plugins, then drive Lifecycle to STOPPED.

        Idempotent: stopping a Platform that isn't running is a no-op.

        Per Section 30a, every started plugin is stopped, in reverse
        discovery order, before `Lifecycle.stop()` is called, so
        business-facing plugins are torn down while platform
        infrastructure is still available to them.
        """
        if not self.is_running:
            return

        self._stop_plugins()
        self._context.lifecycle.stop()
        self._context.logger.info("Platform stopped")

    def _start_plugins(self) -> None:
        """Start every loaded plugin, in discovery order (Section 30a)."""
        plugins = self._context.plugins
        for name in plugins.discovered_plugins():
            plugins.start(name)

    def _stop_plugins(self) -> None:
        """Stop every started plugin, in reverse discovery order (Section 30a)."""
        plugins = self._context.plugins
        for name in reversed(plugins.discovered_plugins()):
            plugins.stop(name)
