"""Tests for structured logging initialization."""

from loguru import logger

from atlas.infrastructure.config import Environment, Settings
from atlas.infrastructure.logging import configure_logging


def test_configure_logging_emits_to_stderr(capsys):
    settings = Settings(_env_file=None, environment=Environment.PRODUCTION)
    configure_logging(settings)

    logger.info("hello from a test")
    captured = capsys.readouterr()

    assert "hello from a test" in captured.err
    assert captured.out == ""


def test_configure_logging_is_idempotent_across_calls(capsys):
    """Reconfiguring should not duplicate sinks (and thus duplicate lines)."""
    settings = Settings(_env_file=None)

    configure_logging(settings)
    configure_logging(settings)

    logger.info("only once")
    captured = capsys.readouterr()

    assert captured.err.count("only once") == 1


def test_development_environment_enables_debug_logging(capsys):
    settings = Settings(_env_file=None, environment=Environment.DEVELOPMENT)
    configure_logging(settings)

    logger.debug("debug visible in development")
    captured = capsys.readouterr()

    assert "debug visible in development" in captured.err


def test_production_environment_suppresses_debug_logging(capsys):
    settings = Settings(_env_file=None, environment=Environment.PRODUCTION)
    configure_logging(settings)

    logger.debug("debug hidden in production")
    captured = capsys.readouterr()

    assert "debug hidden in production" not in captured.err
