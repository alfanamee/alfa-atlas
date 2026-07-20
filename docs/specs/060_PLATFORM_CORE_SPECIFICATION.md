# 060 — Platform Core Specification

**Document ID:** SPEC-060

**Title:** Platform Core Specification

**Status:** Draft

**Version:** 0.2

**Owner:** Architecture

**Authors:**
- Founder
- CTO

**Last Updated:** 2026-07-20

**Related Documents**

- 000_PROJECT_MANIFESTO.md
- 010_ARCHITECTURE.md
- 020_DOMAIN_MODEL.md
- 030_ROADMAP.md
- 040_ENGINEERING_HANDBOOK.md
- 050_DECISION_LOG.md

---

# 1. Purpose

This document defines the technical specification for the ALFA ATLAS Platform Core.

The Platform Core is the foundation that every future subsystem depends upon.

Its responsibilities include application startup, dependency management, lifecycle coordination, plugin loading, and application context management.

The Platform Core intentionally contains no trading logic.

It exists solely to provide a stable runtime foundation for business modules.

---

# 2. Goals

The Platform Core shall provide:

- deterministic application startup
- centralized dependency management
- configuration initialization
- structured logging initialization
- lifecycle management
- plugin loading
- application context
- graceful shutdown
- predictable extension points

The Platform Core should remain small, understandable, and framework-independent.

---

# 3. Non-Goals

The Platform Core must not contain:

- trading strategies
- portfolio management
- order management
- market data
- exchange connectivity
- risk management
- analytics
- persistence logic

Business modules are implemented outside of the Platform Core.

---

# 4. Design Principles

The Platform Core follows the principles defined in the Engineering Handbook.

Additional principles apply.

## 4.1 Explicit Construction

Objects should be created explicitly.

Avoid hidden initialization.

Avoid global mutable state.

---

## 4.2 Composition

The Platform is composed from small services.

Services cooperate.

Services do not inherit behavior from a large framework.

---

## 4.3 Dependency Direction

Dependencies always point inward.

```
Application

↓

Platform

↓

Infrastructure
```

Business modules depend on Platform.

Platform never depends on Business.

---

## 4.4 Deterministic Startup

Every application startup must execute exactly the same sequence.

No component may initialize itself automatically.

---

## 4.5 Framework Independence

The Platform Core should not require:

- FastAPI
- Flask
- Celery
- Redis
- Kubernetes

Future integrations should be adapters rather than architectural requirements.

---

# 5. Platform Overview

The Platform Core consists of the following components.

```
Application
│
├── Bootstrap
├── Context
├── Container
├── Registry
├── Lifecycle
├── Plugin Loader
├── Health
└── Logging
```

Each component owns a single responsibility.

Components communicate through explicit interfaces.

---

# 6. Component Responsibilities

| Component | Responsibility |
|------------|----------------|
| Application | Coordinates startup and shutdown |
| Bootstrap | Initializes platform services |
| Context | Stores shared runtime objects |
| Container | Resolves dependencies |
| Registry | Tracks registered services |
| Lifecycle | Coordinates application state |
| Plugin Loader | Discovers and starts plugins |
| Health | Reports platform health |
| Logging | Centralized logging |

---

# 7. Startup Sequence

The startup sequence is fixed.

```mermaid
flowchart TD

A[main]

--> B[Load Configuration]

--> C[Create Logger]

--> D[Create Application Context]

--> E[Create Service Container]

--> F[Register Core Services]

--> G[Load Plugins]

--> H[Start Lifecycle]

--> I[Application Ready]
```

Every startup must follow this sequence.

No plugin may load before the Service Container exists.

---

# 8. Shutdown Sequence

Shutdown occurs in reverse order.

```mermaid
flowchart TD

A[Shutdown Requested]

--> B[Stop Plugins]

--> C[Stop Lifecycle]

--> D[Release Services]

--> E[Flush Logs]

--> F[Application Stopped]
```

Shutdown should be graceful.

No component should terminate abruptly.

---

# 9. Platform States

