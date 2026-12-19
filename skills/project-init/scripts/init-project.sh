#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_NAME="$(basename "$PWD")"
PROJECT_DESCRIPTION='Multi-agent collaboration project'
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
TEMPLATE_DIR="$(cd "$SCRIPT_DIR/../templates" && pwd -P)"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --project-name) PROJECT_NAME="${2:-}"; shift 2 ;;
    --project-description) PROJECT_DESCRIPTION="${2:-}"; shift 2 ;;
    -h|--help) echo 'Usage: init-project.sh [--project-name NAME] [--project-description TEXT]'; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done
if ! command -v git >/dev/null 2>&1; then
  echo '[ERROR] Git is not installed.' >&2
  exit 1
fi
current_date="$(date +%Y-%m-%d)"
mkdir -p docs/handoff docs/decisions docs/design docs/dev docs/review docs/plans docs/archive docs/assets scripts .temp
escape_sed() { printf '%s' "$1" | sed 's/[\\&|]/\\&/g'; }
render_template() {
  local source="$1" destination="$2"; shift 2
  [[ ! -e "$destination" ]] || { echo "Skip existing file: $destination"; return; }
  local command=(sed -e "s|{{PROJECT_NAME}}|$(escape_sed "$PROJECT_NAME")|g" -e "s|{{PROJECT_DESCRIPTION}}|$(escape_sed "$PROJECT_DESCRIPTION")|g" -e "s|{{PROJECT_ROOT_PATH}}|$(escape_sed "$PWD")|g" -e "s|{{CURRENT_DATE}}|$(escape_sed "$current_date")|g" -e 's|{{AGENT_NAME}}|WorkBuddy|g')
  while [[ $# -gt 0 ]]; do command+=( -e "s|$1|$(escape_sed "$2")|g" ); shift 2; done
  "${command[@]}" "$source" > "$destination"; echo "Generated: $destination"
}
render_template "$TEMPLATE_DIR/AGENTS.template.md" AGENTS.md
render_template "$TEMPLATE_DIR/CLAUDE.template.md" CLAUDE.md
render_template "$TEMPLATE_DIR/ACTIVE_TASKS.template.md" docs/handoff/ACTIVE_TASKS.md
render_template "$TEMPLATE_DIR/ADR.template.md" docs/decisions/01-adr-initial-architecture.md \
  '{{ADR_ID}}' '01' \
  '{{ADR_TITLE}}' 'Multi-agent isolated worktrees and committed-snapshot verification' \
  '{{ADR_FILENAME}}' '01-adr-initial-architecture' \
  '{{PROBLEM_DESCRIPTION}}' 'Shared local directories let agents miss uncommitted dependencies and create false-green verification results.' \
  '{{DECISION_DETAILS}}' 'Each task uses an isolated Git worktree, commits all changes with git add -A, and verifies the commit in a clean temporary worktree.' \
  '{{CONSTRAINTS_AND_WARNINGS}}' 'The main worktree is for coordination only; uncommitted files are never verification evidence. Pin text line endings with .gitattributes and let scripts create their own ignored or system-temp directories.'
for file in new-agent-worktree.sh new-agent-worktree.ps1 finish-agent-worktree.sh finish-agent-worktree.ps1 verify-committed.sh verify-committed.ps1 sync-agentmcp-status.mjs sync-agentmcp-status.sh sync-agentmcp-status.ps1; do
  if [[ ! -e "scripts/$file" ]]; then
    cp "$SCRIPT_DIR/$file" "scripts/$file"
    if [[ "$file" == *.sh || "$file" == *.mjs ]]; then chmod +x "scripts/$file" 2>/dev/null || true; fi
    echo "Copied: scripts/$file"
  else
    echo "Skip existing script: scripts/$file"
  fi
done
if [[ ! -e .gitattributes ]]; then
  cat > .gitattributes <<'EOF'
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
EOF
  echo "Generated: .gitattributes"
else
  echo "Skip existing file: .gitattributes (verify it pins text line endings; see references/clean-snapshot-checklist.md)"
fi
if [[ ! -e .gitignore ]]; then
  printf '%s\n' '# Local temporary files (verification commands must not depend on this directory)' '.temp/' > .gitignore
  echo "Generated: .gitignore"
else
  echo "Skip existing file: .gitignore"
fi
echo "Project [$PROJECT_NAME] initialized."