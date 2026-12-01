# hybrid_demo

Tile/cube hybrid shell: bus, level, physics, WASD nav, mouse look, PresentBackend (CPU DDA or Vulkan wall meshes), and M→map click create/destroy walls. Not Dust2. Window **1280×720** (soft FB 320×180 for CPU/map overlay).

Demo-owned content lives in `seed.jog` (arena + prop cubes), `assets/` (SPIR-V + wall atlas for GPU), plus `content/` / `content.jpk` (M2/M6) and `content_l3/` / `mod.jpk` (L3). Engine keeps reusable mesh/GPU/collision APIs (`wall_mesh_*`, `r3d_gpu_*`, `cm_*` BVH + capsule); demos own content (JOG-268). Nav resolves via capsule-vs-mesh after `phys_rebuild`.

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

Expect `hybrid_demo smoke ok` (CPU oracle) and `hybrid_demo GPU smoke ok` (Vulkan wall meshes). Solid tiles become indexed unit cubes via `r3d_gpu_upload_walls_from_scene`.
