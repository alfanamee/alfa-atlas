"""ApplicationContext: the shared, immutable runtime container.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 12, the context
is created once during Bootstrap and holds references to platform-wide
services. No business objects belong here.

`lifecycle` and `health` are part of the Section 12 interface but are
intentionally absent from this phase: per Section 15 (Bootstrap
Sequence), those services are introduced in a later, separately-approved
implementation phase, and this context will be extended (not modified in
place, since it is frozen) when they exist.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from atlas.infrastructure.config import Settings
from atlas.platform.container import ServiceContainer
from atlas.platform.registry import ServiceRegistry

if TYPE_CHECKING:  # pragma: no cover
    from loguru import Logger


@dataclass(frozen=True, slots=True)
class ApplicationContext:
    """Immutable holder of platform-wide runtime services.

    Frozen so that once Bootstrap constructs a context, no component can
    mutate which services it references — only the objects it points to
    (e.g. the container's internal registrations) may change.
    """

    settings: Settings
    logger: Logger
    container: ServiceContainer
    registry: ServiceRegistry
