"""Runtime Integration tests (Section 25 / Section 30a — Runtime Wiring
Contract).

Every test here exercises `Bootstrap.run()` and `Application.start()` /
`Application.stop()` together, against a plugin package synthesized on
disk for the duration of one test — the same approach `test_plugins.py`
already uses for `PluginLoader` in isolation — rather than mocking
`PluginLoader`. `Settings.plugins_package` (Section 30a) is what makes
this possible: each test points `Bootstrap` at its own temporary plugins
root instead of the real (empty) `atlas.plugins` package.

Ordering assertions use a small shared `recorder` module that both the
synthesized plugin sources and this test file import, so plugin
`start()`/`stop()` calls and `Lifecycle.start()`/`stop()` calls land in
one common, ordered list.
"""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest

from atlas.infrastructure.config import Settings
from atlas.platform.bootstrap import Bootstrap
from atlas.platform.errors import BootstrapError, PluginError
from atlas.platform.health import HealthStatus
from atlas.platform.lifecycle import LifecycleState
from atlas.platform.plugins import PluginState

WORKING_PLUGIN_TEMPLATE = """
from recorder import calls
from atlas.platform.interfaces import Plugin


class {class_name}(Plugin):
    def start(self) -> None:
        calls.append("start:{plugin_name}")

    def stop(self) -> None:
        calls.append("stop:{plugin_name}")


plugin_class = {class_name}
"""

FAILING_START_PLUGIN_TEMPLATE = """
from recorder import calls
from atlas.platform.interfaces import Plugin


class {class_name}(Plugin):
    def start(self) -> None:
        raise RuntimeError("boom on start")

    def stop(self) -> None:
        calls.append("stop:{plugin_name}")


plugin_class = {class_name}
"""

MISSING_CONTRACT_SOURCE = """
# No `plugin_class` attribute exposed at all.
value = 42
"""


def _class_name_for(plugin_name: str) -> str:
    return "".join(part.capitalize() for part in plugin_name.split("_")) + "Plugin"


@pytest.fixture
def plugins_root(tmp_path: Path):
    """Build a fresh plugins root package, plus a shared `recorder`
    module plugin sources import to record call order.

    Yields `(root_name, add_plugin, add_broken_plugin)`. Cleans up
    `sys.path`/`sys.modules` afterwards so tests never leak state.
    """
    root_name = f"fake_runtime_plugins_{uuid.uuid4().hex}"
    root_dir = tmp_path / root_name
    root_dir.mkdir()
    (root_dir / "__init__.py").write_text("")
    (tmp_path / "recorder.py").write_text("calls: list[str] = []\n")

    def add_plugin(name: str, template: str = WORKING_PLUGIN_TEMPLATE) -> None:
        plugin_dir = root_dir / name
        plugin_dir.mkdir()
        source = template.format(class_name=_class_name_for(name), plugin_name=name)
        (plugin_dir / "__init__.py").write_text(source)

    def add_broken_plugin(name: str) -> None:
        plugin_dir = root_dir / name
        plugin_dir.mkdir()
        (plugin_dir / "__init__.py").write_text(MISSING_CONTRACT_SOURCE)

    sys.path.insert(0, str(tmp_path))
    import recorder as _recorder  # noqa: F401  (primes sys.modules; used via `_recorder_calls`)

    yield root_name, add_plugin, add_broken_plugin

    sys.path.remove(str(tmp_path))
    for module_name in list(sys.modules):
        if (
            module_name == root_name
            or module_name.startswith(f"{root_name}.")
            or module_name == "recorder"
        ):
            del sys.modules[module_name]


def _recorder_calls() -> list[str]:
    import recorder

    return recorder.calls


def _wrap_lifecycle_calls(context) -> None:  # noqa: ANN001
    """Instrument this context's `Lifecycle.start()`/`stop()` so their
    position can be compared against plugin start()/stop() order in the
    same shared `recorder.calls` list."""
    import recorder

    lifecycle = context.lifecycle
    original_start = lifecycle.start
    original_stop = lifecycle.stop

    def start() -> None:
        original_start()
        recorder.calls.append("lifecycle:start")

    def stop() -> None:
        original_stop()
        recorder.calls.append("lifecycle:stop")

    lifecycle.start = start  # type: ignore[method-assign]
    lifecycle.stop = stop  # type: ignore[method-assign]


# -- Bootstrap.run(): plugin discovery + load -------------------------


def test_bootstrap_discovers_and_loads_plugins(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")
    add_plugin("research")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    discovered = application.context.plugins.discovered_plugins()
    assert set(discovered) == {"paper_trading", "research"}
    for name in discovered:
        assert application.context.plugins.state_of(name) is PluginState.LOADED


def test_bootstrap_never_starts_plugins(plugins_root):
    """Bootstrap only takes plugins to LOADED; starting them is an
    Application.start() responsibility (Section 30a)."""
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    assert application.context.plugins.state_of("paper_trading") is PluginState.LOADED
    assert _recorder_calls() == []


def test_bootstrap_succeeds_with_zero_plugins(plugins_root):
    root_name, _, _ = plugins_root

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    assert application.context.plugins.discovered_plugins() == []


def test_bootstrap_wraps_plugin_discovery_failure_as_bootstrap_error():
    settings = Settings(_env_file=None, plugins_package="definitely_not_a_real_package_xyz")

    with pytest.raises(BootstrapError):
        Bootstrap().run(settings=settings)


def test_bootstrap_wraps_plugin_load_contract_violation_as_bootstrap_error(plugins_root):
    root_name, _, add_broken_plugin = plugins_root
    add_broken_plugin("broken")

    with pytest.raises(BootstrapError):
        Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))


