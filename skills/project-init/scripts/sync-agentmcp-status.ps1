#!/usr/bin/env pwsh
$ErrorActionPreference = 'Stop'
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine('[ERROR] Node.js (18+) is required to run sync-agentmcp-status.mjs')
    exit 1
}
$scriptPath = Join-Path $PSScriptRoot 'sync-agentmcp-status.mjs'
& node $scriptPath @args
exit $LASTEXITCODE