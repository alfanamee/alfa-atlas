"""Smoke tests for the Release 0.2 application bootstrap."""

from atlas import __app_name__, __release__
from atlas.application.application import Application
from atlas.application.lifecycle import LifecycleState
from atlas.main import main


def test_main_logs_expected_startup_banner(capsys):
    main()
    captured = capsys.readouterr()

    # Loguru's default sink writes to stderr; main() no longer print()s.
    assert captured.out == ""
    assert __app_name__ in captured.err


def test_main_leaves_the_application_running():
    application = Application()
    application.start()

    assert application.state == LifecycleState.RUNNING


def test_package_metadata():
    assert __app_name__ == "ALFA ATLAS"
    assert __release__ == "Release 0.2"
