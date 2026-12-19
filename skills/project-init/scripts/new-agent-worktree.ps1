#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [string]$TaskName = '',
    [string]$AgentName = '',
    [string]$BaseRef = 'HEAD',
    [string]$WorktreeRoot = '',
    [switch]$Help
)

$ErrorActionPreference = 'Stop'

function Show-Usage {
    Write-Output 'Usage: new-agent-worktree.ps1 -TaskName NAME -AgentName NAME [-BaseRef REF] [-WorktreeRoot PATH]'
}

if ($Help) { Show-Usage; exit 0 }

if ([string]::IsNullOrWhiteSpace($TaskName) -or [string]::IsNullOrWhiteSpace($AgentName)) {
    [Console]::Error.WriteLine('-TaskName and -AgentName are required.')
    Show-Usage
    exit 2
}

function Resolve-FullPath {
    param([string]$Path)
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full.Length -gt 3) { $full = $full.TrimEnd('\', '/') }
    return $full
}

function Get-SafeName {
    param([string]$Value)
    $safe = [regex]::Replace($Value, '[^A-Za-z0-9_.-]', '-')
    $safe = $safe.Trim('-')
    if ([string]::IsNullOrEmpty($safe)) {
        [Console]::Error.WriteLine("Name contains no usable characters: $Value")
        exit 2
    }
    return $safe
}

$output = & git rev-parse --show-toplevel 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($output | Out-String))) {
    [Console]::Error.WriteLine('Current directory is not a Git repository.')
    exit 1
}
$repoRoot = Resolve-FullPath (($output | Out-String).Trim())
$projectName = Split-Path -Leaf $repoRoot
$safeTask = Get-SafeName $TaskName
$safeAgent = Get-SafeName $AgentName

$baseOutput = & git -C $repoRoot rev-parse --verify "${BaseRef}^{commit}" 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($baseOutput | Out-String))) {
    [Console]::Error.WriteLine("Base ref is not a valid commit: $BaseRef")
    exit 1
}
$baseCommit = ($baseOutput | Out-String).Trim()

if ([string]::IsNullOrWhiteSpace($WorktreeRoot)) {
    $WorktreeRoot = Join-Path (Split-Path -Parent $repoRoot) "$projectName.agent-worktrees"
}
New-Item -ItemType Directory -Force -Path $WorktreeRoot | Out-Null
$WorktreeRoot = Resolve-FullPath $WorktreeRoot

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$branch = "agent/$safeAgent/$safeTask-$stamp"
$worktreePath = Join-Path $WorktreeRoot "$safeTask-$safeAgent-$stamp"
if (Test-Path -LiteralPath $worktreePath) {
    [Console]::Error.WriteLine("Worktree already exists: $worktreePath")
    exit 1
}

& git -C $repoRoot worktree add -b $branch $worktreePath $baseCommit
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Output 'Created isolated Agent worktree:'
Write-Output "  Path: $worktreePath"
Write-Output "  Branch: $branch"
Write-Output "  Base: $baseCommit"
Write-Output 'Only edit files inside this path. Run finish-agent-worktree.ps1 when done.'