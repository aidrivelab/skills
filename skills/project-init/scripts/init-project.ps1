#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [string]$ProjectName = '',
    [string]$ProjectDescription = 'Multi-agent collaboration project',
    [switch]$Help
)

$ErrorActionPreference = 'Stop'

if ($Help) {
    Write-Output 'Usage: init-project.ps1 [-ProjectName NAME] [-ProjectDescription TEXT]'
    exit 0
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    [Console]::Error.WriteLine('[ERROR] Git is not installed.')
    exit 1
}

function Resolve-FullPath {
    param([string]$Path)
    $full = [System.IO.Path]::GetFullPath($Path)
    if ($full.Length -gt 3) { $full = $full.TrimEnd('\', '/') }
    return $full
}

$projectRoot = Resolve-FullPath (Get-Location).Path
if ([string]::IsNullOrWhiteSpace($ProjectName)) {
    $ProjectName = Split-Path -Leaf $projectRoot
}
$templateDir = Resolve-FullPath (Join-Path $PSScriptRoot '..\templates')
$currentDate = Get-Date -Format 'yyyy-MM-dd'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

foreach ($dir in @('docs/handoff', 'docs/decisions', 'docs/design', 'docs/dev', 'docs/review', 'docs/plans', 'docs/archive', 'docs/assets', 'scripts', '.temp')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot $dir) | Out-Null
}

function Write-TextFile {
    param([string]$Path, [string]$Text)
    [System.IO.File]::WriteAllText($Path, ($Text -replace "`r`n", "`n"), $utf8NoBom)
}

function Render-Template {
    param(
        [string]$Source,
        [string]$Destination,
        [hashtable]$Extra = @{}
    )
    $destinationPath = Join-Path $projectRoot $Destination
    if (Test-Path -LiteralPath $destinationPath) {
        Write-Output "Skip existing file: $Destination"
        return
    }
    $text = [System.IO.File]::ReadAllText($Source, [System.Text.Encoding]::UTF8)
    $text = $text.Replace('{{PROJECT_NAME}}', $ProjectName)
    $text = $text.Replace('{{PROJECT_DESCRIPTION}}', $ProjectDescription)
    $text = $text.Replace('{{PROJECT_ROOT_PATH}}', $projectRoot)
    $text = $text.Replace('{{CURRENT_DATE}}', $currentDate)
    $text = $text.Replace('{{AGENT_NAME}}', 'WorkBuddy')
    foreach ($key in $Extra.Keys) {
        $text = $text.Replace($key, [string]$Extra[$key])
    }
    Write-TextFile -Path $destinationPath -Text $text
    Write-Output "Generated: $Destination"
}

Render-Template -Source (Join-Path $templateDir 'AGENTS.template.md') -Destination 'AGENTS.md'
Render-Template -Source (Join-Path $templateDir 'CLAUDE.template.md') -Destination 'CLAUDE.md'
Render-Template -Source (Join-Path $templateDir 'ACTIVE_TASKS.template.md') -Destination 'docs/handoff/ACTIVE_TASKS.md'
$adrExtra = @{
    '{{ADR_ID}}' = '01'
    '{{ADR_TITLE}}' = 'Multi-agent isolated worktrees and committed-snapshot verification'
    '{{ADR_FILENAME}}' = '01-adr-initial-architecture'
    '{{PROBLEM_DESCRIPTION}}' = 'Shared local directories let agents miss uncommitted dependencies and create false-green verification results.'
    '{{DECISION_DETAILS}}' = 'Each task uses an isolated Git worktree, commits all changes with git add -A, and verifies the commit in a clean temporary worktree.'
    '{{CONSTRAINTS_AND_WARNINGS}}' = 'The main worktree is for coordination only; uncommitted files are never verification evidence. Pin text line endings with .gitattributes and let scripts create their own ignored or system-temp directories.'
}
Render-Template -Source (Join-Path $templateDir 'ADR.template.md') -Destination 'docs/decisions/01-adr-initial-architecture.md' -Extra $adrExtra

foreach ($file in @(
    'new-agent-worktree.ps1', 'new-agent-worktree.sh',
    'finish-agent-worktree.ps1', 'finish-agent-worktree.sh',
    'verify-committed.ps1', 'verify-committed.sh',
    'sync-agentmcp-status.mjs', 'sync-agentmcp-status.ps1', 'sync-agentmcp-status.sh'
)) {
    $destRel = "scripts/$file"
    $dest = Join-Path $projectRoot $destRel
    if (Test-Path -LiteralPath $dest) {
        Write-Output "Skip existing script: $destRel"
    } else {
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $dest
        Write-Output "Copied: $destRel"
    }
}

$gitattributesPath = Join-Path $projectRoot '.gitattributes'
if (Test-Path -LiteralPath $gitattributesPath) {
    Write-Output 'Skip existing file: .gitattributes (verify it pins text line endings; see references/clean-snapshot-checklist.md)'
} else {
    $gitattributes = @'
# Normalize text files to LF in the working tree and keep binary files untouched.
# Required whenever the project hashes, sizes, or byte-compares files.
* text=auto
.gitattributes text eol=lf
.gitignore text eol=lf
*.sh text eol=lf
*.ps1 text eol=lf
*.json text eol=lf
*.md text eol=lf
*.txt text eol=lf
*.yml text eol=lf
*.yaml text eol=lf
*.toml text eol=lf
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.webp binary
*.ico binary
*.pdf binary
*.zip binary
*.woff binary
*.woff2 binary
'@
    Write-TextFile -Path $gitattributesPath -Text $gitattributes
    Write-Output 'Generated: .gitattributes'
}

$gitignorePath = Join-Path $projectRoot '.gitignore'
if (Test-Path -LiteralPath $gitignorePath) {
    Write-Output 'Skip existing file: .gitignore'
} else {
    $gitignore = @'
# Local temporary files (verification commands must not depend on this directory)
.temp/
'@
    Write-TextFile -Path $gitignorePath -Text $gitignore
    Write-Output 'Generated: .gitignore'
}

Write-Output "Project [$ProjectName] initialized."