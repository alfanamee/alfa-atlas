# 050 — Decision Log

**Version:** 1.1

**Status:** Active

**Owner:** Architecture

**Last Updated:** 2026-07-22

---

# Purpose

This document records significant engineering and architectural decisions made throughout the development of ALFA ATLAS.

The purpose of this document is to preserve context behind important decisions.

Understanding **why** a decision was made is often more valuable than knowing **what** was implemented.

Minor implementation details are intentionally excluded.

---

# Decision Lifecycle

Every significant decision follows the same lifecycle.

```

Proposed

↓

Review

↓

Accepted

↓

Implemented

↓

Deprecated (Optional)

↓

Archived (Optional)

```

Only accepted decisions should influence future development.

---

# Decision Register

---

## D-001

### Title

Adopt src Layout

### Status

Accepted

### Date

2026-07-15

### Decision

The Python package is placed under the `src/` directory.

### Reason

Separates source code from repository root.

Prevents accidental imports.

Improves packaging reliability.

### Consequences

- Cleaner package structure
- Better tooling support
- More reliable testing

---

## D-002

### Title

Use uv as Dependency Manager

### Status

Accepted

### Date

2026-07-15

### Decision

Use `uv` as the official package and environment manager.

### Reason

Fast dependency resolution.

Simple workflow.

Excellent Python packaging support.

### Consequences

- Faster onboarding
- Faster dependency installation
- Unified development workflow

---

## D-003

### Title

Adopt Layered Architecture

### Status

Accepted

### Date

2026-07-15

### Decision

Separate the platform into Presentation, Application, Domain, and Infrastructure layers.

### Reason

Improve maintainability.

Reduce coupling.

Support long-term evolution.

### Consequences

Business logic remains independent from frameworks.

---

## D-004

### Title

Use Pydantic Settings

### Status

Accepted

### Date

2026-07-15

### Decision

Centralize configuration using Pydantic Settings.

### Reason

Validation.

Type safety.

Environment support.

### Consequences

Configuration remains explicit and testable.

---

## D-005

### Title

Use Loguru

### Status

Accepted

### Date

2026-07-15

### Decision

Use Loguru as the primary logging framework.

### Reason

Simple API.

Structured logging.

Minimal configuration.

### Consequences

Logging remains an infrastructure concern.

---

## D-006

### Title

Blueprint Before Implementation

### Status

Accepted

### Date

2026-07-15

### Decision

Architectural documentation must precede major implementation work.

### Reason

Reduce architectural drift.

Ensure implementation follows design.

### Consequences

Documentation becomes the primary engineering reference.

---

## D-007

### Title

AI Assists but Humans Decide

### Status

Accepted

### Date

2026-07-15

### Decision

AI may generate implementation and documentation.

Architecture, business rules, and engineering decisions remain human responsibilities.

### Reason

Protect long-term architectural consistency.

### Consequences

AI becomes an engineering assistant rather than an architect.

---

## D-008

### Title

Exchange Independence

### Status

Accepted

### Date

2026-07-15

### Decision

Business logic must remain independent of any exchange.

### Reason

Enable future support for multiple exchanges.

Prevent vendor lock-in.

### Consequences

Exchange implementations become replaceable infrastructure adapters.

---

## D-009

### Title

Runtime Integration Ownership: Bootstrap and Application Orchestrate, Lifecycle Stays Pure

### Status

Accepted

### Date

2026-07-22

### Context

