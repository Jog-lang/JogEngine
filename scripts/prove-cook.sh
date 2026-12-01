#!/usr/bin/env bash
# Prove offline S6 cook pipeline: OBJ/PNG → engine formats, deterministic.
# Usage: ./scripts/prove-cook.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FIX="$ROOT/scripts/fixtures/cook"
OUT1="$(mktemp -d)"
OUT2="$(mktemp -d)"
trap 'rm -rf "$OUT1" "$OUT2"' EXIT

echo "== cook pass 1 → $OUT1"
python3 "$ROOT/scripts/cook-obj.py" "$FIX/cube.obj" \
  -o "$OUT1/meshes/cube.obj" \
  --meshbin "$OUT1/meshes/cube.meshbin" \
  --scale 1.0 --keep-uv
python3 "$ROOT/scripts/cook-png.py" "$FIX/checker.png" \
  -o "$OUT1/textures/checker.ppm" \
  --argb "$OUT1/textures/checker.argb"

echo "== cook pass 2 → $OUT2"
python3 "$ROOT/scripts/cook-obj.py" "$FIX/cube.obj" \
  -o "$OUT2/meshes/cube.obj" \
  --meshbin "$OUT2/meshes/cube.meshbin" \
  --scale 1.0 --keep-uv
python3 "$ROOT/scripts/cook-png.py" "$FIX/checker.png" \
  -o "$OUT2/textures/checker.ppm" \
  --argb "$OUT2/textures/checker.argb"

echo "== deterministic byte match"
for rel in meshes/cube.obj meshes/cube.meshbin textures/checker.ppm textures/checker.argb; do
  if ! cmp -s "$OUT1/$rel" "$OUT2/$rel"; then
    echo "FAIL: non-deterministic $rel" >&2
    exit 1
  fi
  echo "  ok $rel ($(wc -c < "$OUT1/$rel") bytes)"
done

echo "== format checks"
python3 - <<PY
import struct, sys
from pathlib import Path
out = Path("$OUT1")
obj = (out / "meshes/cube.obj").read_text()
assert obj.startswith("# Cooked for JogEngine"), obj[:40]
assert "f 1/1/1" in obj
mb = (out / "meshes/cube.meshbin").read_bytes()
nv, ni = struct.unpack_from("<II", mb, 0)
# cube: 12 tris → 36 indices; welded verts vary with UV/normals
assert nv > 0 and ni % 3 == 0 and 8 + nv * 32 + ni * 4 == len(mb), (nv, ni, len(mb))
ppm = (out / "textures/checker.ppm").read_bytes()
assert ppm.startswith(b"P6\n8 8\n255\n"), ppm[:20]
assert len(ppm) == len(b"P6\n8 8\n255\n") + 8 * 8 * 3
argb = (out / "textures/checker.argb").read_bytes()
assert argb[:4] == b"ARGB"
w, h = struct.unpack_from("<II", argb, 4)
assert (w, h) == (8, 8) and len(argb) == 12 + 8 * 8 * 4
print(f"  meshbin nv={nv} nidx={ni}; ppm/argb 8x8 ok")
PY

# Optional: pack cooked tree as JPK1 (same path hybrid/dust2 ship uses).
python3 "$ROOT/scripts/pack-assets.py" "$OUT1" -o "$OUT1/content.jpk"
test -s "$OUT1/content.jpk"

echo "prove-cook ok"
