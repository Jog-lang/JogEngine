# Hybrid 2D/3D systems (what works today)

How the post–hybrid-stack packages interact in JogEngine `main`, as proven by `examples/hybrid_demo`. This is a **systems map**, not a redesign proposal: document only what exists.

| | |
|---|---|
| Packages | `engine.scene`, `bus`, `level`, `physics`, `nav`, `look`, `graphics`, `mapui`, plus `fs` / `platform_sdl` / `assets` |
| Proof demo | `examples/hybrid_demo` (`JOGENGINE_HYBRID_SMOKE=1`) |
| Frame runner | `engine.app` + `engine.core` PhaseQueue (`POLL` / `SIM` / `PRESENT`) |
| Offline shell | `engine.fs` + `platform_sdl` + `assets` registry + JPK1 pack + JLV1 level blobs |
| Not covered | Dust2 / GPU mesh PresentBackend (`engine.render3d` GPU path); full ECS; M5 action map |

Import as `jog_engine.engine.<pkg>`. Hot paths stay scalar / SoA (no struct returns). Package-owned mutable state uses Jog `object` singletons (`Look`, `Nav`, `MapUi`, `Gfx`, `R3dCam`, `Mesh`, `AssetReq`, `Assets`, `Pack`, `Fs`, `Plat`) with `*_` free fns as the exportable API. Prefer `object` for multi-field package state; tip also allows `var g: Struct` after JOG-267 / Compiler #82.

**Std helpers (JOG-265):** LE pick/poke goes through `std.bytes` (`write_u32_le` / `read_u64_le`, …); capped file loads use `std.io.read_into`. Milli-unit `pokef`/`peekf` wrappers stay engine-local (`MILLI_SCALE`) until IEEE f64 bitcast lands. Prefer `std.math` / `std.os` over demo-local abs/min/env externs.

**Go-style reshape (JOG-266):** `engine.assets` → `texture.jog` / `assets.jog` / `mesh.jog`; `engine.collision` → `collision.jog` + `collision3.jog`; `engine.render3d` → `render3d.jog` + `softmesh.jog` + `mesh_draw.jog` (+ `gpu_present.jog`). Named `ARGB_OPAQUE` / `MILLI_SCALE`. Replaceable iface seams unchanged.

**Demo extract (JOG-268):** Sample arena / prop cubes live in `examples/hybrid_demo/seed.jog`. Engine keeps generic `level_seed_room` / `level_load` / mutate APIs. Palettes, cube half-extent, nav FOV/eye height, look/mapui knobs are set from the demo after init.

**Offline M1 + M4:** `engine.fs` sets a content root (`fs_set_content_root` / `fs_open_content` / `fs_content_path`) and a writable user root (`fs_ensure_user_root` / `fs_user_path`). `engine.platform_sdl` supplies stock `SdlPlatform` (SDL → bus) plus `SdlShell` (window + streaming texture upload + relative-mouse sync). `hybrid_demo` configures sizes/title and still owns map content.

**Offline M2 + M6:** `engine.assets` multi-handle registry (`assets_init` / `assets_load_raw` / `assets_load_ppm` / `assets_release`, gen+status SoA). Ship pack format is **JPK1** (custom uncompressed, not zip — Jog std has no zip codec): magic `JPK1` + version + sequential path/data entries. Runtime: `pack_mount_content` / `pack_open` / `pack_exists`; content reads prefer mounted pack then `fs_open_content` (`assets_read_content`). Cook: `scripts/pack-assets.py`; assemble `dist/<demo>/`: `scripts/assemble-dist.sh`. `hybrid_demo` proves loose `content/` + `content.jpk`.

**Offline M3 + S3:** Level/scene blob format **JLV1** (LE): magic `JLV1` + version + `map_w`/`map_h`/`cube_n` + flags + spawn pose (milli) + tile bytes + cube SoA (`x/y/z` milli + kind). Dims must match the live `Scene` (no resize). APIs: `scene_save_blob` / `scene_load_blob` / `scene_reset` / `scene_blob_size` / spawn getters; `level_save` (user root) / `level_load_file` (content) / `level_load_user` / `level_apply_blob` / `level_reset_scene` / `level_load_user_rebuild` (marks dirty → `LevelRunner` → `phys_rebuild`). `engine.fs` adds `fs_open_user` / `fs_write_user`. Spawn schema is demo-owned (`nav_set_pose` after load). `hybrid_demo` smoke round-trips `smoke-m3.jlv` under the user root.

