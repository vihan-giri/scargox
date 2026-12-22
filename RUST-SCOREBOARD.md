# Cargox vs Rust (and everyone) — scoreboard, gaps, Windows plan

Order (Vihan, 2026-12-20 22:02-22:07 IST): wherever Cargox loses
to Rust or any language, get ahead — within the standing rules:
no money, no fake numbers, fallback/gates preserved, publish
nothing until he says final. Companies like Discord moved to
Rust for speed; the aim is that one day Cargox is the faster,
better move. Speed alone will not move a company — see
"migration readiness" below. Nobody promises companies switch.

## Startup / opening (named target, measured 2026-12-20)

Same hello program, interleaved rounds, median of 51, fork/exec
included for everyone, output verified:

| | startup median | binary |
|---|---:|---:|
| **Cargox native** | **0.52-0.54 ms** | **1,240 B** |
| Zig 0.15.1 ReleaseFast | 0.54 ms | 16,376 B |
| C gcc -O3 | 1.17 ms | 15,960 B |
| Cargox C backend | 1.18-1.20 ms | 6,416 B |
| Rust 1.100.1 opt3+LTO+strip | 1.47 ms | 289,760 B |
| Go 1.25 | 2.60-2.65 ms | 1,503,416 B |

How: native ELF, no libc, no dynamic loader, dead-runtime
elimination, and now a lazy heap arena (mmap on first
allocation, not at startup). Cargox native is ~2.7x faster to
open than Rust here and level with Zig, in a 1.2 KB binary.
Earlier 2.5 ms Cargox startup numbers were the C backend.

## Full scoreboard (measured; older rows from benchmarks/MULTILANG.md)

| Category | Cargox | Rust | Others | Verdict |
|---|---|---|---|---|
| Startup hello | **0.53 ms native** | 1.47 ms | Zig 0.54, C 1.17, Go 2.6 | **win** |
| Runtime fib38+300M | **1037-1043 ms** (C backend) | 1155-1170 | C 1067-1079, C++ 1054, Zig 1150, Go 1307 | **win** (this workload) |
| Runtime fib(28) small | native ~4.0-4.7 ms, C backend ~2.2-3.9 | not rerun small | — | native still behind C backend; optimizer closing |
| Loop 10M | native ~11-13 ms | — | C ~6.9-7.6 ms | **lose vs C** (overflow checks + no range proof yet) |
| String doubling 128MB | 65.5 ms (C backend, earlier) | 212.8 | **Bun 14.5 rope-lazy**, Node 87, C 110 | **lose vs Bun** (rope, see below) |
| Tensor/LLM | LLM 3-4 lines, loss 0.159, 11 MB | framework needed | PyTorch 52 lines | **win lines/RAM** |
| Compile cold (edit) | native build hello ~6-8 ms; C backend 76.5 ms | 102-150 ms | **C 57-60 ms**, Zig 523-736 | native **win**; C-backend path loses to C |
| Compile no-op | **11.4 ms** | 108 | C 59, Zig 529 | **win** |
| Binary hello | **1,240 B native** | 289,760 B | Zig 16,376, C 15,960, Go 1.5 MB | **win by far** |
| RAM bench | 11 MB | 11 MB | Node 67 MB | tie/win (superseded by 2026-12-21 RAM section below) |
| Server req/s heavy | **17,214** | not measured | Go 9,585, Node 8,841 | **win** (measured set) |
| Game FPS | 127 FPS same scene | 107 FPS | Unity/C# setup far heavier | **win** (simple scene, not AAA) |
| Lines/tokens | website 2, game 5, LLM 3-4, Android 15 | website framework 50+ | Python website 26 | **win** |
| Ease (learn in a day) | English mode + friendly errors | borrow checker steep | Python easy, slow | **win vs Rust** |
| Safety proof | compile-time definite-error + borrow/ownership proof (known index/arith/size, mutate-while-iterate, alias-group size, same-handle changed+read in one call, tcp use-after-close; safety 84/84, 2026-12-22) + runtime checks | **borrow checker + formal-ish guarantees** | Zig comptime, Rattle proof | **still lose vs Rust** (no lifetimes/move/thread/formal proof), gap narrowed further |
| Libraries | 11 built-in, 62 functions | **~150k crates** | Python PyPI huge | **lose by far** |
| Targets | Linux x86_64 native, ARM64/ARM32, Android APK, Windows PE32+ EXE + macOS Mach-O (console/GUI subset, structure-verified, **unverified on real Windows/Mac**) | **Windows/macOS/Linux/ARM/wasm, full language** | Zig cross-compile | **lose** (subset + unverified; see Windows section) |
| Java / C# | not benchmarked | — | JDK/.NET not installed; RAM available was ~0.4 GB during measurement, both toolchains are heavy | **unmeasured, stated** |

