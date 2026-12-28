# Speed comparison tables — Scargox vs Rust vs Blood vs Python (DRAFT)

Date prepared: 2026-12-26. Status: **draft only, not published, nothing
pushed.** Additions only: this file is new; no existing file, compiler, or
plain-English syntax was changed.

Honest rule used throughout: a number appears only if it was measured on
this machine (fresh run below, or an existing file in `benchmarks/` with
its date). Anything not measured is marked **not measured / need run**.
No Rust or Blood number was invented.

## 1. Fresh measured run — 2026-12-26 (current native Scargox)

Method:

- Machine: x86_64 Linux VM, 4 CPUs, 7,997 MB RAM total (shared machine,
  other work running, ~359 MB available at start — so treat absolute ms
  as noisy; interleaving + medians are the defence).
- Workload: recursive `fib(38)` + 300,000,000-iteration xorshift loop,
  same algorithm as `benchmarks/bench.rs`. Outputs verified identical
  for Scargox and Rust on every run:
  `39088169 / 153448325775 / -7315073438575712776`.
- Scargox: current shipped compiler (`./scargox build`, native machine
  code, self-hosted stage3). Source was the same algorithm rewritten in
  compact syntax with the loop inside a function — see the validator
  note in section 5; the checked-in `benchmarks/bench.scargox` does not
  build with today's compiler.
- Rust: rustc 1.100.1, `-O -C target-cpu=native -C codegen-units=1
  -C lto=fat -C panic=abort` (maximum-optimisation settings, same as the
  2026-12-20 comparison).
- Python: 3.12.3, **smaller workload** (`benchmarks/bench.py`:
  `fib(30)` + 20M loop). The full-size workload was not run in Python;
  it would take far longer and the smaller number already makes the
  point. Do not quote Python's row as same-size.
- Blood: **not measured / need run.** Blood is not installed on this
  machine and no Blood source exists in `benchmarks/`. See section 4.
- Timing: wall clock per process, 7 interleaved runs each for runtime
  (order alternated), 21 runs for startup, 5 builds for compile time.
  Median reported; full run lists in the appendix.

### Runtime — fib(38) + 300M xorshift (median of 7, lower is better)

| Language | Median | Range | Verdict |
|---|---:|---|---|
| Rust (fat LTO, native CPU) | **1,174 ms** | 1,165–1,270 ms | Fastest in this workload today |
| Scargox (native, current) | 1,418 ms | 1,363–1,488 ms | ~21% slower than Rust here (ranges do not overlap) |
| Python 3.12 (smaller: fib(30)+20M) | 14,857 ms | 14,707–15,006 ms (2 runs) | ~10x slower than Scargox on a much smaller workload |
| Blood | **not measured / need run** | — | Not installed; no number claimed |

Plain reading: on this one recursion + integer-loop workload, today's
native Scargox backend is behind Rust. That is the opposite direction
from the 2026-12-20 numbers in section 2, which came from the old
C-backend (gcc -O3) era. Both are reported; neither is a general
"language X is faster" proof — allocation, hashmap, string, SIMD, and
tensor workloads can rank differently and mostly need fresh native-era
reruns (section 6).

### Compile time — bench program (median of 5 builds, lower is better)

| Build | Median | Note |
|---|---:|---|
| Scargox `./scargox build` (native) | **18.9 ms** | Single file, no separate linker step |
| rustc plain `-O` | 126.5 ms | Closest like-for-like Rust row: Scargox ~6.7x faster to compile |
| rustc fat LTO + codegen-units=1 | 4,095 ms | Maximum optimisation; **not like-for-like** — do not quote the ~216x ratio as a fair win |
| Python | n/a | No native binary is produced; `py_compile` is not comparable |
| Blood | **not measured / need run** | — |

### Startup — hello program (median of 21 runs, lower is better)

| Language | Median |
|---|---:|
| Scargox | **0.42 ms** |
| Rust | 1.66 ms |
| Python 3.12 | 26.36 ms |
| Blood | **not measured / need run** |

