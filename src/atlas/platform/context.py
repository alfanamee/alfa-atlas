"""ApplicationContext: the shared, immutable runtime container.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 12, the context
is created once during Bootstrap and holds references to platform-wide
services. No business objects belong here.

`plugins` completes the Section 12/23 interface for Runtime Integration
(PR #8): per Section 30a (Runtime Wiring Contract), `Bootstrap` constructs
the `PluginLoader`, discovers and loads plugins (DISCOVERED -> LOADED),
and places the resulting loader here — the same pattern already used for
`lifecycle` and `health`. `Application` is the sole consumer that calls
`start()`/`stop()` on it at runtime; `Lifecycle` never references it
(Section 19, D-009 in 050_DECISION_LOG.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from atlas.infrastructure.config import Settings
from atlas.platform.container import ServiceContainer
from atlas.platform.health import HealthService
from atlas.platform.lifecycle import Lifecycle
from atlas.platform.plugins import PluginLoader
from atlas.platform.registry import ServiceRegistry

if TYPE_CHECKING:  # pragma: no cover
    from loguru import Logger


@dataclass(frozen=True, slots=True)
class ApplicationContext:
    """Immutable holder of platform-wide runtime services.

    Frozen so that once Bootstrap constructs a context, no component can
    mutate which services it references — only the objects it points to
    (e.g. the container's internal registrations, the lifecycle's own
    internal state, or the plugin loader's internal plugin records) may
    change.
    """

    settings: Settings
    logger: Logger
    container: ServiceContainer
    registry: ServiceRegistry
    lifecycle: Lifecycle
    health: HealthService
    plugins: PluginLoader
