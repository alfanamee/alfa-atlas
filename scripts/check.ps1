#Requires -Version 5.1
<#
.SYNOPSIS
    Runs the full ALFA ATLAS validation suite: lint, format check, type
    check, and tests.

.DESCRIPTION
    Mirrors the checks enforced in .github/workflows/ci.yml, so
    contributors can reproduce a CI failure locally with one command.
    Stops at the first failing step and forwards its exit code.

.EXAMPLE
    ./scripts/check.ps1
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

function Invoke-Step {
    param(
        [string]$Name,
        [string[]]$Command
    )

    Write-Host "==> $Name" -ForegroundColor Cyan
    & $Command[0] $Command[1..($Command.Length - 1)]

    if ($LASTEXITCODE -ne 0) {
        Write-Error "$Name failed (exit code $LASTEXITCODE)"
        exit $LASTEXITCODE
    }
}

Invoke-Step -Name "Ruff check"        -Command @("uv", "run", "ruff", "check")
Invoke-Step -Name "Ruff format check" -Command @("uv", "run", "ruff", "format", "--check")
Invoke-Step -Name "Mypy"              -Command @("uv", "run", "mypy", "src")
Invoke-Step -Name "Pytest"            -Command @("uv", "run", "pytest")

Write-Host "==> All checks passed" -ForegroundColor Green
