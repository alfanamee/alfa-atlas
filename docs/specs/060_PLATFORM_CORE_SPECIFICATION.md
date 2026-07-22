# 060 — Platform Core Specification

**Document ID:** SPEC-060

**Title:** Platform Core Specification

**Status:** Draft

**Version:** 0.3

**Owner:** Architecture

**Authors:**
- Founder
- CTO

**Last Updated:** 2026-07-22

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
Application (runtime orchestrator)
│
├── Bootstrap (construction-time orchestrator)
│     ├── Context
│     ├── Container
│     ├── Registry
│     ├── Lifecycle
│     ├── Plugin Loader
│     └── Health
└── Logging
```

Each component owns a single responsibility.

Components communicate through explicit interfaces.

`Application` and `Bootstrap` are the only two components with an
orchestration responsibility, and they own different phases: `Bootstrap`
orchestrates one-time construction of the object graph; `Application`
orchestrates runtime start/stop of that already-constructed graph. See
§30a (Runtime Wiring Contract) for the full division of responsibility.

---

# 6. Component Responsibilities

| Component | Responsibility |
|------------|----------------|
| Application | Runtime orchestrator: drives start()/stop() over an already-constructed graph, including Lifecycle and Plugin Loader |
| Bootstrap | Construction-time orchestrator: builds the object graph exactly once, including discovering and loading (not starting) plugins |
| Context | Stores shared runtime objects |
| Container | Resolves dependencies |
| Registry | Tracks registered services |
| Lifecycle | Pure state machine coordinating Platform runtime state; owns no other component |
| Plugin Loader | Discovers, loads, starts, and stops plugins, driven by Bootstrap (discover/load) and Application (start/stop) |
| Health | Reports platform health |
| Logging | Centralized logging |

---

# 7. Startup Sequence

The startup sequence is fixed and spans two phases owned by two different
components: construction (`Bootstrap.run()`) and runtime start
(`Application.start()`). See §30a for the authoritative, implementation-level
version of this sequence.

```mermaid
flowchart TD

A[main] --> B[Bootstrap.run: Load Configuration]
B --> C[Bootstrap.run: Create Logger]
C --> D[Bootstrap.run: Create Registry]
D --> E[Bootstrap.run: Create Service Container]
E --> F[Bootstrap.run: Register Core Services incl. Lifecycle, Health]
F --> G[Bootstrap.run: Construct Plugin Loader]
G --> H[Bootstrap.run: Discover Plugins]
H --> I[Bootstrap.run: Load Plugins]
I --> J[Bootstrap.run: Create Application Context incl. Plugin Loader]
J --> K[Bootstrap.run: Return unstarted Application]
K --> L[Application.start: Start Plugins]
L --> M[Application.start: Start Lifecycle]
M --> N[Application Ready]
```

Every startup must follow this sequence.

No plugin may load before the Service Container exists.

No plugin may start before it has been loaded.

`Lifecycle` reaches `READY` only after all loaded plugins have been
started, so `LifecycleState.READY` means the Platform *and* every plugin
are operational.

---

# 8. Shutdown Sequence

Shutdown occurs across the same two phases, owned by `Application.stop()`
first and then process-level teardown.

```mermaid
flowchart TD

A[Shutdown Requested] --> B[Application.stop: Stop Plugins in reverse discovery order]
B --> C[Application.stop: Stop Lifecycle]
C --> D[Release Services]
D --> E[Flush Logs]
E --> F[Application Stopped]
```

Shutdown should be graceful.

No component should terminate abruptly.

Plugins are stopped before `Lifecycle` transitions to `STOPPED`, and in the
reverse of their discovery order, so that business-facing plugins are torn
down while platform infrastructure (`Lifecycle`, `Logger`, `Container`) is
still available to them. See §30a for rationale and the full ordering
contract.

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

This state machine belongs to `Lifecycle` alone. `Lifecycle` has no
awareness of plugins; see §19.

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

Its responsibility is runtime orchestration: starting and stopping an
already-constructed object graph.

The Application does not implement business logic.

The Application does not construct Platform services — that is
`Bootstrap`'s responsibility (§15, §17).

---

## Responsibilities

- start platform (Lifecycle + Plugin Loader)
- stop platform (Lifecycle + Plugin Loader)
- own ApplicationContext
- start loaded plugins, in discovery order, before Lifecycle reaches READY
- stop started plugins, in reverse discovery order, before Lifecycle reaches STOPPED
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

    @property
    def is_running(self) -> bool:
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
- Plugin Loader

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

    plugins: PluginLoader
```

