# Hybrid tile/cube demo shell — scene ownership (JOG-252).
# Not Dust2; hooks for events/physics/level/graphics land in later leaves.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.3.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
