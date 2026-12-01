#!/usr/bin/env python3
"""Cook a PNG into JogEngine texture formats (offline Should S6).

Outputs (under a demo content root — never into engine/ library core):
  *.ppm   — binary P6 (RGB, maxval 255); engine.assets tex_load_ppm / assets_load_ppm
  *.argb  — magic b\"ARGB\" + u32le w + u32le h + w*h ARGB8888 LE pixels
            (engine.assets tex_load_argb)

Deterministic: row-major top→bottom, no metadata, fixed PPM header newlines.

Requires Pillow (python3-pillow on Fedora).

Usage:
  scripts/cook-png.py src.png -o content/textures/atlas.ppm
  scripts/cook-png.py src.png -o content/textures/atlas.ppm --argb content/textures/atlas.argb
  scripts/cook-png.py src.png --argb-only -o content/textures/atlas.argb
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    print("error: Pillow required (dnf install python3-pillow)", file=sys.stderr)
    sys.exit(2)


def cook_png(
    src: Path,
    *,
    ppm: Path | None = None,
    argb: Path | None = None,
) -> dict[str, int]:
    if ppm is None and argb is None:
        raise SystemExit("need at least one of --output PPM or --argb")

    im = Image.open(src)
    im = im.convert("RGBA")
    w, h = im.size
    pixels = im.tobytes()  # RGBA top→bottom

    if ppm is not None:
        rgb = bytearray(w * h * 3)
        for i in range(w * h):
            rgb[i * 3] = pixels[i * 4]
            rgb[i * 3 + 1] = pixels[i * 4 + 1]
            rgb[i * 3 + 2] = pixels[i * 4 + 2]
        # Header must end with a single whitespace before binary payload (tex_decode_ppm).
        header = f"P6\n{w} {h}\n255\n".encode("ascii")
        ppm.parent.mkdir(parents=True, exist_ok=True)
        ppm.write_bytes(header + bytes(rgb))
        print(f"wrote {ppm} {w}x{h} P6 ({len(header) + len(rgb)} bytes)")

    if argb is not None:
        out = bytearray(12 + w * h * 4)
        out[0:4] = b"ARGB"
        struct.pack_into("<II", out, 4, w, h)
        for i in range(w * h):
            r = pixels[i * 4]
            g = pixels[i * 4 + 1]
            b = pixels[i * 4 + 2]
            a = pixels[i * 4 + 3]
            # ARGB8888 little-endian byte order in memory: B,G,R,A per tex_poke32 pattern
            # Engine stores packed i64 ARGB; file format is LE u32 per pixel as AARRGGBB
            # value bytes: low byte B … see texture.jog poke32 LE → B G R A in file.
            o = 12 + i * 4
            out[o] = b
            out[o + 1] = g
            out[o + 2] = r
            out[o + 3] = a
        argb.parent.mkdir(parents=True, exist_ok=True)
        argb.write_bytes(bytes(out))
        print(f"wrote {argb} {w}x{h} ARGB ({len(out)} bytes)")

    return {"w": w, "h": h}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src", type=Path, help="Source PNG")
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Output P6 PPM path (under demo content root)",
    )
    ap.add_argument(
        "--argb",
        type=Path,
        default=None,
        help="Also (or only with --argb-only) write ARGB blob",
    )
    ap.add_argument(
        "--argb-only",
        action="store_true",
        help="Treat -o as ARGB path (no PPM)",
    )
    args = ap.parse_args()
    if not args.src.is_file():
        print(f"error: not a file: {args.src}", file=sys.stderr)
        return 1
    ppm = None
    argb = args.argb
    if args.argb_only:
        if args.output is None and argb is None:
            ap.error("--argb-only needs -o or --argb")
        argb = argb or args.output
        ppm = None
    else:
        ppm = args.output
        if ppm is None and argb is None:
            ap.error("need -o PPM and/or --argb")
    cook_png(args.src, ppm=ppm, argb=argb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
