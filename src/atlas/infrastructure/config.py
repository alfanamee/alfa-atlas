"""Centralized application configuration.

All application settings are defined on a single `Settings` model so there
is exactly one place to look when a new configuration value is needed.
Values may be supplied via environment variables (optionally loaded from a
`.env` file) or, for tests and embedding, passed directly to `Settings()`.

Business logic must depend on a `Settings` instance passed to it — never
read environment variables directly — so behavior stays testable and
decoupled from how configuration happens to be sourced.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """The environment the application is running in.

    `paper` sits between `testing` and `production`: it represents live
    market data and timing running against a simulated (non-capital)
    execution path — a distinct, trading-specific stage that a generic
    `staging` label would obscure.
    """

    DEVELOPMENT = "development"
    TESTING = "testing"
    PAPER = "paper"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Application-wide settings.

    Kept intentionally minimal for Release 0.2. New settings should be
    added here as flat, well-typed fields rather than nested ad-hoc
    dictionaries, so validation and documentation stay centralized.
    """

    model_config = SettingsConfigDict(
        env_prefix="ATLAS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ALFA ATLAS"
    version: str = "0.2.0"
    environment: Environment = Environment.DEVELOPMENT


@lru_cache
def get_settings() -> Settings:
    """Construct (and cache) application settings.

    Cached with `lru_cache` so the process loads and validates
    configuration exactly once — the same pattern FastAPI's dependency
    system uses — while remaining a function boundary that a future
    dependency-injection container can override or bypass.
    """
    return Settings()
