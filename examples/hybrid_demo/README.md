# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, mouse look, PresentBackend CPU (DDA 3D / tiles 2D), and M→map click create/destroy walls. Not Dust2.

Demo-owned content lives in `seed.jog` (arena + prop cubes) plus `content/` / `content.jpk` (M2/M6 assets) and `content_l3/` / `mod.jpk` (L3 DLC/mod overlay). Engine packages are configured from `main.jog` (look/nav/mapui/graphics palettes, `engine.input` action binds) — no hybrid sample map inside `engine/` (JOG-268). Uses `engine.fs`, `engine.platform_sdl`, `engine.assets` (registry + JPK1 stack + L2 debug hot-reload + L3 overlays), JLV1 level blob save/load, M5 action map (`input_bind` → nav/look/mapui), S1 audio, S2 `engine.persist` settings blobs, S4 `engine.render2d` soft-FB UI kit (panel/text/button), S5 `engine.hybrid` (`hybrid_register` + stock POLL/SIM/PRESENT slots), S6 cook (`scripts/cook-png.py` / `cook-obj.py` → content root), L1 JPF1 prefabs, and L4 `engine.world` archetype SoA (`World.spawn` / mask query).

Systems overview (frame loop, seams, schemas): [`../../docs/hybrid-systems.md`](../../docs/hybrid-systems.md).

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build
export LD_LIBRARY_PATH=../../prefix/lib64:../../prefix/lib:${LD_LIBRARY_PATH:-}

# pack jog_sdl 0.1.5 if needed:
# (cd ../.. && ./scripts/pack-deps.sh)

# cook PNG/OBJ into content/ then refresh JPK (S6):
# python3 ../../scripts/cook-png.py art.png -o content/checker.ppm
# python3 ../../scripts/pack-assets.py content -o content.jpk
# L3 mod/DLC overlay pack (later paths override base):
# python3 ../../scripts/pack-assets.py content_l3 -o mod.jpk
# prove cook determinism: ../../scripts/prove-cook.sh


"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo

# optional ship folder (binary + jpk + loose content):
# (cd ../.. && ./scripts/assemble-dist.sh hybrid_demo)
```

Expect `hybrid_demo smoke ok`. Smoke covers fs roots, multi-handle registry + JPK pack, L3 mod overlay (`mod.jpk` override + new path), L2 debug hot-reload (PPM + mesh content stamp / file rewrite / mtime bump / IO cancel), JLV1 level blob save/reset/load + phys rebuild, action-map WASD + M toggle, silent `AudioBackend` + beep clip, persist settings blob round-trip, soft-FB UI kit (panel + label + button hit-test), `hybrid_register` PhaseQueue wiring, JPF1 prefab instantiate, L4 archetype SoA (distinct masks + query/iterate), look clamp, map click-edit, DDA. CPU PresentBackend DDA walls + soft cubes; relative mouse look while play mode; M opens map; left-click tiles to create/destroy walls.