The Platform operates as a finite state machine.

```mermaid
stateDiagram-v2

[*] --> CREATED

CREATED --> STARTING

STARTING --> READY

READY --> STOPPING

STOPPING --> STOPPED

STOPPED --> [*]
```

Only valid transitions are permitted.

State changes should always be logged.

---

# 10. Directory Layout

The Platform Core will reside under:

```
src/

atlas/

platform/

bootstrap.py

container.py

context.py

registry.py

lifecycle.py

health.py

plugins.py

interfaces.py
```

Each file owns exactly one responsibility.

Large utility modules should be avoided.

---

**End of Part 1**

# 11. Application

## 11.1 Responsibility

The Application is the root object of the Platform.

Its responsibility is orchestration.

The Application does not implement business logic.

It coordinates platform services.

---

## Responsibilities

- start platform
- stop platform
- own ApplicationContext
- own Lifecycle
- coordinate Bootstrap
- expose runtime state

---

## Public Interface

```python
class Application:

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    @property
    def context(self) -> ApplicationContext:
        ...
```

Application must not expose internal implementation details.

---

# 12. Application Context

## Purpose

ApplicationContext is the shared runtime container.

It stores references to platform-wide services.

It is created once during bootstrap.

---

## Responsibilities

ApplicationContext owns:

- Settings
- Logger
- ServiceContainer
- ServiceRegistry
- Lifecycle
- HealthService

No business objects shall be stored here.

---

## Public Interface

```python
class ApplicationContext:

    settings: Settings

    logger: Logger

    container: ServiceContainer

    registry: ServiceRegistry

    lifecycle: Lifecycle

    health: HealthService
```

The context should be immutable after initialization.

---

# 13. Service Container

## Purpose

The Service Container manages dependency resolution.

It is intentionally simple.

It is not a full Dependency Injection framework.

---

## Goals

The container shall support:

- register singleton
- resolve service
- verify registration

Nothing more.

---

## Public Interface

```python
class ServiceContainer:

    def register(
        self,
        interface: type,
        instance: object,
    ) -> None:
        ...

    def resolve(
        self,
        interface: type,
    ) -> object:
        ...

    def contains(
        self,
        interface: type,
    ) -> bool:
        ...
```

---

## Registration Rules

Each interface may be registered once.

Duplicate registration shall raise an exception.

Example

```python
container.register(Logger, logger)

container.register(Settings, settings)
```

Valid.

---

```python
container.register(Logger, logger)

container.register(Logger, another_logger)
```

Invalid.

---

## Resolution Rules

Resolving an unknown service shall fail immediately.

Never return None.

```python
logger = container.resolve(Logger)
```

Good.

---

```python
logger = container.resolve(Database)
```

Raises

```text
ServiceNotRegisteredError
```

---

## Lifetime

Only singleton lifetime is supported.

Transient services are out of scope.

Scoped services are out of scope.

---

## Thread Safety

The initial implementation assumes:

Single Thread only.

Thread-safe containers are future work.

---

# 14. Service Registry

## Purpose

The Registry tracks available services.

Unlike the Container,

the Registry does not resolve dependencies.

It only stores metadata.

---

## Responsibilities

- service discovery
- service listing
- diagnostics

---

## Public Interface

```python
class ServiceRegistry:

    def register(
        self,
        interface: type,
    ) -> None:
        ...

    def registered_services(
        self,
    ) -> list[type]:
        ...
```

---

## Registry Rules

The Registry never owns objects.

The Container owns objects.

The Registry owns metadata.

---

Relationship

```text
Registry

knows

↓

Logger exists

Container

owns

↓

Logger instance
```

---

# 15. Bootstrap

Bootstrap is responsible for constructing the Platform.

No other component may create Platform services.

---

## Bootstrap Sequence

```text
Create Settings

↓

Create Logger

↓

Create Registry

↓

Create Container

↓

Register Services

↓

Create Context

↓

Return Application
```

---

## Bootstrap Responsibilities

Bootstrap shall:

