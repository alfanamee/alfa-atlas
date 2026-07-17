"""Tests for Bootstrap: fixed startup sequence and fail-fast behavior."""

import pytest

from atlas.infrastructure.config import Environment, Settings
from atlas.platform.application import Application
from atlas.platform.bootstrap import Bootstrap
from atlas.platform.container import ServiceContainer
from atlas.platform.errors import BootstrapError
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
