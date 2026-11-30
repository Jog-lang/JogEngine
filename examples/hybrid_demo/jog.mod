# Hybrid tile/cube demo — scene + bus + level + physics + WASD + soft 3D (JOG-252…256).
# Not Dust2; full PresentBackend is JOG-259.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.3.jogz
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
