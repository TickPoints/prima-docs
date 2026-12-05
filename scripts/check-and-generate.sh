#!/usr/bin/env bash
#
# Workflow entry point: regenerate the stdlib reference pages only when the latest
# `prima` release is newer than the version stored in `src/data/stdlib.json`.
#
# Exit codes:
#   0  success (either up-to-date or regenerated)
#   1  failure (network / release resolution / generation error)
#
# The deploy workflow calls this with `set -e` semantics and decides whether to
# deploy by checking `git diff` afterwards.
set -euo pipefail

REPO="${REPO:-TickPoints/prima-language}"
SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPTS_DIR/lib.sh"

ROOT="$(cd "$SCRIPTS_DIR/.." && pwd)"
MANIFEST="$ROOT/src/data/stdlib.json"

CURRENT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$MANIFEST")"

echo "resolving latest release of $REPO ..."
LATEST="$(latest_release_tag "$REPO")"

if [[ "$LATEST" == "$CURRENT" ]]; then
  echo "up-to-date (latest release $LATEST == stored $CURRENT); nothing to regenerate"
  exit 0
fi

echo "new release detected: stored $CURRENT -> latest $LATEST"
"$ROOT/scripts/generate.sh" --version "$LATEST"
echo "regenerated docs for $LATEST"