## RAM (measured 2026-12-21, Vihan's "to theek karo" order)

Method matters: `ru_maxrss` on this VM has an ~11MB floor
(`/bin/true` measures 11.1MB), which is where the old
"11MB = 11MB tie" came from. Real numbers below are
`/proc/<pid>/status` VmRSS/VmHWM of the running program
(sleep at end) or peak VmHWM polled during a build.
Rust = rustc 1.100.1 `-O -C lto=fat -C strip=symbols`.

Runtime RSS, same workload both sides:

| Workload | Cargox | Rust | C |
|---|---:|---:|---:|
| hello + sleep | **20 KB** | 2,120 KB | 1,544 KB |
| tensor 4x10M f32 + Adam step | **156,276 KB** | 158,424 KB | — |
| array push 1M i64 | **7,836 KB** (was 16,032) | 9,916 KB | — |
| 10k small dicts (3 keys) | **1,436 KB** (was 5,816) | 3,716-3,780 KB re-measured (HashMap<&str,f64> kept alive in a Vec, best case for Rust; String+enum values 5,296-5,324 KB) | — |

Compiler peak RSS (VmHWM) building a program, before -> after:

| Build | Before | After | Time before -> after | Binary before -> after |
|---|---:|---:|---|---|
| 2-line website | 184.6 MB | **38.3 MB** | 1,363 -> 204 ms | 372,736 -> 157,760 B |
| 5-line game | 218.5 MB | **37.9 MB** | 1,353 -> 177 ms | 410,144 -> 144,912 B |
| 3-line LLM | 185.0 MB | **21.9 MB** | 1,275 -> 106 ms | 376,832 -> 108,736 B |
| hello | 3.8 MB | 4.0 MB | ~11 ms | 1,328 B |
| compiler self-build (63k lines) | 1,177 MB | **1,013 MB** | ~30 -> ~36 s | — |

For scale, `rustc -O -C lto=fat` compiling the hello+sleeper
program peaked at 182.5MB. The compiler self-build peak is
still the weak spot: check (lex+parse+validate) is 168MB,
the optimizer adds ~380MB of peak over `--no-opt`, and the
bump arena never reclaims transient AST/codegen allocations.
Stated, not hidden; next lever is optimizer allocation
reuse, not a claim made here.

What changed (all in the x86_64 backend/runtime emit):
1. **Selective runtime inclusion** — a build now parses only
   the Cargox-written runtime modules it uses (web/game/llm/
   netdb/rt), not all five (~800KB source) every time. The
   modules have no `cgxrt_*` calls into each other; ARM64
   already selected this way. This is most of the website/
   game/LLM build win above, in RAM, time and binary size.
2. **Lazy array buffers** — `array_new` no longer allocates
   both the int and string buffers; each is allocated on
   first use of that kind, and growth copies only buffers
   that exist. Most arrays hold one kind.
3. **In-place array growth** — if a buffer ends exactly at
   the arena top, growth bumps the heap pointer instead of
   alloc+memcpy, so no abandoned copy is left in the arena.
   This took the 1M-push array from 16.0MB to 7.8MB RSS.
4. **Dict initial capacity 64 -> 16 entries** and no memset
   of fresh bump-arena pages (they are zero by construction).
5. **Dict entry 32B -> 16B, initial capacity 16 -> 4**
   (2026-12-21, dict-RAM worker): num/str share one value
   slot and kind (1=num, 2=str) is tagged in the key
   pointer's low bits (rt_alloc is 16-aligned; every
   dereference masks it off). A cap-4 table fills to 3
   entries before growing (one slot always empty so
   missing-key probes terminate); larger tables still grow
   at 70% load. Per 3-key dict: 32B header alloc + 64B
   entries + 3x16B strdup-ed keys = 144B, vs 536B+keys
   before. That took the 10k-dicts workload from 5,816 KB
   to **1,436 KB VmRSS, ~2.6x under Rust's best-case
   HashMap** above, even though the Cargox dicts hold
   mixed num/str values with owned keys and the arena
   still never frees. Key interning was rejected: the
   compiler's own dict keys are mostly unique generated
   names, so a global intern table would retain every key
   plus table overhead and raise compiler RAM. Measured
   with a compiler built from this source in an isolated
   copy (concurrent workers in the tree; shipped stage3
   rebuilds at integration). Dict-program binaries grow
   ~32-40B (masking/growth code); hello is unchanged at
   2,264B. ARM64/ARM32 dict runtime still has the old
   layout (Android packaging untouched by this change).
   Gates in the isolated copy: suite 107/107, security
   20/20, native 261 pass / 0 fail / 45 skip, differential
   347 pass / 0 fail / 375 skip, bootstrap gen1=gen2=gen3
   byte-identical (4,748,688 B); dict stress (growth to
   5,000 keys, num<->str kind flips, missing keys, JSON,
   join_parts) byte-identical output vs the old runtime.

