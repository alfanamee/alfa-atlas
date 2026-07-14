"""Application entry point for ALFA ATLAS."""

from atlas.application.application import Application


def main() -> None:
    """Create and start the ALFA ATLAS application.

    All bootstrap responsibility (configuration, logging, lifecycle)
    belongs to `Application`. This function stays a thin entry point so
    it doesn't accumulate startup logic over time.
    """
    application = Application()
    application.start()


if __name__ == "__main__":
    main()
