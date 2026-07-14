"""Tests for the Application bootstrap: config + logging + lifecycle."""

from atlas.application.application import Application
from atlas.application.lifecycle import LifecycleState
from atlas.infrastructure.config import Environment, Settings


def test_application_defaults_to_a_loaded_settings_instance():
    application = Application()

    assert isinstance(application.settings, Settings)


def test_application_accepts_injected_settings():
    settings = Settings(_env_file=None, environment=Environment.PAPER)

    application = Application(settings=settings)

    assert application.settings is settings


def test_application_starts_in_created_state():
    application = Application()

    assert application.state == LifecycleState.CREATED


def test_start_moves_application_to_running(capsys):
    application = Application()

    application.start()

    assert application.state == LifecycleState.RUNNING


def test_shutdown_moves_running_application_to_stopped(capsys):
    application = Application()
    application.start()

    application.shutdown()

    assert application.state == LifecycleState.STOPPED


def test_start_logs_app_name_version_and_environment(capsys):
    settings = Settings(_env_file=None)
    application = Application(settings=settings)

    application.start()
    captured = capsys.readouterr()

    assert settings.app_name in captured.err
    assert settings.version in captured.err
    assert settings.environment.value in captured.err
