# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, mouse look, PresentBackend (CPU DDA or Vulkan wall meshes), and M→map click create/destroy walls. Window **1280×720** (soft FB 320×180 for CPU/map overlay).

Demo-owned content lives in `seed.jog` (arena + prop cubes) plus `content/` / `content.jpk` (M2/M6 assets) and `content_l3/` / `mod.jpk` (L3 DLC/mod overlay). Engine packages are configured from `main.jog` (look/nav/mapui/graphics palettes, `engine.input` action binds) — no hybrid sample map inside `engine/` (JOG-268). Uses `engine.fs`, `engine.platform_sdl`, `engine.assets` (registry + JPK1 stack + L2 debug hot-reload + L3 overlays), JLV1 level blob save/load, M5 action map (`input_bind` → nav/look/mapui), S1 audio, S2 `engine.persist` settings blobs, S4 `engine.render2d` soft-FB UI kit (panel/text/button), S5 `engine.hybrid` (`hybrid_register` + stock POLL/SIM/PRESENT slots), S6 cook (`scripts/cook-png.py` / `cook-obj.py` → content root), L1 JPF1 prefabs, and L4 `engine.world` archetype SoA (`World.spawn` / mask query). Demo assets live in `assets/` (SPIR-V + wall atlas for GPU). Prop cubes use Wavefront `content/meshes/prop_cube.obj`. Engine keeps generic `engine.objects`, `r3d_gpu_*`, `cm_*` BVH + capsule; wall kinds stay in the example.

Systems overview: [`../../docs/hybrid-systems.md`](../../docs/hybrid-systems.md).

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

"$JOG_BUILD" build -o out/hybrid_demo
# tip jog-v2 (0.2.15+) recommended: JOG=…/JogCompiler/zig-out/bin/jog
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo

# GPU wall-mesh smoke + interactive:
JOGENGINE_HYBRID_GPU_SMOKE=1 JOGENGINE_PRESENT=vulkan ./out/hybrid_demo
JOGENGINE_PRESENT=vulkan ./out/hybrid_demo
```

Expect `hybrid_demo smoke ok` (CPU oracle) and `hybrid_demo GPU smoke ok` (Vulkan wall meshes). Floors/walls/slopes/holes upload via `r3d_gpu_upload_level` (ambient + directional + character glow).

## Floors, kinds, jump (multi-floor feature set)

The demo registers three floors (each one wall height above the last; floors double as ceilings) and four tile kinds in `floors.jog`:

| Kind | Meaning |
| --- | --- |
| Wall | Full wall-height block |
| Half wall | Half wall height; jump onto it from the ground |
| Slope | Real ramp mesh in the collision BVH; climbs one floor over one tile; 4 orientations |
| Hole | Empty floor tile; the player falls to the next solid floor below, or respawns at spawn if there is none |

The engine only knows a generic tile-kind registry (`TileKinds`), a layered `Scene`, `LevelMesh` and the mesh character controller; the hybrid-specific kinds and seed live in the demo.

**Infinite Levels (JOG-298):** `levels.jog` hosts a `Dungeon` directory — each Level owns a `std.arena` + `Scene` (authored multi-layer Level 1; BSP Floor/Wall Levels ≥2). Stairs down are Object markers + cell coords. Resident window ±3 (max 7); unload uses `arena.release()`. Seed = world seed + level index (deterministic revisit). Smoke: `smoke_dungeon_window` under `JOGENGINE_HYBRID_SMOKE=1`.

A slope needs a Hole in the floor directly above its high half, otherwise the ceiling blocks the climb.

Controls:

- 3D: WASD + mouse look; **SPACE** jumps (apex about 0.55 of wall height; direction is the WASD held at press, air control afterwards).
- Map (**M**): mouse wheel changes the viewed/edited floor (only that floor is shown); click places the selected kind; palette on the right (Wall, Half wall, Slope, Hole, erase); **R** or right-click rotates the slope before placing. Edits are in memory only.

Smokes (`floors_smoke.jog`) cover the registry, jump apex, half-wall block and jump, both ramps, hole falls, void respawn and palette/wheel/rotate edits.