Not done, stated: string concat in a loop still copies
(`s = s + x` x200k OOM-killed at 5.5GB in testing) — the
rope-string fix in gap 1 below is the honest cure; in-place
strcat was rejected because it would mutate strings already
stored in dicts/arrays. ARM64/ARM32 runtime emit still has
the old dual-buffer array layout. Gates after the change:
suite 107/107, security 20/20, native 261 pass / 0 fail /
45 skip, bootstrap genE=genF byte-identical (4,748,280 B).

## Remaining gaps and the fix plan (no category dropped)

1. **Bun rope strings (14.5 vs 65.5 ms).** Bun/Node do not copy
   on `s = s + s`; they keep a lazy rope and only `len` is
   asked, so almost no work happens. Honest fix: rope strings
   in the native runtime — `rt_strcat` above a size threshold
   creates a rope node {left,right,len}; `len`/print walk it
   without flattening; every other consumer (compare, substr,
   dict key, file path, byte_at, hash, JSON...) materializes
   first. That audit surface is exactly why it is not rushed
   in half-done: one missed consumer is a crash, which breaks
   Vihan's no-error gate. Design is ready; implementation is
   the next runtime stage, gated by native differential tests.
   Until then this category is a stated loss.
2. **Loop vs C (11-13 vs ~7 ms).** GCC proves the induction
   variable cannot overflow and drops checks; Cargox checks
   every add. Fix: scalar-evolution-lite range proof for loop
   variables bounded by a constant comparison, then elide the
   overflow branch only where proven. Planned with LICM/GVN.
3. **C cold compile (57-60 vs 76.5 ms)** is the C-backend path
   (Python/self-hosted frontend + cc). The native path already
   builds hello in ~6-8 ms, ahead of C. Final state (N4)
   removes the C path, closing this by construction.
4. **Safety proof.** Compile-time safety pass landed
   2026-12-21 (validate.cargox `val_safety`, after normal
   validation; tests/safety_test.py 42/42): definite errors
   are rejected at `check`/build time with underline +
   solution — constant/known-constant index outside a
   known-size list/big-list/text, negative index, any index
   into a known-empty list/text, div/mod by a known zero,
   shift by a known out-of-range amount, known-constant
   overflow (+ - * <<, compound forms, unary minus of
   INT_MIN), known decimal cast that does not fit i64/i32,
   negative zeros/ones/fill size, byte_at/slice past the end
   of known-length text, and borrow-lite: push/pop/clear/
   resize/reassign of a list (or its alias) while a for-each
   loop reads it. Facts are forgotten after branches/loops
   and across user-function calls, so only definite errors
   are rejected; conditional/dynamic cases stay on the
   friendly runtime checks (overflow/div0/index/shift/cast),
   and defined-safe defaults (array_get_* = 0 outside,
   pop-empty = 0, substr clamps) are not rejected. This is
   NOT Rust-equal and not a borrow checker: no reference/
   pointer types exist to check, handles alias freely, and
   there is no lifetime, move/use-after-free, data-race,
   loop-carried or interprocedural proof; byte_at/slice
   with a *dynamic* index still lack a runtime upper bound
   (known-length constant cases are now compile-time
   errors). A real ownership/borrow system remains a
   language-design stage — stated, not faked.
5. **Libraries (11 vs ~150k crates).** Cannot be matched by
   count overnight. Strategy that fits Cargox: zero-install
   built-ins for the common 80% (web, JSON, SQLite, HTTPS,
   LLM, game, Android already in), then grow libraries in
   batches with tests. Count gap stays stated.