- validate configuration
- initialize logging
- create platform services
- register services
- construct ApplicationContext
- return a fully initialized Application

Bootstrap shall not:

- load trading modules
- connect to exchanges
- execute strategies

---

# 16. Dependency Rules

Allowed

```text
Application

↓

Context

↓

Container

↓

Registry
```

Allowed

```text
Application

↓

Lifecycle
```

Forbidden

```text
Plugin

↓

Application
```

Forbidden

```text
Platform

↓

Trading
```

Forbidden

```text
Infrastructure

↓

Application
```

All dependencies shall follow Architecture Layering defined in
010_ARCHITECTURE.md.

---

# 17. Construction Policy

Objects shall be created exactly once.

Platform services shall never instantiate each other.

Example

Good

```python
logger = Logger()

container.register(Logger, logger)
```

Bad

```python
class Foo:

    def __init__(self):

        self.logger = Logger()
```

Platform services should receive dependencies explicitly.

---

**End of Part 2**

# 18. Plugin System

## Purpose

The Plugin System enables ALFA ATLAS to extend functionality without modifying the Platform Core.

Business capabilities are implemented as plugins.

The Platform Core must remain independent of all plugins.

---

## Design Principles

Plugins shall:

- be isolated
- be optional
- be independently testable
- communicate only through Platform services

Plugins shall never communicate directly with one another.

---

## Plugin Discovery

The Platform discovers plugins from:

```
src/
atlas/
plugins/
```

Each immediate child package represents one plugin.

Example

```
plugins/

paper_trading/

research/

exchange/

analytics/
```

---

## Plugin Contract

Every plugin must implement the same interface.

```python
from abc import ABC, abstractmethod


class Plugin(ABC):

    @abstractmethod
    def start(self) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...
```

---

## Plugin Lifecycle

Every plugin follows the same lifecycle.

```text
DISCOVERED

↓

LOADED

↓

STARTED

↓

STOPPED
```

Plugins may never transition directly from DISCOVERED to STOPPED.

---

## Plugin Registration

Plugins register themselves during startup.

Example

```python
container.register(
    MarketDataPlugin,
    plugin,
)
```

Registration occurs only once.

---

## Plugin Loading Order

Plugins load after the Platform has been initialized.

Required order

```text
Configuration

↓

Logging

↓

Container

↓

Registry

↓

Context

↓

Plugins

↓

Ready
```

Plugins must never load before the Container exists.

---

## Plugin Isolation

Plugins must not import:

- another plugin
- trading modules
- exchange modules

Allowed

```text
Plugin

↓

Platform
```

Forbidden

```text
Plugin

↓

Plugin
```

---

# 19. Lifecycle Management

## Purpose

Lifecycle coordinates application execution.

It owns the runtime state of the Platform.

---

## Responsibilities

Lifecycle shall:

- start services
- stop services
- coordinate plugins
- expose current state

Lifecycle shall not:

- execute business logic
- own configuration
- resolve dependencies

---

## Lifecycle States

```mermaid
stateDiagram-v2

[*] --> CREATED

CREATED --> STARTING

STARTING --> READY

READY --> STOPPING

STOPPING --> STOPPED

STOPPED --> [*]
```

Every transition shall be deterministic.

---

## Public Interface

```python
class Lifecycle:

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    @property
    def state(self) -> LifecycleState:
        ...
```

---

## Transition Rules

Allowed

```
CREATED

↓

STARTING

↓

READY
```

Allowed

```
READY

↓

STOPPING

↓

STOPPED
```

Forbidden

```
READY

↓

CREATED
```

Forbidden

```
STOPPED

↓

READY
```

---

# 20. Health Monitoring

## Purpose

The Health Service reports the operational state of the Platform.

It does not monitor infrastructure.

It monitors the Platform itself.

---

## Health States

```python
class HealthStatus(Enum):

    NOT_STARTED = "not_started"

    STARTING = "starting"

    READY = "ready"

    STOPPING = "stopping"

    STOPPED = "stopped"

    FAILED = "failed"
```

---

