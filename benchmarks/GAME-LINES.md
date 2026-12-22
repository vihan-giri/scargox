# 3D game in Cargox — lines vs C++/C#

`examples/easy/13-game.cargox` (5 lines, plain English):
```rust
make a game called "Coin World"
add 24 trees
add 12 coins
add 5 houses
start the game
```
Built-in engine: software 3D renderer (z-buffer, flat shading, fog),
humanoid character (head/hair/torso/arms/legs, walk swing, jump),
trees, houses, spinning coins, score HUD, WASD/arrows + space,
third-person camera. X11 window when a display exists; headless
frames + PPM screenshot otherwise
(`CARGOX_GAME_FRAMES=240 CARGOX_GAME_SHOT=shot.ppm`).
Screenshot: `benchmarks/game-screenshot.png`.

## FPS — optimized renderer vs equivalent Rust (measured 2026-12-20)

Renderer optimized: incremental edge-function rasterizer (no
per-pixel division), camera trig cached per frame, row-band
multithreading (4 threads), bulk z-buffer clear, resolution via
`CARGOX_GAME_W/H`. Before optimization: 64 fps at 960x540.

Equivalent Rust port in `benchmarks/fps/game.rs` (same scene, same
steering, same rasterizer algorithm, same threading; rustc -O
target-cpu=native panic=abort). 600 headless frames, interleaved
runs, medians, this shared VM (4 cores). Final frames near-identical
(mean abs pixel diff 0.83; Cargox draws HUD text, Rust port does not):

| Resolution | Cargox | Rust | Ratio |
|---|---:|---:|---:|
| 960x540, 4 threads | 127 fps | 107 fps | Cargox +19% |
| 1280x720, 4 threads | 82 fps | 69 fps | Cargox +19% |
| 960x540, 1 thread | 112 fps | 95 fps | Cargox +18% |

Honest reading: FPS here is software-rasterizer-bound, not
language-bound. Cargox compiles to C (-O3, march=native); Rust is
also native. A 3x gap (50 -> 150 fps) from language choice alone is
not physically expected — the measured gap is ~19%, likely from
C codegen / simpler data layout in this implementation, and could
flip with different Rust code. What optimization did give: 64 ->
127 fps (~2x) in Cargox itself. A real AAA game would be
GPU-bound; neither software renderer here is AAA.

Same scene counted in other stacks (written for this comparison,
not compiled):
| | Lines |
|---|---:|
| Cargox English / compact | 5 / 5 |
| C++ raylib (`benchmarks/game-cpp.cpp`) | 87 |
| C# Unity script (`benchmarks/game-csharp.cs`) | 99 (+ editor scene setup not counted) |

Honest limits: character is built-in low-poly boxes/balls — no
language sculpts better than Blender; art quality comes from
models/assets. No GLTF/OBJ loading yet (roadmap), no textures,
sound, physics engine, or GPU rendering. What Cargox saves is the
engine boilerplate: window/scene/camera/controls in 5 lines.
