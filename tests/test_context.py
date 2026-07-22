"""Tests for the immutable ApplicationContext."""

import dataclasses

import pytest
from loguru import logger

from atlas.infrastructure.config import Settings
from atlas.platform.container import ServiceContainer
from atlas.platform.context import ApplicationContext
from atlas.platform.health import HealthService
from atlas.platform.lifecycle import Lifecycle
from atlas.platform.plugins import PluginLoader
from atlas.platform.registry import ServiceRegistry


def _build_context() -> ApplicationContext:
    lifecycle = Lifecycle(logger=logger)
    container = ServiceContainer()
    registry = ServiceRegistry()
    return ApplicationContext(
        settings=Settings(_env_file=None),
        logger=logger,
        container=container,
        registry=registry,
        lifecycle=lifecycle,
        health=HealthService(lifecycle=lifecycle),
        plugins=PluginLoader(container, registry, logger),
    )


def test_context_exposes_required_services():
    context = _build_context()

    assert isinstance(context.settings, Settings)
    assert context.logger is logger
    assert isinstance(context.container, ServiceContainer)
    assert isinstance(context.registry, ServiceRegistry)
    assert isinstance(context.lifecycle, Lifecycle)
    assert isinstance(context.health, HealthService)
    assert isinstance(context.plugins, PluginLoader)


def test_context_is_immutable_after_initialization():
    context = _build_context()

    with pytest.raises(dataclasses.FrozenInstanceError):
        context.settings = Settings(_env_file=None)  # type: ignore[misc]


def test_context_does_not_allow_new_attributes():
    """`slots=True` means no attributes beyond the declared fields exist.

    `frozen=True` intercepts every `__setattr__` before slots would even
    be checked, so the exact exception type can vary by Python version;
    what matters is that the assignment is rejected outright.
    """
    context = _build_context()

    with pytest.raises((AttributeError, TypeError)):
        context.extra_attribute = "not allowed"  # type: ignore[attr-defined]


def test_two_contexts_hold_independent_services():
    first = _build_context()
    second = _build_context()

    assert first.container is not second.container
    assert first.registry is not second.registry
    assert first.lifecycle is not second.lifecycle
    assert first.health is not second.health
    assert first.plugins is not second.plugins
