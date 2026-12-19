#!/usr/bin/env bash
set -Eeuo pipefail
usage() { echo 'Usage: verify-committed.sh [--commit REF] [--setup-command CMD] --verification-command CMD [--verification-command CMD ...]'; }
COMMIT='HEAD'; SETUP_COMMANDS=(); VERIFICATION_COMMANDS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --commit) COMMIT="${2:-}"; shift 2 ;;
    --setup-command) SETUP_COMMANDS+=("${2:-}"); shift 2 ;;
    --verification-command) VERIFICATION_COMMANDS+=("${2:-}"); shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
[[ ${#VERIFICATION_COMMANDS[@]} -gt 0 ]] || { echo '--verification-command is required.' >&2; usage >&2; exit 2; }
repo_root="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo 'Current directory is not a Git repository.' >&2; exit 1; }; repo_root="$(cd "$repo_root" && pwd -P)"
commit_hash="$(git -C "$repo_root" rev-parse --verify "${COMMIT}^{commit}" 2>/dev/null)" || { echo "Target is not a valid commit: $COMMIT" >&2; exit 1; }
temp_root="${TMPDIR:-/tmp}"; temp_root="${temp_root%/}"; mkdir -p "$temp_root"
verification_path="${temp_root}/project-init-verify-$(date +%s)-${RANDOM}-$$"; [[ ! -e "$verification_path" ]] || { echo "Temporary verification path already exists: $verification_path" >&2; exit 1; }
cleanup() {
  if [[ "${worktree_added:-0}" == 1 ]]; then
    if ! git -C "$repo_root" worktree remove --force "$verification_path" >/dev/null 2>&1; then
      rm -rf "$verification_path" 2>/dev/null || true
      git -C "$repo_root" worktree prune >/dev/null 2>&1 || true
    fi
  elif [[ -d "$verification_path" ]]; then
    rmdir "$verification_path" 2>/dev/null || true
  fi
}
trap cleanup EXIT
git -C "$repo_root" worktree add --detach "$verification_path" "$commit_hash"; worktree_added=1; echo "Created clean verification worktree for commit $commit_hash: $verification_path"
run_command() { local command="$1"; printf '\n> %s\n' "$command"; (cd "$verification_path" && bash -c "$command"); }
for command in "${SETUP_COMMANDS[@]}"; do run_command "$command"; done; for command in "${VERIFICATION_COMMANDS[@]}"; do run_command "$command"; done
[[ -z "$(git -C "$verification_path" status --porcelain)" ]] || { echo 'Verification changed tracked files.' >&2; exit 1; }; echo "Clean commit verification passed: $commit_hash"