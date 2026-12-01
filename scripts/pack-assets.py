#!/usr/bin/env python3
"""Cook a JogEngine JPK1 asset pack (offline Must M6 / Later L3 overlays).

Layout (little-endian, uncompressed — no zip dependency in Jog std):
  magic b"JPK1"
  u32 version = 1
  u32 entry_count
  for each entry:
    u16 path_len
    path bytes (UTF-8, relative, forward slashes)
    u32 data_len
    data bytes

Usage:
  scripts/pack-assets.py <content-dir> -o dist/game.jpk
  scripts/pack-assets.py examples/hybrid_demo/content -o examples/hybrid_demo/content.jpk
  scripts/pack-assets.py examples/hybrid_demo/content_l3 -o examples/hybrid_demo/mod.jpk
"""
from __future__ import annotations

import argparse
import os
import struct
import sys


MAGIC = b"JPK1"
VERSION = 1


def collect_files(root: str) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            entries.append((rel, full))
    entries.sort(key=lambda t: t[0])
    return entries


def pack(root: str, out_path: str) -> int:
    files = collect_files(root)
    if not files:
        print(f"error: no files under {root}", file=sys.stderr)
        return 1
    parts: list[bytes] = []
    for rel, full in files:
        data = open(full, "rb").read()
        path_b = rel.encode("utf-8")
        if len(path_b) > 65535:
            print(f"error: path too long: {rel}", file=sys.stderr)
            return 1
        parts.append(struct.pack("<H", len(path_b)))
        parts.append(path_b)
        parts.append(struct.pack("<I", len(data)))
        parts.append(data)
    blob = MAGIC + struct.pack("<II", VERSION, len(files)) + b"".join(parts)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(blob)
    print(f"packed {len(files)} entries → {out_path} ({len(blob)} bytes)")
    for rel, _ in files:
        print(f"  {rel}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Cook JogEngine JPK1 asset pack")
    ap.add_argument("content_dir", help="Directory of loose content files")
    ap.add_argument("-o", "--output", required=True, help="Output .jpk path")
    args = ap.parse_args()
    root = os.path.abspath(args.content_dir)
    if not os.path.isdir(root):
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 1
    return pack(root, os.path.abspath(args.output))


if __name__ == "__main__":
    sys.exit(main())
