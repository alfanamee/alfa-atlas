# PR #8 — Specification Freeze Manifest

## Summary

- **PR number:** PR #8 (Specification Freeze — precedes Runtime Integration Implementation)
- **Short description:** Applies the architectural decisions agreed during the PR #8 Definition of Ready review to the Platform Specification and Decision Log. Resolves the Runtime Ownership inconsistency between §7/§8/§19, introduces the Runtime Wiring Contract (§30a), extends the Testing Strategy with a Runtime Integration section, updates Error Handling categories for plugin failure semantics, resolves the pre-existing §23 completeness gap (HealthService/ServiceRegistry/PluginLoader), and records the decision as D-009.
- **Completion status:** Specification-only. No source code, tests, or implementation are included or affected.

## File Inventory

**MODIFIED**

- `docs/specs/060_PLATFORM_CORE_SPECIFICATION.md` — version 0.2 → 0.3
- `docs/050_DECISION_LOG.md` — version 1.0 → 1.1

**NOT MODIFIED (reviewed for consistency, no change required)**

- `docs/000_PROJECT_MANIFESTO.md`
- `docs/010_ARCHITECTURE.md` — its "Runtime Lifecycle" diagram already models `Load Plugins` as a step before `Ready`, independent of `Lifecycle`'s internal state naming, so it was already consistent with the adopted decision. No edit needed.
- `docs/020_DOMAIN_MODEL.md`
- `docs/030_ROADMAP.md`
- `docs/040_ENGINEERING_HANDBOOK.md`

**NOT INCLUDED (out of scope for this freeze, per instructions)**

- `src/atlas/**` — no production source code changes
- `tests/**` — no test changes
- Any implementation of Runtime Integration itself

## Itemized Changes — `060_PLATFORM_CORE_SPECIFICATION.md`

