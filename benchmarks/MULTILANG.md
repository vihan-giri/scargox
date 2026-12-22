# Cargox vs sab languages — 2026-12-20 (naapa hua)

Machine: 4 vCPU, 7.8 GiB RAM (shared/load ke saath), interleaved
medians, outputs verify kiye. Script: `bench_multilang.py`,
sources: `multilang/`. Versions: gcc/g++ 13.3, rustc 1.100.1,
Go 1.25.5 (free install), Zig 0.15.1 (free install), Node 24.22,
Bun 1.4.4, Python 3.12.
**Java aur C#/.NET nahi chalaye** — machine par the nahi, dono
bhaari hain (JDK/.NET SDK + runtime, RAM free sirf ~0.4 GiB tha);
unke number nahi banaye gaye. Rattle alag file me hai
(`RATTLE-COMPARISON.md`) — install hi mumkin nahi tha is VM par.

## Numbers (median)

| Cheez | Cargox | C | C++ | Rust | Go | Zig | Node | Bun | Python |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Runtime fib38+300M ms | **1043** | 1079 | 1054 | 1170 | 1307 | 1150 | 1609* | 1425* | chhota kaam hi 15380 |
| String 128MB ms | 108 | 107 | 226 | 217 | 280 | 201 | 87† | 9† | 244 |
| Startup hello ms | 2.3 | 2.2 | 2.1 | 2.4 | 3.5 | **1.6** | 85 | 8.6 | 27.8 |
| Cold edit compile ms | 71 | **57** | 78 | 102 | 266 | 523 | — | — | — |
| No-op rebuild ms | **12** | 59 | 82 | 108 | 77 | 529 | — | — | — |
| Hello binary (stripped) | **6.4 KB** | 14.5 KB | 14.5 KB | 337 KB | 1.50 MB | 16.4 KB | runtime chahiye | runtime chahiye | runtime chahiye |
| Peak RAM bench | 11 MB | 11 | 11 | 11 | 11 | 11 | 67 MB | — | 11 (chhota kaam) |
| Website lines | **2 (poori premium site)** | stdlib server nahi | stdlib server nahi | framework chahiye | 16 (bare) | stdlib server mushkil | 6 (bare) | 6 (bare) | 11 (bare) |
| Website req/s | 6609 | — | — | — | **8705** | — | 5721 | — | 3451‡ |

\* JS xorshift 32-bit adapted (Number 53-bit hai), output i64 walo
se alag. † Node/Bun string rope lazy hai — len bina materialize
kiye milta hai, isliye itna tez; asal bytes chahiye to kaam badhega.
‡ Python stdlib HTTP/1.0, har request naya connection; baaki
keep-alive sequential. Python runtime full size chalaya hi nahi
(fib30+20M chhota kaam 15.4 s laga).

Source size (code lines/chars): bench program — Cargox 19/362,
C 17/467, C++ 7/349, Rust 19/381, Go 21/337, Zig 22/567, JS 5/327.
String program — Cargox 3/52, Python 3/45, JS 1/62, Rust 1/118,
C++ 1/123, Go 9/114, C 5/279, Zig 17/503. Hello — Cargox 1/15,
Python 1/15, JS 1/22, Rust 1/30, C++ 1/49, C 1/54, Go 3/60, Zig 7/204.
(One-liner style me C++/JS chars kam pad sakte hain; Cargox ki
asli jeet generator wale kaam me hai: website 2, game 5, LLM 3-4 lines.)

## Kis language ko kahan beat karta hai (sach)

- **Python: lagbhag har cheez me beat.** Runtime (chhota kaam hi
  15 s vs poora kaam 1.04 s), string 244 vs 108, startup 27.8 vs
  2.3, website 11 bare lines/3451 req/s vs 2 premium lines/6609,
  binary standalone vs runtime. Sirf string-program chars me
  Python 45 vs Cargox 52 aage.
- **Node: lagbhag har cheez me beat.** Runtime 1609 vs 1043,
  startup 85 vs 2.3, RAM 67 vs 11 MB, website 6 bare lines/5721
  vs 2/6609. String rope ki wajah se Node 87 vs 108 aage (lazy).