---

## Package roles

| Package | Owns | Does not own |
|---|---|---|
| **fs** | Content/user roots; open/write helpers | Registry handles, save schema |
| **assets** | Multi-handle registry + JPK1 pack mount/read + tex/mesh helpers | Demo content layout; zip/PCK |
| **platform_sdl** | Stock `SdlPlatform` + `SdlShell` soft present / mouse lock | Bus handlers, map content, PresentBackend draw |
| **scene** | Tile grid, cube SoA, optional `World*`, generation, hook bits, JLV1 blob + reset | Event ring, dirty API, collision bake, camera, fb draw |
| **bus** | Frame ring + phase dispatch (`EventBus` / `BusRunner`) | SDL poll (stock: `platform_sdl`) |
| **level** | Mutate/query walls, dirty + applied gen, seed/load, JLV1 file save/load | Tile storage (`scene`), bodies (`physics`), demo maps |
| **physics** | Tile AABB/circle resolve, wall grid bake (`PhysicsBackend`) | Player intent (nav), editor clicks (mapui) |
| **nav** | WASD sticky keys, floor pose, dir/plane/pitch, r3d bind | Mouse look polarity (look), mouse lock (mapui) |
| **look** | Relative mouse → yaw/pitch + clamp (`LookController`) | Movement; map-open gating (demo/mapui) |
| **graphics** | Soft ARGB fb, DDA 3D / full-frame 2D (`PresentBackend`) | Corner map overlay (mapui), SDL upload (`platform_sdl`) |
| **mapui** | M overlay, mouse-lock policy, click create/destroy | Full-frame 2D view (`gfx` `GFX_VIEW_2D`) |

**Scene hooks** (`SCENE_HOOK_EVENTS|PHYSICS|LEVEL|GRAPHICS`) are bit + optional `ud`. Hook gates inside `scene` are no-ops so packages avoid import cycles; the demo calls the sibling package when the bit is set.

---

## Frame loop / event flow

`app_frame` runs PhaseQueue slots. `hybrid_demo` registers three kinds and a `DemoBusRunner`.

```mermaid
sequenceDiagram
  participant SDL as platform_sdl.SdlPlatform
  participant Bus as engine.bus
  participant Runner as DemoBusRunner
  participant Nav as engine.nav
  participant Look as engine.look
  participant Map as engine.mapui
  participant Phys as engine.physics
  participant Lvl as engine.level
  participant Gfx as engine.graphics

  Note over SDL,Gfx: POLL
  SDL->>Bus: push KEY / MOUSE / MOUSE_MOVE / QUIT
  Bus->>Runner: dispatch INPUT
  Runner->>Nav: on_key
  Runner->>Map: on_key (M toggle)
  Runner->>Look: on_mouse_move (if lock)
  Runner->>Map: click (if map open)

  Note over SDL,Gfx: SIM
  Bus->>Runner: dispatch SIM (TICK)
  Runner->>Phys: phys_step (hook)
  Runner->>Nav: nav_step (if map closed)
  Runner->>Lvl: level_rebuild
  Lvl->>Phys: on_rebuild → phys_rebuild

  Note over SDL,Gfx: PRESENT
  Bus->>Runner: dispatch RENDER
  Runner->>Gfx: gfx_present
  Runner->>Map: mapui_draw on gfx fb
  Bus->>Bus: frame_end (clear ring)
```

After `app_frame`, the demo calls `sdl_shell_sync_mouse` from `mapui_wants_mouse_lock()` and `sdl_shell_present` to upload `gfx_fb`.