PR #8 (Runtime Integration) required wiring the existing, previously
inert `PluginLoader` (introduced in PR #6) into the actual startup and
shutdown sequence. The Definition of Ready review for PR #8 found that
SPEC-060 §19 assigned Lifecycle the responsibility to "coordinate
plugins," while §7 (Startup Sequence), §8 (Shutdown Sequence), and the
Runtime Lifecycle diagram in 010_ARCHITECTURE.md all modeled plugin
loading as a step alongside — not inside — Lifecycle's own start/stop
transitions. This inconsistency meant PR #8 could not begin without first
deciding which component owns plugin coordination at runtime.

### Decision

`Lifecycle` does not own, construct, or reference `PluginLoader` in any
form, and none of its responsibilities include plugin coordination.

`Bootstrap` constructs `PluginLoader` and `Lifecycle` as sibling
components during one-time object graph construction, and performs
plugin discovery and loading (DISCOVERED → LOADED) at that time.

`Application` — not `Lifecycle` — drives plugin start and stop at
runtime (LOADED → STARTED and STARTED → STOPPED), sequenced immediately
around its existing calls to `Lifecycle.start()` and `Lifecycle.stop()`:
plugins start before Lifecycle reaches READY, and plugins stop (in
reverse discovery order) before Lifecycle reaches STOPPED.

The full construction and runtime sequence is recorded as the
authoritative contract in SPEC-060 §30a.

### Alternatives Considered

- **Lifecycle owns PluginLoader directly.** Inject `PluginLoader` into
  `Lifecycle`'s constructor and drive plugin start/stop from within
  `Lifecycle.start()`/`stop()`. Rejected: this would break `Lifecycle`'s
  already-merged, already-tested public interface from PR #7, couple a
  pure state machine to plugin failure handling, and would not actually
  resolve the inconsistency — it would require rewriting §7 and §8 to
  match §19 instead of the reverse, with no clear reason to prefer that
  direction.
- **A new dedicated runtime-orchestrator component**, separate from both
  `Bootstrap` and `Application`. Rejected as unnecessary: `Application`
  already exists specifically for this responsibility (§11 — "start
  platform / stop platform"), and introducing a new component to
  duplicate that role would violate the Engineering Handbook's guidance
  to prefer an existing module over a new one when one can reasonably
  own the responsibility.

### Rationale

- Preserves `Lifecycle` exactly as merged in PR #7: no regression risk to
  already-tested code, and no need to reopen a just-completed milestone.
- Matches what §7, §8, and 010_ARCHITECTURE.md already modeled
  independently of §19 — three sources agreeing against one outlier is
  strong evidence the outlier's wording was imprecise, not that the
  architecture was undecided.
- Keeps every component's reason to change singular, per the Engineering
  Handbook's "Small Components" principle: `Lifecycle` changes only if
  Platform state semantics change; `PluginLoader` changes only if plugin
  behavior changes; `Application` changes only if runtime orchestration
  changes.
- Allows plugin failures to be handled with Fail Fast semantics (§21,
  §26) without introducing `HealthStatus.FAILED`: a plugin `start()`
  failure simply prevents `Lifecycle.start()` from ever being called, so
  `HealthService` continues reporting an accurate `NOT_STARTED` rather
  than requiring a new persisted failure state.

### Consequences

- `Lifecycle` (`src/atlas/platform/lifecycle.py`) requires no changes for
  PR #8.
- `Application.start()`/`stop()` gain a second collaborator
  (`PluginLoader`) alongside `Lifecycle`, formalizing `Application` as
  the Platform's sole runtime orchestrator.
- `ApplicationContext` gains one field: `plugins: PluginLoader`.
- `Settings` gains one field: `plugins_package: str = "atlas.plugins"`.
- SPEC-060 §7, §8, §11, §12, §15, §16, §18, §19, §20, §21, §23, §25, §28,
  §30 are amended, and a new §30a is added, to make the specification
  internally consistent with this decision. See PR8_SPEC_FREEZE/MANIFEST.md
  for the itemized list.
- `HealthStatus.FAILED` remains defined but unreachable; it is not
  reintroduced as part of this decision.

---

# Future Decisions

Future architectural decisions should be recorded here before implementation whenever possible.

Examples include:

- Introducing a message broker
- Supporting distributed execution
- Changing persistence technology
- Adopting event sourcing
- Supporting multiple portfolios

---

# Decision Guidelines

Record a decision when it:

- Changes architecture
- Changes engineering standards
- Changes development workflow
- Introduces a major dependency
- Alters the domain language

Do not record:

- Bug fixes
- Refactoring
- Formatting
- Minor implementation details

---

# Relationship to Other Documents

This document complements the Blueprint.

| Document | Purpose |
|----------|---------|
| 000 Project Manifesto | Project vision |
| 010 Architecture | System structure |
| 020 Domain Model | Business language |
| 030 Product Roadmap | Product direction |
| 040 Engineering Handbook | Development standards |
| 050 Decision Log | Engineering decisions |

---

# Future Evolution

As the project grows, individual decisions may be extracted into dedicated Architecture Decision Records (ADR).

Example

```

docs/

adr/

ADR-0001-src-layout.md

ADR-0002-layered-architecture.md

ADR-0003-event-driven.md

```

This document should remain a concise index of important decisions.

---

# Conclusion

Good engineering decisions should never rely on memory.

Documenting architectural decisions preserves context, improves onboarding, and supports long-term maintainability.

Every significant decision should strengthen the platform rather than increase technical debt.

---

**End of Document**
