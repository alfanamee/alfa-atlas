"""Tests for the Plugin System: Plugin ABC and PluginLoader (Section 18).

Plugin packages are synthesized on disk under `tmp_path` for each test and
imported under a unique root package name, mirroring real discovery of
`atlas.plugins` without touching the real package or leaking module state
between tests.
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest

from atlas.platform.container import ServiceContainer
from atlas.platform.errors import PluginError
from atlas.platform.interfaces import Plugin
from atlas.platform.plugins import PluginLoader, PluginState
from atlas.platform.registry import ServiceRegistry


class _FakeLogger:
    """Minimal stand-in for the loguru Logger used elsewhere in the Platform."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def debug(self, message: str, *args: object) -> None:
        self.calls.append(("DEBUG", message.format(*args)))

    def info(self, message: str, *args: object) -> None:
        self.calls.append(("INFO", message.format(*args)))

    def warning(self, message: str, *args: object) -> None:
        self.calls.append(("WARNING", message.format(*args)))

    def error(self, message: str, *args: object) -> None:
        self.calls.append(("ERROR", message.format(*args)))


WORKING_PLUGIN_SOURCE = """
from atlas.platform.interfaces import Plugin


class WorkingPlugin(Plugin):
    def __init__(self) -> None:
        self.started = False
        self.stopped = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.stopped = True


plugin_class = WorkingPlugin
"""

FAILING_START_PLUGIN_SOURCE = """
from atlas.platform.interfaces import Plugin


class FailingStartPlugin(Plugin):
    def start(self) -> None:
        raise RuntimeError("boom on start")

    def stop(self) -> None:
        pass


plugin_class = FailingStartPlugin
"""

FAILING_STOP_PLUGIN_SOURCE = """
from atlas.platform.interfaces import Plugin


class FailingStopPlugin(Plugin):
    def start(self) -> None:
        pass

    def stop(self) -> None:
        raise RuntimeError("boom on stop")


plugin_class = FailingStopPlugin
"""

FAILING_CONSTRUCTOR_PLUGIN_SOURCE = """
from atlas.platform.interfaces import Plugin


class FailingConstructorPlugin(Plugin):
    def __init__(self) -> None:
        raise RuntimeError("boom on construct")

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass


plugin_class = FailingConstructorPlugin
"""

MISSING_CONTRACT_SOURCE = """
# No `plugin_class` attribute exposed at all.
value = 42
"""

NOT_A_PLUGIN_SOURCE = """
class NotAPlugin:
    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass


plugin_class = NotAPlugin
"""

ABSTRACT_PLUGIN_SOURCE = """
from atlas.platform.interfaces import Plugin

plugin_class = Plugin
"""


@pytest.fixture
def plugins_root(tmp_path: Path):
    """Build a fresh, uniquely-named plugins root package for one test.

    Yields a factory `add(name, source)` that writes a plugin subpackage,
    plus the root package name once `build()` is called to finalize and
    import the root. Cleans up sys.path and sys.modules afterwards so
    tests never leak state into each other.
    """
    root_name = f"fake_plugins_{uuid.uuid4().hex}"
    root_dir = tmp_path / root_name
    root_dir.mkdir()
    (root_dir / "__init__.py").write_text("")

    def add_plugin(name: str, source: str) -> None:
        plugin_dir = root_dir / name
        plugin_dir.mkdir()
        (plugin_dir / "__init__.py").write_text(source)

    def add_non_package_module(name: str) -> None:
        (root_dir / f"{name}.py").write_text("")

    sys.path.insert(0, str(tmp_path))

    yield root_name, add_plugin, add_non_package_module

    sys.path.remove(str(tmp_path))
    for module_name in list(sys.modules):
        if module_name == root_name or module_name.startswith(f"{root_name}."):
            del sys.modules[module_name]


class _LoaderHandle:
    """Bundles a PluginLoader with the collaborators it was built from,
    so tests can assert on container/registry state without reaching
    into the loader's private attributes."""

    def __init__(
        self,
        loader: PluginLoader,
        container: ServiceContainer,
        registry: ServiceRegistry,
        logger: _FakeLogger,
    ) -> None:
        self.loader = loader
        self.container = container
        self.registry = registry
        self.logger = logger


