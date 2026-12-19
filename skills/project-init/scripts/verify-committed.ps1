#!/usr/bin/env pwsh
[CmdletBinding(PositionalBinding = $false)]
param(
    [string]$Commit = 'HEAD',
    [string[]]$SetupCommand = @(),
    [string[]]$VerificationCommand = @(),
    [Parameter(ValueFromRemainingArguments = $true, Position = 0)][string[]]$AdditionalVerificationCommand = @(),
    [switch]$Help
)

$ErrorActionPreference = 'Stop'

function Show-Usage {
    Write-Output 'Usage: verify-committed.ps1 [-Commit REF] [-SetupCommand CMD] -VerificationCommand CMD [CMD ...]'
}

if ($Help) { Show-Usage; exit 0 }

$VerificationCommand = @($VerificationCommand) + @($AdditionalVerificationCommand)
if ($VerificationCommand.Count -eq 0) {
    [Console]::Error.WriteLine('-VerificationCommand is required.')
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

$commitOutput = & git -C $repoRoot rev-parse --verify "${Commit}^{commit}" 2>$null
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($commitOutput | Out-String))) {
    [Console]::Error.WriteLine("Target is not a valid commit: $Commit")
    exit 1
}
$commitHash = ($commitOutput | Out-String).Trim()

$tempRoot = Resolve-FullPath ([System.IO.Path]::GetTempPath())
$verificationPath = Join-Path $tempRoot ("project-init-verify-" + [Guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $verificationPath) {
    [Console]::Error.WriteLine("Temporary verification path already exists: $verificationPath")
    exit 1
}

$script:worktreeAdded = $false
function Remove-VerificationWorktree {
    if ($script:worktreeAdded) {
        & git -C $repoRoot worktree remove --force $verificationPath *> $null
        if (Test-Path -LiteralPath $verificationPath) {
            try {
                Remove-Item -LiteralPath $verificationPath -Recurse -Force -ErrorAction Stop
            } catch {
                [Console]::Error.WriteLine("Warning: remove this temporary worktree manually: $verificationPath")
            }
        }
        & git -C $repoRoot worktree prune *> $null
    } elseif (Test-Path -LiteralPath $verificationPath) {
        try { Remove-Item -LiteralPath $verificationPath -Recurse -Force -ErrorAction Stop } catch { }
    }
}

$exitCode = 0
try {
    & git -C $repoRoot worktree add --detach $verificationPath $commitHash
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create clean verification worktree.' }
    $script:worktreeAdded = $true
    Write-Output "Created clean verification worktree for commit ${commitHash}: $verificationPath"

    $pwshExe = $null
    try { $pwshExe = (Get-Process -Id $PID).Path } catch { }
    if ([string]::IsNullOrWhiteSpace($pwshExe)) {
        $pwshCommand = Get-Command pwsh -ErrorAction SilentlyContinue
        if ($pwshCommand) { $pwshExe = $pwshCommand.Source }
    }
    if ([string]::IsNullOrWhiteSpace($pwshExe)) { $pwshExe = 'pwsh' }

    $commands = @()
    $commands += @($SetupCommand | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    $commands += @($VerificationCommand | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })

    foreach ($command in $commands) {
        Write-Output ''
        Write-Output "> $command"
        Push-Location -LiteralPath $verificationPath
        try {
            & $pwshExe -NoProfile -NoLogo -Command $command
            $code = $LASTEXITCODE
        } finally {
            Pop-Location
        }
        if ($code -ne 0) {
            throw "Command failed with exit code ${code}: $command"
        }
    }

    $status = & git -C $verificationPath status --porcelain
    if ($LASTEXITCODE -ne 0) { throw 'Failed to inspect verification worktree status.' }
    if ($status) { throw 'Verification changed tracked files.' }
    Write-Output "Clean commit verification passed: $commitHash"
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    $exitCode = 1
} finally {
    Remove-VerificationWorktree
}
exit $exitCode