"""Platform-level exception hierarchy.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 21 (Error
Handling), every exception raised by a Platform Core component inherits
from `PlatformError`, so callers can catch Platform failures generically
without enumerating every specific failure mode.

`ConfigurationError` and `PluginError` are part of the full Section 21
hierarchy but are owned by components outside this phase's scope
(configuration validation depth and the Plugin System, respectively) and
are intentionally omitted until those phases are implemented.
"""

from __future__ import annotations


class PlatformError(Exception):
    """Base class for all Platform Core errors."""


class BootstrapError(PlatformError):
    """Raised when the Platform fails to construct during bootstrap.

    Per Section 21, a bootstrap failure is fatal: the Platform must never
    continue in an inconsistent state, so `Bootstrap.run()` never returns
    a partially-initialized `Application`.
    """


class ServiceNotRegisteredError(PlatformError):
    """Raised when resolving a service interface that was never registered.

    Per Section 13 (Resolution Rules), resolving an unknown service must
    fail immediately rather than returning `None`.
    """


class DuplicateServiceError(PlatformError):
    """Raised when registering a service interface more than once.

    Per Section 13 (Registration Rules), each interface may be registered
    exactly once.
    """
