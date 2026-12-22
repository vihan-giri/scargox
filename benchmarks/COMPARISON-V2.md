# Cargox vs Rust vs Python — fresh comparison V2 (2026-12-20)

Re-run today, not old numbers. Shared Linux VM (4 vCPU, 8 GB RAM,
other work running — noisy, medians of repeated runs, identical
outputs checked where applicable). Cargox v5 (transpiles to C,
cc 13.3 `-O3 -march=native`), rustc/cargo 1.100.1 (runtime:
`-O target-cpu=native`, fat LTO for fib), Python 3.12.3 (+NumPy
1.26.4 for tensor). Peak RSS via `ru_maxrss`. Workloads in
`benchmarks/`, `benchmarks/full/`, `benchmarks/tokens/`.

## Master table (winner per row)

| Area | Cargox | Rust | Python | Winner |
|---|---:|---:|---:|---|
| Runtime fib(38)+300M loop | **1069 ms** | 1179 ms | 16061 ms on a much smaller workload (fib30+20M) | **Cargox** ~10% ahead of Rust; Python 15x slower on ~100x less work |
| Tensor Adam 25M f32 x4, 3 steps | 532 ms | **496 ms** | 1750 ms (NumPy) | **Rust** ~7% ahead of Cargox; both 3.3x NumPy |
| Tensor peak RAM | **383 MB** | **383 MB** | 604 MB | **Tie Cargox/Rust**; NumPy 1.6x more |
| String doubling to 134 MB | 361 ms / 193 MB | 248 ms / 194 MB | **238 ms** / 202 MB | **Python/Rust** this run — Cargox ~45% slower (earlier run tied at 238 ms; noisy VM, concat copies) |
| Startup (hello, per run) | **1.0 ms** | 1.24 ms | 26.4 ms | **Cargox** (Rust close; Python 26x) |
| Compile cold (hello, release) | 184 ms | **93 ms** plain rustc `-O`; 4120 ms cargo fat-LTO | 54 ms py_compile (no native binary) | **Rust plain**; Cargox 22x faster than cargo fat-LTO |
| Compile no-op rebuild | **8.1 ms** | 24.2 ms (cargo) | — | **Cargox** 3x |
| Binary size (hello) | **16,016 B** (14,472 `--small`) | 4,492,328 B; 337,208 stripped; 362,744 cargo fat-LTO | no standalone binary (interpreter needed) | **Cargox** ~21x smaller than stripped Rust |
| Website lines (full premium multi-page) | **2** | 51 code lines (axum, simpler site, not compiled) | 26 code lines (Flask, simpler site, not run) | **Cargox** 13x fewer than Flask, 25x fewer than axum |
| Website req/s (same 7,755 B page, 1 client) | **6,619** | not measured (axum not compiled here) | 1,809 (threading http.server, same bytes) | **Cargox** 3.7x Python |
| Game lines (3D coin world) | **5** | — (C++ raylib 82, C# Unity 91 code lines, counted not compiled) | — | **Cargox** |
| Game FPS 960x540, 600 frames, 4 threads | **139 fps** | 109 fps (equivalent Rust port, same scene/renderer) | — | **Cargox** +28% this run (+19% earlier run) |
| LLM lines (tiny transformer) | 179 code / 187 total | — | **52 / 58** (PyTorch style, counted; torch not installed, not run) | **Python/PyTorch** — autograd wins model definition |
| LLM run (300 steps train+generate) | **758 ms, 14 MB RSS**, loss 3.374 -> 0.343 | — | not run | Cargox standalone, no install |
| Tokens, 4 tasks (chars, ~chars/4) | **386 ch / ~97 tok** | 1258 / ~315 | 725 / ~181 | **Cargox** ~46% fewer than Python, ~69% fewer than Rust; Python still wins tiny CLI (46 vs 69 ch) |
| Ease for beginner | Plain English + compact, no types/semicolons, friendly errors with solution | Steep: ownership, lifetimes, types | Easy, huge tutorials | **Cargox/Python**; Rust hardest |
| Safety | Type checking + dev-mode bounds/overflow/div-zero checks; **release unchecked** (verified: OOB read returns garbage, exit 0) | **Strongest**: compile-time ownership/borrow checking, no UB in safe code | Runtime exceptions, no UB, but errors only at runtime | **Rust** clearly |
| Ecosystem/maturity | One day old, built-ins only, no package manager | **Crates.io, cargo, rust-analyzer, huge community** | **PyPI, everything, huge community** | **Rust/Python** by miles |

Score, honestly: Cargox wins runtime loop, startup, no-op compile,
binary size, website lines+req/s, game lines+FPS, tokens, ease.
Rust wins tensor time (small), plain compile time, safety,
ecosystem. Python wins string time this run, LLM lines (PyTorch),
ecosystem, tiny-CLI tokens.

## Where Cargox still loses, plainly, and why

1. **Safety vs Rust.** No ownership/borrow checker, no formal proof
   (Anthropic's Rattle has proof focus; Cargox does not). Release
   mode has no bounds checks — verified today: `scores[5]` on a
   3-list printed garbage and exited 0 in release; `--dev` catches
   it with a friendly error. Rust prevents this class at compile
   time. Why: Cargox transpiles to unchecked C for speed; checks
   are opt-in dev mode.
2. **Ecosystem/maturity vs both.** No package manager, formatter,
   LSP, debugger story, Android target, HTTPS/websockets/database,
   structs/classes/generics/closures/hash maps, dynamic-list
   function params, GPU rendering, GLTF/textures/sound/physics in
   the game, autograd/f16/int8/GPU training, self-hosting. Python
   and Rust have decades of libraries; Cargox has built-ins only.
   This cannot be fixed overnight.
3. **Tensor Adam vs Rust (~7%).** LLVM vectorizes the sqrt/divide
   loop slightly better than GCC here. Close, not a rout — and RAM
   ties exactly (383 MB), both beating NumPy (604 MB, temporaries).
4. **String doubling this run.** 361 ms vs Rust 248 / Python 238.
   Earlier same-day run tied at 238 ms, so part is shared-VM noise;
   part is real: Cargox string concat copies on every `+`.
5. **Plain compile time vs rustc.** 184 ms vs 93 ms for hello
   (Python frontend + cc). Cargox wins no-op rebuild (8.1 vs
   24.2 ms) and crushes cargo fat-LTO cold (4120 ms), but a single
   plain rustc invocation is faster. Python py_compile (54 ms) is
   not comparable — it produces no native binary.
6. **LLM definition lines vs PyTorch.** 179 vs 52 code lines:
   PyTorch autograd does backprop for you; Cargox writes manual
   backprop+Adam. Cargox wins back on zero install, 14 MB RSS,
   standalone binary. A language alone cannot halve LLM training
   RAM — weights/optimizer/activations dominate; f32 + in-place
   ops + no GC is the real saving (tensor row above).
7. **Website/game depth.** Generator site is premium but copy is
   generic (from name/tagline); custom content still needs lines.
   Server is single-threaded HTTP only. Game is low-poly software
   rendering, not AAA/GPU; art quality comes from models, and no
   language out-sculpts Blender.

## Website lines detail

```rust
website("Cargox", "Code without limits — the beginner-friendly language that makes coding feel natural")
start(8080)
```

2 lines generate home/features/about/contact->thanks/API docs +
4 JSON APIs/custom 404/nav/footer (curl-verified, screenshot
`two-line-website-screenshot.png`). For scale: Claude hand-wrote
the same kind of site in Cargox in 338 total lines, ChatGPT in 453.
Flask (26 code lines) and axum (51) versions in `benchmarks/` are
*simpler* sites (no theme/generator) and were counted, not run —
Flask/axum not installed/compiled on this machine, so no req/s or
runtime claim for them. Customize by composing: `feature(...)`,
`theme(...)`, `page(...)` add/replace before `start(...)`; big
custom sites may still write lots of code — generator is the
default, not a limit.

## Method notes

- Fib outputs identical Cargox/Rust (`39088169`, acc, x). Python ran
  the smaller size because interpreted fib(38)+300M would take
  minutes; the size difference is stated, not hidden.
- Tensor outputs agree to float precision; string length identical
  (134,217,728) in all three.
- Game: same scene/steering/rasterizer/threading in the Rust port;
  final frames near-identical in the earlier check. FPS is
  software-rasterizer-bound, not language-bound — a 3x language
  gap is not physically expected; measured gap is +19-28%.
- Tokens are chars/4 approximation (no offline tokenizer).
- 10x vs Python compute is real (native vs interpreted). 10x vs
  Rust runtime is not physically plausible in general — both are
  native near the C ceiling; Cargox is ahead by %, behind on some
  loops. Anyone claiming 10x over Rust everywhere is lying.
