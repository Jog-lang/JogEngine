# Hybrid tile/cube demo shell — scene + replaceable event bus (JOG-252/253).
# Not Dust2; physics/level/graphics hooks land in later leaves.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.3.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
