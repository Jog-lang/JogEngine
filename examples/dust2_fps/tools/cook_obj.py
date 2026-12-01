#!/usr/bin/env python3
"""Thin wrapper → repo scripts/cook-obj.py (offline S6).

Preserves the dust2 CLI:
  python3 tools/cook_obj.py /path/to/de_dust2.obj assets/de_dust2.obj
  python3 tools/cook_obj.py src.obj assets/de_dust2.obj --meshbin assets/de_dust2.meshbin
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
COOK = REPO / "scripts" / "cook-obj.py"


def main() -> None:
    if not COOK.is_file():
        raise SystemExit(f"missing {COOK}")
    argv = list(sys.argv[1:])
    # Historical dust2 defaults (atlas UV + scale 0.5) unless caller overrides.
    if "--atlas-uv" not in argv and "--keep-uv" not in argv:
        argv = ["--atlas-uv", *argv]
    if "--scale" not in argv:
        argv = ["--scale", "0.5", *argv]
    sys.argv = [str(COOK), *argv]
    runpy.run_path(str(COOK), run_name="__main__")


if __name__ == "__main__":
    main()
