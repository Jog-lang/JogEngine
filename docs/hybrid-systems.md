# Hybrid 2D/3D systems (what works today)

How the post–hybrid-stack packages interact in JogEngine `main`, as proven by `examples/hybrid_demo`. This is a **systems map**, not a redesign proposal: document only what exists.

| | |
|---|---|
| Packages | `engine.scene`, `bus`, `level`, `physics`, `input`, `nav`, `look`, `graphics`, `mapui`, `hybrid`, `audio`, `persist`, `render2d` UI kit, plus `fs` / `platform_sdl` / `assets` |
| Proof demo | `examples/hybrid_demo` (`JOGENGINE_HYBRID_SMOKE=1`) |
| Frame runner | `engine.app` + `engine.core` PhaseQueue (`POLL` / `SIM` / `PRESENT`) via `engine.hybrid` register |
| Offline shell | `engine.fs` + `platform_sdl` + `assets` registry (+ debug hot-reload) + JPK1 pack stack (base + L3 overlays) + JLV1 level blobs + JPF1 prefabs + action map + audio clips + persist blobs + soft-FB UI kit + hybrid register |
| GPU walls | `engine.render3d` `wall_mesh_*` + `r3d_gpu_upload_walls_from_scene`; hybrid `JOGENGINE_PRESENT=vulkan` |
| Mesh collision | `engine.collision` `cm_*` static BVH + capsule/sphere vs tris; `phys_rebuild` bakes wall boxes; `phys_try_move_circle` resolves via mesh when BVH ready |
| Not covered | gamepad |

Import as `jog_engine.engine.<pkg>`. Hot paths stay scalar / SoA (no struct returns). Package-owned mutable state uses Jog `object` singletons (`Look`, `Nav`, `MapUi`, `Gfx`, `R3dCam`, `Mesh`, `AssetReq`, `Assets`, `Pack`, `Fs`, `Plat`) with `*_` free fns as the exportable API. Prefer `object` for multi-field package state; tip also allows `var g: Struct` after JOG-267 / Compiler #82.

**Std helpers (JOG-265):** LE pick/poke goes through `std.bytes` (`write_u32_le` / `read_u64_le`, …); capped file loads use `std.io.read_into`. Milli-unit `pokef`/`peekf` wrappers stay engine-local (`MILLI_SCALE`) until IEEE f64 bitcast lands. Prefer `std.math` / `std.os` over demo-local abs/min/env externs.

**Go-style reshape (JOG-266):** `engine.assets` → `texture.jog` / `assets.jog` / `mesh.jog`; `engine.collision` → `collision.jog` + `collision3.jog` + `mesh_bvh.jog`; `engine.render3d` → `render3d.jog` + `softmesh.jog` + `mesh_draw.jog` (+ `gpu_present.jog`). Named `ARGB_OPAQUE` / `MILLI_SCALE`. Replaceable iface seams unchanged.

**Demo extract (JOG-268):** Sample arena / prop cubes live in `examples/hybrid_demo/seed.jog`. Engine keeps generic `level_seed_room` / `level_load` / mutate APIs. Palettes, cube half-extent, nav FOV/eye height, look/mapui knobs are set from the demo after init.

**Offline M1 + M4:** `engine.fs` sets a content root (`fs_set_content_root` / `fs_open_content` / `fs_content_path`) and a writable user root (`fs_ensure_user_root` / `fs_user_path`). `engine.platform_sdl` supplies stock `SdlPlatform` (SDL → bus) plus `SdlShell` (window + streaming texture upload + relative-mouse sync). `hybrid_demo` configures sizes/title and still owns map content.

**Offline M2 + M6:** `engine.assets` multi-handle registry (`assets_init` / `assets_load_raw` / `assets_load_ppm` / `assets_release`, gen+status SoA). Ship pack format is **JPK1** (custom uncompressed, not zip — Jog std has no zip codec): magic `JPK1` + version + sequential path/data entries. Runtime: `pack_mount_content` / `pack_open` / `pack_exists`; content reads prefer mounted pack then `fs_open_content` (`assets_read_content`). Cook: `scripts/pack-assets.py`; assemble `dist/<demo>/`: `scripts/assemble-dist.sh`. `hybrid_demo` proves loose `content/` + `content.jpk`.

