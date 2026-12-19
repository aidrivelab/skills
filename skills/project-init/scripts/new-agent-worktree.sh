#!/usr/bin/env bash
set -Eeuo pipefail

usage() { echo 'Usage: new-agent-worktree.sh --task-name NAME --agent-name NAME [--base-ref REF] [--worktree-root PATH]'; }
TASK_NAME=""; AGENT_NAME=""; BASE_REF="HEAD"; WORKTREE_ROOT=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --task-name) TASK_NAME="${2:-}"; shift 2 ;;
    --agent-name) AGENT_NAME="${2:-}"; shift 2 ;;
    --base-ref) BASE_REF="${2:-}"; shift 2 ;;
    --worktree-root) WORKTREE_ROOT="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[[ -n "$TASK_NAME" && -n "$AGENT_NAME" ]] || { echo '--task-name and --agent-name are required.' >&2; usage >&2; exit 2; }
repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo 'Current directory is not a Git repository.' >&2; exit 1; }
repo_root="$(cd "$repo_root" && pwd -P)"; project_name="$(basename "$repo_root")"
safe_name() { local value; value="$(printf '%s' "$1" | LC_ALL=C sed 's/[^[:alnum:]_.-]/-/g; s/^-*//; s/-*$//')"; [[ -n "$value" ]] || { echo "Name contains no usable characters: $1" >&2; exit 2; }; printf '%s' "$value"; }
safe_task="$(safe_name "$TASK_NAME")"; safe_agent="$(safe_name "$AGENT_NAME")"
base_commit="$(git -C "$repo_root" rev-parse --verify "${BASE_REF}^{commit}" 2>/dev/null)" || { echo "Base ref is not a valid commit: $BASE_REF" >&2; exit 1; }
if [[ -z "$WORKTREE_ROOT" ]]; then WORKTREE_ROOT="$(dirname "$repo_root")/${project_name}.agent-worktrees"; fi
mkdir -p "$WORKTREE_ROOT"; WORKTREE_ROOT="$(cd "$WORKTREE_ROOT" && pwd -P)"
stamp="$(date +%Y%m%d-%H%M%S)"; branch="agent/${safe_agent}/${safe_task}-${stamp}"; worktree_path="${WORKTREE_ROOT}/${safe_task}-${safe_agent}-${stamp}"
[[ ! -e "$worktree_path" ]] || { echo "Worktree already exists: $worktree_path" >&2; exit 1; }
git -C "$repo_root" worktree add -b "$branch" "$worktree_path" "$base_commit"
printf 'Created isolated Agent worktree:\n  Path: %s\n  Branch: %s\n  Base: %s\n' "$worktree_path" "$branch" "$base_commit"
echo 'Only edit files inside this path. Run finish-agent-worktree.sh when done.'