# -- Application.start(): plugin start + Lifecycle transition ---------


def test_start_transitions_plugins_to_started(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")
    add_plugin("research")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    application.start()

    for name in application.context.plugins.discovered_plugins():
        assert application.context.plugins.state_of(name) is PluginState.STARTED


def test_start_reaches_lifecycle_ready_only_after_plugins_are_started(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")
    add_plugin("research")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    _wrap_lifecycle_calls(application.context)

    application.start()

    discovered = application.context.plugins.discovered_plugins()
    expected_start_calls = [f"start:{name}" for name in discovered]
    assert _recorder_calls() == [*expected_start_calls, "lifecycle:start"]
    assert application.context.lifecycle.state is LifecycleState.READY


def test_health_is_ready_only_after_start(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    assert application.context.health.is_ready() is False

    application.start()

    assert application.context.health.is_ready() is True


def test_start_with_zero_plugins_succeeds(plugins_root):
    root_name, _, _ = plugins_root

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    application.start()

    assert application.is_running is True


# -- Application.stop(): plugin stop + Lifecycle transition -----------


def test_stop_transitions_plugins_to_stopped_in_reverse_discovery_order(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")
    add_plugin("research")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    application.start()
    _recorder_calls().clear()
    _wrap_lifecycle_calls(application.context)

    application.stop()

    discovered = application.context.plugins.discovered_plugins()
    expected_stop_calls = [f"stop:{name}" for name in reversed(discovered)]
    assert _recorder_calls() == [*expected_stop_calls, "lifecycle:stop"]
    for name in discovered:
        assert application.context.plugins.state_of(name) is PluginState.STOPPED
    assert application.context.lifecycle.state is LifecycleState.STOPPED


def test_stop_with_zero_plugins_succeeds(plugins_root):
    root_name, _, _ = plugins_root

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    application.start()
    application.stop()

    assert application.is_running is False


# -- Failure propagation (Section 21 — Startup Abort Rules) -----------


def test_plugin_start_failure_propagates_and_lifecycle_never_starts(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("broken", template=FAILING_START_PLUGIN_TEMPLATE)

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    with pytest.raises(PluginError):
        application.start()

    assert application.context.lifecycle.state is LifecycleState.CREATED
    assert application.context.health.status() is HealthStatus.NOT_STARTED
    assert application.context.health.is_ready() is False


def test_plugin_start_failure_does_not_start_lifecycle_even_with_other_plugins(plugins_root):
    """A single failing plugin aborts the whole start() call — plugins
    are not started "as many as possible" (Fail Fast, Section 26)."""
    root_name, add_plugin, _ = plugins_root
    add_plugin("broken", template=FAILING_START_PLUGIN_TEMPLATE)
    add_plugin("healthy")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    with pytest.raises(PluginError):
        application.start()

    assert application.context.lifecycle.state is LifecycleState.CREATED


# -- Idempotency --------------------------------------------------------


def test_start_twice_does_not_start_plugins_twice(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    application.start()
    application.start()

    assert _recorder_calls() == ["start:paper_trading"]
    assert application.context.plugins.state_of("paper_trading") is PluginState.STARTED


def test_stop_twice_does_not_stop_plugins_twice(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    application.start()
    _recorder_calls().clear()

    application.stop()
    application.stop()

    assert _recorder_calls() == ["stop:paper_trading"]
    assert application.context.plugins.state_of("paper_trading") is PluginState.STOPPED


def test_stop_before_start_does_not_touch_plugins(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))

    application.stop()

    assert _recorder_calls() == []
    assert application.context.plugins.state_of("paper_trading") is PluginState.LOADED


# -- Full lifecycle round trip -------------------------------------------


def test_full_start_stop_cycle_with_multiple_plugins(plugins_root):
    root_name, add_plugin, _ = plugins_root
    add_plugin("paper_trading")
    add_plugin("research")
    add_plugin("analytics")

    application = Bootstrap().run(settings=Settings(_env_file=None, plugins_package=root_name))
    _wrap_lifecycle_calls(application.context)

    application.start()
    application.stop()

    discovered = application.context.plugins.discovered_plugins()
    expected = [
        *(f"start:{name}" for name in discovered),
        "lifecycle:start",
        *(f"stop:{name}" for name in reversed(discovered)),
        "lifecycle:stop",
    ]
    assert _recorder_calls() == expected
    assert application.context.lifecycle.state is LifecycleState.STOPPED
    for name in discovered:
        assert application.context.plugins.state_of(name) is PluginState.STOPPED