**Offline L3:** Mod / DLC packs (Godot extra-PCK style). `pack_mount_*` installs the base layer (clears prior stack); `pack_overlay_content` / `pack_overlay_path` append up to `PACK_LAYER_CAP` (4) overlays. Lookups (`pack_exists` / `pack_open` / `assets_read_content`) search highest layer first so later packs override earlier paths. `pack_layer_count` / `pack_unmount` manage the stack. Demos own overlay content; `hybrid_demo` cooks `mod.jpk` from `content_l3/` and smoke-proves override + new-path load.

**Offline M3 + S3:** Level/scene blob format **JLV1** (LE): magic `JLV1` + version + `map_w`/`map_h`/`cube_n` + flags + spawn pose (milli) + tile bytes + cube SoA (`x/y/z` milli + kind). Dims must match the live `Scene` (no resize). APIs: `Scene.save_blob` / `Scene.load_blob` / `Scene.reset` / `Scene.blob_size` / `SceneBlob` spawn getters; `level_save` (user root) / `level_load_file` (content) / `level_load_user` / `level_apply_blob` / `level_reset_scene` / `level_load_user_rebuild` (marks dirty → `LevelRunner` → `phys_rebuild`). `engine.fs` adds `fs_open_user` / `fs_write_user`. Spawn schema is demo-owned (`nav_set_pose` after load). `hybrid_demo` smoke round-trips `smoke-m3.jlv` under the user root.

**Offline M5:** `engine.input` action map (keyboard first): `input_bind(action, scancode)`, `input_on_key`, `input_down` / `input_just_pressed` / `input_consume_pressed`, play/map mode (`INPUT_MODE_PLAY` / `INPUT_MODE_MAP`). Stock actions: `ACTION_MOVE_*` / `ACTION_STRAFE_*` / `ACTION_TOGGLE_MAP`. `nav_step` reads move actions in play mode; `mapui_poll_actions` consumes toggle; `look_on_mouse_move` gates on play mode. `hybrid_demo` owns binds (W/A/S/D + M).

**Offline S1:** `engine.audio` clip table + `AudioBackend` seam. Clips are S16LE PCM handles (`audio_clip_beep` / `audio_clip_load_raw` via content/pack). Voices: `audio_play` / `audio_stop` / `audio_stop_all` (one-shot or loop, `AUDIO_BUS_SFX` / `AUDIO_BUS_MUSIC`, milli volumes). Main-thread only: `audio_pump` mixes → `PutAudioStreamData` (no callback `go`). Stock `StreamAudio` (`audio_init`) vs silent `MuteAudio` (`audio_init_silent`) for mute/tests. `hybrid_demo` smoke uses silent backend + beep clip (device-free).

**Offline S2:** `engine.persist` capped save/settings blobs under the user root (`persist_write` / `persist_read` / `persist_exists`, `PERSIST_BLOB_CAP`). Routes through `engine.fs` (`fs_write_user` / `fs_open_user` / `fs_user_exists`); game owns schema (binary fine — no JSON required). Level/scene blobs stay in `engine.level` / `engine.scene`. `hybrid_demo` smoke round-trips a local `SET1` settings blob.

**Offline S4:** Soft-FB immediate UI kit on `engine.render2d` (`ui.jog`): bordered panel (`r2d_ui_panel_border`), built-in 5×7 glyph-strip text (`r2d_ui_text` / `r2d_ui_glyph`), and button hit-test helpers (`r2d_ui_hit` / `r2d_ui_button` / `r2d_ui_button_label`). Bind the soft fb with `r2d_bind_fb` first. Demos own labels; no Node UI. `hybrid_demo` smoke draws a panel + `UI` label + clickable `OK` button with synthetic pointer coords.

