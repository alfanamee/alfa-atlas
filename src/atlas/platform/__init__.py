"""Platform Core: deterministic startup, dependency management, and the
shared runtime context every future subsystem is built on.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md, this package currently
implements Application, Bootstrap, ApplicationContext, ServiceContainer,
and ServiceRegistry (Sections 11-17), plus the Plugin System (Section 18)
as a standalone, fully-tested component: `interfaces.Plugin` and
`plugins.PluginLoader`.

Lifecycle and Health are later, separately-approved phases and are
intentionally absent. Wiring `PluginLoader` into Bootstrap's actual
startup sequence is Runtime Integration work (Section 30, PR #8) and has
not happened yet — `Bootstrap` and `Application` are unchanged, and
nothing in `plugins.py` is invoked automatically.

The Platform Core contains no trading, exchange, or portfolio logic.
"""
