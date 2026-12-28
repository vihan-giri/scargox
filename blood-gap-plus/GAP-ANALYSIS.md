# Blood (anomalyco/blood) vs Scargox — gaps BEYOND the excluded list

Date: 2026-12-26. Sources: Blood repo README (12,884 stars, 482 forks at crawl,
created 2026-12-12, MIT, early pre-alpha) https://github.com/anomalyco/blood
plus secondary coverage (sinaneldem.tr, flaviocopes.com, dev.to, aifrontierpost).
Vendor numbers below are Blood's own, not independently reproduced by us.
Excluded per task (not analysed, HTTPS fix not done): OS support, memory
safety/ownership/linear types, LSP/debugger/package manager, syntax taste,
community size, HTTPS/TLS.

## Other gaps where Blood is ahead

| # | Gap | Blood (evidence) | Scargox today (evidence in tree) | Prototype here |
|---|---|---|---|---|
| 1 | WebAssembly target | Native + freestanding `wasm32-unknown-unknown`; benchmark module 25–27% smaller than Rust after gzip (vendor, 6 workloads, speed withheld) | README roadmap: "no wasm target yet"; targets are x86_64/ARM64/Win/macOS subsets + APK | `wasm/` hand-encoded .wasm emitter, run in Node ✅ |
| 2 | Typed effects / services | `fn f() needs {std.sys.Fs} fails {IoError}`; `provide {MemFs / Clock.Fixed / Tasks.Deterministic}` swaps impl, resolved at compile time; failure row in signature | Builtins (`read/save/time_ms/https_get/run_cmd…`) callable anywhere, undeclared; no service swap for tests | `effects/` checker (annotation-based) + provide registry ✅ |
| 3 | Property-based testing | Built-in: `(seed, mut random: std.Tape)`, generated input, shrinking (535→1 row example), `--replay` token | `testing` library exists among 903, but no generator/shrink/replay in compiler or AGENTS.md | `property/` shrink+replay ✅ + runnable `.scargox` example |
| 4 | Model checking | `verify` lib explores every reachable state of finite model, shortest path to violation (airlock) | No state-space checker; validate.scargox rejects definite errors only | `modelcheck/` BFS + shortest counterexample ✅ |
| 5 | Incremental check + test selection | Query-based store; `blood check` reuses results (~0.2s one-line change in 3.6M LOC, vendor); `blood test` skips unaffected tests; cache outside repo, size-capped | `check` is codegen-free/fast, but no dependency cache or affected-test selection found | `incremental/` hash+dep selection ✅ |
| 6 | GPU native UI | `ui` draws native windows on GPU (controls/layout/text/animation, 64-line checklist app), `ui.web` for browser, `tui/terminal/vt/motion` | Software renderer (engine v2 HDR/PBR approx, X11 game, HTML engine game, Android/Win app DSL); no GPU UI toolkit, no TUI kit | Roadmap only (`ROADMAP.md`) — not feasible additions-only |
| 7 | Stdlib depth (not count) | Same-repo deep libs: `bsqlite` (SQLite in Blood), `pg`, `redis`, `kv`, `grpc`, `jsonrpc`, `otel`, `metrics`, toml/yaml/cbor/msgpack/proto, deflate/gzip/zstd/lz4/xz/snappy/zip/tar, `regex/diff/fuzzy/syntax`, `image/audio` | 903 libs / 8,731 fns breadth, zero-install — but many are formula/helper depth; SQLite+JSON+https_get built in, no pg/redis/grpc/otel/zstd/regex-engine depth evidenced | Depth audit note in `ROADMAP.md`; signatures scan ✅ |
| 8 | Agent packaging | `skills/blood/SKILL.md` (218 lines, Write/Not table), ~26,900 lines machine-readable signatures, offline `blood guide` one-screen, `blood map`/`show --sig`, scaffold writes AGENTS.md telling agent to check+test | Already strong: `AGENTS.md`, `PROMPT-FOR-ANY-AI.md`, `llms.txt` — but no installable SKILL.md package, no generated signature index, no `guide` command | `agent/SKILL.md` + `GUIDE.md` + `signatures.py` ✅ |
| 9 | Diagnostics for agents | Stable refusal codes (`use_after_move`, `live_view`…), diagnostics name exact fix, seconds edit→verdict loop | Friendly line:col + underline + solution + `check --json` already; gap = stable codes + machine-applicable fix field | `verify/diagnostics.py` ✅ |
| 10 | Structured concurrency | `scope/fork/all/race/race_ok/with_timeout/par_map`, scope waits for all, race cancels loser; deterministic virtual-time scheduler for tests | fork_process/shared_zeros/parallel render bands + multi-thread HTTP pool; no scoped task API, no deterministic scheduler | `concurrency/` virtual-time scope/race/all/timeout ✅ |
| 11 | Refinement types + contracts | `type Month = u8 where self>=1 && self<=12`, literal rejected at compile time, `.check` at boundary; requires/ensures (runtime, not proof — their own caveat) | Typed mode + validate pass (definite index/arith errors); no user refinement types | `verify/refinement.py` ✅ (runtime boundary check) |
| 12 | Compile-time derive | `@derive(std.Json/Eq/Show/sql.Row/http.Api/cli…)` generates codec+router+client from one definition; API test without socket | Dense generators (website/game/app/LLM) are Scargox's strength, but no user-type derive for JSON/SQL/CLI/HTTP from a record | `derive/` generator prototype ✅ |
| 13 | Explicit SIMD / perf surface | `std.simd.u8x32` → AVX2 with bounds-check hoisting; bench/profile/lint in one CLI; dogfood apps `bgrep/bfd/bjq`, 3.6M LOC self-host | Tensor/ML builtins + raster kernels are fast paths, but no user SIMD types; benchmarks exist, no `bench/profile/lint` CLI verbs found | Roadmap only |
| 14 | Deterministic testability as a whole | MemFs + Fixed clock + Deterministic tasks + loopback HTTP + in-memory SQLite = whole app testable with zero I/O, same result every run | seed_random exists; file/clock/net/task fakes do not | Covered by 2+3+10 prototypes |

## Where Scargox is ahead / Blood caveats (honest counterweight)
- Plain-English mode, 2-line website / 5-line game / 10–15-line Android app,
  anime + LLM generators, no-cloud promise, Hindi page — Blood has none of these.
- Blood is early pre-alpha: no backward compatibility before 1.0, breaking
  changes in recent releases, ownership checker known gaps, crypto/TLS
  unaudited ("do not use in production"), no outside PRs, Windows experimental,
  `ui` on Linux needs Vulkan/wgpu-native/Wayland stack. Its 0.2s-check and
  wasm-size numbers are vendor claims. Scargox tiny native binaries (~1.2–2.2KB
  hello) vs Blood needing Clang 16+ toolchain.

## What "closing" each gap really takes
Prototypes here prove the *shape* in Python tooling + Scargox examples.
Real closure = compiler work: wasm codegen backend in selfhost/, effects in
parser+validate, property/modelcheck in test runner, query cache in check,
GPU UI via wgpu/Vulkan bindings, deep libs written in Scargox. None of that
is done by this folder; see ROADMAP.md for order/effort honesty.
