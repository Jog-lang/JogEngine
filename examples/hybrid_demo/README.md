# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, mouse look, PresentBackend CPU (DDA 3D / tiles 2D), and M→map click create/destroy walls. Not Dust2.

Demo-owned content lives in `seed.jog` (arena + prop cubes) plus `content/` / `content.jpk` (M2/M6 assets). Engine packages are configured from `main.jog` (look/nav/mapui/graphics palettes and knobs) — no hybrid sample map inside `engine/` (JOG-268). Uses `engine.fs`, `engine.platform_sdl`, `engine.assets` (registry + JPK1), and JLV1 level blob save/load (`level_save` / `scene_reset` / `level_load_user_rebuild`).

Systems overview (frame loop, seams, schemas): [`../../docs/hybrid-systems.md`](../../docs/hybrid-systems.md).

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

# pack jog_sdl 0.1.5 if needed:
# (cd ../.. && ./scripts/pack-deps.sh)

# refresh content.jpk after editing content/:
# python3 ../../scripts/pack-assets.py content -o content.jpk

"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo

# optional ship folder (binary + jpk + loose content):
# (cd ../.. && ./scripts/assemble-dist.sh hybrid_demo)
```

Expect `hybrid_demo smoke ok`. Smoke covers fs roots, multi-handle registry + JPK pack, JLV1 level blob save/reset/load + phys rebuild, WASD wall walk, look clamp, map click-edit, DDA. CPU PresentBackend DDA walls + soft cubes; relative mouse look while map closed; M opens map; left-click tiles to create/destroy walls.
