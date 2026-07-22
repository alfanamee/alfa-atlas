"""Tests for the Platform `Application` (Section 11 / Section 23)."""

from loguru import logger

from atlas.infrastructure.config import Settings
from atlas.infrastructure.logging import configure_logging
from atlas.platform.application import Application
from atlas.platform.container import ServiceContainer
from atlas.platform.context import ApplicationContext
from atlas.platform.health import HealthService
from atlas.platform.lifecycle import Lifecycle, LifecycleState
from atlas.platform.plugins import PluginLoader
from atlas.platform.registry import ServiceRegistry


def _build_context(settings: Settings | None = None) -> ApplicationContext:
    lifecycle = Lifecycle(logger=logger)
    container = ServiceContainer()
    registry = ServiceRegistry()
    return ApplicationContext(
        settings=settings if settings is not None else Settings(_env_file=None),
        logger=logger,
        container=container,
        registry=registry,
        lifecycle=lifecycle,
        health=HealthService(lifecycle=lifecycle),
        plugins=PluginLoader(container, registry, logger),
    )


def test_application_exposes_the_context_it_was_built_with():
    context = _build_context()

    application = Application(context=context)

    assert application.context is context


def test_application_is_not_running_before_start():
    application = Application(context=_build_context())

    assert application.is_running is False


def test_start_marks_the_application_as_running():
    application = Application(context=_build_context())

    application.start()

    assert application.is_running is True


def test_start_drives_the_lifecycle_to_ready():
    context = _build_context()
    application = Application(context=context)

    application.start()

    assert context.lifecycle.state is LifecycleState.READY


def test_stop_marks_a_running_application_as_not_running():
    application = Application(context=_build_context())
    application.start()

    application.stop()

    assert application.is_running is False


def test_stop_drives_the_lifecycle_to_stopped():
    context = _build_context()
    application = Application(context=context)
    application.start()

    application.stop()

    assert context.lifecycle.state is LifecycleState.STOPPED


def test_start_is_idempotent(capsys):
    settings = Settings(_env_file=None)
    configure_logging(settings)
    application = Application(context=_build_context(settings))

    application.start()
    application.start()
    captured = capsys.readouterr()

    assert application.is_running is True
    assert captured.err.count("ready") == 1


def test_stop_before_start_is_a_no_op(capsys):
    settings = Settings(_env_file=None)
    configure_logging(settings)
    application = Application(context=_build_context(settings))

    application.stop()
    captured = capsys.readouterr()

    assert application.is_running is False
    assert captured.err == ""


def test_stop_is_idempotent():
    application = Application(context=_build_context())
    application.start()

    application.stop()
    application.stop()

    assert application.is_running is False


def test_start_logs_app_name_version_and_environment(capsys):
    settings = Settings(_env_file=None)
    configure_logging(settings)
    application = Application(context=_build_context(settings))

    application.start()
    captured = capsys.readouterr()

    assert settings.app_name in captured.err
    assert settings.version in captured.err
    assert settings.environment.value in captured.err
