# Cargox vs Rust — honest comparison (2026-12-20)

Vihan ke order par Rust install karke dono ko same machine par compare
kiya gaya. Jo number hai wahi likha hai — jahan Cargox haarta hai, wahan
haarta hai likha hai.

## Setup

- Machine: AMD EPYC 9D25 (4 CPUs available), 7.8 GiB RAM, Linux
  7.0.0-58-generic x86_64. Note: machine par dusra kaam bhi chal raha tha,
  isliye pehle runtime runs noisy the; saaf rerun ke numbers neeche hain.
- Rust: **rustc 1.100.1 (20ddd0171 2026-11-25), cargo 1.100.1** —
  official rustup, minimal profile, stable, free. Install location:
  `~/workspace/tools/rust/` (RUSTUP_HOME=`~/workspace/tools/rust/rustup`,
  CARGO_HOME=`~/workspace/tools/rust/cargo`, binaries in
  `~/workspace/tools/rust/cargo/bin/`). Size 620 MB.
- Cargox: v1/v2 compiler `cargox.py`, transpiles to C, `cc -O3
  -march=native` (gcc 13.3.0). `--fast` mode = `-O1`.
- Workload (dono me same algorithm, `bench.cargox` / `bench.rs`):
  recursive `fib(38)` + 300 million xorshift loop. Outputs byte-identical
  verified: `39088169 / 153448325775 / -7315073438575712776`.

## 1. Runtime speed — Cargox is workload me ~8% tez (sirf is workload me)

Clean rerun, 9 interleaved runs each:

| | median | min | max |
|---|---|---|---|
| Cargox (gcc -O3 backend) | **1.071 s** | 1.054 s | 1.080 s |
| Rust (`-C opt-level=3 -C target-cpu=native -C codegen-units=1 -C lto=fat -C panic=abort`) | 1.160 s | 1.140 s | 1.184 s |

- Is ek workload (recursion + integer loop) me Cargox median me ~7.7%
  tez nikla, ranges overlap nahi hue. Wajah backend hai: Cargox ka code
  gcc -O3 se compile hota hai, koi bounds check / runtime overhead nahi.
- **Ye "Cargox Rust se tez hai" ka general proof NAHI hai.** Ek hi
  workload hai, dusre workloads (allocation, hashmap, strings, SIMD)
  me Rust aage nikal sakta hai. Pehle noisy run me bhi Cargox median
  1.126 s vs Rust 1.158 s tha, direction same thi.
- Binary size: Cargox **16 KB**, Rust 1.94 MB (Rust std static link
  hota hai). Chhote tools ke liye Cargox binary bahut halka hai.

**Verdict: runtime — is workload me Cargox aage, general claim abhi nahi.**

## 2. Compile speed — release me Cargox bahut tez, no-op me Cargo tez

Median of 7 builds (cargo cold = median of 3). Bench program compile:

| Build | median |
|---|---|
| Cargox release cold (no cache) | 213 ms |
| Cargox `--fast` cold (no cache) | 159 ms |
| Cargox cached no-op (source unchanged) | 73 ms |
| rustc debug (`-C opt-level=0`) | 167 ms |
| rustc release (matched max flags, fat LTO) | 5,378 ms |
| cargo build debug, cold | 180 ms |
| cargo build debug, no-op | **23 ms** |
| cargo build --release, cold (fat LTO profile) | 3,839 ms |
| cargo build --release, no-op | **23 ms** |

One-line edit rebuild (constant badal kar):

| Edit rebuild | median |
|---|---|
| Cargox release | 201 ms |
| Cargox `--fast` | 154 ms |
| rustc debug | 134 ms |
| rustc release (fat LTO) | 4,505 ms |
| cargo build debug | 139 ms |
| cargo build --release | 3,982 ms |

Sachai ke saath padho:
- Release build me Cargox Rust se **~20x tez compile** hota hai, lekin
  ek wajah ye hai ki Rust side fat LTO + codegen-units=1 (sabse slow,
  sabse optimized setting) tha, Cargox side single-file gcc -O3.
  Fair baat: Cargox ka release build sach me ~200 ms hai, ye beginner
  ke liye bada fayda hai.
