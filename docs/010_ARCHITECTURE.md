# 010 — ALFA ATLAS Architecture

**Version:** 1.0

**Status:** Active

**Owner:** Project Architecture

**Last Updated:** 2026-07-15

---

# Purpose

This document defines the architecture of ALFA ATLAS.

It exists to establish long-term architectural boundaries before implementing business features.

This document is **normative**.

If implementation conflicts with this document, the implementation must be changed—not the architecture.

Every contributor, including AI assistants, must follow the architectural rules defined here.

---

# Vision

ALFA ATLAS is an **Algorithmic Trading Platform**.

Its purpose is to provide a modular, extensible, and exchange-agnostic platform for researching, validating, and executing algorithmic trading strategies.

The platform supports the complete trading lifecycle:

Research

↓

Backtesting

↓

Paper Trading

↓

Live Trading

while preserving strict separation between business logic, infrastructure, and external services.

The platform must remain maintainable for years rather than optimized only for today's implementation.

---

# Architectural Goals

ALFA ATLAS is designed to achieve the following goals:

- High Maintainability
- High Testability
- High Modularity
- Exchange Independence
- Predictable System Evolution
- Explicit Dependency Management
- Long-Term Scalability

The architecture always takes priority over implementation convenience.

---

# Design Principles

## 1. Domain First

Business rules own the system.

Infrastructure exists only to support business rules.

Business logic must never depend on:

- Exchange SDKs
- Databases
- Web Frameworks
- Logging Frameworks
- External APIs

The Domain layer must remain completely independent.

---

## 2. Exchange Agnostic

Strategies never know which exchange executes orders.

Exchange-specific implementations are infrastructure concerns.

Supported exchanges may include:

- Binance
- Bybit
- OKX
- Hyperliquid

Replacing an exchange must not require modifications to strategy code.

---

## 3. Composition over Inheritance

Favor composition instead of deep inheritance hierarchies.

Small independent components are:

- easier to test
- easier to replace
- easier to extend

Inheritance should only be used when it models a true "is-a" relationship.

---

## 4. Explicit Dependencies

Dependencies must be injected.

Objects should never create their own dependencies internally.

Avoid:

- global state
- hidden dependencies
- service locators

As the platform grows, Dependency Injection becomes the default construction mechanism.

---

## 5. Event-Oriented Design

Modules should communicate through events whenever appropriate.

Avoid direct coupling between unrelated modules.

Prefer:

Producer

↓

Event

↓

Consumer

instead of

Module A

↓

calls

↓

Module B

This enables better scalability and extensibility.

---

## 6. Human Owns Capital

AI never owns capital.

AI may:

- analyze
- recommend
- summarize
- optimize

AI must never:

- execute trades autonomously
- allocate capital
- override human risk controls

Human operators always retain final authority.

This principle originates from the Project Manifesto.

---

# Architectural Layers

```
                 Presentation
                      │
                      ▼
                 Application
                      │
          ┌───────────┴───────────┐
          ▼                       ▼
       Domain              Infrastructure
```

Dependencies always point downward.

Reverse dependencies are prohibited.

---

# Layer Responsibilities

## Presentation Layer

Responsibilities

- REST API
- CLI
- Dashboard
- User Interaction

Presentation translates external requests into application use cases.

Presentation never contains business logic.

Must NOT contain:

- Trading Strategy
- Portfolio Logic
- Risk Rules
- Exchange Logic

---

## Application Layer

Responsibilities

- Startup
- Shutdown
- Workflow Coordination
- Use Cases
- Service Orchestration

The Application layer coordinates operations.

It does not make business decisions.

Application answers:

"What should happen next?"

It never answers:

"What is the correct trading decision?"

---

## Domain Layer

Responsibilities

- Strategy
- Portfolio
- Position
- Order
- Risk
- Business Rules

This is the heart of ALFA ATLAS.

Everything else exists only to support this layer.

The Domain layer owns:

- business concepts
- invariants
- validation
- decision making

Domain must remain framework-independent.

---

## Infrastructure Layer

Responsibilities

