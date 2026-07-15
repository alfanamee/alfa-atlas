#Requires -Version 5.1
<#
.SYNOPSIS
    Auto-fixes lint and formatting issues where possible.

.DESCRIPTION
    Runs `ruff check --fix` followed by `ruff format`. Does not touch
    type checking or tests — those are verification steps, not
    auto-fixable, and remain the responsibility of check.ps1.

.EXAMPLE
    ./scripts/format.ps1
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

Write-Host "==> Ruff check --fix" -ForegroundColor Cyan
uv run ruff check --fix
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==> Ruff format" -ForegroundColor Cyan
uv run ruff format
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "==> Done" -ForegroundColor Green
