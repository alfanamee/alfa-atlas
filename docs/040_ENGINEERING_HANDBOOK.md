# 040 — Engineering Handbook

**Version:** 1.0

**Status:** Active

**Owner:** Engineering

**Last Updated:** 2026-07-15

---

# Purpose

This handbook defines the engineering standards and development workflow of ALFA ATLAS.

Its purpose is to ensure consistency, maintainability, and long-term quality across the project.

Every contributor—including AI assistants—must follow the standards defined in this document.

When implementation conflicts with this handbook, the implementation should be reviewed before being merged.

---

# Engineering Philosophy

Engineering decisions should prioritize long-term maintainability over short-term convenience.

The following principles guide every implementation.

- Readability over cleverness
- Explicit over implicit
- Simplicity over complexity
- Composition over inheritance
- Interfaces over implementations
- Automation over manual processes
- Consistency over personal preference

Software is expected to evolve.

The code should be written for future maintainers rather than today's author.

---

# Repository Structure

The repository follows a predictable layout.

```
docs/
configs/
scripts/
src/
tests/
```

Responsibilities

| Directory | Responsibility |
|-----------|----------------|
| docs | Architecture and project documentation |
| configs | Configuration files |
| scripts | Development and automation scripts |
| src | Application source code |
| tests | Automated tests |

Avoid creating generic folders such as

- utils
- helpers
- misc
- common

unless a clear architectural reason exists.

---

# Branch Strategy

Development follows a feature branch workflow.

```
main
        │
        ▼
feature/<name>
        │
        ▼
Pull Request
        │
        ▼
Review
        │
        ▼
Merge
```

Rules

- Never develop directly on `main`.
- One feature per branch.
- Keep Pull Requests focused and small.
- Merge only after review.

---

# Commit Convention

The project follows Conventional Commits.

Examples

```
feat:
fix:
docs:
test:
refactor:
build:
ci:
chore:
```

Examples

```
feat(runtime): add service registry

fix(portfolio): correct unrealized pnl calculation

docs(architecture): update dependency rules

test(strategy): add signal generation tests
```

Commit messages should describe **why** the change exists, not only **what** changed.

---

# Pull Request Workflow

Every feature follows the same workflow.

```
Create Branch

↓

Implement

↓

Run Tests

↓

Update Documentation

↓

Create Pull Request

↓

Review

↓

Merge
```

Each Pull Request should address a single concern.

Large Pull Requests should be divided into smaller ones.

---

# Code Review Standards

Code review is not only about correctness.

Every review should evaluate:

- Architecture
- Domain consistency
- Maintainability
- Readability
- Test coverage
- Documentation

Reviewers should prioritize architectural quality over formatting.

Formatting issues can be automated.

Architectural mistakes cannot.

---

# Testing Philosophy

Testing is part of implementation.

Every feature should include appropriate automated tests.

Testing hierarchy

```
Unit Tests

↓

Integration Tests

↓

End-to-End Tests
```

Business logic should be testable without:

- Internet access
- Exchange connections
- Databases
- External services

A feature without tests is considered incomplete unless explicitly justified.

---

# Documentation Standards

Documentation evolves with the codebase.

The following documents should be updated whenever applicable.

| Document | Update When |
|----------|-------------|
| 010 Architecture | Architectural boundaries change |
| 020 Domain Model | Business concepts change |
| 030 Roadmap | Product direction changes |
| 040 Engineering Handbook | Development process changes |
| 050 Decision Log | Significant engineering decisions are made |

Documentation is part of the product.

---

# Dependency Management

Every dependency introduces long-term maintenance cost.

Before adding a dependency, consider:

- Can the standard library solve the problem?
- Is the dependency actively maintained?
- Is the dependency widely adopted?
- Does it align with project architecture?

Avoid introducing dependencies for minor convenience.

---

# AI Collaboration

AI is an engineering assistant.

AI may:

- Generate implementation
- Generate tests
- Improve documentation
- Suggest refactoring
- Explain existing code

AI must not:

- Redesign architecture without approval
- Change the domain language
- Modify the roadmap
- Introduce undocumented design decisions
- Merge code without human review

Human engineers remain responsible for all architectural and business decisions.

---

# Engineering Decision Rules

Before creating a new module, ask:

- Can an existing module own this responsibility?
- Does this increase coupling?
- Does this violate architectural boundaries?

Before introducing a new dependency, ask:

- Is the standard library sufficient?
- Is the dependency justified?
- Will it increase maintenance cost?

Before changing the domain model, ask:

- Does 020_DOMAIN_MODEL.md require an update?

Before changing architecture, ask:

- Does 010_ARCHITECTURE.md require an update?

---

# Definition of Done

A feature is complete only when:

- Architecture remains valid.
- Domain boundaries remain respected.
- Tests pass.
- Documentation is updated.
- Pull Request has been reviewed.
- No unnecessary dependencies were introduced.
- No unfinished TODOs remain.

Completion means the feature is ready to be maintained—not only executed.

---

# Engineering Principles

The project values long-term engineering quality.

Prefer:

- Small modules
- Clear interfaces
- Predictable behavior
- Deterministic tests
- Explicit dependencies

Avoid:

- Hidden side effects
- Circular dependencies
- Global mutable state
- Premature optimization
- Unnecessary abstractions

Every implementation should improve the platform rather than increase technical debt.

---

# Continuous Improvement

Engineering standards are expected to evolve.

Changes to this handbook should occur only when:

- Better engineering practices are identified.
- The architecture evolves.
- Development workflow improves.
- New project requirements emerge.

The handbook should remain stable while adapting thoughtfully to the project's growth.

---

# Conclusion

Engineering quality is not measured by the amount of code written.

It is measured by how easily the platform can evolve, be understood, and be maintained.

Every contributor is responsible for preserving the long-term quality of ALFA ATLAS.

---

**End of Document**