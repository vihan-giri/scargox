# Cargox V4 — stuck points fix + Rattle + multi-language (2026-12-20)

Baseline pehle confirm: 97 tests pass. Ab **103 tests pass**
(6 naye safety tests). Scripts: `bench_v4.py`, `bench_multilang.py`.

## Jo fix hua

| Atki hui cheez | Pehle (V3) | Ab | Rival | Verdict |
|---|---:|---:|---:|---|
| Cold compile hello (cache-miss edit) | 101 ms | **71-86 ms** (session load par nirbhar) | rustc -O 102-112, rustc debug 94-102, C 57 | Rust se aage; C ab bhi aage (Python frontend) |
| No-op rebuild | 8 ms | 9-12 ms | cargo ~24 (V2) | Aage |
| Safety release | bounds+div-zero; overflow dev-only | **overflow, INT64_MIN/-1, bad shift, float->int cast, negative/OOM list — sab release me friendly error** | Rust borrow checker, Rattle proof | Bahut paas; formal proof ab bhi nahi |
| Adam tensor | 442 ms (25M, V3 session) | 5M x4 10 steps: **136-148 ms** vs purana Cargox 393-407 (**~2.9x tez**), Rust f32 141 | Rust barabar | Apne purane se ~3x; Rust ke barabar |
| Runtime fib38+300M | 1058 ms | **1034-1043 ms** (checked arithmetic ke baad bhi) | Rust 1156-1170, C 1079, C++ 1054 | Sabse tez naapa gaya |
| String 128MB | 99 ms | 108 ms (load variance) | C 107, Rust 217, Python 244 | C barabar, baaki se aage |

Compile fix ka asal kaaran: shell launcher cache-miss par Python
compiler ko bhi apna cache banane deta tha (double hashing+copy
~15-20 ms) aur stale compiler copy ka bug bhi tha; dono fix.
`expand_imports` ab bina-import program me `re` import nahi karta.

Adam fix: bias-correction divisions loop se bahar, f32 math float
me (pehle har element double). Output purane se identical.

Safety fix ke tests: release overflow, INT64_MIN/-1, bad shift
(runtime + constant), float cast overflow, negative list size —
sab friendly error, exit 1, crash/garbage nahi.

## Regression guardrails — sab safe

Website 2 lines, game 5 lines, LLM 3-4 lines, easy English,
binary 6,416 B, startup 2.3 ms, tokens unchanged — 103/103 tests
pass, jisme website curl routes, game headless frames aur tiny
LLM smoke shamil hain.

## Rattle

Install mumkin nahi is VM par (32 GiB + 12 cores 4-6 h bootstrap,
0 releases; machine 7.8 GiB/4 vCPU). Poora proof aur official
daavon se comparison: `RATTLE-COMPARISON.md`. Proof/safety me
Rattle aage; ease/lines/tokens/install/edit-to-binary (naapa
hua) me Cargox aage.

## Multi-language

Poori table: `MULTILANG.md`. Saar: Python/Node/Bun/Go/Rust/Zig ko
naapi hui zyadatar cheezon me beat; C/C++ runtime barabari, cold
compile me C aage (57 vs 71); Go website speed me aage (8705 vs
6609 req/s); Zig startup me aage (1.6 vs 2.3 ms); Node/Bun string
rope lazy hone se aage; ecosystem ginti me sab bade aage.
Java/C# nahi chalaye (bhaari, RAM kam) — number nahi banaye.

## Ab bhi peeche (saaf)

Formal proof/borrow checker (Rust/Rattle), ecosystem ginti,
cold compile vs C, website server single-threaded (Go aage),
HTTPS server/websockets/LSP/Android/GPU nahi hai.

## Final numbers (2026-12-20 post-fix)
- Runtime: Cargox 1036.6ms vs C 1066.8 vs C++ 1054.4 vs Rust
  1154.5 (median, same output) — C/C++ se 1ms+ aage target poora.
- String 128MB: Cargox 65.5ms (Bun rope 14.5 lazy, Node 87.1).
- Cold compile: Cargox 76.5ms vs Rust 150.5; C 60.4 ab bhi aage
  (Python frontend startup ceiling).
- Server: ~17-18k req/s heavy, 2MB RAM, Go/Node se aage.
- Security: 20/20 attack tests pass; formal proof ab bhi peeche.
- Android: 15-line Cargox app -> 4.5MB signed APK, no INTERNET
  permission, glassmorphism, 3 tabs.
- Tests: 103 pass + security 20 pass.