## Public Interface

```python
class HealthService:

    def status(self) -> HealthStatus:
        ...

    def is_ready(self) -> bool:
        ...

    def is_running(self) -> bool:
        ...
```

---

## Health Rules

NOT_STARTED

means

Lifecycle has not yet been started (`LifecycleState.CREATED`).

This is the Platform's health prior to `Application.start()` being
called. It is not an error condition.

While status is NOT_STARTED:

- `is_ready()` shall return `False`
- `is_running()` shall return `False`

---

READY

means

- configuration loaded
- container initialized
- lifecycle started
- plugins loaded

FAILED

means

Platform initialization could not complete.

---

# 21. Error Handling

## Design Principles

Platform errors must fail fast.

Silent failures are prohibited.

---

## Categories

Recoverable

- plugin load failure
- optional configuration
- missing optional plugin

Fatal

- invalid configuration
- duplicate service registration
- missing required service
- bootstrap failure

---

## Exception Hierarchy

```text
PlatformError

├── ConfigurationError

├── BootstrapError

├── ServiceNotRegisteredError

├── DuplicateServiceError

├── PluginError
```

All Platform exceptions inherit from PlatformError.

---

## Logging Requirements

Every fatal exception shall be logged.

Every startup failure shall terminate the Platform.

The Platform must never continue in an inconsistent state.

---

# 22. Logging Strategy

Logging is initialized before any Platform service.

The logger is injected through the Service Container.

Platform components must never create their own logger instances.

---

## Log Levels

DEBUG

- startup details
- dependency registration
- plugin discovery

INFO

- startup complete
- shutdown complete
- plugin loaded

WARNING

- optional plugin missing
- deprecated configuration

ERROR

- recoverable failure

CRITICAL

- bootstrap failure
- unrecoverable Platform error

---

## Logging Rules

Every state transition shall be logged.

Every plugin shall log startup and shutdown.

Every fatal exception shall include:

- exception type
- message
- stack trace

---

**End of Part 3**

# 23. Public Interfaces

The Platform Core exposes only a minimal public surface.

Consumers should interact only through stable interfaces.

Implementation details are private.

---

## Application

```python
class Application:

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    @property
    def context(self) -> ApplicationContext:
        ...
```

---

## Application Context

```python
class ApplicationContext:

    settings: Settings

    logger: Logger

    container: ServiceContainer

    registry: ServiceRegistry

    lifecycle: Lifecycle

    health: HealthService
```

---

## Service Container

```python
class ServiceContainer:

    def register(
        self,
        interface: type,
        instance: object,
    ) -> None:
        ...

    def resolve(
        self,
        interface: type,
    ) -> object:
        ...

    def contains(
        self,
        interface: type,
    ) -> bool:
        ...
```

---

## Lifecycle

```python
class Lifecycle:

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    @property
    def state(self) -> LifecycleState:
        ...
```

---

## Plugin

```python
class Plugin:

    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...
```

These interfaces define the Platform API.

No additional public APIs should be introduced without updating this specification.

> **Note (recorded follow-up, not part of this revision):** `HealthService`
> and `ServiceRegistry` are referenced by type in the `ApplicationContext`
> stub above but do not yet have their own subsections in this section,
> unlike their siblings `Lifecycle` and `ServiceContainer`. This is a
> pre-existing completeness gap tracked as separate follow-up work and is
> intentionally not resolved in this revision.

---

# 24. Directory Layout

The Platform shall follow the structure below.

```
src/

atlas/

application/

infrastructure/

platform/

    __init__.py

    application.py

    bootstrap.py

    container.py

    context.py

    registry.py

    lifecycle.py

    health.py

    plugins.py

    interfaces.py

plugins/

tests/

    test_bootstrap.py

    test_container.py

    test_context.py

    test_registry.py

    test_plugins.py

    test_health.py

    test_lifecycle.py
```

Each module shall have a single responsibility.

Platform modules should remain small.

Target size:

- preferred < 250 lines
- maximum 400 lines

Large modules should be split.

---

