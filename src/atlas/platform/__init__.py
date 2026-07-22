"""Platform Core: deterministic startup, dependency management, and the
shared runtime context every future subsystem is built on.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md, this package implements
Application, Bootstrap, ApplicationContext, ServiceContainer, and
ServiceRegistry (Sections 11-17); the Plugin System (Section 18):
`interfaces.Plugin` and `plugins.PluginLoader`; Lifecycle & Health
(Sections 19-20); and Runtime Integration (Section 30a): `Bootstrap`
constructs `PluginLoader` and drives plugin discovery/load, while
`Application` drives plugin start/stop around `Lifecycle.start()`/
`stop()`.

The Platform Core contains no trading, exchange, or portfolio logic.
"""
