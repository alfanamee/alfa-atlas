"""Plugin Loader: discovers, loads, starts, and stops Platform plugins.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md Section 18, plugins are
business-capability packages that extend ALFA ATLAS without modifying the
Platform Core. Each immediate child package of the plugins root (by
default `atlas.plugins`) represents exactly one plugin.

Every plugin follows the fixed lifecycle:

    DISCOVERED -> LOADED -> STARTED -> STOPPED

A plugin may never transition directly from DISCOVERED (or LOADED) to
STOPPED (Section 18 — Plugin Lifecycle); this loader only allows the
single valid forward transition out of each state.

This module implements only the loader itself. Per Section 30
(Implementation Order), wiring `PluginLoader` into Bootstrap's actual
startup sequence is Runtime Integration work (PR #8) and is intentionally
out of scope here — nothing in this module is invoked automatically by
`Bootstrap` or `Application`.

Plugin contract
----------------
Each plugin package's `__init__.py` must expose a module-level
`plugin_class` attribute: a concrete subclass of
`atlas.platform.interfaces.Plugin`. The loader instantiates it with no
constructor arguments. A plugin missing this attribute, or exposing
something that isn't a concrete `Plugin` subclass, is a contract
violation and raises `PluginError`.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from dataclasses import dataclass
from enum import Enum, auto
from typing import TYPE_CHECKING

from atlas.platform.container import ServiceContainer
from atlas.platform.errors import PluginError
from atlas.platform.interfaces import Plugin
from atlas.platform.registry import ServiceRegistry

if TYPE_CHECKING:  # pragma: no cover
    from loguru import Logger


class PluginState(Enum):
    """A plugin's position in the fixed lifecycle (Section 18)."""

    DISCOVERED = auto()
    LOADED = auto()
    STARTED = auto()
    STOPPED = auto()


@dataclass
class _PluginRecord:
    """Internal bookkeeping the loader keeps for one discovered plugin."""

    name: str
    module_name: str
    state: PluginState = PluginState.DISCOVERED
    plugin_class: type[Plugin] | None = None
    instance: Plugin | None = None