6. **Java/C# unmeasured.** Free to install, but this VM had
   ~0.4 GB RAM available at measurement time and other stage
   work running; JDK + .NET SDK would risk OOM-killing stage
   work. Benchmark when RAM is free; numbers are not invented.

## Company-migration readiness (honest)

Discord-class companies do not move for one benchmark. Needed
beyond speed: library ecosystem, safety guarantees, debugger/
LSP/tooling, stability/versioning promise, hiring pool,
interop with existing Rust/C code, Windows/macOS targets,
support. Cargox today: speed/size/startup/ease wins above,
self-hosted compiler, friendly errors, 2-line website / 5-line
game / 15-line Android generators. Missing: most of the list
above. Feasible now, in order: Windows target (below), LSP +
formatter polish, more libraries, compile-time safety checks,
a Rust-to-Cargox migration guide (syntax mapping, ownership ->
runtime-checks explanation, incremental adoption: one small
service first, FFI/HTTP boundary, measure, then expand).
That guide is a sketch to write once Windows + LSP land;
promising a company switch before then would be fake.

## Windows apps — W1+W2 built 2026-12-21, W3 verification open

Order 2026-12-20 22:07 IST. State after the Windows/macOS
worker (2026-12-21): **own PE32+ writer + Win32 GUI in
Cargox itself** (`selfhost/windows.cargox`, no C/MinGW/linker),
plus a macOS Mach-O writer (`selfhost/macos.cargox`, no
C/clang). Use:

    cargox build program.cargox -o program.exe --windows
    cargox build app.cargox -o app.exe        # .exe = Windows
    cargox build program.cargox -o program --macos

- **W1 console DONE (subset):** print/println/write/print_err
  of constant text + exit(n) -> kernel32
  SetConsoleOutputCP(65001)/GetStdHandle/WriteFile/ExitProcess.
  `examples/windows-hello.cargox` -> **1,536 B EXE**
  (`dist/windows-hello.exe`, sha256 d5edfb59...), vs Rust
  Windows hello hundreds of KB. Variables/loops/functions are
  a friendly subset error (line + solution, nothing built) --
  the full Win64-ABI runtime stage is not done or claimed.
- **W2 GUI DONE (subset):** the same 15-line app DSL as
  Android (`examples/windows-app.cargox`) -> real Win32 window
  via user32 W APIs (UTF-16 text, Hindi-safe):
  RegisterClassExW/CreateWindowExW STATIC/EDIT/BUTTON/
  checkbox controls, GUI font, message loop, button click ->
  MessageBoxW, WM_DESTROY -> PostQuitMessage. Tabs stack
  vertically in one window (no tab control yet).
  **5,120 B EXE** (`dist/windows-app.exe`, sha256 a79505f4...).
- **macOS attempt DONE (console subset):** Mach-O 64 x86_64,
  LC_MAIN + dyld/libSystem load commands, raw write syscalls,
  same print subset. `examples/macos-hello.cargox` ->
  **4,096 B** (`dist/macos-hello`, sha256 48202b7c...).
  Unsigned, Intel only (Rosetta if at all on Apple Silicon),
  no GUI/AppKit yet; app DSL on --macos is a friendly error.
- **W3 verification OPEN, stated plainly:** no Wine and no
  Mac on this VM (checked 2026-12-21; nothing bought), so
  both are **structure-verified only** --
  `tests/windows_macos_test.py` 33/33 (PE/Mach-O parse,
  imports, UTF-16, entry-code audit; it caught an imm8
  frame-size bug), `file`/`objdump` agree (PE32+ console/GUI
  x86-64, Mach-O 64-bit x86_64 PIE). **Unverified on real
  Windows and real macOS** until real hardware runs them;
  startup speed on Windows is therefore unmeasured, not
  claimed. Next step is Vihan/a Windows machine running
  `dist/windows-app.exe` and a Mac running `dist/macos-hello`
  (may need right-click -> Open / `codesign -s -`).
- Gates (compiler built from this source, isolated snapshot
  incl. concurrent workers): windows_macos 33/33, security
  20/20, native 261 passed/0 failed/45 skipped, suite
  105/107 (2 fails = another worker's new validate error
  wording vs old suite expectations, not this target),
  bootstrap gen2=gen3 byte-identical fixed point
  (4,916,392 B; gen1 differed because shipped seed lags
  concurrent source). Additive behind --windows/--macos/.exe
  routing, validate-first friendly errors, Linux path
  untouched by this worker; shipped stage3 rebuild happens
  at integration on a quiet tree.
