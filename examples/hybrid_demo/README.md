# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, mouse look, PresentBackend CPU (DDA 3D / tiles 2D), and M→map click create/destroy walls. Not Dust2.

Demo-owned content lives in `seed.jog` (arena + prop cubes). Engine packages are configured from `main.jog` (look/nav/mapui/graphics palettes and knobs) — no hybrid sample map inside `engine/` (JOG-268). Uses `engine.fs` (content/user roots) and `engine.platform_sdl` (stock Platform + soft-FB present).

Systems overview (frame loop, seams, schemas): [`../../docs/hybrid-systems.md`](../../docs/hybrid-systems.md).

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

# pack jog_sdl 0.1.5 if needed:
# (cd ../.. && ./scripts/pack-deps.sh)

"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Expect `hybrid_demo smoke ok`. CPU PresentBackend DDA walls + soft cubes; relative mouse look (mouse-right turns right; slight default look-down; pitch clamped) while map closed; M opens map (mouse unlock); left-click tiles to create/destroy walls — phys rebuilds live.
