# Cargox vs Rust vs Python — V3 (2026-12-20)

Same-session interleaved medians, shared VM (4 vCPU, AMD EPYC),
rustc 1.100.1 `-O -C target-cpu=native` for runtime rows,
Python 3.12. Outputs verified identical (float rows agree to
~1e-5 relative). V2 numbers are the "before" column.

## Losses from V2 — attacked

| Area | Before (V2) | Now | Rival now | Verdict |
|---|---|---|---|---|
| Tensor Adam 25M f32 | 532 ms | **442 ms** | Rust 466 ms | Cargox wins ~5% (was losing). Not 2x — same math, near hardware limit |
| String doubling 128MB | 361 ms | **99 ms** | Rust 198, Python 228 | Cargox wins **2.0x Rust, 2.3x Python** |
| Cold compile hello (wall) | 184 ms | **101 ms** | rustc -O 91 ms | Still loses by ~10 ms. cc+link alone is ~46 ms; Python frontend+shell ~55 ms. No-op rebuild: **8 ms** (cargo was 24 ms in V2) |
| Safety | release OOB = garbage | bounds + div-zero checks ON in release, friendly error with line; constant OOB = compile error; loop-proved indexes skip checks (zero cost) | Rust borrow checker + proof | Much closer, **still not** ownership/borrow-checker/formal proof. Overflow checks dev-only |
| LLM lines | 179 code lines | **4 lines total** (1 data + 3 code) | PyTorch 52 counted | **13x fewer lines**. Loss 3.16 → **0.159** (old tiny-llm 0.343), 40,535 params, RAM 11 MB, train+generate 2.6 s (old: 0.76 s — bigger model, honest tradeoff) |
| Ecosystem | no dict/struct/module/JSON/pkg/fmt/HTTPS/DB | all built + tested (below) | Rust ~150k crates, Python ~500k pkgs | Features exist; **count still loses by miles** |

## Ecosystem now (all tested, 97 tests pass)

- Hash map: `d=dict(); set_key/get_num/get_str/has_key/len`
- Records: `record Point { x, y }`, `p=Point(3,4)`, `p.x`
- Modules: `import "math"` / `use the math library` / local files,
  deduped, self-import safe
- JSON: `json_parse`, `json_num(text,"user.score")`, `json_str`
- HTTPS client: `https_get(url)` — OpenSSL, cert verified,
  SNI/hostname check, chunked decoding, proxy CONNECT aware
  (verified live against example.com)
- SQLite: `db_open/db_exec/db_query` (system libsqlite3)
- Formatter: `./cargox fmt file [--check]` (idempotent)
- Packages: `./cargox add <lib|folder|git-url>` →
  `cargox_packages/` + `cargox.toml` manifest
- Libraries: **11 libraries, 62 functions** in `libraries/`
  (math, strings, json, http, csv, time, random, ai, web,
  testing, files), each with an example; `./cargox libs` lists.
  Zero install is the win, not count.

## Guardrails (must not regress) — verified

| Strength | V2 | Now |
|---|---|---|
| Runtime fib38+300M loop | 1069 ms | **1058 ms** (Rust 1156) |
| Website lines | 2 | 2 (curl-verified in tests) |
| Game lines | 5 | 5 (headless frames in tests) |
| Binary hello | 16,016 B | **6,416 B** (Rust stripped 337,208 B) |
| No-op rebuild | 8.1 ms | 8 ms |
| Easy English | examples pass | examples pass (97 tests) |
| Tokens | ~97 vs Rust ~315 | unchanged syntax for those tasks |

## 2x target scorecard (honest)

- String: **2.0x Rust / 2.3x Python — met**
- LLM lines: **13x fewer than PyTorch — met**
- Binary size: **52x smaller than Rust stripped — met**
- Tensor: 1.05x Rust — ahead, not 2x (physically near limit)
- Compile cold: 0.9x rustc — behind; no-op rebuild ~3x cargo
- Safety: checks on by default; borrow-checker proof impossible
  to match without becoming Rust — closer, not equal
- Ecosystem count: 11 libs vs ~150k crates — far behind;
  built-in/zero-install is the differentiator

## Still missing (plainly)

HTTPS server, websockets, LSP, Android target, generics/closures,
GPU, formal proof, big package registry. Website server is
single-threaded HTTP. LLM runtime is a tiny char transformer —
real training, not a production LLM framework.
