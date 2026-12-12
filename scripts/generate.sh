#!/usr/bin/env bash
#
# Regenerate the stdlib reference pages and manifest from a `prima` binary.
#
# The stdlib is a set of embedded `.pra` signature modules; `prima doc --stdlib`
# concatenates one `# Module `name`` section per module. This script resolves a
# `prima` binary, runs the doc generator, renders one Starlight page per module
# (with frontmatter) plus `src/data/stdlib.json`, and stamps the producing
# version. `scripts/render_docs.py` does the splitting and rendering.
#
# Usage:
#   generate.sh --binary /path/to/prima [--stamp v0.3.0]   use a local binary
#   generate.sh --version v0.7.3                           download the release binary
#   generate.sh                                            latest release (query + download)
#
# Environment:
#   REPO           default TickPoints/prima-language
#   TARGET         default x86_64-unknown-linux-gnu
#   MODULES_PATH   default crates/prima-stdlib/src/modules
#   SOURCES_DIR    optional local `modules/` directory for the doc-boundary lookup
#                  (otherwise the `.pra` files are fetched from the release tag)
#   SPEC_VERSION   optional language-spec stamp; skips the GitHub lookup
set -euo pipefail

REPO="${REPO:-TickPoints/prima-language}"
TARGET="${TARGET:-x86_64-unknown-linux-gnu}"
MODULES_PATH="${MODULES_PATH:-crates/prima-stdlib/src/modules}"
SOURCES_DIR="${SOURCES_DIR:-}"

SCRIPTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib.sh
source "$SCRIPTS_DIR/lib.sh"

ROOT="$(cd "$SCRIPTS_DIR/.." && pwd)"
DOCS_DIR="$ROOT/src/content/docs/stdlib"
CLASSES_DIR="$ROOT/src/content/docs/classes"
DATA_DIR="$ROOT/src/data"
BINARY=""
VERSION=""
STAMP=""

usage() {
  cat <<'EOF'
Regenerate the stdlib reference pages and manifest from a `prima` binary.

Usage:
  generate.sh --binary /path/to/prima [--stamp v0.7.3]   use a local binary
  generate.sh --version v0.7.3                           download the release binary
  generate.sh                                            latest release (query + download)

Environment: REPO, TARGET, MODULES_PATH
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --binary) BINARY="$2"; shift 2 ;;
    --version) VERSION="$2"; shift 2 ;;
    --stamp) STAMP="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "error: unknown option $1" >&2; usage >&2; exit 1 ;;
  esac
done

if [[ -z "$VERSION" ]]; then
  VERSION="$(latest_release_tag "$REPO")"
  echo "latest release of $REPO is $VERSION"
fi

# Resolve the prima binary (download from the release unless --binary was given).
if [[ -n "$BINARY" ]]; then
  [[ -x "$BINARY" ]] || { echo "error: not executable: $BINARY" >&2; exit 1; }
  PRIMA_BIN="$BINARY"
else
  ASSET="prima-${VERSION}-${TARGET}"
  BIN_DIR="$ROOT/prima-bin"
  mkdir -p "$BIN_DIR"
  PRIMA_BIN="$BIN_DIR/prima"
  if [[ -x "$PRIMA_BIN" && "$(cat "$PRIMA_BIN.version" 2>/dev/null || true)" == "$VERSION" ]]; then
    echo "using cached $VERSION binary"
  else
    echo "downloading $ASSET ..."
    curl -fsSL -o "$PRIMA_BIN.tmp" "https://github.com/$REPO/releases/download/${VERSION}/${ASSET}"
    chmod +x "$PRIMA_BIN.tmp"
    mv -f "$PRIMA_BIN.tmp" "$PRIMA_BIN"
    printf '%s\n' "$VERSION" > "$PRIMA_BIN.version"
  fi
fi
echo "using prima binary: $PRIMA_BIN"

# Resolve the version stamp: explicit --stamp wins, then --version, then the binary.
if [[ -z "$STAMP" ]]; then
  if [[ -n "$VERSION" ]]; then
    STAMP="$VERSION"
  else
    RAW="$("$PRIMA_BIN" --version 2>/dev/null | head -n1)"
    DETECTED="${RAW##* }"
    STAMP="v${DETECTED#v}"
  fi
fi
[[ "$STAMP" =~ ^v[0-9]+(\.[0-9]+)+$ ]] || { echo "error: unusable version stamp: $STAMP" >&2; exit 1; }
echo "stamping docs as $STAMP"

# Best-effort: read the language spec version at the release so the landing page
# never advertises a stale spec. Failure only drops the label. `SPEC_VERSION`
# overrides the lookup (useful offline, e.g. when rendering from a local source
# checkout).
SPEC_REF="${VERSION:-main}"
SPEC_VERSION="${SPEC_VERSION:-}"
if [[ -z "$SPEC_VERSION" ]]; then
  SPEC_VERSION="$(curl -fsSL --max-time 15 \
    "https://raw.githubusercontent.com/$REPO/$SPEC_REF/docs/SPECIFICATIONS-zh_CN.md" 2>/dev/null \
    | head -n1 | grep -oE 'v[0-9]+(\.[0-9]+)+' | head -n1 || true)"
fi
if [[ -n "$SPEC_VERSION" ]]; then
  echo "language spec: $SPEC_VERSION"
fi

# 1. Run the toolchain doc generator into a scratch file.
ALL="$(mktemp "${TMPDIR:-/tmp}/prima-stdlib.XXXXXX")"
trap 'rm -f "$ALL"' EXIT
"$PRIMA_BIN" doc --stdlib > "$ALL"

if [[ ! -s "$ALL" ]]; then
  echo "error: \`prima doc --stdlib\` produced no output" >&2
  exit 1
fi
if grep -qE '^(error|warning)\[' "$ALL"; then
  echo "error: \`prima doc --stdlib\` emitted diagnostics; docs are incomplete:" >&2
  grep -E '^(error|warning)\[' "$ALL" | head -n 5 >&2
  exit 1
fi

# 2. Split into pages + manifest, cleaning stale pages.
mkdir -p "$DOCS_DIR" "$CLASSES_DIR" "$DATA_DIR"
EXTRA_ARGS=()
if [[ -n "$SOURCES_DIR" ]]; then
  EXTRA_ARGS=(--sources-dir "$SOURCES_DIR")
fi

python3 "$ROOT/scripts/render_docs.py" \
  --input "$ALL" \
  --docs-dir "$DOCS_DIR" \
  --classes-dir "$CLASSES_DIR" \
  --manifest "$DATA_DIR/stdlib.json" \
  --version "$STAMP" \
  --repo "$REPO" \
  --modules-path "$MODULES_PATH" \
  --spec-version "$SPEC_VERSION" \
  "${EXTRA_ARGS[@]}"

echo "done: pages in src/content/docs/{stdlib,classes}/, manifest in src/data/stdlib.json"