@pytest.fixture
def loader_factory(plugins_root):
    root_name, add_plugin, add_non_package_module = plugins_root

    def make() -> PluginLoader:
        container = ServiceContainer()
        registry = ServiceRegistry()
        logger = _FakeLogger()
        loader = PluginLoader(container, registry, logger, package_name=root_name)
        loader.handle = _LoaderHandle(loader, container, registry, logger)  # type: ignore[attr-defined]
        return loader

    return make, add_plugin, add_non_package_module


# -- Plugin ABC ------------------------------------------------------------


def test_plugin_cannot_be_instantiated_directly():
    with pytest.raises(TypeError):
        Plugin()  # type: ignore[abstract]


def test_concrete_plugin_subclass_can_be_instantiated():
    class ConcretePlugin(Plugin):
        def start(self) -> None:
            pass

        def stop(self) -> None:
            pass

    ConcretePlugin()  # does not raise


# -- Discovery ---------------------------------------------------------


def test_load_raises_when_plugin_class_already_registered(plugins_root, tmp_path: Path):
    root_name, add_plugin, _ = plugins_root
    root_dir = tmp_path / root_name

    # A shared module both plugin packages import their `plugin_class` from,
    # so the two packages end up registering the *same* class.
    (root_dir / "shared_plugin_class.py").write_text(WORKING_PLUGIN_SOURCE)

    shared_import = (
        f"from {root_name}.shared_plugin_class import WorkingPlugin\nplugin_class = WorkingPlugin\n"
    )
    add_plugin("first", shared_import)
    add_plugin("second", shared_import)

    container = ServiceContainer()
    registry = ServiceRegistry()
    logger = _FakeLogger()
    loader = PluginLoader(container, registry, logger, package_name=root_name)
    loader.discover()
    loader.load("first")

    with pytest.raises(PluginError):
        loader.load("second")

    assert loader.state_of("second") is PluginState.DISCOVERED


