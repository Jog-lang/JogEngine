# Hybrid tile/cube demo — scene + bus + level + physics + WASD + soft 3D + map (JOG-252…257).
# Not Dust2; click edit JOG-258; PresentBackend JOG-259.
module hybrid_demo
version 0.1.0
root main.jog
require jog_engine ../..
# Path-require local JogSDL for Scancode.M (JogSDL #40 / 0.1.4); packed jogz follows merge.
require jog_sdl ../../../JogSDL
link.linux SDL3
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib
