"""Bootstrap: constructs the Platform Core in the fixed startup sequence.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 15, no component
other than `Bootstrap` may create Platform services. `Bootstrap.run()` is
the single place that wires Settings, the logger, the `ServiceContainer`,
the `ServiceRegistry`, `Lifecycle`, and `HealthService` together into an
`ApplicationContext`, then returns a ready-to-start `Application`.

Sequence (Section 15): Settings -> Logger -> Registry -> Container ->
Register Services -> Context -> Application. `Lifecycle` and
`HealthService` are constructed as part of "Register Services", following
the same pattern already used for Settings and the logger.

Bootstrap does not load trading modules, connect to exchanges, or execute
strategies (Section 15 — Bootstrap Responsibilities). It also does not
wire `PluginLoader` into the startup sequence, construct it, or invoke
plugin discovery/loading — that remains future Runtime Integration work,
consistent with the scope note in `lifecycle.py`
and `plugins.py`.
"""

from __future__ import annotations

from loguru import logger as _logger

from atlas.infrastructure.config import Settings, get_settings
from atlas.infrastructure.logging import configure_logging
from atlas.platform.application import Application
from atlas.platform.container import ServiceContainer
from atlas.platform.context import ApplicationContext
from atlas.platform.errors import BootstrapError
from atlas.platform.health import HealthService
from atlas.platform.lifecycle import Lifecycle
from atlas.platform.registry import ServiceRegistry


class Bootstrap:
    """Constructs the Platform, following the fixed startup sequence."""

    def run(self, settings: Settings | None = None) -> Application:
        """Construct and return a fully initialized, unstarted `Application`.

        Args:
            settings: Explicit `Settings` to use. When omitted, settings
                are loaded via `get_settings()`.

        Raises:
            BootstrapError: if the Platform cannot be constructed. The
                Platform must never continue in an inconsistent state
                (Section 21 — Error Handling), so a failure here never
                yields a partially-initialized `Application`.
        """
        try:
            resolved_settings = settings if settings is not None else get_settings()
            configure_logging(resolved_settings)

            registry = ServiceRegistry()
            container = ServiceContainer()

            lifecycle, health = self._register_core_services(
                container=container,
                registry=registry,
                settings=resolved_settings,
            )

            context = ApplicationContext(
                settings=resolved_settings,
                logger=_logger,
                container=container,
                registry=registry,
                lifecycle=lifecycle,
                health=health,
            )
        except Exception as exc:
            raise BootstrapError(f"Platform bootstrap failed: {exc}") from exc

        return Application(context=context)

    @staticmethod
    def _register_core_services(
        *,
        container: ServiceContainer,
        registry: ServiceRegistry,
        settings: Settings,
    ) -> tuple[Lifecycle, HealthService]:
        """Register the core services every Platform instance provides.

        Returns the constructed `Lifecycle` and `HealthService` so `run()`
        can place them on the `ApplicationContext`; every core service is
        also registered in the `ServiceContainer`/`ServiceRegistry`, the
        same pattern already used for `Settings` and the logger.
        """
        container.register(Settings, settings)
        registry.register(Settings)

        logger_type = type(_logger)
        container.register(logger_type, _logger)
        registry.register(logger_type)

        lifecycle = Lifecycle(logger=_logger)
        container.register(Lifecycle, lifecycle)
        registry.register(Lifecycle)

        health = HealthService(lifecycle=lifecycle)
        container.register(HealthService, health)
        registry.register(HealthService)

        return lifecycle, health
