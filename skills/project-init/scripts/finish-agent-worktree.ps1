#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [string]$CommitMessage = '',
    [switch]$Help
)

$ErrorActionPreference = 'Stop'

function Show-Usage {
    Write-Output 'Usage: finish-agent-worktree.ps1 -CommitMessage "message"'
}

if ($Help) { Show-Usage; exit 0 }

if ([string]::IsNullOrWhiteSpace($CommitMessage)) {
    [Console]::Error.WriteLine('-CommitMessage is required.')
    Show-Usage
    exit 2
}

function Resolve-FullPath {
    param([string]$Path)
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full.Length -gt 3) { $full = $full.TrimEnd('\', '/') }
    return $full
}

$output = & git rev-parse --show-toplevel 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($output | Out-String))) {
    [Console]::Error.WriteLine('Current directory is not a Git repository.')
    exit 1
}
$repoRoot = Resolve-FullPath (($output | Out-String).Trim())

$worktreeList = & git -C $repoRoot worktree list --porcelain
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine('Failed to list Git worktrees.')
    exit 1
}
$mainLine = $worktreeList | Where-Object { $_ -like 'worktree *' } | Select-Object -First 1
if (-not $mainLine) {
    [Console]::Error.WriteLine('Failed to locate the main worktree.')
    exit 1
}
$mainWorktree = Resolve-FullPath ($mainLine.Substring('worktree '.Length))

$comparison = if ($IsWindows -or $env:OS -eq 'Windows_NT') { [System.StringComparison]::OrdinalIgnoreCase } else { [System.StringComparison]::Ordinal }
if ([string]::Equals($repoRoot, $mainWorktree, $comparison)) {
    [Console]::Error.WriteLine('Refusing to commit in the main worktree. Create an isolated worktree first.')
    exit 1
}

Write-Output 'Staging every change in the current isolated worktree...'
& git -C $repoRoot add -A
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& git -C $repoRoot diff --cached --check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$staged = & git -C $repoRoot diff --cached --name-only
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
$stagedFiles = @($staged | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
if ($stagedFiles.Count -eq 0) {
    [Console]::Error.WriteLine('There are no changes to commit.')
    exit 1
}

Write-Output 'Files included in this complete commit:'
$stagedFiles | ForEach-Object { Write-Output $_ }

& git -C $repoRoot commit -m $CommitMessage
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$commit = (& git -C $repoRoot rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$status = & git -C $repoRoot status --porcelain
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if ($status) {
    [Console]::Error.WriteLine('Worktree is still dirty after commit.')
    exit 1
}

Write-Output "Complete commit created: $commit"
Write-Output 'Run verify-committed.ps1 (or verify-committed.sh on Linux/macOS) against this commit before reporting completion.'