# 25. Testing Strategy

Every Platform component requires unit tests.

---

## Bootstrap

Verify

- startup succeeds
- startup fails correctly
- services created

---

## Container

Verify

- register
- resolve
- duplicate registration
- unknown service

---

## Registry

Verify

- service registration
- service listing

---

## Context

Verify

- immutable references
- required services exist

---

## Lifecycle

Verify

- valid transitions
- invalid transitions
- shutdown

---

## Plugin Loader

Verify

- discovery
- loading
- startup
- shutdown
- failure handling

---

## Health

Verify

- NOT_STARTED
- STARTING
- READY
- STOPPING
- STOPPED
- FAILED

---

## Coverage Target

Minimum coverage

```
95%
```

Preferred

```
100%
```

Platform code should maintain near-complete test coverage.

---

# 26. Coding Rules

Platform code shall follow the Engineering Handbook.

Additional rules apply.

---

## No Global State

Forbidden

```python
LOGGER = Logger()
```

Allowed

```python
logger = container.resolve(Logger)
```

---

## Explicit Dependencies

Forbidden

```python
class Foo:

    def __init__(self):

        self.logger = Logger()
```

Allowed

```python
class Foo:

    def __init__(

        self,

        logger: Logger,

    ):
        self.logger = logger
```

---

## Small Components

One responsibility.

One reason to change.

---

## Fail Fast

Configuration problems shall stop startup immediately.

The Platform must never continue in an invalid state.

---

# 27. Future Extension Points

The following capabilities are intentionally excluded from this specification.

Future specifications may introduce them.

- Scheduler
- Event Bus
- Message Queue
- Metrics
- Tracing
- REST API
- gRPC
- Authentication
- Secrets Management
- Distributed Execution
- Multi-node Coordination

These extensions shall not require redesigning the Platform Core.

---

# 28. Acceptance Criteria

The Platform Core implementation is complete when the following conditions are satisfied.

---

## Startup

```bash
uv run atlas
```

Produces output similar to

```text
ALFA ATLAS v0.3.0

Loading configuration...
✓

Initializing logging...
✓

Creating application context...
✓

Initializing service container...
✓

Registering platform services...
✓

Loading plugins...
✓

Starting lifecycle...
✓

Application ready.
```

---

## Shutdown

Application terminates gracefully.

Every service is released.

Every plugin is stopped.

Logs are flushed.

No uncaught exception remains.

---

## Testing

All unit tests pass.

```bash
uv run pytest
```

Coverage target satisfied.

---

## Static Analysis

The following commands succeed.

```bash
uv run ruff check

uv run ruff format --check

uv run mypy src
```

---

## Architecture

The implementation satisfies

- Manifesto
- Architecture
- Domain Model
- Engineering Handbook

No architecture violations exist.

---

# 29. Out of Scope

The following are explicitly excluded.

- Trading Engine
- Portfolio
- Position
- Strategy
- Risk
- Market Data
- Exchange Connectivity
- Database
- REST API
- Web UI

These belong to later milestones.

---

# 30. Implementation Order

The Platform Core shall be implemented in four pull requests.

| PR | Scope |
|----|-------|
| PR #5 | Bootstrap, Application Context, Service Container |
| PR #6 | Plugin System |
| PR #7 | Lifecycle & Health |
| PR #8 | Runtime Integration & Final Validation |

Each pull request shall pass:

- Ruff
- MyPy
- Pytest
- Coverage

before merge.

---

# 31. Definition of Done

The Platform Core is considered complete when:

- all Platform services initialize correctly
- dependency resolution is deterministic
- plugins load successfully
- lifecycle is fully operational
- graceful shutdown succeeds
- automated tests pass
- static analysis passes
- documentation matches implementation

No business functionality is required.

---

# End of Specification

This specification defines the Platform Core of ALFA ATLAS.

Business capabilities shall be implemented on top of this foundation.

Platform components must remain framework-independent, deterministic, and maintainable.

Future milestones shall extend the Platform through composition rather than modification whenever possible.
