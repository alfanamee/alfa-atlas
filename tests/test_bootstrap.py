"""Tests for Bootstrap: fixed startup sequence and fail-fast behavior."""

import pytest

from atlas.infrastructure.config import Environment, Settings
from atlas.platform.application import Application
from atlas.platform.bootstrap import Bootstrap
from atlas.platform.container import ServiceContainer
from atlas.platform.errors import BootstrapError
from atlas.platform.health import HealthService, HealthStatus
from atlas.platform.lifecycle import Lifecycle, LifecycleState
from atlas.platform.plugins import PluginLoader
from atlas.platform.registry import ServiceRegistry


def test_run_returns_an_application():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert isinstance(application, Application)


def test_run_uses_the_provided_settings():
    settings = Settings(_env_file=None, environment=Environment.PAPER)

    application = Bootstrap().run(settings=settings)

    assert application.context.settings is settings


def test_run_without_explicit_settings_loads_settings():
    application = Bootstrap().run()

    assert isinstance(application.context.settings, Settings)


def test_run_produces_a_context_with_a_container_and_registry():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert isinstance(application.context.container, ServiceContainer)
    assert isinstance(application.context.registry, ServiceRegistry)


def test_run_registers_settings_in_the_container():
    settings = Settings(_env_file=None)

    application = Bootstrap().run(settings=settings)

    assert application.context.container.resolve(Settings) is settings


def test_run_registers_settings_in_the_registry():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert Settings in application.context.registry.registered_services()


def test_run_registers_the_logger_in_the_container():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    logger_type = type(application.context.logger)

    assert application.context.container.resolve(logger_type) is application.context.logger


def test_returned_application_is_not_yet_started():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert application.is_running is False


def test_two_runs_produce_independent_containers():
    first = Bootstrap().run(settings=Settings(_env_file=None))
    second = Bootstrap().run(settings=Settings(_env_file=None))

    assert first.context.container is not second.context.container


def test_bootstrap_failure_raises_bootstrap_error(monkeypatch):
    def _boom(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("logging sink explosion")

    monkeypatch.setattr("atlas.platform.bootstrap.configure_logging", _boom)

    with pytest.raises(BootstrapError):
        Bootstrap().run(settings=Settings(_env_file=None))


def test_bootstrap_error_chains_the_original_exception(monkeypatch):
    original = RuntimeError("logging sink explosion")

    def _boom(*_args: object, **_kwargs: object) -> None:
        raise original

    monkeypatch.setattr("atlas.platform.bootstrap.configure_logging", _boom)

    with pytest.raises(BootstrapError) as exc_info:
        Bootstrap().run(settings=Settings(_env_file=None))

    assert exc_info.value.__cause__ is original


# -- Lifecycle & Health --------------------------------------------


def test_run_produces_a_context_with_a_lifecycle_in_created_state():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert isinstance(application.context.lifecycle, Lifecycle)
    assert application.context.lifecycle.state is LifecycleState.CREATED


def test_run_produces_a_context_with_a_health_service():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert isinstance(application.context.health, HealthService)


def test_run_registers_lifecycle_in_the_container():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert application.context.container.resolve(Lifecycle) is application.context.lifecycle


def test_run_registers_lifecycle_in_the_registry():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert Lifecycle in application.context.registry.registered_services()


def test_run_registers_health_service_in_the_container():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert application.context.container.resolve(HealthService) is application.context.health


def test_run_registers_health_service_in_the_registry():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert HealthService in application.context.registry.registered_services()


def test_health_service_reports_not_started_before_the_application_is_started():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert application.context.health.status() is HealthStatus.NOT_STARTED
    assert application.context.health.is_ready() is False
    assert application.context.health.is_running() is False


def test_health_service_reflects_the_context_lifecycle_once_started():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    application.start()

    assert application.context.health.is_running() is True
    assert application.context.health.is_ready() is True


def test_two_runs_produce_independent_lifecycles():
    first = Bootstrap().run(settings=Settings(_env_file=None))
    second = Bootstrap().run(settings=Settings(_env_file=None))

    assert first.context.lifecycle is not second.context.lifecycle


# -- Plugin Loader (Section 30a — Runtime Wiring Contract) -----------------


def test_run_produces_a_context_with_a_plugin_loader():
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert isinstance(application.context.plugins, PluginLoader)


def test_run_discovers_no_plugins_by_default():
    """`atlas.plugins` ships empty (Section 18); discovery must not fail
    just because zero plugins exist (Section 21 — Recoverable)."""
    application = Bootstrap().run(settings=Settings(_env_file=None))

    assert application.context.plugins.discovered_plugins() == []


def test_run_uses_settings_plugins_package(monkeypatch):
    """Bootstrap passes `Settings.plugins_package` through to the
    constructed `PluginLoader` rather than relying on its hardcoded
    default (Section 30a — Configuration additions)."""
    captured: dict[str, object] = {}
    original_init = PluginLoader.__init__

    def _capturing_init(self: PluginLoader, *args: object, **kwargs: object) -> None:
        captured["package_name"] = kwargs.get("package_name")
        original_init(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(PluginLoader, "__init__", _capturing_init)

    settings = Settings(_env_file=None, plugins_package="atlas.plugins")
    Bootstrap().run(settings=settings)

    assert captured["package_name"] == "atlas.plugins"


def test_run_wraps_plugin_discovery_failure_as_bootstrap_error():
    """An unimportable plugins root is fatal at construction time and
    must never yield a partially-initialized Application (Section 21 —
    Startup Abort Rules)."""
    settings = Settings(_env_file=None, plugins_package="does_not_exist_at_all_xyz")

    with pytest.raises(BootstrapError):
        Bootstrap().run(settings=settings)


def test_two_runs_produce_independent_plugin_loaders():
    first = Bootstrap().run(settings=Settings(_env_file=None))
    second = Bootstrap().run(settings=Settings(_env_file=None))

    assert first.context.plugins is not second.context.plugins
