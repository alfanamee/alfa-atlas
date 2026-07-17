"""Platform Core: deterministic startup, dependency management, and the
shared runtime context every future subsystem is built on.

Per docs/specs/060_PLATFORM_CORE_SPECIFICATION.md, this package currently
implements Application, Bootstrap, ApplicationContext, ServiceContainer,
and ServiceRegistry (Sections 11-17). Lifecycle, Health, and the Plugin
System are later, separately-approved phases and are intentionally absent.

The Platform Core contains no trading, exchange, or portfolio logic.
"""
