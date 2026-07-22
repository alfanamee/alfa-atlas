"""Tests for centralized application configuration."""

import pytest

from atlas.infrastructure.config import Environment, Settings, get_settings


@pytest.fixture(autouse=True)
def _clear_settings_cache():
    """`get_settings()` is lru_cache'd; clear it so tests don't leak state."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_default_settings_use_expected_values(monkeypatch):
    # Ensure a stray ATLAS_* var (or a real .env) in the environment
    # can't leak into this assertion.
    monkeypatch.delenv("ATLAS_ENVIRONMENT", raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "ALFA ATLAS"
    assert settings.environment == Environment.DEVELOPMENT


def test_environment_is_overridable_via_env_var(monkeypatch):
    monkeypatch.setenv("ATLAS_ENVIRONMENT", "production")

    settings = Settings(_env_file=None)

    assert settings.environment == Environment.PRODUCTION


@pytest.mark.parametrize(
    "value",
    ["development", "testing", "paper", "production"],
)
def test_all_expected_environments_are_accepted(monkeypatch, value):
    monkeypatch.setenv("ATLAS_ENVIRONMENT", value)

    settings = Settings(_env_file=None)

    assert settings.environment == Environment(value)


def test_invalid_environment_is_rejected(monkeypatch):
    monkeypatch.setenv("ATLAS_ENVIRONMENT", "not-a-real-environment")

    try:
        Settings(_env_file=None)
    except ValueError:
        pass
    else:
        raise AssertionError("expected an invalid environment to be rejected")


def test_staging_is_no_longer_a_valid_environment(monkeypatch):
    """`staging` was replaced by `paper` for the trading-framework lifecycle."""
    monkeypatch.setenv("ATLAS_ENVIRONMENT", "staging")

    try:
        Settings(_env_file=None)
    except ValueError:
        pass
    else:
        raise AssertionError("expected 'staging' to be rejected")


def test_get_settings_returns_a_settings_instance():
    assert isinstance(get_settings(), Settings)


def test_get_settings_is_cached():
    """lru_cache means repeated calls return the *same* instance."""
    first = get_settings()
    second = get_settings()

    assert first is second


# -- plugins_package (Section 30a — Runtime Wiring Contract) ---------------


def test_default_plugins_package_is_atlas_plugins(monkeypatch):
    monkeypatch.delenv("ATLAS_PLUGINS_PACKAGE", raising=False)

    settings = Settings(_env_file=None)

    assert settings.plugins_package == "atlas.plugins"


def test_plugins_package_is_overridable_via_env_var(monkeypatch):
    monkeypatch.setenv("ATLAS_PLUGINS_PACKAGE", "some.other.plugins")

    settings = Settings(_env_file=None)

    assert settings.plugins_package == "some.other.plugins"


def test_plugins_package_is_overridable_via_constructor():
    settings = Settings(_env_file=None, plugins_package="custom.plugins")

    assert settings.plugins_package == "custom.plugins"
