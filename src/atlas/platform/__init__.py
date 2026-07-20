"""Platform Core: deterministic startup, dependency management, and the
shared runtime context every future subsystem is built on.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md, this package currently
implements Application, Bootstrap, ApplicationContext, ServiceContainer,
and ServiceRegistry (Sections 11-17), plus the Plugin System (Section 18)
as a standalone, fully-tested component: `interfaces.Plugin` and
`plugins.PluginLoader`, and Lifecycle & Health (Section 19-20).

Wiring `PluginLoader` into Bootstrap's actual startup sequence remains
future Runtime Integration work and has not happened yet.

The Platform Core contains no trading, exchange, or portfolio logic.
"""