- Debug/edit loop me dono takkar ke hain: rustc debug 134–167 ms,
  Cargox --fast 154–159 ms, cargo debug edit 139 ms.
- **No-op rebuild me Cargo jeet-ta hai: 23 ms vs Cargox 73 ms.**
  Cargox ka 73 ms zyadatar Python compiler startup hai. Compiler ko
  khud Cargox/C me likhne (self-host) ya daemon/cache behtar karne se
  ye gap band hoga.
- Rattle ka target (<100 ms edit-to-binary) abhi Cargox bhi nahi chhoo
  raha: best edit rebuild 154 ms (--fast). TinyCC in-process dev mode
  iska roadmap jawab hai.

**Verdict: compile speed — release Cargox, no-op Cargo, debug edit tie ke paas.**

## 3. Memory (RAM) — aur LLM training wala sach

Peak RSS measure kiya gaya (`ru_maxrss`, method ka floor ~11 MB hai,
isliye chhote numbers me ~11 MB overhead samjho).

### Tensor/Adam-style workload (25M parameters)

Weights + gradient + Adam m + Adam v = 4 arrays × 25M × 4 bytes
(f32) = **400 MB data**, 3 Adam update steps, same output
`12190.955132` dono me:

| | peak RSS | time |
|---|---|---|
| Rust (Vec<f32>, in-place update) | **383 MB** | 0.47–0.79 s |
| Python + NumPy (float32) | 603 MB | 1.26–2.00 s |
| Cargox | **chal hi nahi sakta abhi** | — |

- Python/NumPy 220 MB zyada isliye liya kyunki expressions
  (`0.1 * g`, `np.sqrt(v)`) beech me temporary arrays banate hain.
  In-place likhne se Python bhi kam lega. Language ka jaadu nahi,
  allocation style ka farak hai.
- **Cargox me abhi dynamic bada array banane ka tareeka hi nahi hai**
  (arrays sirf chhote literal `[10, 20, 30]`). Tensor/LLM kaam ke liye
  ye sabse pehla upgrade hai: `zeros(n)`, `fill(n, x)`, dynamic list.

### String doubling (16 bytes → 134 MB string, 23 doublings)

| | peak RSS |
|---|---|
| Rust | 194 MB |
| Python | 202 MB |
| Cargox | 258 MB |

Cargox yahan **sabse zyada RAM leta hai** kyunki string concat purani
memory free nahi karta (leak). Rust/Python purani string chhod dete
hain. Ye fix karna zaroori hai (free/arena/ownership).

### LLM training me RAM asal me kahan jaati hai

Vihan ka example tha: 60 GB RAM, Python 50, Rust 40, Cargox 20.
Sach ye hai ki **koi language training RAM aadhi nahi kar sakti**,
kyunki zyadatar RAM model ke data ki hai, language ki nahi:

- Example 7B parameter model, Adam training fp32: weights 28 GB +
  gradients 28 GB + Adam ke m/v states 56 GB = **112 GB**, activations
  aur data alag. Ye numbers language badalne se nahi badalte.
- Language/runtime overhead iske saamne chhota hissa hai (MBs se
  kuch GB tak, framework ke temporaries ke saath).
- Upar ke test me Rust ne 400 MB data ko 383 MB RSS me rakha — matlab
  data ke barabar, usse kam nahi. Cargox bhi in-place tensor ops ke
  saath Rust ke barabar hi hoga, aadha nahi. **20 GB vs 50 GB wala
  claim bina measurement ke nahi kiya jayega.**
- Asli RAM bachat in cheezon se aati hai (language se zyada technique se):
  - f16/bf16/int8 weights (28 GB → 14/7 GB) — roadmap
  - 8-bit / memory-efficient optimizer (Adam states 56 GB → ~14 GB) — roadmap
  - Gradient checkpointing (activations dobara compute, store nahi) — roadmap
  - In-place ops, temporary arrays na banana — design rule, tensor lib ke saath aayega
  - mmap/streaming dataset (poora data RAM me nahi) — roadmap
  - Arena/pool allocation, no GC, tiny runtime — **Cargox me aaj hai**
    (koi GC nahi, 16 KB binary, runtime lagbhag zero)
  - String/array memory free karna — **aaj NAHI hai, fix chahiye**

