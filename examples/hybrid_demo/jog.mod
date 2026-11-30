# Hybrid tile/cube demo shell — scene + bus + level + physics (JOG-252…255).
# Not Dust2; graphics PresentBackend lands later.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.3.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
