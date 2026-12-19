#!/usr/bin/env bash
set -Eeuo pipefail
usage() { echo 'Usage: finish-agent-worktree.sh --commit-message "message"'; }
COMMIT_MESSAGE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --commit-message) COMMIT_MESSAGE="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[[ -n "$COMMIT_MESSAGE" ]] || { echo '--commit-message is required.' >&2; usage >&2; exit 2; }
repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo 'Current directory is not a Git repository.' >&2; exit 1; }
repo_root="$(cd "$repo_root" && pwd -P)"
main_worktree="$(git -C "$repo_root" worktree list --porcelain | sed -n 's/^worktree //p' | head -n 1)"; main_worktree="$(cd "$main_worktree" && pwd -P)"
[[ "$repo_root" != "$main_worktree" ]] || { echo 'Refusing to commit in the main worktree. Create an isolated worktree first.' >&2; exit 1; }
echo 'Staging every change in the current isolated worktree...'; git -C "$repo_root" add -A; git -C "$repo_root" diff --cached --check
staged_files="$(git -C "$repo_root" diff --cached --name-only)"; [[ -n "$staged_files" ]] || { echo 'There are no changes to commit.' >&2; exit 1; }
printf 'Files included in this complete commit:\n%s\n' "$staged_files"; git -C "$repo_root" commit -m "$COMMIT_MESSAGE"
commit="$(git -C "$repo_root" rev-parse HEAD)"; [[ -z "$(git -C "$repo_root" status --porcelain)" ]] || { echo 'Worktree is still dirty after commit.' >&2; exit 1; }
echo "Complete commit created: $commit"; echo 'Run verify-committed.sh (or verify-committed.ps1 on Windows) against this commit before reporting completion.'