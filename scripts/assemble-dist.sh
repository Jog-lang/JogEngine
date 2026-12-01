#!/usr/bin/env bash
# Assemble offline ship layout: binary + JPK content pack under dist/.
# Offline Must M6 + Later L3 — pairs with scripts/pack-assets.py (JPK1 format).
# Optional MOD_CONTENT_DIR cooks an overlay pack (pack_overlay_*) next to the base.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO="${1:-hybrid_demo}"
OUT_DIR="${OUT_DIR:-$ROOT/dist/$DEMO}"
CONTENT_DIR="${CONTENT_DIR:-$ROOT/examples/$DEMO/content}"
MOD_CONTENT_DIR="${MOD_CONTENT_DIR:-}"
BIN="${BIN:-$ROOT/examples/$DEMO/out/$DEMO}"
JPK_NAME="${JPK_NAME:-content.jpk}"
MOD_JPK_NAME="${MOD_JPK_NAME:-mod.jpk}"

if [[ ! -x "$BIN" ]]; then
  echo "error: binary not found/executable: $BIN (build the demo first)" >&2
  exit 1
fi
if [[ ! -d "$CONTENT_DIR" ]]; then
  echo "error: content dir missing: $CONTENT_DIR" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
cp -f "$BIN" "$OUT_DIR/$DEMO"
python3 "$ROOT/scripts/pack-assets.py" "$CONTENT_DIR" -o "$OUT_DIR/$JPK_NAME"
# Also copy loose content for debug / fallback (optional).
mkdir -p "$OUT_DIR/content"
cp -a "$CONTENT_DIR/." "$OUT_DIR/content/"
if [[ -n "$MOD_CONTENT_DIR" ]]; then
  if [[ ! -d "$MOD_CONTENT_DIR" ]]; then
    echo "error: mod content dir missing: $MOD_CONTENT_DIR" >&2
    exit 1
  fi
  python3 "$ROOT/scripts/pack-assets.py" "$MOD_CONTENT_DIR" -o "$OUT_DIR/$MOD_JPK_NAME"
fi
ls -la "$OUT_DIR"
echo "dist ready: $OUT_DIR (run from here with content root \".\" and pack $JPK_NAME${MOD_CONTENT_DIR:+ + overlay $MOD_JPK_NAME})"