def test_discover_finds_immediate_child_packages(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    add_plugin("research", WORKING_PLUGIN_SOURCE)
    loader = make()

    discovered = loader.discover()

    assert set(discovered) == {"paper_trading", "research"}


def test_discover_ignores_non_package_modules(loader_factory):
    make, add_plugin, add_non_package_module = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    add_non_package_module("not_a_plugin")
    loader = make()

    discovered = loader.discover()

    assert discovered == ["paper_trading"]


def test_discover_does_not_import_plugin_code(loader_factory):
    make, add_plugin, _ = loader_factory
    # A plugin whose import would fail; discovery must not trigger it.
    add_plugin("broken", "raise RuntimeError('should not run at discovery time')")
    loader = make()

    discovered = loader.discover()  # does not raise

    assert discovered == ["broken"]
    assert loader.state_of("broken") is PluginState.DISCOVERED


def test_discover_is_idempotent_and_preserves_existing_state(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")

    loader.discover()

    assert loader.state_of("paper_trading") is PluginState.LOADED


def test_discover_raises_when_plugins_root_is_not_a_package(tmp_path):
    module_name = f"fake_plugins_module_{uuid.uuid4().hex}"
    (tmp_path / f"{module_name}.py").write_text("")
    sys.path.insert(0, str(tmp_path))
    try:
        container = ServiceContainer()
        registry = ServiceRegistry()
        logger = _FakeLogger()
        loader = PluginLoader(container, registry, logger, package_name=module_name)

        with pytest.raises(PluginError):
            loader.discover()
    finally:
        sys.path.remove(str(tmp_path))
        sys.modules.pop(module_name, None)


def test_discover_raises_when_plugins_root_cannot_be_imported():
    container = ServiceContainer()
    registry = ServiceRegistry()
    logger = _FakeLogger()
    loader = PluginLoader(container, registry, logger, package_name="does_not_exist_at_all")

    with pytest.raises(PluginError):
        loader.discover()


# -- Load ----------------------------------------------------------------


def test_load_transitions_discovered_to_loaded(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    loader.load("paper_trading")

    assert loader.state_of("paper_trading") is PluginState.LOADED


def test_load_registers_plugin_with_container_and_registry(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    loader.load("paper_trading")

    instance = loader.instance_of("paper_trading")
    assert instance is not None
    plugin_class = type(instance)
    handle = loader.handle  # type: ignore[attr-defined]
    assert handle.container.resolve(plugin_class) is instance
    assert plugin_class in handle.registry.registered_services()


def test_load_unknown_plugin_raises(loader_factory):
    make, _, _ = loader_factory
    loader = make()

    with pytest.raises(PluginError):
        loader.load("never_discovered")


def test_load_twice_raises_invalid_transition(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")

    with pytest.raises(PluginError):
        loader.load("paper_trading")


def test_load_import_failure_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", "import definitely_nonexistent_module_xyz\n")
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.load("broken")

    assert loader.state_of("broken") is PluginState.DISCOVERED


def test_load_missing_plugin_class_attribute_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", MISSING_CONTRACT_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.load("broken")


def test_load_non_plugin_subclass_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", NOT_A_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.load("broken")


def test_load_abstract_plugin_class_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", ABSTRACT_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.load("broken")


def test_load_constructor_failure_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", FAILING_CONSTRUCTOR_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.load("broken")

    assert loader.state_of("broken") is PluginState.DISCOVERED


# -- Start / Stop ------------------------------------------------------


def test_start_transitions_loaded_to_started_and_calls_plugin_start(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")

    loader.start("paper_trading")

    assert loader.state_of("paper_trading") is PluginState.STARTED
    assert loader.instance_of("paper_trading").started is True  # type: ignore[union-attr]


def test_start_before_load_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.start("paper_trading")


def test_start_twice_raises(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")
    loader.start("paper_trading")

    with pytest.raises(PluginError):
        loader.start("paper_trading")


def test_start_failure_raises_and_leaves_state_loaded(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", FAILING_START_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("broken")

    with pytest.raises(PluginError):
        loader.start("broken")

    assert loader.state_of("broken") is PluginState.LOADED


def test_stop_transitions_started_to_stopped_and_calls_plugin_stop(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")
    loader.start("paper_trading")

    loader.stop("paper_trading")

    assert loader.state_of("paper_trading") is PluginState.STOPPED
    assert loader.instance_of("paper_trading").stopped is True  # type: ignore[union-attr]


def test_stop_before_start_raises(loader_factory):
    """A plugin may never transition directly from LOADED to STOPPED."""
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("paper_trading")

    with pytest.raises(PluginError):
        loader.stop("paper_trading")


def test_stop_immediately_after_discovery_raises(loader_factory):
    """A plugin may never transition directly from DISCOVERED to STOPPED."""
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    with pytest.raises(PluginError):
        loader.stop("paper_trading")


def test_stop_failure_raises_and_leaves_state_started(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("broken", FAILING_STOP_PLUGIN_SOURCE)
    loader = make()
    loader.discover()
    loader.load("broken")
    loader.start("broken")

    with pytest.raises(PluginError):
        loader.stop("broken")

    assert loader.state_of("broken") is PluginState.STARTED


# -- Introspection -----------------------------------------------------


def test_discovered_plugins_returns_all_discovered_names(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    add_plugin("research", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    assert set(loader.discovered_plugins()) == {"paper_trading", "research"}


def test_state_of_unknown_plugin_raises(loader_factory):
    make, _, _ = loader_factory
    loader = make()

    with pytest.raises(PluginError):
        loader.state_of("never_discovered")


def test_instance_of_is_none_before_load(loader_factory):
    make, add_plugin, _ = loader_factory
    add_plugin("paper_trading", WORKING_PLUGIN_SOURCE)
    loader = make()
    loader.discover()

    assert loader.instance_of("paper_trading") is None


def test_instance_of_unknown_plugin_raises(loader_factory):
    make, _, _ = loader_factory
    loader = make()

    with pytest.raises(PluginError):
        loader.instance_of("never_discovered")
