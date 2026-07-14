"""Smoke tests for the Release 0.1 application skeleton."""

from atlas import __app_name__, __release__
from atlas.main import main


def test_main_prints_expected_banner(capsys):
    main()
    captured = capsys.readouterr()
    lines = captured.out.splitlines()

    assert lines == [__app_name__, __release__, "Application Started"]


def test_package_metadata():
    assert __app_name__ == "ALFA ATLAS"
    assert __release__ == "Release 0.1"