- Exchange APIs
- Databases
- Redis
- Configuration
- Logging
- Filesystem
- Message Brokers

Infrastructure implements interfaces required by higher layers.

Infrastructure may be replaced without changing domain logic.

---

# Dependency Rules

Allowed

Presentation

↓

Application

↓

Domain

↓

Infrastructure

Infrastructure

↓

External Libraries

---

Forbidden

Domain

→ FastAPI

Domain

→ SQLAlchemy

Domain

→ Redis

Domain

→ CCXT

Domain

→ Loguru

Strategy

→ Binance

Strategy

→ HTTP

Risk Engine

→ Database

Portfolio

→ Exchange SDK

Business Rules

→ Environment Variables

---

# Runtime Lifecycle

Application Startup

↓

Load Configuration

↓

Initialize Logging

↓

Initialize Infrastructure

↓

Register Services

↓

Load Plugins

↓

Ready

↓

Execute Use Cases

↓

Shutdown Requested

↓

Graceful Shutdown

↓

Release Resources

↓

Exit

---

# Extension Model

The platform is designed for extension rather than modification.

Future modules include:

## Exchanges

- Binance
- Bybit
- OKX
- Hyperliquid

## Storage

- PostgreSQL
- SQLite
- DuckDB

## Market Data

- REST
- WebSocket
- Historical Files

## Execution

- Paper Trading
- Live Trading

## Analytics

- Reports
- Metrics
- AI Analysis

Extensions should plug into the system through well-defined interfaces.

Core modules should remain unchanged.

---

# Module Boundaries

Each module owns its own responsibility.

Examples

Strategy

Owns:

- Signals

Does NOT own:

- Orders
- Risk
- Portfolio

---

Risk

Owns:

- Position sizing
- Exposure limits
- Validation

Does NOT own:

- Strategy
- Exchange
- Portfolio

---

Exchange

Owns:

- Order submission
- Order cancellation
- Market data retrieval

Does NOT own:

- Business decisions

---

Portfolio

Owns:

- Positions
- Balance
- Unrealized PnL
- Realized PnL

Does NOT own:

- Strategy
- Exchange API

---

# Error Handling Philosophy

Failures are expected.

The platform must fail safely.

Preferred order:

Retry

↓

Recover

↓

Graceful Degradation

↓

Shutdown

Silent failures are prohibited.

---

# Testing Philosophy

Every architectural layer must be independently testable.

Preferred testing pyramid:

Unit Tests

↓

Integration Tests

↓

End-to-End Tests

Business logic must be testable without:

- Exchange connections
- Databases
- Internet access

---

# Logging Philosophy

Logging is an infrastructure concern.

Business logic must never configure logging.

Logs should be:

- structured
- searchable
- deterministic

Logging must never influence business decisions.

---

# Non Goals

ALFA ATLAS is NOT:

- a single trading bot
- an exchange wrapper
- a dashboard application
- an AI trading agent
- a machine learning framework

Those are components.

ALFA ATLAS is the platform that hosts those components.

---

# Definition of Done

A feature is complete only when:

- Architecture remains valid
- Layer boundaries are respected
- Tests pass
- Documentation is updated
- No forbidden dependency is introduced
- Public interfaces remain stable

Implementation is never considered complete without architecture compliance.

---

# Architecture Review Checklist

Every Pull Request must answer:

- Does this change respect layer boundaries?
- Does this introduce a forbidden dependency?
- Can the business logic still be tested independently?
- Does this increase coupling?
- Can this change be reverted without affecting unrelated modules?
- Is documentation required?

If any answer is unsatisfactory, the Pull Request should not be merged.

---

# Future Evolution

The architecture is expected to remain stable.

Business features evolve frequently.

Infrastructure evolves occasionally.

Architecture evolves rarely.

Architectural changes require explicit review and documented justification.

---

# Conclusion

ALFA ATLAS is designed as a long-lived engineering platform.

The architecture intentionally prioritizes:

- clarity
- maintainability
- modularity
- explicit boundaries
- long-term evolution

over short-term implementation speed.

Every future release should strengthen these principles rather than weaken them.

---

**End of Document**