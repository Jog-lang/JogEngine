# Hybrid tile/cube demo shell — scene + bus + dynamic level (JOG-252/253/254).
# Not Dust2; physics/graphics hooks land in later leaves.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.3.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
