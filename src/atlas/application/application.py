"""The `Application` bootstrap.

`Application` is the single object responsible for composing an ALFA
ATLAS process: it loads configuration, initializes logging, and drives
the startup/shutdown lifecycle. `main.py` should do nothing more than
construct an `Application` and start it.
"""

from __future__ import annotations

from loguru import logger

from atlas.application.lifecycle import Lifecycle, LifecycleState
from atlas.infrastructure.config import Settings, get_settings
from atlas.infrastructure.logging import configure_logging


class Application:
    """Composes configuration, logging, and lifecycle into a running app.

    Dependencies are accepted as constructor arguments with sensible
    defaults, rather than being reached for internally, so alternative
    settings or a future dependency-injection container can be substituted
    in tests without changing this class.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings if settings is not None else get_settings()
        self.lifecycle = Lifecycle()

    @property
    def state(self) -> LifecycleState:
        return self.lifecycle.state

    def start(self) -> None:
        """Initialize logging and run the startup lifecycle."""
        configure_logging(self.settings)
        self.lifecycle.start()

        logger.info(
            "{} v{} [{}]",
            self.settings.app_name,
            self.settings.version,
            self.settings.environment.value,
        )

    def shutdown(self) -> None:
        """Run the shutdown lifecycle."""
        logger.info("Application Shutting Down")
        self.lifecycle.stop()