**Offline S5:** Package register bundle on `engine.hybrid` (Bevy Plugin analogue for PhaseQueue). `hybrid_bind(scene, world, player)` + `hybrid_bind_hooks(scene)` + `hybrid_register()` wires `HYBRID_KIND_POLL` / `SIM` / `PRESENT` into the PhaseQueue in one call. Stock `HybridRunner` / `HybridBusRunner` (or free `hybrid_poll` / `hybrid_sim` / `hybrid_present` + `hybrid_bus_on_event`) run the hybrid stack; demos may wrap for smoke counters / bus injects. SystemRunner is still passed to `app_frame` each tick (PhaseQueue stores kind+ud only). `hybrid_demo` uses the register path.

**Offline S6:** Headless asset cook pipeline (OBJ/PNG → engine formats). Repo tools: `scripts/cook-obj.py` (Wavefront → cooked triangulated OBJ + optional GPU `meshbin`) and `scripts/cook-png.py` (PNG → P6 PPM and/or `ARGB` blob). Outputs land under each demo’s **content root** (JOG-268 — never into `engine/`). Deterministic byte output; prove with `scripts/prove-cook.sh` on `scripts/fixtures/cook/`. Consumption: hybrid loads cooked PPM via `assets_load_ppm` / `fs`+JPK (`content/checker.ppm`); dust2 loads cooked OBJ via `mesh_load_obj` and `meshbin` via `r3d_gpu_upload_meshbin` (`examples/dust2_fps/assets/`). Pack cooked trees with `scripts/pack-assets.py`. Dust2’s `tools/cook_obj.py` is a thin wrapper over `scripts/cook-obj.py`.

**Offline L1:** Prefab / instantiate props (**JPF1**). PackedScene-style nesting without Node trees: relative cube-prop blob (same milli + `x/y/z/kind` record as JLV1 cubes) + instantiate into a live `Scene` at an origin offset; optional `World` entities (`World.create` + `Transform3`). APIs in `engine.scene` (`prefab.jog`): `prefab_write_header` / `prefab_write_prop` / `prefab_capture` / `prefab_valid` / `prefab_instantiate` / `prefab_instantiate_world` / `prefab_destroy_last_entities` + last-instance getters. Local prop indices are stable in the blob; world entity ids are stable across destroy + re-instantiate when the same free slots remain (`World.clear` available for full reset). `hybrid_demo` owns a two-prop pair (`hybrid_prefab_pair_blob`) and smoke round-trips `smoke-l1.jpf` under the user root.

**Offline L2:** Debug hot-reload for assets (Raylib-style). `engine.assets` keeps a loose-content fingerprint (`mtime` stamp) per live RAW/PPM handle; `assets_debug_hot_reload(1)` gates `assets_hot_reload_poll`, which reloads changed files in place (same handle, gen bump) and cancels in-flight async PPM via IO generation when the path matches. `assets_debug_bump_mtime` / `assets_reload` cover simulated stamp bumps and explicit reload. Content-relative mesh loads (`mesh_load_content`) track the same stamp/gen on the mesh singleton and participate in the same poll. Pack-mounted entries are immutable (stamp watches `fs` content root only). Release leaves hot-reload off. `hybrid_demo` smoke rewrites `content/smoke-l2.ppm` / `.obj`, proves file-change + bump + cancel.

**Offline L3 (mod/DLC):** See M2/M6 + L3 note above — stacked JPK1 overlays.

**Offline L4:** Archetype-style SoA on `engine.world` (Bevy-shaped evolution without ClassDB/reflection). Component-mask bits (`COMP_TRANSFORM2` / `COMP_TRANSFORM3` / `COMP_VELOCITY2` / `COMP_HEALTH` / `COMP_TAG`) group entities into exact-mask tables (`ARCH_CAP`). `World.spawn(mask)` / `World.despawn`; query via `World.arch_matches` / `World.query_count` / `World.query_nth` (superset). Existing `World.create` stays mask-less compatible; Transform2/3 SoA columns unchanged. Generic velocity/health/tag SoA hosted for demos. `hybrid_demo` smoke spawns distinct masks and iterates matching archetypes. L5–L7 won't implement.