| Section | Change | Rationale |
|---|---|---|
| Header | Version 0.2 → 0.3, Last Updated → 2026-07-22 | Reflects this amendment |
| §5 Platform Overview | Redrawn to show `Application` as runtime orchestrator and `Bootstrap` as construction-time orchestrator, with `PluginLoader`/`Lifecycle` as Bootstrap's siblings | Makes the ownership decision visible at the top of the document, not just buried in §30a |
| §6 Component Responsibilities | Reworded `Application`, `Bootstrap`, `Lifecycle`, `Plugin Loader` rows | Table previously implied `Lifecycle` "coordinates state" without excluding plugins, and didn't distinguish Bootstrap's construction-time role from Application's runtime role |
| §7 Startup Sequence | Flowchart expanded to show `Bootstrap.run()` vs `Application.start()` phases explicitly, including discover/load/start-plugins steps | Previous diagram's single "Load Plugins" box was the direct source of the §7-vs-§19 ambiguity |
| §8 Shutdown Sequence | Flowchart annotated with `Application.stop()` ownership and reverse-discovery-order note | Same reason as §7; also documents why "Stop Plugins" precedes "Stop Lifecycle" rather than following naive LIFO |
| §9 Platform States | Added one sentence: this state machine belongs to Lifecycle alone | Directly closes the §19 ambiguity at the point the diagram is defined |
| §11 Application | Responsibilities list expanded to include starting/stopping plugins; Public Interface gained `is_running` (already implemented in PR #7 code but missing from this table) | Application is now explicitly the runtime orchestrator for both Lifecycle and PluginLoader |
| §12 Application Context | Added `plugins: PluginLoader` to Responsibilities and Public Interface | Required by the Runtime Wiring Contract |
| §15 Bootstrap | Bootstrap Sequence and Bootstrap Responsibilities updated to include Plugin Loader construction, discovery, and load; explicit "Bootstrap shall not start plugins" added | Bootstrap is now explicitly construction-time-only |
| §16 Dependency Rules | Added allowed edges `Bootstrap → PluginLoader`, `Application → PluginLoader`, `Bootstrap → Lifecycle`; added forbidden edge `Lifecycle → PluginLoader` | Makes the ownership decision enforceable as an explicit rule, not just prose |
| §18 Plugin System | Plugin Lifecycle and Plugin Loading Order sections annotated with which component (Bootstrap vs Application) drives which transition | Removes the "future Runtime Integration work" placeholder language now that the work is specified |
| §19 Lifecycle Management | Removed "coordinate plugins" from Responsibilities; added explicit "Lifecycle shall not own or reference the Plugin Loader"; added a note superseding the earlier draft and referencing D-009 | This is the core fix for the identified inconsistency |
| §20 Health Monitoring | Added note explaining why `HealthStatus.FAILED` remains unreachable, cross-referencing §21 | Answers the DoR's failure-semantics question directly at the point FAILED is defined |
| §21 Error Handling | Categories table updated: "plugin load failure" moved Recoverable → Fatal; "missing optional plugin" narrowed to mean absence from discovery only; added new "Startup Abort Rules" subsection | Resolves the DoR's flagged ambiguity between Fail Fast (§26) and the previous "plugin load failure is recoverable" classification |
| §23 Public Interfaces | Added `PluginLoader` subsection (previously entirely absent); added `Service Registry` subsection; updated `ApplicationContext` stub to include `plugins`; removed the stale "recorded follow-up, not part of this revision" note about the HealthService/ServiceRegistry gap | Resolves the pre-existing completeness gap noted in the PR #7 manifest, batched with this revision as planned |
| §24 Directory Layout | Added `tests/test_runtime_integration.py` to the expected test file list | Matches new §25 subsection |
| §25 Testing Strategy | Added full "Runtime Integration" subsection | Directly fulfils the DoR's testing-requirements gap |
| §28 Acceptance Criteria | Startup transcript updated to show discover/load/start-plugins as distinct checkmarked steps; Shutdown criteria updated to state plugins stop before Lifecycle stops | Keeps the acceptance criteria consistent with §7/§8/§30a |
| §30 Implementation Order | Added one sentence confirming PR #8's scope is now fully defined by §30a and §25 | Explicit signal that no open questions remain |
| **New §30a Runtime Wiring Contract** | New section: ownership diagram, construction sequence, runtime start sequence, runtime stop sequence, ApplicationContext additions, configuration additions, dependency-rule summary | This is the single authoritative implementation contract requested by the DoR; consolidates what would otherwise be scattered across §7, §8, §11, §12, §15, §16, §18 |
| §31 Definition of Done | Updated bullet list to reference plugin start/stop and Runtime Integration tests explicitly | Keeps Definition of Done consistent with the new §30a |

## Itemized Changes — `050_DECISION_LOG.md`

| Section | Change | Rationale |
|---|---|---|
| Header | Version 1.0 → 1.1, Last Updated → 2026-07-22 | Reflects the new entry |
| Decision Register | Added **D-009: Runtime Integration Ownership: Bootstrap and Application Orchestrate, Lifecycle Stays Pure**, with Context, Decision, Alternatives Considered, Rationale, and Consequences | Records the architectural decision permanently, per the Handbook's Decision Log guidelines ("record a decision when it changes architecture") |

## Internal Consistency Review

The following cross-document checks were performed before finalizing this freeze:

| Check | Result |
|---|---|
| §7 Startup Sequence vs §19 Lifecycle Responsibilities | **Resolved.** §19 no longer claims plugin coordination; §7 now shows the Bootstrap/Application phase split explicitly. |
| §8 Shutdown Sequence vs §19 Lifecycle Responsibilities | **Resolved.** Same fix; §8 additionally annotated to explain the plugins-before-lifecycle ordering, which was correct in the original spec but previously unexplained. |
| §19 (Lifecycle) vs `010_ARCHITECTURE.md` Runtime Lifecycle diagram | **Confirmed consistent**, no change needed — the architecture diagram already modeled plugin loading outside Lifecycle's concern. |
| §16 Dependency Rules vs §19 Lifecycle Responsibilities | **Resolved.** §16 now explicitly forbids `Lifecycle → PluginLoader` and explicitly allows `Bootstrap → PluginLoader` and `Application → PluginLoader`, matching §19's amended text. |
| §12 ApplicationContext vs §23 Public Interfaces | **Resolved.** Both now list `plugins: PluginLoader` identically. |
| §18 Plugin Lifecycle vs §30a Runtime Wiring Contract | **Confirmed consistent.** §18's DISCOVERED→LOADED→STARTED→STOPPED states map onto §30a's Bootstrap (discover/load) and Application (start/stop) phases with no gaps or overlaps. |
| §21 Error Handling vs §26 Fail Fast | **Resolved.** "Plugin load failure" reclassified from Recoverable to Fatal, removing the prior tension with Fail Fast. |
| §20 HealthStatus.FAILED vs §21 Startup Abort Rules | **Resolved, deliberately left unreachable.** §21's new Startup Abort Rules explain why a plugin failure surfaces as a propagated exception rather than a persisted `FAILED` status, so no contradiction remains between "FAILED is defined" and "FAILED is never set." |
| §23 Public Interfaces vs implemented code (`ApplicationContext`, `Lifecycle`) | **Resolved.** The stale "recorded follow-up" note about HealthService/ServiceRegistry is removed; both now have subsections. `PluginLoader` added for the first time, matching its new role in `ApplicationContext`. |
| §25 Testing Strategy vs §30a Runtime Wiring Contract | **Confirmed consistent.** Every ordering and failure-propagation rule stated in §30a has a corresponding verification bullet in the new §25 Runtime Integration subsection. |
| §30 Implementation Order vs §30a | **Confirmed consistent.** §30's PR #8 scope line now points to §30a as its definition. |

No unresolved contradictions remain between Architecture, Platform Specification, Decision Log, Startup Sequence, Shutdown Sequence, Lifecycle, Plugin System, Dependency Rules, or Testing Strategy.

## Validation Note

This is a documentation-only deliverable. No `ruff`, `mypy`, or `pytest` commands apply, since no source code or tests were changed. The next milestone (PR #8 — Runtime Integration Implementation) should validate the amended specification against those tools once code is written to match §30a.

## Completion Statement

Per the Specification Freeze objective: Runtime Integration Implementation can begin immediately after this archive is merged, with no unresolved architectural decisions. §30a is the single source of truth for construction order, runtime start/stop order, `ApplicationContext` shape, configuration additions, and dependency rules. §25's Runtime Integration subsection defines the acceptance tests for that implementation. §21 defines fatal vs. recoverable plugin failure handling without introducing `HealthStatus.FAILED`. D-009 records why.
