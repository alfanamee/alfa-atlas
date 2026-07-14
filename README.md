# ALFA ATLAS

A production-grade algorithmic trading research and execution platform.

> See [`docs/00_PROJECT_MANIFESTO.md`](docs/00_PROJECT_MANIFESTO.md) for the engineering
> philosophy governing this project.

## Status

**Release 0.1 — Project Foundation**

This release establishes the clean project skeleton only. No trading, research, or AI
functionality is implemented yet.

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

Expected output:

```
ALFA ATLAS
Release 0.1
Application Started
```

## Project Layout

```
src/
    atlas/
        __init__.py     # package metadata
        __main__.py      # enables `python -m atlas`
        main.py          # application entry point
tests/                   # test suite
configs/                 # runtime/environment configuration (future)
scripts/                 # developer/operational scripts (future)
```

## Development

```bash
# Run tests
uv run pytest
```

## License

MIT — see [LICENSE](LICENSE).
