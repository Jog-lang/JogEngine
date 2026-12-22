# JogEngine

Reusable CPU-3D packages for Jog (`module jog_engine`, `kind library`) plus a Wolfenstein-style software raycaster demo (native and Emscripten).

| | |
|---|---|
| Repo | https://github.com/Jog-lang/JogEngine |
| Local path | `/home/plague_doc/Documents/Projects/Jog/JogEngine` |
| Toolchain | JogCompiler **v2** + JogBuild **v2** (pack / `.jogz`). Emscripten browser needs tip **v2** with [#39](https://github.com/Jog-lang/JogCompiler/pull/39) + [#40](https://github.com/Jog-lang/JogCompiler/pull/40) (fixes MainLoop `RuntimeError: unreachable`). |

## Layout

```
JogEngine/
  jog.mod                 # export …/look/graphics/mapui/hybrid/…
  docs/hybrid-systems.md  # hybrid 2D/3D systems map (scene…mapui + hybrid_demo)
  engine/math/ time/ core/ world/ (L4 archetypes) app/ fs/ platform_sdl/ scene/ bus/ level/ physics/ nav/ look/
  engine/objects/ graphics/ mapui/ hybrid/ jobs/ assets/ msg/ collision/ render2d/ (UI kit) render3d/ render/ audio/ persist/
  deps/jog_sdl-*.jogz     # packed JogSDL (gitignored; scripts/pack-deps.sh)
  examples/core_loop/     # Clock/System/PhaseQueue/World/App smoke
  examples/render_smoke/  # engine.render device smoke (CPU + fallback; Vulkan local)
  examples/hybrid_demo/   # tile/cube hybrid shell; content/ + meshes/ + content.jpk
  examples/raycaster/     # native 3D demo
    examples/tilemap2d/     # Phase 2 tiles+sprites+UI
  examples/raycaster-emscripten/
  scripts/                # cook-obj/png (S6), pack-assets.py (JPK1), pack-deps, assemble-dist, SDL3 helpers
  dist/                   # optional ship layout (gitignored); scripts/assemble-dist.sh
  prefix/                 # local SDL3 3.4.18 (gitignored); symlink sibling JogSDL/prefix OK
```

Import engine packages as `jog_engine.engine.<pkg>` (directory `source engine` keeps the `engine.` segment, same pattern as `jog_sdl.sdl.window`).

**Hybrid stack (working today):** scene → bus → level → physics → nav → look → graphics (`PresentBackend`) → mapui, registered via `engine.hybrid` (`hybrid_register`) and proven by `examples/hybrid_demo`. Systems overview + interaction schemas: [`docs/hybrid-systems.md`](docs/hybrid-systems.md).

## Setup

```bash
export JOG=~/.local/bin/jog-v2          # tip v2: #39 mangle + #40 extern emit for wasm browser
export JOG_BUILD=~/.local/bin/jog-build # must support `pack`

cd /home/plague_doc/Documents/Projects/Jog/JogEngine
./scripts/pack-deps.sh                  # → deps/jog_sdl-0.1.0.jogz from ../JogSDL

# SDL3 prefix (or: ln -s ../JogSDL/prefix prefix && ln -s ../JogSDL/prefix-emscripten prefix-emscripten)
./scripts/fetch-sdl3.sh
./scripts/build-sdl3.sh
# wasm:
./scripts/build-sdl3-emscripten.sh
```

## Native raycaster

```bash
export JOG JOG_BUILD
cd examples/raycaster
"$JOG_BUILD" build -o out/raycaster
JOGENGINE_RAYCASTER_SMOKE=1 "$JOG_BUILD" run -o out/raycaster
# or: JOGENGINE_RAYCASTER_SMOKE=1 ./out/raycaster
```

`JOGENGINE_RAYCASTER_SERIAL=1` forces serial column bands (no go pool).

## Emscripten raycaster

```bash
source ~/emsdk/emsdk_env.sh
cd examples/raycaster-emscripten
./start.sh --rebuild
# or: "$JOG_BUILD" build --target wasm32-emscripten -o out/raycaster.html
```

Browser smoke: `JOGENGINE_RAYCASTER_SMOKE=1` (Module env / start.sh notes).

## Core loop smoke

```bash
cd examples/core_loop
"$JOG_BUILD" build -o out/core_loop
JOGENGINE_CORE_SMOKE=1 ./out/core_loop
```

(`jog_f32_bits` is in the JogCompiler runtime — no host `libf32bits`.)

## Render device smoke

```bash
cd examples/render_smoke
"$JOG_BUILD" build -o out/render_smoke
JOGENGINE_RENDER_SMOKE=1 ./out/render_smoke          # cpu ok + fallback ok
JOGENGINE_PRESENT=vulkan JOGENGINE_RENDER_SMOKE=1 ./out/render_smoke  # + gpu ok (local, needs a GPU)
```

`engine.render` is the generic device seam (`RenderDevice` + `RenderBackend`):
window, backend choice + init-time CPU fallback, color fb + depth targets, texture/mesh
handles, uniform push, indexed draw, present and PPM readback. CI proves the CPU soft-FB
and forced-fallback phases headless (`SDL_VIDEODRIVER=dummy`); the Vulkan phase runs on
the Fedora dev box.

## Hybrid demo shell

```bash
cd examples/hybrid_demo
"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Tile/cube level host via scene + bus + level + physics + action-map WASD nav + mouse look + PresentBackend (CPU DDA 3D / top-down 2D, Vulkan-shaped stub) + M map click-edit. Offline: `engine.fs` roots, multi-handle `engine.assets` registry (debug hot-reload), JPK1 pack stack (`content.jpk` base + optional `pack_overlay_*` DLC/mod; cook with `scripts/pack-assets.py`, ship folder via `scripts/assemble-dist.sh`), OBJ/PNG cook (`scripts/cook-obj.py` / `scripts/cook-png.py`; prove `scripts/prove-cook.sh`), JLV1 level blobs + JPF1 prefab instantiate (`engine.scene`), `engine.input` action map, `engine.audio` clip table / `AudioBackend`, `engine.persist` blobs, `engine.render2d` soft-FB UI kit, `engine.hybrid` PhaseQueue register. Three floors with Wall / Half wall / Slope / Hole tile kinds (map: wheel = floor, R / right-click = rotate, palette; 3D: SPACE jump) — see `examples/hybrid_demo/README.md`. See [`docs/hybrid-systems.md`](docs/hybrid-systems.md).


## Library check

```bash
cd /home/plague_doc/Documents/Projects/Jog/JogEngine
"$JOG_BUILD" check .
```

## CI

`.github/workflows/ci.yml` (GitHub Actions) — fast `check` job builds JogCompiler v2 + JogBuild v2,
packs JogSDL from a sibling checkout (`scripts/pack-deps.sh`), and runs `jog-build check .`;
`smoke` job then fetches/builds SDL3 (cached), builds the core_loop/raycaster/hybrid_demo/
render_smoke examples, and runs the core_loop + render_smoke smokes headless
(`SDL_VIDEODRIVER=dummy`). hybrid_demo + raycaster remain disabled in CI: wave-8 runs
reproduced the historical JOG-002.11 hang on the runner even with fixed deps/pin
(user-space busy-spin, `stat=R`, single thread, SIGTERM-immune) — runner repro obtained,
diagnosis is next wave. Both smokes run locally (see their READMEs); JOG-002.11 tracker
notes carry the evidence.
