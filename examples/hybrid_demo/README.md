# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, soft 3D, and M→2D map overlay (`engine.mapui`) with mouse unlock. Not Dust2.

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Expect `hybrid_demo smoke ok`. M toggles map on shared `engine.level`; mouse relative off while open. Click edit later.
