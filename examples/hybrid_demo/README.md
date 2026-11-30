# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD `engine.nav`, and soft-mesh `engine.graphics` (minimal 3D view; full PresentBackend later). Not Dust2.

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Expect `hybrid_demo smoke ok`. WASD → bus KEY → `nav_step` → `phys_try_move_*`; PRESENT → `gfx_present` soft cubes/tiles.
