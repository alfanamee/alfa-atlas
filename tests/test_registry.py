"""Tests for the Service Registry (metadata tracking, not object ownership)."""

from atlas.platform.registry import ServiceRegistry


class Greeter:
    pass


class AnotherGreeter:
    pass


def test_registered_services_is_empty_initially():
    registry = ServiceRegistry()

    assert registry.registered_services() == []


def test_register_adds_interface_to_registered_services():
    registry = ServiceRegistry()

    registry.register(Greeter)

    assert registry.registered_services() == [Greeter]


def test_register_is_idempotent_for_the_same_interface():
    registry = ServiceRegistry()

    registry.register(Greeter)
    registry.register(Greeter)

    assert registry.registered_services() == [Greeter]


def test_register_preserves_registration_order():
    registry = ServiceRegistry()

    registry.register(Greeter)
    registry.register(AnotherGreeter)

    assert registry.registered_services() == [Greeter, AnotherGreeter]


def test_registered_services_returns_a_copy_not_the_internal_list():
    registry = ServiceRegistry()
    registry.register(Greeter)

    services = registry.registered_services()
    services.append(AnotherGreeter)

    assert registry.registered_services() == [Greeter]
