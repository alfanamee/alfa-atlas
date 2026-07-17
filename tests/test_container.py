"""Tests for the Service Container (register / resolve / contains)."""

import pytest

from atlas.platform.container import ServiceContainer
from atlas.platform.errors import DuplicateServiceError, ServiceNotRegisteredError


class Greeter:
    def greet(self) -> str:
        return "hello"


class AnotherGreeter:
    def greet(self) -> str:
        return "hi"


class Unregistered:
    pass


def test_register_then_resolve_returns_the_same_instance():
    container = ServiceContainer()
    instance = Greeter()

    container.register(Greeter, instance)

    assert container.resolve(Greeter) is instance


def test_contains_is_false_before_registration():
    container = ServiceContainer()

    assert container.contains(Greeter) is False


def test_contains_is_true_after_registration():
    container = ServiceContainer()
    container.register(Greeter, Greeter())

    assert container.contains(Greeter) is True


def test_duplicate_registration_raises():
    container = ServiceContainer()
    container.register(Greeter, Greeter())

    with pytest.raises(DuplicateServiceError):
        container.register(Greeter, Greeter())


def test_duplicate_registration_does_not_replace_the_original_instance():
    container = ServiceContainer()
    original = Greeter()
    container.register(Greeter, original)

    with pytest.raises(DuplicateServiceError):
        container.register(Greeter, Greeter())

    assert container.resolve(Greeter) is original


def test_resolving_unknown_service_raises():
    container = ServiceContainer()

    with pytest.raises(ServiceNotRegisteredError):
        container.resolve(Unregistered)


def test_resolving_unknown_service_never_returns_none():
    container = ServiceContainer()

    try:
        container.resolve(Unregistered)
    except ServiceNotRegisteredError:
        pass
    else:
        raise AssertionError("expected ServiceNotRegisteredError to be raised")


def test_different_interfaces_resolve_independently():
    container = ServiceContainer()
    greeter = Greeter()
    another = AnotherGreeter()

    container.register(Greeter, greeter)
    container.register(AnotherGreeter, another)

    assert container.resolve(Greeter) is greeter
    assert container.resolve(AnotherGreeter) is another