class PluginLoader:
    """Discovers plugin packages and drives them through their lifecycle.

    The loader never creates its own `ServiceContainer` or
    `ServiceRegistry` (Section 17 — Construction Policy); both are
    injected explicitly, and must already exist, since plugins must
    never load before the Container exists (Section 18 — Plugin Loading
    Order).
    """

    def __init__(
        self,
        container: ServiceContainer,
        registry: ServiceRegistry,
        logger: Logger,
        package_name: str = "atlas.plugins",
    ) -> None:
        self._container = container
        self._registry = registry
        self._logger = logger
        self._package_name = package_name
        self._plugins: dict[str, _PluginRecord] = {}

    # -- Discovery -----------------------------------------------------

    def discover(self) -> list[str]:
        """Find immediate child packages of the plugins root.

        Each newly-found package is recorded in state DISCOVERED.
        Discovery only walks the package structure — it never imports a
        plugin's own code, so discovery alone cannot violate Plugin
        Isolation (Section 18).

        Calling this repeatedly is safe: plugins already known to the
        loader keep their current state instead of being reset.

        Returns:
            Every currently-discovered plugin name, in discovery order.

        Raises:
            PluginError: if the plugins root package cannot be imported
                or is not itself a package.
        """
        try:
            package = importlib.import_module(self._package_name)
        except ImportError as exc:
            raise PluginError(
                f"Cannot discover plugins: plugins root package "
                f"'{self._package_name}' could not be imported"
            ) from exc

        search_path = getattr(package, "__path__", None)
        if search_path is None:
            raise PluginError(f"Plugins root '{self._package_name}' is not a package (no __path__)")

        for module_info in pkgutil.iter_modules(search_path):
            if not module_info.ispkg:
                continue
            name = module_info.name
            if name not in self._plugins:
                self._plugins[name] = _PluginRecord(
                    name=name,
                    module_name=f"{self._package_name}.{name}",
                )
                self._logger.debug("Discovered plugin: {}", name)

        return list(self._plugins)

    # -- Load ------------------------------------------------------------

    def load(self, name: str) -> None:
        """Import a discovered plugin and register it with the Platform.

        Transitions the plugin from DISCOVERED to LOADED.

        Raises:
            PluginError: if `name` was never discovered, is not
                currently in DISCOVERED state, fails to import, does not
                expose a valid `plugin_class`, fails to construct, or is
                already registered in the container.
        """
        record = self._require_record(name)
        if record.state is not PluginState.DISCOVERED:
            raise PluginError(
                f"Plugin '{name}' cannot be loaded from state "
                f"{record.state.name}; expected DISCOVERED"
            )

        try:
            module = importlib.import_module(record.module_name)
        except ImportError as exc:
            raise PluginError(f"Plugin '{name}' failed to import") from exc

        plugin_class = getattr(module, "plugin_class", None)
        if not (
            isinstance(plugin_class, type)
            and issubclass(plugin_class, Plugin)
            and not inspect.isabstract(plugin_class)
        ):
            raise PluginError(
                f"Plugin '{name}' does not expose a concrete `plugin_class` "
                "implementing atlas.platform.interfaces.Plugin"
            )

        try:
            instance = plugin_class()
        except Exception as exc:
            raise PluginError(f"Plugin '{name}' failed to construct") from exc

        if self._container.contains(plugin_class):
            raise PluginError(f"Plugin '{name}' is already registered for {plugin_class.__name__}")

        self._container.register(plugin_class, instance)
        self._registry.register(plugin_class)

        record.plugin_class = plugin_class
        record.instance = instance
        record.state = PluginState.LOADED
        self._logger.info("Plugin loaded: {}", name)

    # -- Start / Stop ----------------------------------------------------

    def start(self, name: str) -> None:
        """Start a loaded plugin. Transitions LOADED to STARTED.

        Raises:
            PluginError: if `name` was never discovered, is not
                currently in LOADED state, or the plugin's own `start()`
                raises.
        """
        record = self._require_record(name)
        if record.state is not PluginState.LOADED:
            raise PluginError(
                f"Plugin '{name}' cannot be started from state {record.state.name}; expected LOADED"
            )
        instance = record.instance
        assert instance is not None  # guaranteed by LOADED state

        try:
            instance.start()
        except Exception as exc:
            raise PluginError(f"Plugin '{name}' failed to start") from exc

        record.state = PluginState.STARTED
        self._logger.info("Plugin started: {}", name)

    def stop(self, name: str) -> None:
        """Stop a started plugin. Transitions STARTED to STOPPED.

        Per Section 18, a plugin may never transition directly from
        DISCOVERED or LOADED to STOPPED, so stopping is only valid from
        STARTED.

        Raises:
            PluginError: if `name` was never discovered, is not
                currently in STARTED state, or the plugin's own `stop()`
                raises.
        """
        record = self._require_record(name)
        if record.state is not PluginState.STARTED:
            raise PluginError(
                f"Plugin '{name}' cannot be stopped from state "
                f"{record.state.name}; expected STARTED"
            )
        instance = record.instance
        assert instance is not None  # guaranteed by STARTED state

        try:
            instance.stop()
        except Exception as exc:
            raise PluginError(f"Plugin '{name}' failed to stop") from exc

        record.state = PluginState.STOPPED
        self._logger.info("Plugin stopped: {}", name)

    # -- Introspection -----------------------------------------------------

    def discovered_plugins(self) -> list[str]:
        """Return the names of all plugins discovered so far, in order."""
        return list(self._plugins)

    def state_of(self, name: str) -> PluginState:
        """Return the current lifecycle state of a discovered plugin."""
        return self._require_record(name).state

    def instance_of(self, name: str) -> Plugin | None:
        """Return the loaded plugin instance, or `None` if not yet loaded."""
        return self._require_record(name).instance

    def _require_record(self, name: str) -> _PluginRecord:
        try:
            return self._plugins[name]
        except KeyError:
            raise PluginError(f"Unknown plugin: '{name}'") from None
