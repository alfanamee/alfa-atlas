"""Public Platform interfaces (Section 23).

Currently defines only `Plugin` (Section 18 — Plugin Contract, Section 23
— Public Interfaces). `Application`, `ApplicationContext`, and
`ServiceContainer` are concrete classes rather than ABCs elsewhere in
this package and are not duplicated here; `Lifecycle`'s interface is a
later, separately-approved phase and is intentionally absent.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Plugin(ABC):
    """Contract every plugin must implement.

    Per Section 18, plugins communicate only through Platform services
    and never with one another. This interface is deliberately minimal:
    a plugin exposes nothing beyond `start`/`stop` to the Platform.
    """

    @abstractmethod
    def start(self) -> None:
        """Start the plugin. Called once, after the plugin is loaded."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Stop the plugin. Called once, while the plugin is started."""
        ...
