# Hybrid tile/cube demo — scene + bus + level + physics + WASD + soft 3D + map click-edit (JOG-252…258).
# Not Dust2; PresentBackend JOG-259.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
# Needs jog_sdl 0.1.5 (Scancode.M + mouse button events) — scripts/pack-deps.sh.
require jog_sdl ../../deps/jog_sdl-0.1.5.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