```
ASCII (same story):

  SdlPlatform ──push──► bus ring ──dispatch INPUT──► nav / look / mapui
                         │
  SIM: tick + phys_step + nav_step? + level_rebuild ──► phys_rebuild
                         │
  PRESENT: gfx_present (DDA|2D) ──► mapui_draw overlay ──► bus_clear
                         │
  SdlShell: mouse lock sync + texture.update(gfx_fb) + present
```

---

## Level ↔ physics ↔ nav

```mermaid
flowchart LR
  subgraph edit [Mutate]
    MapClick[mapui_click]
    LevelAPI[level_create/destroy/set]
  end
  subgraph host [Scene tiles]
    Tiles[scene.tiles + gen]
  end
  subgraph phys [Physics]
    Rebuild[phys_rebuild]
    Grid[coll_grid AABBs]
    Resolve[phys_try_move_*]
  end
  subgraph move [Nav]
    WASD[nav_step WASD]
    Pose[object Nav pose]
  end
  MapClick --> LevelAPI
  LevelAPI -->|dirty + gen bump| Tiles
  Tiles -->|level_rebuild when dirty| Rebuild
  Rebuild --> Grid
  WASD --> Resolve
  Resolve -->|level_solid / out pos| Pose
  Tiles --> Resolve
```

**Invariants**

- OOB / missing tiles read as **wall** (`scene_get_tile`).
- `level_*` marks dirty; `level_rebuild` requires `SCENE_HOOK_LEVEL` and calls `LevelRunner.on_rebuild`, then syncs applied gen.
- Stock pairing: `PhysLevelRunner` or demo runner → `phys_rebuild` (one AABB body per solid tile).
- Nav moves a circle through `phys_try_move_circle`; camera bind uses the same floor plane as resolve (`x,y`).

---

## PresentBackend presentation path

```mermaid
flowchart TB
  Cam[r3d camera from nav/look]
  Hook{SCENE_HOOK_GRAPHICS?}
  View{Gfx.view}
  DDA[gfx_dda_walls level_solid]
  Cubes[soft-mesh scene cubes]
  Tiles2D[gfx_draw_tiles_2d full frame]
  Fb[gfx ARGB fb + depth]
  Overlay[mapui_draw corner panel]
  SDL[SdlShell present]

  Cam --> DDA
  Hook -->|yes| View
  View -->|GFX_VIEW_3D| DDA --> Fb
  DDA --> Cubes --> Fb
  View -->|GFX_VIEW_2D| Tiles2D --> Fb
  Fb --> Overlay --> SDL
```

**Seams**

| Seam | Stock | Notes |
|---|---|---|
| `Platform` | `platform_sdl.SdlPlatform` | SDL poll → `bus_push_*`; relative drain via `plat_set_rel_drain` / `sdl_shell_sync_mouse`. |
| Soft present | `platform_sdl.SdlShell` | Window + streaming texture; `sdl_shell_present` uploads soft ARGB fb. |
| `PresentBackend` | `CpuPresent` / `VulkanPresent` | `begin_frame` / `present_2d` / `present_3d` / `end_frame`. Free helpers `gfx_begin_frame` / `gfx_end_frame` remain for non-iface call sites. |
| `GraphicsBackend` | `SoftGraphics` → `gfx_present` | Hot path prefers `gfx_dispatch_present` (iface cast optional). |
| Backend kind | `GFX_BACKEND_CPU` \| `VULKAN` | Vulkan-shaped stub still soft-draws until a real GPU bind. |

`mapui` overlay ≠ `GFX_VIEW_2D`: overlay is a small panel on the 3D (or 2D) fb; view mode replaces the whole frame.

---

## Map overlay vs 3D + look / input polarity

```mermaid
stateDiagram-v2
  [*] --> Play3D: map closed
  Play3D --> MapOpen: M edge down
  MapOpen --> Play3D: M edge down

  state Play3D {
    [*] --> Locked
    Locked: relative mouse on
    Locked: MOUSE_MOVE → look
    Locked: WASD → nav_step
  }
  state MapOpen {
    [*] --> Unlocked
    Unlocked: relative mouse off
    Unlocked: look ignored
    Unlocked: nav_step skipped
    Unlocked: LMB → create/destroy wall
  }
```

