"""Application entry point for ALFA ATLAS."""

from atlas import __app_name__, __release__


def main() -> None:
    """Start the ALFA ATLAS application.

    Release 0.1 is a foundation milestone: it establishes the project
    skeleton and confirms the application boots cleanly. Future releases
    will wire in configuration loading, logging, and the research /
    execution subsystems described in the project manifesto.
    """
    print(__app_name__)
    print(__release__)
    print("Application Started")


if __name__ == "__main__":
    main()
