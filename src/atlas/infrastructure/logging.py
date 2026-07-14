"""Structured logging setup.

Logging configuration is isolated here so business logic never touches
Loguru directly for setup — modules that want to log simply
`from loguru import logger` and call it, while this module is the single
place that decides sinks, format, and level.
"""

from __future__ import annotations

import sys

from loguru import logger

from atlas.infrastructure.config import Environment, Settings

_LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)


def configure_logging(settings: Settings) -> None:
    """Configure the global Loguru logger for the running application.

    Replaces Loguru's default sink with one whose level and format are
    driven by `settings`, so logging behavior changes with configuration
    rather than with code edits.
    """
    logger.remove()

    level = "DEBUG" if settings.environment == Environment.DEVELOPMENT else "INFO"

    logger.add(
        sys.stderr,
        level=level,
        format=_LOG_FORMAT,
        backtrace=False,
        diagnose=False,
    )

    logger.bind(app_name=settings.app_name, environment=settings.environment.value)
