#Requires -Version 5.1
<#
.SYNOPSIS
    Bootstraps the ALFA ATLAS local development environment.

.DESCRIPTION
    Thin wrapper around `uv sync`. Kept as a dedicated script (rather than
    asking every contributor to remember the raw command) so environment
    setup stays a single, documented entry point per
    docs/040_ENGINEERING_HANDBOOK.md — Repository Structure / scripts.

.EXAMPLE
    ./scripts/setup.ps1
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv is not installed or not on PATH. See https://docs.astral.sh/uv/"
    exit 1
}

Write-Host "==> Syncing dependencies (uv sync)" -ForegroundColor Cyan
uv sync
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==> Installing pre-commit hooks" -ForegroundColor Cyan
uv run pre-commit install
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==> Setup complete" -ForegroundColor Green
