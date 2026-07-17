"""Service Registry: tracks which service interfaces are available.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 14, the Registry
is distinct from the Container: it never owns objects, only metadata.

```text
Registry  knows  -> "Logger exists"
Container owns   -> the Logger instance
```

Used for service discovery, listing, and diagnostics.
"""

from __future__ import annotations


class ServiceRegistry:
    """Tracks metadata about which service interfaces are registered.

    Registering the same interface more than once is a no-op rather than
    an error: unlike `ServiceContainer` (which owns a single instance per
    interface and must reject duplicates to protect that invariant), the
    Registry only records "this interface exists" — recording it twice
    changes nothing about what is true.
    """

    def __init__(self) -> None:
        self._services: list[type] = []

    def register(self, interface: type) -> None:
        """Record that `interface` is an available service."""
        if interface not in self._services:
            self._services.append(interface)

    def registered_services(self) -> list[type]:
        """Return the interfaces currently registered, in registration order."""
        return list(self._services)
