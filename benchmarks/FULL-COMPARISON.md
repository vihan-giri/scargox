# Cargox vs Python vs Rust — full comparison (2026-12-20)

Machine: shared Linux VM, 4 vCPU, 8 GB RAM (other work running, so
numbers are noisy — medians of repeated runs, identical outputs
checked). Versions: Cargox v4 (cc 13.3 -O3 -march=native), rustc
1.100.1 (-O, fat LTO, codegen-units=1, target-cpu=native for runtime),
Python 3.12.3 (+NumPy for tensor/array). Peak RSS via ru_maxrss.
Workloads in `benchmarks/full/` + `benchmarks/bench.*`.

## Runtime (median ms, lower is better)
| Workload | Cargox | Rust | Python | Verdict |
|---|---:|---:|---:|---|
| fib(38)+300M loop | 1058 | 1165 | 14758 (smaller: fib30+20M) | Cargox ~9% ahead of Rust; Python 14x slower on a ~100x smaller workload |
| Tensor Adam 25M f32 x4 arrays, 3 steps | 723 (best 453) | 463 | 1217 (NumPy) | Rust ahead ~1.3-1.6x; Cargox ahead of NumPy |
| Array sum 25M f64 | 155 | 212 | 199 (NumPy) | noisy, roughly tied |
| String doubling to 134 MB | 238 | 261 | 253 | tied; Cargox leak fixed |
| File write+read 16 MB | 43 | 42 | 93 | tied with Rust, 2.2x Python |
| Startup (hello) | 1.5 | 1.8 | 26.7 | Cargox/Rust tied, ~18x Python |

**Honest rule:** vs Python, 10x+ runtime is real for compute loops
(native vs interpreted). Vs Rust, 10x is physically impossible in
general — both compile to native code near the C ceiling. Cargox is
ahead by % on some workloads, behind on tensor Adam (LLVM
vectorizes the sqrt/div loop better than GCC here).

## Peak memory (MB, lower is better)
| Workload | Cargox | Rust | Python |
|---|---:|---:|---:|
| Tensor Adam 25M (4x f32 = 400 MB data) | 383 | 383 | 604 (NumPy temporaries) |
| String doubling 134 MB | 193 | 194 | 202 |
| Array sum 25M f64 | 192 | 193 | 222 |
| File 16 MB | 34 | 34 | 58 |

Before this phase Cargox could not run the tensor test at all and
leaked to 258 MB on strings. Now: f32 dynamic arrays + in-place ops
match Rust exactly on tensor RAM and beat NumPy by 37%. A language
alone cannot halve LLM training RAM (weights/optimizer/activations
dominate); f32 storage + no temporaries + no GC is the real saving.

## Compile time (median ms, hello program)
| | Cargox | Rust/Cargo | Python |
|---|---:|---:|---:|
| Cold release | 171 | 3913 (cargo fat-LTO) / 92 (rustc plain -O) | 51 (py_compile, no native binary) |
| One-line edit release | 159 | 3899 (cargo fat-LTO) / 118 (cargo debug) | — |
| Dev/fast edit | 157 | 95 (rustc debug) | — |
| No-op rebuild | **7.7** | 23.7 (cargo) | — |

Cargox no-op now beats Cargo (shell cache, no Python startup).
Cold/edit: Cargox beats fat-LTO release by ~23x but that is not
like-for-like; plain rustc -O / debug is faster than Cargox's
Python-frontend + cc path. Python startup floor here: ~13 ms;
self-hosting the compiler would remove most of the frontend cost.

## Binary size
| Program | Cargox | Rust |
|---|---:|---:|
| hello | 16,016 B | 1,932,720 B |
| tensor | 16,056 B | 2,038,744 B |
| 10k-line program | 16,016 B | 4,492,928 B |

Cargox binary is ~120x smaller. Python has no binary — it needs the
interpreter + libraries installed to run anything.

## Lines to write (same work)
| Task | Cargox compact | Cargox English | Python | Rust |
|---|---:|---:|---:|---:|
| Website (home/about/api, themed) | 5 | 5 | 16 (Flask, unthemed) | 12 (axum, unthemed) |
| Tensor Adam step 1M | 6 | — | 9 (NumPy) | 15 |
| File word-count tool | 3 | 3 | 3 | 6 |
| CLI sum args | 3 | 5 | 2 | 5 |
| 3D game scene | 5 | 5 | — | 87 (C++/raylib) |
| Tiny LLM train+generate | 187 | — | 58 (PyTorch) | — |

Python still wins tiny CLI one-liners and PyTorch wins model
definition (autograd + classes). Cargox wins website/game/tensor
setup. Detail: TOKENS.md, GAME-LINES.md, LLM-LINES.md.

## Safety / ecosystem / maturity (honest)
| Area | Cargox | Rust | Python |
|---|---|---|---|
| Memory safety | dev-mode bounds/overflow/div-zero checks with friendly errors; release unchecked | compile-time ownership, always safe | runtime checks, GC |
| Ecosystem | builtins only (web/game/ML/file/string) | crates.io huge | PyPI huge |
| Graphics | built-in low-poly 3D game | wgpu/bevy etc. | pygame etc. |
| Android | none yet | supported | Kivy/BeeWare |
| Package manager | none (pack bundles instead) | Cargo | pip |
| Maturity | days old, 79 tests | production | production |

Ecosystem/maturity cannot become 10x overnight. What was added this
round: dynamic tensors, memory freeing, dev safety checks, themes/
static/cookies, game engine, ML core + tiny LLM, playground, voice
dictation, pack bundles. Still missing: structs/generics/modules/
hash maps, HTTPS/websockets/DB, Android, package manager, LSP,
formatter, f16/int8 tensors, GPU.