**Look polarity (JOG-261 defaults)**

| Input | Effect |
|---|---|
| Mouse right (`+dx`) | Turn right (positive yaw) unless `Look.yaw_invert=1` |
| Mouse up (`−dy`, SDL Y-down) | Look up (positive pitch) |
| Mouse down (`+dy`) | Look down |
| Default pitch | Slight look-down (`−LOOK_DEFAULT_PITCH_MAG`, applied via `*-1.0`) |
| Clamp | Configurable `[min,max]`, default ±85° |

Bus event payloads (INPUT):

| Type | `a,b,c,d` |
|---|---|
| `BUS_EV_KEY` | scancode, down, 0, 0 |
| `BUS_EV_MOUSE_MOVE` | dx, dy, 0, 0 |
| `BUS_EV_MOUSE` | fb_x, fb_y, button, down |

---

## Replaceable / extendable seams

| Interface | Package | Stock impl | Wired in hybrid_demo |
|---|---|---|---|
| `Platform` | platform_sdl | `SdlPlatform` | `sdl_platform` + `SdlShell` |
| `EventBus` + `BusRunner` | bus | `DefaultBus` | cast + `DemoBusRunner` |
| `LevelRunner` | level | `LevelNopRunner` / `PhysLevelRunner` | `DemoLevelRunner` → `phys_rebuild` |
| `PhysicsBackend` | physics | `TilePhysics` | cast smoke |
| `NavController` | nav | `DefaultNav` | cast + free `nav_*` on hot path |
| `LookController` | look | `DefaultLook` | cast smoke + free `look_on_mouse_move` |
| `PresentBackend` | graphics | `CpuPresent` / `VulkanPresent` | cast smoke; frame uses `gfx_present` |
| `GraphicsBackend` | graphics | `SoftGraphics` | cast smoke |
| `MapUiController` | mapui | `DefaultMapUi` | cast + free `mapui_*` |
| Scene hooks | scene | bitset + ud | all four bits set (`ud` null) |

Content replaceability: demos own grids via `level_load` / `level_seed_room` / JLV1 blobs + local seed helpers (`examples/hybrid_demo/seed.jog`). Engine does not ship a hybrid sample arena.

### External config surfaces (set after package `*_init`)

| Package | Setters |
|---|---|
| look | `look_set_sensitivity` / `look_set_pitch_limits` / `look_set_invert_yaw` / `look_set_default_pitch` |
| nav | `nav_bind_keys` / `nav_set_speed` / `nav_set_radius` / `nav_set_plane_scale` / `nav_set_eye_z` |
| mapui | `mapui_bind_toggle_key` / `mapui_set_layout` / `mapui_set_palette` |
| graphics | `gfx_set_backend` / `gfx_set_view` / `gfx_set_cube_half` / `gfx_set_palette_3d` / `gfx_set_palette_2d` |
| physics | `phys_init(tile_size, …)` |

---

## Caller wiring checklist (`hybrid_demo`)

1. `fs_init` / `fs_set_content_root` / `fs_ensure_user_root` (demo-owned roots)
2. `assets_init` (+ optional `pack_mount_content("content.jpk")` for ship layout)
3. `app_init` / `bus_init` / `world_init` / `scene_init`
4. `phys_init` / `gfx_init` / `mapui_init` / `look_init` (+ sens / clamp / default pitch / palettes / cube half)
5. `hybrid_seed_scene` (demo map + cubes); `phys_rebuild`
6. `nav_init` + speed/radius/FOV/eye + `nav_bind_keys` + `look_apply_default_pitch` + `nav_bind_camera`
7. `scene_set_hook` for EVENTS / PHYSICS / LEVEL / GRAPHICS
8. PhaseQueue: POLL / SIM / PRESENT → `DemoRunner`
9. `plat_sdl_init_video` / `sdl_shell_open` / `sdl_platform`
10. Loop: `app_frame` → `sdl_shell_sync_mouse` → `sdl_shell_present`

See package file headers under `engine/*/…jog` for public API notes that match this map.