The context should be immutable after initialization.

`plugins` is populated by `Bootstrap` in the same way `lifecycle` and
`health` are populated — constructed once, before the frozen context is
built, and never reassigned afterward.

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

Bootstrap is the **construction-time orchestrator**: it runs exactly once,
builds the object graph, and returns an unstarted `Application`. It never
starts or stops anything at runtime — that is `Application`'s
responsibility (§11, §30a).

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

Register Core Services (Lifecycle, HealthService)

↓

Construct Plugin Loader

↓

Discover Plugins

↓

Load Plugins

↓

Create Context (including Plugin Loader)

↓

Return unstarted Application
```

---

## Bootstrap Responsibilities

Bootstrap shall:

- validate configuration
- initialize logging
- create platform services
- register services
- construct the Plugin Loader
- discover plugins
- load discovered plugins (DISCOVERED → LOADED only; never STARTED)
- construct ApplicationContext
- return a fully constructed, unstarted Application

Bootstrap shall not:

- load trading modules
- connect to exchanges
- execute strategies
- start plugins (LOADED → STARTED is an `Application.start()` responsibility)
- start Lifecycle

A failure at any Bootstrap step — including plugin discovery or plugin
load — is fatal and raises `BootstrapError`, consistent with §21.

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

Allowed

```text
Application

↓

Plugin Loader
```

Allowed

```text
Bootstrap

↓

Plugin Loader
```

Allowed

```text
Bootstrap

↓

Lifecycle
```

Forbidden

```text
Lifecycle

↓

Plugin Loader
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

`Lifecycle` must not hold, construct, or call any method on `PluginLoader`.
Plugin coordination at runtime is an `Application` responsibility; plugin
coordination at construction time is a `Bootstrap` responsibility. See D-009
in 050_DECISION_LOG.md.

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

The plugins root package is configurable via `Settings.plugins_package`
(default `"atlas.plugins"`); see §30a.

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

`Bootstrap` drives DISCOVERED → LOADED, during construction. `Application`
drives LOADED → STARTED and STARTED → STOPPED, at runtime. See §30a.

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

Plugins load after the Platform's Container and Registry have been
initialized, and before ApplicationContext is constructed.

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

Plugin Discovery

↓

Plugin Load

↓

Context

↓

Application (unstarted)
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

Lifecycle coordinates application runtime state.

It owns the runtime state of the Platform, and nothing else.

---

## Responsibilities

Lifecycle shall:

- start (transition CREATED → STARTING → READY)
- stop (transition READY → STOPPING → STOPPED)
- expose current state

Lifecycle shall not:

- execute business logic
- own configuration
- resolve dependencies
- own or reference the Plugin Loader
- coordinate plugins in any way

Plugin coordination — starting and stopping plugins — is owned entirely by
`Application`, sequenced around calls to `Lifecycle.start()`/`stop()`. See
§11 and §30a. `Lifecycle` is a pure state machine: its correctness can be
verified without any knowledge of what the Platform happens to load.

This supersedes an earlier draft of this section, which listed "coordinate
plugins" as a Lifecycle responsibility. That wording conflicted with §7,
§8, and 010_ARCHITECTURE.md's Runtime Lifecycle diagram, all of which
already modeled plugin loading as a step alongside, not inside, Lifecycle's
own transitions. See D-009 in 050_DECISION_LOG.md.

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

This interface takes no `PluginLoader` (or any other orchestration-target)
dependency, and none shall be added.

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

`FAILED` remains reserved but unreachable for this milestone. See §21 for
the reasoning: a plugin-start failure surfaces as a raised exception out of
`Application.start()`, with `Lifecycle` remaining in `CREATED`
(`HealthStatus.NOT_STARTED`), rather than as a persisted health value.
Reintroducing `FAILED` as reachable is deferred until a future consumer
needs to observe failure state *after* the raising call has already
returned to its caller.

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
- plugins loaded and started
- lifecycle started

FAILED

means

Platform initialization could not complete. Currently unreachable; see
above.

---

# 21. Error Handling

## Design Principles

Platform errors must fail fast.

Silent failures are prohibited.

---

## Categories

Recoverable

- optional configuration
- plugin simply absent from discovery (zero plugins found is not a failure)

Fatal

