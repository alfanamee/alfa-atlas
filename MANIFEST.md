# PR #8B — Runtime Integration Implementation Manifest

## Summary

- **PR number:** PR #8B (Runtime Integration Implementation)
- **Short description:** Implements Runtime Integration exactly as defined by `docs/specs/060_PLATFORM_CORE_SPECIFICATION.md` §30a (Runtime Wiring Contract) and ADR D-009. `Bootstrap` now constructs a `PluginLoader` and drives plugin discovery and load (DISCOVERED → LOADED) as part of one-time construction. `Application` now drives plugin start and stop (LOADED → STARTED → STOPPED) around its existing `Lifecycle.start()`/`stop()` calls. `Lifecycle` itself is untouched — it still takes no dependency on `PluginLoader`, per the frozen architecture.
- **Completion status:** Complete. All required behavior, error handling, and tests implemented per the frozen specification. No architectural decisions were introduced; none were needed.
- **Inconsistencies found:** None that blocked implementation. One pre-existing, out-of-scope observation is noted at the end of this manifest.

## File Inventory

**MODIFIED**

- `src/atlas/infrastructure/config.py` — `Settings` gains `plugins_package: str = "atlas.plugins"`
- `src/atlas/platform/context.py` — `ApplicationContext` gains `plugins: PluginLoader`
- `src/atlas/platform/bootstrap.py` — constructs `PluginLoader`; discovers and loads plugins during construction
- `src/atlas/platform/application.py` — `start()`/`stop()` now drive `PluginLoader` around `Lifecycle`
- `src/atlas/platform/__init__.py` — docstring updated; no longer describes Runtime Integration as pending future work
- `.env.example` — documents the new `ATLAS_PLUGINS_PACKAGE` variable
- `tests/test_context.py` — `_build_context()` helper updated to include `plugins`
- `tests/test_platform_application.py` — `_build_context()` helper updated to include `plugins`
- `tests/test_bootstrap.py` — added Plugin Loader construction/discovery/configuration/failure coverage
- `tests/test_config.py` — added `plugins_package` default/override coverage

**NEW**

- `tests/test_runtime_integration.py` — full end-to-end Runtime Integration suite (see Testing below)

**NOT MODIFIED**

- `src/atlas/platform/lifecycle.py` — unchanged, as required: no dependency on `PluginLoader` was added
- `src/atlas/platform/plugins.py` — unchanged: `PluginLoader` needed no changes to be driven by `Bootstrap`/`Application`
- `src/atlas/platform/interfaces.py`, `container.py`, `registry.py`, `errors.py`, `health.py` — unchanged
- `tests/test_plugins.py`, `test_container.py`, `test_registry.py`, `test_lifecycle.py`, `test_health.py`, `test_application.py` — unchanged; all continue to pass

## Behavior Implemented (per §30a)

**Construction (`Bootstrap.run()`)**

1. Load `Settings`, configure logging, create `ServiceRegistry`/`ServiceContainer` (unchanged)
2. Register core services: `Settings`, logger, `Lifecycle`, `HealthService` (unchanged)
3. Construct `PluginLoader(container, registry, logger, package_name=settings.plugins_package)`
4. `PluginLoader.discover()`, then `PluginLoader.load(name)` for each discovered plugin, in discovery order
5. Construct `ApplicationContext`, now including `plugins`
6. Return the unstarted `Application`

Steps 3–4 run inside `Bootstrap.run()`'s existing `try`/`except Exception` block — no new exception handling was added, since a discovery or load failure was already guaranteed to surface as `BootstrapError` by the pre-existing catch-all.

**Runtime start (`Application.start()`)**

1. No-op if already running (unchanged)
2. Start every discovered plugin, in discovery order (`PluginLoader.start(name)`)
3. Log startup banner (unchanged)
4. `Lifecycle.start()`

If step 2 raises, step 4 is never reached — `PluginError` propagates unwrapped to the caller, and `Lifecycle.state` stays `CREATED`.

**Runtime stop (`Application.stop()`)**

1. No-op if not running (unchanged)
2. Stop every discovered plugin, in **reverse** discovery order (`PluginLoader.stop(name)`)
3. `Lifecycle.stop()`
4. Log "Platform stopped" (unchanged)

## Error Handling (per §21)

- No new exception type was introduced. `PluginError` (already `PlatformError`) covers both load-time and runtime plugin failures, exactly as specified.
- Plugin discovery/load failures during `Bootstrap.run()` are wrapped as `BootstrapError` by the existing catch-all — confirmed by `test_bootstrap_wraps_plugin_discovery_failure_as_bootstrap_error` and `test_bootstrap_wraps_plugin_load_contract_violation_as_bootstrap_error`.
- Plugin `start()` failures during `Application.start()` propagate `PluginError` unwrapped, and leave `Lifecycle.state` at `CREATED` / `HealthService.status()` at `NOT_STARTED` — confirmed by `test_plugin_start_failure_propagates_and_lifecycle_never_starts`.
- `HealthStatus.FAILED` was **not** introduced. Nothing in this implementation required it: a start failure is observable directly as a raised exception at the call site, and `NOT_STARTED` remains an accurate description of `Lifecycle` never having left `CREATED`.