---

## Package roles

| Package | Owns | Does not own |
|---|---|---|
| **fs** | Content/user roots; open/write/exists helpers | Registry handles, save schema |
| **assets** | Multi-handle registry + JPK1 pack stack (base + overlays) + tex/mesh helpers + debug hot-reload | Demo content layout; cook tools (`scripts/cook-*`); zip/PCK; release hot-reload |
| **platform_sdl** | Stock `SdlPlatform` + `SdlShell` soft present / mouse lock | Bus handlers, map content, PresentBackend draw |
| **world** | Entity id+gen, Transform2/3 SoA, L4 archetype mask tables + spawn/query | ClassDB/reflection ECS; dynamic component add/remove beyond respawn |
| **scene** | Tile grid, cube SoA, optional `World*`, generation, hook bits, JLV1 blob + reset, JPF1 prefab instantiate | Event ring, dirty API, collision bake, camera, fb draw |
| **bus** | Frame ring + phase dispatch (`EventBus` / `BusRunner`) | SDL poll (stock: `platform_sdl`) |
| **level** | Mutate/query walls, dirty + applied gen, seed/load, JLV1 file save/load | Tile storage (`scene`), bodies (`physics`), demo maps |
| **physics** | Tile AABB/circle resolve, wall grid bake (`PhysicsBackend`) | Player intent (nav), editor clicks (mapui) |
| **input** | Action↔scancode binds, pressed/edge, play/map mode | SDL poll; gameplay rules |
| **nav** | Floor pose, dir/plane/pitch, r3d bind; move from actions | Raw scancodes; mouse look polarity (look) |
| **look** | Relative mouse → yaw/pitch + clamp (`LookController`); play-mode gate | Movement; map overlay |
| **graphics** | Soft ARGB fb, DDA 3D / full-frame 2D (`PresentBackend`) | Corner map overlay (mapui), SDL upload (`platform_sdl`) |
| **mapui** | Overlay, mouse-lock policy, click create/destroy; toggle via action | Full-frame 2D view (`gfx` `GFX_VIEW_2D`); key binds (demo/`input`) |
| **hybrid** | PhaseQueue register + stock POLL/SIM/PRESENT runners / bus wiring | Demo content, binds, smoke injects, save schema |
| **audio** | Clip table, voices, bus volumes, `AudioBackend` pump | WAV decode helpers; callback mix; game music logic |
| **persist** | Capped blob write/read/exists under user root | Save schema; JSON codec; level/scene blobs |
| **render2d** | Atlas/sprites + soft-FB UI kit (panel/text/button) | Game menus/layout; Node tree; SDL widgets |

**Scene hooks** (`SCENE_HOOK_EVENTS|PHYSICS|LEVEL|GRAPHICS`) are bit + optional `ud`. Hook gates inside `scene` are no-ops so packages avoid import cycles; the demo calls the sibling package when the bit is set.

---

## Frame loop / event flow

`app_frame` runs PhaseQueue slots. `hybrid_demo` calls `hybrid_register()` (three kinds) and wraps stock hybrid slots with a `DemoBusRunner` for smoke counters.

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
  Runner->>Input: on_key + clear edges per POLL
  Runner->>Nav: poll move-action edges
  Runner->>Map: poll TOGGLE_MAP
  Runner->>Look: on_mouse_move (play mode)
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

  SdlPlatform ──push──► bus ring ──dispatch INPUT──► input → nav / look / mapui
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

