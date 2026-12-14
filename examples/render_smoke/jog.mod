# JOG-003.02: engine.render smoke (CPU + forced fallback + local Vulkan).
module render_smoke
version 0.1.0
root main.jog
require jog_engine ../..
require jog_sdl ../../deps/jog_sdl-0.1.6.jogz
link.linux SDL3
libdir.linux .
libdir.linux ../../prefix/lib64
libdir.linux ../../prefix/lib