## Testing

`tests/test_runtime_integration.py` exercises `Bootstrap.run()` and `Application.start()`/`stop()` together against plugin packages synthesized on disk for each test (via `Settings.plugins_package` pointing at a temporary root), mirroring the approach `test_plugins.py` already used for `PluginLoader` in isolation. Coverage, matching the required list:

| Requirement | Test(s) |
|---|---|
| Bootstrap.run() | `test_bootstrap_discovers_and_loads_plugins`, `test_bootstrap_never_starts_plugins`, `test_bootstrap_succeeds_with_zero_plugins` |
| Plugin discovery | `test_bootstrap_discovers_and_loads_plugins`, `test_bootstrap_wraps_plugin_discovery_failure_as_bootstrap_error` |
| Plugin loading | `test_bootstrap_discovers_and_loads_plugins`, `test_bootstrap_wraps_plugin_load_contract_violation_as_bootstrap_error` |
| Plugin startup | `test_start_transitions_plugins_to_started` |
| Lifecycle transition | `test_start_reaches_lifecycle_ready_only_after_plugins_are_started`, `test_health_is_ready_only_after_start` |
| Graceful shutdown | `test_stop_transitions_plugins_to_stopped_in_reverse_discovery_order`, `test_full_start_stop_cycle_with_multiple_plugins` |
| Failure propagation | `test_plugin_start_failure_propagates_and_lifecycle_never_starts`, `test_plugin_start_failure_does_not_start_lifecycle_even_with_other_plugins` |
| Startup ordering | `test_start_reaches_lifecycle_ready_only_after_plugins_are_started` (plugin starts strictly precede `lifecycle:start` in a shared call-order log) |
| Shutdown ordering | `test_stop_transitions_plugins_to_stopped_in_reverse_discovery_order` (reverse-order plugin stops strictly precede `lifecycle:stop`) |
| Idempotency | `test_start_twice_does_not_start_plugins_twice`, `test_stop_twice_does_not_stop_plugins_twice`, `test_stop_before_start_does_not_touch_plugins` |

`tests/test_bootstrap.py` and `tests/test_config.py` gained additional narrower unit-level coverage of the same construction-time behavior (Plugin Loader presence on the context, `plugins_package` being passed through, zero-plugin default) alongside the full integration suite.

## Validation

Executed against a full reconstruction of the repository in an isolated sandbox (Python 3.12.3), assembled from every source and test file visible in project knowledge, since this session does not have direct access to the actual repository. This mirrors the same caveat the PR #7 manifest carried.

| Command | Result |
|---|---|
| `ruff check .` (on modified/new files) | Passed — `All checks passed!` |
| `ruff format --check .` (on modified/new files) | Passed — all 9 modified/new files already formatted |
| `mypy --strict src` | Passed — `Success: no issues found in 21 source files` |
| `pytest` (full suite, 141 tests) | Passed — `141 passed`; 100% line/branch coverage on every file in the Modified/New inventory above (`context.py`, `bootstrap.py`, `application.py` each report 100%) |

**Note on provenance:** as with PR #7, these results come from a reconstructed sandbox, not the live repository. Please re-run the four `uv run` commands from the task against the real repository as the authoritative check before merging. Three files *not* included in this deliverable (`container.py`, `lifecycle.py`, `plugins.py` — all unmodified) showed cosmetic `ruff format` differences in the sandbox reconstruction traceable to a line-length setting in this session's approximated `pyproject.toml`, not to any change in those files; they are unmodified and excluded from this archive, so this has no bearing on the actual repository's formatting state.

## Observation (not fixed, out of scope)

While reconstructing the repository for validation, `src/atlas/main.py` was found to still construct and start the legacy `atlas.application.application.Application` (the pre-Platform-Core bootstrap from milestone M0/M1), not `atlas.platform.bootstrap.Bootstrap` / `atlas.platform.application.Application`. The two `Application` classes are unrelated, and the process entry point (`python -m atlas` / the `atlas` console script) does not currently exercise Runtime Integration, Lifecycle, Health, or Plugin Loading at all. This predates PR #8 and is not something Runtime Integration introduced or was asked to fix — the task scope is Bootstrap/Application within `atlas.platform` only, and `main.py` is not named in §30a or the required behavior list. Reported here rather than silently fixed, per the instruction to report specification/implementation inconsistencies rather than invent solutions. Wiring `main.py` to the Platform Core looks like it belongs to a future, separately-approved milestone.