### Binary size (measured 2026-12-26)

| Program | Scargox | Rust |
|---|---:|---:|
| hello | **2,368 B** | 289,760 B (stripped) |
| bench (fib+xorshift) | **3,376 B** | 1,935,896 B (not stripped) |

Python and Blood: no standalone binary measured (Python needs its
interpreter installed; Blood not measured / need run).

## 2. Historical measured tables — 2026-12-20 (C-backend era, NOT current)

Source files: `benchmarks/MULTILANG.md`, `benchmarks/COMPARISON-V4.md`,
`benchmarks/RUST-COMPARISON.md`, `benchmarks/FULL-COMPARISON.md`,
`benchmarks/RESULTS.md`. In that era Scargox transpiled to C and gcc
13.3 `-O3 -march=native` did the optimising, with a Python frontend.
The C backend and Python compiler were deleted on 2026-12-21
(self-hosted native backend since). **These numbers describe that old
compiler. They must not be published as today's speed** — section 1
shows the runtime ranking on the same workload has since flipped.

Runtime fib(38)+300M, post-fix rerun 2026-12-20 (median ms):
Scargox 1,036.6 · C++ 1,054.4 · C 1,066.8 · Zig 1,153.8 · Rust 1,154.5 ·
Go 1,307.5 · Bun 1,438.3 · Node 1,660.3 · Python smaller workload only
(fib(30)+20M ≈ 15.4 s). Blood: not measured (did not exist in the tree;
Blood repo was created 2026-12-12 per `GAP-ANALYSIS.md`, but it was
never run here).

Other 2026-12-20 measured rows (same caveat):

| Workload | Scargox (C-backend) | Rust | Python | Source |
|---|---:|---:|---:|---|
| String doubling to 128 MB | 65.5 ms | 212.8 ms | 266.5 ms | MULTILANG.md post-fix |
| Tensor Adam 25M f32, 3 steps | 442 ms | 466 ms | 1,217 ms (NumPy) | COMPARISON-V3.md / FULL-COMPARISON.md (sessions differ; FULL shows 723 median, best 453) |
| Array sum 25M f64 | 155 ms | 212 ms | 199 ms (NumPy) | FULL-COMPARISON.md (noisy, roughly tied) |
| File write+read 16 MB | 43 ms | 42 ms | 93 ms | FULL-COMPARISON.md |
| Website server, 50 clients | ~17,214 req/s | not measured | ~61 req/s (collapsed under load) | MULTILANG.md post-fix |
| Cold compile hello | 71–86 ms | 102–112 ms (rustc -O) | n/a | COMPARISON-V4.md |
| No-op rebuild | 9–12 ms | ~24 ms (cargo, V2 session) | n/a | COMPARISON-V4.md |

## 3. Recent measured rows — 2026-12-26 (native era, Python only rival)

| Workload | Scargox | Python+NumPy | Rust | Blood | Source |
|---|---:|---:|---|---|---|
| 2B-param streaming fill+sum, f32 buffer-reuse | 964/1,086 ms, 95.4 MB RSS | 3,347/3,595 ms, 126.4 MB | not measured / need run | not measured / need run | benchmarks/low-ram-llm/RESULTS-2B-FIX.md |
| Same, int8 + free_tensor | 236/238 ms, 23.8 MB | 2,315/2,381 ms, 54.9–55.1 MB | not measured / need run | not measured / need run | same |
| Same, bf16 + free_tensor | 1,005/1,044 ms, 47.6 MB | 6,069/6,178 ms (float16, different format), 78.8 MB | not measured / need run | not measured / need run | same |
| Toy chat LLM train+answer, 275,995 params | 167.9 s, 22.4 MB, loss 0.248 | 214.5 s, 61.5 MB, loss 0.132 | not measured / need run | not measured / need run | benchmarks/chat-llm/README.md |

Caveats carried from those files: fill+sum is not transformer training
or generation; bf16 vs float16 is not same precision; the low-RAM
compiler build used there was built from current source but not yet
swapped into the shipped stage3; Python's chat loss/answers were
better at the same steps. Rust/Blood rows for these workloads do not
exist — filling them needs new runs, not estimates.

