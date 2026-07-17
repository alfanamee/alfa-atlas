"""Platform-level exception hierarchy.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 21 (Error
Handling), every exception raised by a Platform Core component inherits
from `PlatformError`, so callers can catch Platform failures generically
without enumerating every specific failure mode.

`ConfigurationError` is part of the full Section 21 hierarchy but is
owned by a component outside this phase's scope (configuration
validation depth) and is intentionally omitted until that phase is
implemented.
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


class PluginError(PlatformError):
    """Raised for any Plugin System failure (Section 18).

    Covers contract violations (a plugin package missing a valid
    `plugin_class`), invalid lifecycle transitions (e.g. stopping a
    plugin that was never started), and failures raised by a plugin's
    own discovery, import, construction, `start()`, or `stop()`.
    """