- **Bun: zyadatar beat, string me nahi.** Runtime 1425 vs 1043,
  startup 8.6 vs 2.3; string rope 9 ms (lazy, materialize nahi).
- **Go: zyadatar beat.** Runtime 1307 vs 1043, string 280 vs 108,
  compile 266/77 vs 71/12, binary 1.5 MB vs 6.4 KB, website
  16 bare lines vs 2. **Go aage: website speed 8705 vs 6609 req/s**
  (Go server multi-threaded hai, Cargox single-threaded) aur
  bench chars 337 vs 362. Ecosystem/goroutines Go ke paas hain.
- **Rust: naapi hui cheezon me zyadatar beat.** Runtime 1170 vs
  1043, string 217 vs 108, compile 102/108 vs 71/12, binary
  337 KB vs 6.4 KB. **Rust aage: safety proof/borrow checker,
  ~150k crates ecosystem, maturity.** Startup barabar (2.4 vs 2.3).
- **Zig: zyadatar beat.** Runtime 1150 vs 1043, string 201 vs 108,
  compile 523/529 vs 71/12 (Zig compile bahut slow nikla), binary
  16.4 vs 6.4 KB, lines/chars har program me zyada. **Zig aage:
  startup 1.6 vs 2.3 ms.** Safety/comptime Zig ke paas hai.
- **C: barabari, kuch me aage kuch me peeche.** Cargox khud C me
  transpile hota hai, isliye runtime 1043 vs 1079 (Cargox halka
  aage, noise ke paas), string 108 vs 107 barabar, startup barabar.
  **C aage: cold compile 57 vs 71 ms** (Python frontend ka kharcha).
  Cargox aage: no-op rebuild 12 vs 59, binary 6.4 vs 14.5 KB,
  lines/chars, safety checks, website/game/LLM generators.
- **C++: barabari ke paas.** Runtime 1054 vs 1043, startup 2.1 vs
  2.3. Cargox aage: string 108 vs 226, compile 71/12 vs 78/82,
  binary 6.4 vs 14.5 KB. C++ aage: ecosystem/templates, bench
  one-liner chars.

## Ek line me

Cargox Python/Node/Bun/Go/Rust/Zig ko naapi hui zyadatar cheezon
me beat karta hai; C/C++ ke saath runtime barabari hai (backend hi
C hai) aur cold compile me C aage hai; Go website speed me aage
hai; Rust/Rattle safety-proof me aage hain; ecosystem ginti me
sab bade languages aage hain. Koi language har ek cheez me haari
nahi hai — upar har haar likhi hai.

## Post-fix rerun (2026-12-20, unroll + parallel string + new server)

Runtime fib38+300M ms: **Cargox 1036.6**, C++ 1054.4, C 1066.8,
Zig 1153.8, Rust 1154.5, Go 1307.5, Bun 1438.3, Node 1660.3.
Cargox C se 30.2ms aur C++ se 17.8ms aage (median, output same,
C/C++ -O3 fair) — 1ms target poora.
String 128MB ms: Bun 14.5 (rope, lazy), **Cargox 65.5**, Node 87.1,
C 110.6, C++ 206.3, Zig 211.6, Rust 212.8, Python 266.5, Go 296.9.
Startup ms: Zig 1.6, C++ 2.2, C 2.3, Cargox 2.5, Rust 2.5, Go 3.6,
Bun 8.6, Python 28.2, Node 89.1.
Cold edit compile ms: C 60.4, Cargox 76.5, C++ 81.0, Rust 150.5,
Go 452.6, Zig 735.5. No-op: Cargox 11.4 sabse tez.
Server heavy load (50 clients): Cargox ~17,214 req/s, p95 0.26ms,
CPU 36% ek core, RAM 2MB; Go 9,585 req/s, 45%, 13MB; Node
8,841 req/s, 53%, 83MB; purana Cargox ~4,385 req/s; Python
collapse ~61 req/s. (load_test.py, raw sockets, keep-alive)
Java/C# is machine par installed nahi (bhaari, RAM kam) — number
nahi banaye gaye.
