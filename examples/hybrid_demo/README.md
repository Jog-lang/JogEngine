# hybrid_demo

Minimal JogEngine shell for a **tile/cube hybrid level** (JOG-252). Owns an `engine.scene` (tiles + cube props + World bind). Not Dust2.

Hooks for a replaceable event bus, dynamic level, physics, and graphics PresentBackend are registered as no-ops until later leaves land.

```bash
export JOG=~/.local/bin/jog-v2
export JOG_BUILD=~/.local/bin/jog-build

cd examples/hybrid_demo
"$JOG_BUILD" build -o out/hybrid_demo
JOGENGINE_HYBRID_SMOKE=1 ./out/hybrid_demo
```

Expect: `hybrid_demo smoke ok`. Interactive: window clears; Escape/quit to exit.
