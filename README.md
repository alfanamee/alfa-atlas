# ALFA ATLAS

A production-grade algorithmic trading research and execution platform.

> See [`docs/000_PROJECT_MANIFESTO.md`](docs/000_PROJECT_MANIFESTO.md) for the engineering
> philosophy governing this project.

## Status

**Release 0.2 — Application Bootstrap Framework**

This release introduces application lifecycle, configuration, and structured logging.
It is still not about trading — no exchange, strategy, or AI functionality is
implemented yet.

## Requirements

- Python 3.14
- [uv](https://docs.astral.sh/uv/)

## Getting Started

```bash
# Install dependencies and create the local environment
uv sync

# Run the application
uv run atlas
```

Expected output (written as a single structured log line to stderr):

```
... | INFO     | atlas.application.application:start - ALFA ATLAS v0.2.0 [development]
```

## Configuration

Settings are centralized in `atlas.infrastructure.config.Settings` (Pydantic Settings)
and may be overridden via `ATLAS_`-prefixed environment variables or a `.env` file
(see [`.env.example`](.env.example)). `get_settings()` is cached with `functools.lru_cache`
so configuration is loaded and validated once per process:

| Variable            | Default      | Description                                                  |
|----------------------|--------------|----------------------------------------------------------------|
| `ATLAS_APP_NAME`      | `ALFA ATLAS` | Application display name                                       |
| `ATLAS_VERSION`       | `0.2.0`      | Application version string                                     |
| `ATLAS_ENVIRONMENT`   | `development`| One of `development`, `testing`, `paper`, `production`         |

The logging level is derived from `ATLAS_ENVIRONMENT`: `development` enables `DEBUG`
logging; `testing`, `paper`, and `production` use `INFO`.

## Project Layout

```
src/
    atlas/
        __init__.py                     # package metadata
        __main__.py                     # enables `python -m atlas`
        main.py                         # thin entry point: build + start Application
        application/
            __init__.py
            application.py               # Application: composes config, logging, lifecycle
            lifecycle.py                 # Lifecycle: startup/shutdown state machine + hooks
        infrastructure/
            __init__.py
            config.py                    # Settings (Pydantic Settings)
            logging.py                   # Loguru sink configuration
tests/                   # test suite
configs/                 # runtime/environment configuration (future)
scripts/                 # developer/operational scripts (future)
```

## Development

```bash
# Install dependencies + git hooks
uv sync
uv run pre-commit install

# Lint, format check, type check, and test — mirrors CI
uv run ruff check
uv run ruff format --check
uv run mypy src
uv run pytest
```

On Windows, the same checks are available as PowerShell helpers under `scripts/`:

| Script | Purpose |
|--------|---------|
| `scripts/setup.ps1` | `uv sync` + install pre-commit hooks |
| `scripts/check.ps1` | Run lint, format check, type check, and tests (mirrors CI) |
| `scripts/format.ps1` | Auto-fix lint issues and apply formatting |

Test coverage is collected automatically (`pytest-cov`, configured in `pyproject.toml`) and
printed as part of `uv run pytest`.

CI (`.github/workflows/ci.yml`) runs the same four checks on every push and Pull Request to
`main`.

## License

MIT — see [LICENSE](LICENSE).
