"""Service Container: singleton dependency resolution for the Platform.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 13, the
container is intentionally simple — it is not a full dependency-injection
framework. It only supports registering and resolving singleton service
instances by interface (type). Transient and scoped lifetimes are out of
scope. The initial implementation assumes single-threaded use.
"""

from __future__ import annotations

from typing import cast

from atlas.platform.errors import DuplicateServiceError, ServiceNotRegisteredError


class ServiceContainer:
    """Registers and resolves singleton service instances by interface."""

    def __init__(self) -> None:
        self._services: dict[type, object] = {}

    def register[T](self, interface: type[T], instance: T) -> None:
        """Register `instance` as the singleton implementation of `interface`.

        Each interface may be registered exactly once (Section 13 —
        Registration Rules).

        Raises:
            DuplicateServiceError: if `interface` is already registered.
        """
        if interface in self._services:
            raise DuplicateServiceError(
                f"Service already registered for interface: {interface.__name__}"
            )
        self._services[interface] = instance

    def resolve[T](self, interface: type[T]) -> T:
        """Return the singleton instance registered for `interface`.

        Resolving an unknown service fails immediately and never returns
        `None` (Section 13 — Resolution Rules).

        Raises:
            ServiceNotRegisteredError: if no instance is registered for
                `interface`.
        """
        try:
            instance = self._services[interface]
        except KeyError:
            raise ServiceNotRegisteredError(
                f"No service registered for interface: {interface.__name__}"
            ) from None
        return cast(T, instance)

    def contains(self, interface: type) -> bool:
        """Return whether a singleton instance is registered for `interface`."""
        return interface in self._services