- OOB / missing tiles read as **wall** (`Scene.get_tile`).
- `level_*` marks dirty; `level_rebuild` requires `SCENE_HOOK_LEVEL` and calls `LevelRunner.on_rebuild`, then syncs applied gen.
- Stock pairing: `PhysLevelRunner` or demo runner → `phys_rebuild` (one AABB body + 12 collision tris per solid tile → BVH).
- Nav moves a capsule (vertical, height 1) through `phys_try_move_circle` → mesh BVH when ready; camera bind uses the same floor plane as resolve (`x,y`).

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
| Backend kind | `GFX_BACKEND_CPU` \| `VULKAN` | Vulkan draws GPU wall meshes when `r3d_gpu_*` ready; else CPU DDA fallback. |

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
| `AudioBackend` | audio | `StreamAudio` / `MuteAudio` | cast smoke (silent); free `audio_*` |
| Scene hooks | scene | bitset + ud | all four bits set (`ud` null) |

Content replaceability: demos own grids via `level_load` / `level_seed_room` / JLV1 blobs + local seed helpers (`examples/hybrid_demo/seed.jog`). Engine does not ship a hybrid sample arena.

### External config surfaces (set after package `*_init`)

| Package | Setters |
|---|---|
| look | `look_set_sensitivity` / `look_set_pitch_limits` / `look_set_invert_yaw` / `look_set_default_pitch` |
| input | `input_bind` / `input_set_mode` (demo-owned scancodes) |
| nav | `nav_set_speed` / `nav_set_radius` / `nav_set_plane_scale` / `nav_set_eye_z` (+ optional `nav_bind_keys`) |
| mapui | `mapui_set_layout` / `mapui_set_palette` (+ optional `mapui_bind_toggle_key`) |
| graphics | `gfx_set_backend` / `gfx_set_view` / `gfx_set_cube_half` / `gfx_set_palette_3d` / `gfx_set_palette_2d` |
| physics | `phys_init(tile_size, …)` |
| audio | `audio_init` / `audio_init_silent`; `audio_set_master` / `audio_set_bus` / `audio_mute` |

---

## Caller wiring checklist (`hybrid_demo`)

1. `fs_init` / `fs_set_content_root` / `fs_ensure_user_root` (demo-owned roots); optional `persist_init`
2. `assets_init` (+ optional `pack_mount_content("content.jpk")` and `pack_overlay_content("mod.jpk")` for ship/DLC layout)
3. `app_init` / `bus_init` / `World.init` / `Scene.init`
4. `phys_init` / `gfx_init` / `input_init` / `mapui_init` / `look_init` (+ sens / clamp / default pitch / palettes / cube half)
5. `input_bind` for move + toggle actions; `input_set_mode(PLAY)`
6. `hybrid_seed_scene` (demo map + cubes); `phys_rebuild`
7. `nav_init` + speed/radius/FOV/eye + `look_apply_default_pitch` + `nav_bind_camera`
8. `hybrid_bind(scene, world, player)` + `hybrid_bind_hooks(scene)` + `hybrid_register()` (S5)
9. Loop runner: stock `HybridRunner`, or demo wrapper calling `hybrid_poll` / `hybrid_sim` / `hybrid_present`
10. `plat_sdl_init_video` / `sdl_shell_open` / `sdl_platform`
11. Loop: `app_frame` → `sdl_shell_sync_mouse` → `sdl_shell_present`

See package file headers under `engine/*/…jog` for public API notes that match this map.


## Floors, tile kinds and jump

- `engine.level`: `TileKinds` is a generic registry (id, name, vertical profile, colour, has_floor); `Scene` is multi-layer (per-cell kind + rotation per floor); `LevelMesh` is the triangle soup built from it and shared by the CPU raster, the GPU upload and the collision BVH. The engine does not know any kind by name.
- `engine.physics` / `engine.nav`: the mesh character controller adds gravity, step-up, jump (`Input.consume_pressed(ACTION_JUMP)`, apex fraction configurable), a kill plane and spawn respawn.
- `engine.mapui`: floor selection (`MapUi.wheel`), generic palette (`palette_add` / `palette_select`, automatic erase entry), `rotate`, `click`.
- The example (`examples/hybrid_demo/floors.jog`) registers Wall, Half wall, Slope and Hole, seeds three floors and owns the rules (a slope needs a Hole above its high half).
- The runtime bump heap is 16 MiB (level mesh + BVH SoA need about 2.3 MB).
