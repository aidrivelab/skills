#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
if ! command -v node >/dev/null 2>&1; then
  echo '[ERROR] Node.js (18+) is required to run sync-agentmcp-status.mjs' >&2
  exit 1
fi
exec node "$SCRIPT_DIR/sync-agentmcp-status.mjs" "$@"