**Verdict: memory — aaj Rust jeet-ta hai (Cargox tensor chala hi nahi
sakta, string me leak hai). Cargox ka fayda tiny runtime/no GC hai,
lekin LLM RAM aadhi karna language ka kaam nahi, precision/optimizer/
checkpointing ka kaam hai.**

## 4. Ease of writing — Cargox easy style saaf jeet-ta hai

Same program (hello + variables + if + function + loop), teeno style
me likh kar count kiya:

| Style | lines | characters |
|---|---|---|
| Rust | 19 | 381 |
| Cargox v1 (Rust-jaisa) | 19 | 381 |
| Cargox easy (v2) | 17 | **258** |

Beginner ko pehle din kitne concepts samajhne padenge:

- **Rust:** fn, main, let, mut, type (i64), `->` return type,
  `println!` macro aur `{}` placeholders, semicolons, braces,
  `1..=5` range, last expression bina semicolon return hota hai.
  Aage ownership/borrow checker — Rust ki sabse badi taakat aur
  beginner ke liye sabse badi deewar.
- **Cargox easy:** print, `naam = value`, if/else, `for i in 1 to 5`,
  fn + return. Bas ~5 concepts. Na main, na mut, na type, na semicolon.

**Verdict: ease — Cargox easy style. Rust beginner ke liye hard hai,
ye duniya bhar me maana jata hai.**

## 5. Safety, ecosystem, all-rounder readiness — Rust bahut aage

| Category | Winner | Kyun |
|---|---|---|
| Runtime speed (is workload) | Cargox ~8% | gcc backend, no checks |
| Compile speed (release) | Cargox ~20x | single-file C, no LTO |
| Compile speed (no-op) | Cargo 23 ms | Cargox Python startup 73 ms |
| Ease of writing | Cargox easy | 258 vs 381 chars, ~5 concepts |
| Memory safety | **Rust** | borrow checker, bounds checks; Cargox me array bahar gaya to crash/garbage, string leak hai |
| Ecosystem/libraries | **Rust** | crates.io par lakhon libraries; Cargox stdlib abhi chhoti hai |
| Graphics/web/Android/AI libs | **Rust** | sab ready hai; Cargox me roadmap hai, bana nahi |
| Package manager/tooling | **Rust** | Cargo, rustfmt, LSP; Cargox me kuch nahi abhi |
| Binary size | Cargox 16 KB | Rust 1.94 MB |
| Maturity/production use | **Rust** | saalon se production me; Cargox v1/v2, aaj bana |

## Cargox ko Rust ko harane/barabar aane ke liye upgrades (priority order)

1. **Dynamic arrays/tensors** — `zeros(n)`, `fill`, push/grow list,
   f32/f64 arrays. Bina iske AI/data/all-rounder claim khokhla hai.
2. **Memory management fix** — string/array free, arena allocation.
   Leak band hoga to RAM test me Rust ke barabar aayega.
3. **Safety bina speed khoye** — dev mode me bounds checks + overflow
   checks (galti par saaf error), release me optimizer ke saath checks
   hoist/remove. Borrow checker jaisa bada system baad ka faisla hai.
4. **Structs, enums, generics, modules/import** — bade program ke liye.
5. **Stdlib badhao** — hashmap, JSON, HTTP server/client, file/dir
   tools; phir graphics window, phir Android.
6. **Tooling** — package manager, formatter, LSP (editor me error
   underline), aur behtar error messages.
7. **Compile speed aur** — TinyCC in-process dev mode (<100 ms target),
   compiler self-host karke no-op 73 ms → Cargo ke 23 ms ke paas.
8. **Low-memory AI features** — f16/bf16/int8 tensor type, in-place
   ops, mmap data loading, gradient checkpointing, 8-bit optimizer.
   Tabhi "kam RAM me training" wala daawa sach hoga, technique se,
   jaadu se nahi.

## Ek line me verdict

Aaj Cargox **easy likhne, tez compile aur chhote binary** me Rust se
aage hai, is ek workload me runtime me bhi ~8% aage nikla; lekin
**safety, libraries, tensor/AI, tooling aur maturity me Rust bahut
aage hai.** Cargox ko asal all-rounder banne ke liye upar wale
upgrades ek-ek karke banane aur test karne honge.
