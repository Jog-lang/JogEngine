# Hybrid tile/cube demo — scene + bus + level + physics + WASD + mouse look + PresentBackend CPU + map.
# Demo content in seed.jog + floors.jog (kinds, 3 floors); floors_smoke.jog proves them; engine systems configured from main.jog (JOG-268). Not Dust2.
module hybrid_demo
version 0.1.0
root main.jog
source seed.jog
source floors.jog
source floors_smoke.jog
source levels.jog
require jog_engine ../..
# Needs jog_sdl 0.1.6 (Scancode.M/R, mouse buttons + wheel) — scripts/pack-deps.sh.
require jog_sdl ../../deps/jog_sdl-0.1.6.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
