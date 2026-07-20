"""ApplicationContext: the shared, immutable runtime container.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 12, the context
is created once during Bootstrap and holds references to platform-wide
services. No business objects belong here.

`lifecycle` and `health` were absent from an earlier implementation
phase (Section 15 deferred them to a later, separately-approved phase).
That phase is this one:
`Lifecycle` and `HealthService` now exist (Sections 19-20), so the
context is extended here to hold them, completing the Section 12/23
interface. Both fields are populated once, by `Bootstrap`, before the
frozen instance is constructed — the dataclass itself is never mutated
after `__init__`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from atlas.infrastructure.config import Settings
from atlas.platform.container import ServiceContainer
from atlas.platform.health import HealthService
from atlas.platform.lifecycle import Lifecycle
from atlas.platform.registry import ServiceRegistry

if TYPE_CHECKING:  # pragma: no cover
    from loguru import Logger


@dataclass(frozen=True, slots=True)
class ApplicationContext:
    """Immutable holder of platform-wide runtime services.

    Frozen so that once Bootstrap constructs a context, no component can
    mutate which services it references — only the objects it points to
    (e.g. the container's internal registrations, or the lifecycle's own
    internal state) may change.
    """

    settings: Settings
    logger: Logger
    container: ServiceContainer
    registry: ServiceRegistry
    lifecycle: Lifecycle
    health: HealthService