- invalid configuration
- duplicate service registration
- missing required service
- bootstrap failure
- plugin contract violation or load failure for a discovered plugin
- plugin `start()` failure

A plugin package that is *absent* from discovery is not an error — §18
already treats zero plugins as valid. A plugin package that *is*
discovered but fails to load (contract violation) or fails to start (an
exception from its own `start()`) is always fatal: continuing with a
half-loaded or half-started plugin would violate Fail Fast (§26).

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

No new exception type is introduced for Runtime Integration. `PluginError`
covers both plugin load failures (raised during `Bootstrap.run()`, and
therefore already wrapped as `BootstrapError` by Bootstrap's existing
catch-all) and plugin `start()`/`stop()` failures (raised during
`Application.start()`/`stop()`, and propagated to the caller unwrapped,
since `Application` introduces no new catch-all of its own).

---

## Startup Abort Rules

- A failure during `Bootstrap.run()` (configuration, service registration,
  plugin discovery, or plugin load) raises `BootstrapError` and never
  yields a partially-constructed `Application`.
- A failure during `Application.start()` (a plugin's `start()` raising)
  propagates `PluginError` to the caller. `Lifecycle.start()` is never
  called in this case, so `Lifecycle.state` remains `CREATED` and
  `HealthService.status()` remains `NOT_STARTED` — an accurate, not a
  misleading, report.
- `Application.start()` does not catch and suppress plugin failures under
  any circumstance.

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

    @property
    def is_running(self) -> bool:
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

    plugins: PluginLoader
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

## Service Registry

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

## Health Service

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

## Plugin Loader

```python
class PluginLoader:

    def discover(self) -> list[str]:
        ...

    def load(self, name: str) -> None:
        ...

    def start(self, name: str) -> None:
        ...

    def stop(self, name: str) -> None:
        ...

    def discovered_plugins(self) -> list[str]:
        ...

    def state_of(self, name: str) -> PluginState:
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

The previous completeness gap in this section — `HealthService` and
`ServiceRegistry` referenced by type in `ApplicationContext` without their
own subsections — is resolved above. `PluginLoader` is added to this
section for the same reason, now that Runtime Integration makes it part of
the Platform's active public surface via `ApplicationContext.plugins`.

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

    test_runtime_integration.py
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

## Runtime Integration

Every Runtime Integration test exercises `Bootstrap.run()` and
`Application.start()`/`stop()` together, against a synthesized temporary
plugin package (the same pattern already used by `test_plugins.py`),
rather than mocking `PluginLoader`.

Verify

- `Bootstrap.run()` constructs a fully wired, unstarted `Application`
  whose context includes a `PluginLoader` with all plugins discovered and
  loaded (DISCOVERED → LOADED)
- plugin discovery: an unimportable plugins root raises `BootstrapError`
  and no `Application` is returned
- plugin loading: a discovered plugin missing `plugin_class`, or exposing
  something that is not a concrete `Plugin` subclass, raises
  `BootstrapError` during `Bootstrap.run()`
- plugin start: `Application.start()` transitions every loaded plugin
  LOADED → STARTED, in discovery order, before `Lifecycle` starts
- Lifecycle transition: `Lifecycle.state` reaches `READY` only after every
  plugin has reached `STARTED`; `HealthService.is_ready()` is `True` only
  at that point
- graceful shutdown: `Application.stop()` transitions every started plugin
  STARTED → STOPPED, in reverse discovery order, before `Lifecycle`
  transitions to `STOPPED`
- failure propagation: a plugin whose `start()` raises causes
  `Application.start()` to propagate `PluginError`, and `Lifecycle.state`
  remains `CREATED` (`HealthService.status()` remains `NOT_STARTED`)
- idempotency: calling `Application.start()` twice does not call
  `PluginLoader.start()` a second time for any plugin; the same holds for
  `Application.stop()` and `PluginLoader.stop()`
- startup ordering: with ≥2 plugins, a shared call-order log confirms all
  plugins are started, in discovery order, strictly before
  `Lifecycle.start()` is invoked
- shutdown ordering: with ≥2 plugins, a shared call-order log confirms all
  plugins are stopped, in reverse discovery order, strictly before
  `Lifecycle.stop()` is invoked
- zero plugins: an empty plugins package is not an error; startup and
  shutdown both succeed trivially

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

Discovering plugins...
✓

Loading plugins...
✓

Starting plugins...
✓

Starting lifecycle...
✓

Application ready.
```

---

## Shutdown

Application terminates gracefully.

Every plugin is stopped before Lifecycle stops.

Every service is released.

Logs are flushed.

No uncaught exception remains.

---

## Testing

All unit tests pass, including the Runtime Integration suite (§25).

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

PR #8's scope is fully defined by §30a (Runtime Wiring Contract) and the
Runtime Integration subsection of §25. No aspect of PR #8's design remains
undecided as of this revision.

---

# 30a. Runtime Wiring Contract

This section is the authoritative, implementation-level contract for
Runtime Integration (PR #8). It resolves the ownership question raised
during PR #8's Definition of Ready review; see D-009 in
050_DECISION_LOG.md for the decision record.

## Ownership

```
Application (runtime orchestrator)
   ↓
Bootstrap (construction-time orchestrator)
   ├── PluginLoader   (infrastructure component)
   └── Lifecycle      (pure state machine)
```

- `Bootstrap` constructs the object graph exactly once, and performs
  plugin discovery and loading as part of that construction.
- `Application` owns runtime `start()`/`stop()`, driving both
  `PluginLoader` and `Lifecycle` at the appropriate points.
- `Lifecycle` remains a pure state machine. It must not own, construct,
  or reference `PluginLoader` in any form.

## Construction (owned by `Bootstrap.run()`)

1. Load `Settings`
2. Configure logging
3. Create `ServiceRegistry`, `ServiceContainer`
4. Register core services: `Settings`, `Logger`, `Lifecycle`,
   `HealthService` (unchanged from PR #7)
5. Construct `PluginLoader(container, registry, logger, package_name=settings.plugins_package)`
6. `PluginLoader.discover()` — find all plugin packages
7. For each discovered plugin, in discovery order: `PluginLoader.load(name)`
   — DISCOVERED → LOADED
8. Construct `ApplicationContext`, including `plugins: PluginLoader`
9. Construct and return an unstarted `Application`

Steps 5–7 execute inside `Bootstrap.run()`'s existing exception handling —
a discovery failure or a plugin contract violation therefore already
raises `BootstrapError`, with no new exception-handling logic required.

## Runtime start (owned by `Application.start()`)

1. No-op if already running (existing idempotency, unchanged)
2. Log startup banner (existing behavior, unchanged)
3. For each LOADED plugin, in discovery order: `PluginLoader.start(name)`
   — LOADED → STARTED
4. `Lifecycle.start()` — CREATED → STARTING → READY

If step 3 raises for any plugin, step 4 is never reached: `PluginError`
propagates to the caller of `Application.start()`, and `Lifecycle.state`
remains `CREATED`.

## Runtime stop (owned by `Application.stop()`)

1. No-op if not running (existing idempotency, unchanged)
2. For each STARTED plugin, in **reverse** discovery order:
   `PluginLoader.stop(name)` — STARTED → STOPPED
3. `Lifecycle.stop()` — READY → STOPPING → STOPPED
4. Log "Platform stopped" (existing behavior, unchanged)

## ApplicationContext additions

`ApplicationContext` gains one field: `plugins: PluginLoader`, populated
by `Bootstrap` exactly like `lifecycle` and `health` are populated today.
The context remains frozen after construction.

## Configuration additions

`Settings` gains `plugins_package: str = "atlas.plugins"`, replacing
`PluginLoader`'s current hardcoded default parameter. `Bootstrap` passes
this setting explicitly when constructing `PluginLoader`. This is a
specification requirement for the implementation phase of PR #8; it is
not applied to source code as part of this Specification Freeze.

## Dependency rules

See §16 for the full, authoritative table. Summary: `Bootstrap` and
`Application` may both depend on `PluginLoader`; `Lifecycle` may not.

---

# 31. Definition of Done

The Platform Core is considered complete when:

- all Platform services initialize correctly
- dependency resolution is deterministic
- plugins load, start, and stop successfully, per §30a
- lifecycle is fully operational, with no knowledge of plugins
- graceful shutdown succeeds, in the order defined by §8 and §30a
- automated tests pass, including Runtime Integration (§25)
- static analysis passes
- documentation matches implementation

No business functionality is required.

---

# End of Specification

This specification defines the Platform Core of ALFA ATLAS.

Business capabilities shall be implemented on top of this foundation.

Platform components must remain framework-independent, deterministic, and maintainable.

Future milestones shall extend the Platform through composition rather than modification whenever possible.
