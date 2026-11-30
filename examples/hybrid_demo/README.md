# hybrid_demo

Tile/cube scene ownership shell plus replaceable `engine.bus` (INPUT → SIM → RENDER), dynamic `engine.level` tile walls, and `engine.physics` tile collision/resolve. Not Dust2.

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Expect `hybrid_demo smoke ok`. Hooks: events → `engine.bus`; level dirty flush → `LevelRunner` → `phys_rebuild`; physics → `phys_step` / `PhysicsBackend`; graphics reserved.