## 4. Blood — what is known, and what is not

- Measured by us: **nothing.** Blood is not installed here, no Blood
  benchmark source exists in `benchmarks/`, and no Blood runtime,
  compile-time, startup, or binary-size number in this draft comes
  from a run on this machine.
- Vendor claims only (from `GAP-ANALYSIS.md`, Blood's own README,
  not independently reproduced): wasm benchmark module 25–27% smaller
  than Rust after gzip across 6 workloads, with speed withheld;
  `blood check` reuses query results (~0.2 s one-line change in a
  3.6M LOC tree). Neither is a speed number we can put in a table
  against Scargox.
- To measure Blood honestly, the run needed is: install Blood
  (pre-alpha, needs Clang 16+ toolchain per GAP-ANALYSIS.md), write
  the same fib(38)+300M xorshift, string, and tensor workloads in
  Blood, verify identical output, then interleave medians on this
  machine exactly as in section 1. Until then every Blood cell stays
  **not measured / need run**.

## 5. Blocker found while preparing this draft (not fixed here)

The checked-in `benchmarks/bench.scargox` (and
`benchmarks/multilang/bench.scargox`, same source) does not build with
the current compiler: it rejects `x ^= x << 13` with "Shift by 13 is
not allowed (use 0 to 63)". A minimal top-level
`x=88172645463325252` followed by `x = x ^ (x << 13)` fails the same
way, while the same code inside a function, or inside a loop after
mutation, builds and runs correctly — so this looks like a validator
constant-folding bug with a misleading message, not a syntax removal.
Plain-English syntax is unchanged by this draft. The fresh run in
section 1 used the function form and produced the identical checksum.
Fixing the validator and refreshing the checked-in bench source are
separate, approval-gated work; nothing was changed here.

## 6. What still needs a run before any of this is publishable

1. Blood: install + same workloads + interleaved medians (section 4).
2. Native-era reruns of the 2026-12-20 rows: string 128 MB, tensor
   Adam 25M, array sum, file I/O, website req/s — Scargox vs Rust vs
   Python, same session, identical outputs. Today's compiler is not
   the C-backend compiler those numbers came from.
3. Rust rows for the 2026-12-26 low-RAM/chat workloads, if those
   tables are ever shown next to Rust.
4. A quieter machine (or more repetitions) for the runtime row:
   section 1 ran with other work on a shared 4-CPU VM. The Scargox vs
   Rust ranges did not overlap, but absolute ms will move.
5. Python full-size fib(38)+300M: only if a same-size Python number is
   ever needed; expect minutes, not seconds. The smaller-workload row
   must stay labelled as smaller.

## Appendix — fresh run data (2026-12-26)

Runtime ms, in run order (interleaved, order alternated):
Scargox 1386.2, 1488.3, 1362.8, 1428.2, 1418.4, 1403.1, 1434.4
(median 1418.4). Rust 1174.2, 1169.0, 1269.9, 1164.5, 1211.8, 1174.0,
1218.6 (median 1174.2). Python smaller workload: 15006.4, 14707.3.

Compile bench ms: Scargox 36.5, 18.7, 18.0, 18.9, 20.7 (median 18.9;
first build includes cold cache). Rust fat LTO 3985.3, 4095.1, 4531.3,
4031.5, 4231.5 (median 4095.1). Rust plain `-O` 149.5, 125.4, 144.1,
122.2, 126.5 (median 126.5).

Startup hello ms medians (21 runs each): Scargox 0.42, Rust 1.66,
Python 26.36.

Reproduce: build `benchmarks/bench.rs` with the rustc flags in
section 1; build the same algorithm in Scargox compact syntax with
the xorshift loop inside a function taking the seed as a parameter
(section 5); run both interleaved, verify the three output lines
match, report medians. Python: `python3 benchmarks/bench.py`
(smaller workload, labelled).
