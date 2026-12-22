# Scargox native backend — removing C completely

Order (Vihan, 2026-12-20 18:38–18:40 IST): after self-hosting is
proven, remove C completely — no C code generation, no embedded C
runtime templates, no external cc anywhere in the normal path.
Compiler in Scargox, native backend emitting machine code directly,
runtime Scargox/native. Only Scargox underneath.

Hard gate (Vihan): "ऐसा करना कि बाहर error आ ही ना" — the new
path must not become default until full suite + security +
differential vs Python/C backend + fuzz all pass, friendly errors
identical, never crash/garbage/raw internal error. Automatic
fallback to the proven C path until parity is proven. No feature
change; nothing may break or slow down unmeasured. Nothing
published; no money.

## Stage N1 DONE (2026-12-20): x86_64 Linux ELF backend
`selfhost/native.scargox` (3,908 lines of Scargox): own instruction
encoder, ELF writer, syscall-only runtime (write/read/open/close/
access/mmap arena/clock_gettime/nanosleep/exit), bump allocator.
Use: `scargox-stage3 build f.scargox -o f --native` (automatic
fallback to C backend with a note when a feature is outside the
subset) or `--native-only` (no fallback; proves cc unused).

Native subset (runs with cc absent, proven by test):
- i64/f64/bool/str, vars, arithmetic/comparison/logic/bitwise/
  shifts, overflow + div-zero + index checks with the same
  friendly runtime messages as the C backend
- if/elif/else, while, for-range, repeat, for-each fixed list,
  break/continue, functions (<=6 inputs, recursion, implicit
  return, param/return type inference from call sites)
- fixed lists (literal, index read/write, len, for-each)
- print/println/write (%.15g-style float formatting), string
  concat/compare/index, len/upper/lower/trim/substr/index_of/
  starts_with/ends_with/replace/count/str_contains/chr
- parse_int/parse_float (atoll/atof semantics), str_of_int/
  str_of_float, abs/min/max/sqrt/floor/ceil/pow/log/exp/tanh
  (own series implementations, no libm)
- env/argc/arg/exit, input/input_line/ask/input_int,
  read/read_file/save/write_file/file_exists, time_ms
  (monotonic), sleep_ms, seed_random/random_range (exact glibc
  srand/rand sequence, hi exclusive like the C backend)
- plain-English mode and imports (frontend is shared)

Still via C fallback (friendly note, never a broken result):
dict/JSON, records, tensors/LLM, website server, game, HTTPS,
SQLite, Android app, pack/zip/tcp/fork builtins, functions with
>6 inputs, printing a list, float %.

Proof (2026-12-20, this machine):
- tests/native_test.py: 95 passed, 0 failed — 13 examples + 13
  snippets byte-identical stdout/stderr/exit vs C backend;
  5 out-of-subset programs: friendly native-only error +
  --native fallback builds+runs; unknown-var keeps its real
  error (no fallback masking); cc-absent proof: PATH without
  cc/gcc/clang, --native-only build+run works, no .c generated.
- Differential gate tests/differential_test.py: 527 passed,
  0 failed (corpus check-json + generated-C identity Python vs
  self-hosted, edge cases, 150 mutation fuzz x2 compilers).
  First run found 23 diffs (JSON unicode escaping, suggestion
  tie-break, Python RecursionError on deep nesting) — all fixed.
- Full suite on self-hosted compiler: 105/105, security 20/20.
- Benchmarks (median): hello build C 65.4ms vs native 12.7ms;
  battery build C 263.1ms vs native 27.6ms (~5-10x faster
  compile, no cc). Runtime: battery C 1.0ms vs native 0.5ms;
  fib(28) C 1.9ms vs native 4.3ms (native ~2.3x slower on
  call-heavy code — no optimizer yet, stack machine).
  Hello binary: C 6,416B vs native 7,264B (full runtime always
  emitted; dead-routine elimination not done yet).

## What C remains (honest inventory)
1. `selfhost/templates.scargox` — 64 embedded C runtime helpers
   (web server, game, LLM, dict/JSON, HTTPS, SQLite, tensors)
   + Kotlin Android template. Biggest C surface.
2. `selfhost/codegen.scargox` generates C; `cli.scargox` invokes
   cc. This is the fallback path and still the default.
3. `scargox.py` Python stage-0 + `./scargox` launcher (rollback).
4. Android: Kotlin template + kotlinc/d8/aapt2 (not C, but not
   Scargox either; ARM native comes after x86_64).

"C removed" is NOT claimed: only the N1 subset compiles+runs
with cc absent. Default remains the C backend until the gate
passes for the whole language.

## Removal order from here
- N2: dict/JSON, records, file/system builtins (append/delete/
  mkdir/list_dir/run_cmd/pack/zip/tcp), >6-arg functions,
  growable tensors + LLM math, dead-runtime elimination,
  simple optimizer (register allocation/inlining) to close the
  fib gap. Compiler itself must compile natively in this stage
  (it needs dict + write_bytes + tcp for playground).
- N3: website server runtime in native code (sockets/HTTP/
  fork), game runtime (X11 protocol directly), HTTPS (TLS —
  large), SQLite file format (large). These decide when
  templates.scargox can actually be deleted.
- N4: native bootstrap (native-built compiler builds itself,
  byte-identical), launcher default switches, Python + C
  templates deleted, grep proof: no cc call, no generated .c.
- N5: ARM64 backend (Android/Linux ARM), Android app without
  Kotlin (native activity / direct APK with native lib).

## Coverage checklist
- [x] N1 core subset + ELF + cc-absent proof + benchmarks
- [x] Differential native vs C on examples/snippets (95/95)
- [x] Fuzz compiler frontend (differential gate, 527/527)
- [x] N2 dict/JSON/files/records/tensors/LLM + optimizer (verified 2026-12-21: native 123/123, suite 105/105, security 20/20, differential 537/537)
- [x] N3 website/game/HTTPS/SQLite runtimes (verified 2026-12-21 native-only, game segfault fixed+regression)
- [x] N4 native bootstrap + delete C templates + Python (verified 2026-12-21: bootstrap gen1=gen2=gen3 byte-identical, grep proof clean, cc+python-absent matrix, shipped stage3 in git)
- [x] N5 ARM64/Android (ARM64 qemu execution proven 2026-12-21: arm64 161/161 with qemu; Redmi 9 device test PASSED 2026-12-22: Vihan's screenshots show pure Scargox Life APK v2.0 open on his Redmi 9, Home/Tasks/Settings tabs working)

## Update 2026-12-20 evening (coordinator, verified)
- N2/N3 native runtimes integrated: dict/JSON, records, file/system,
  >6-arg functions, tensors/LLM math, website server, game
  (direct X11 protocol + headless), HTTPS/TLS, SQLite.
- Dead-runtime elimination: hello native binary 928B (was 27KB
  with all runtimes emitted), fib 1,552B.
- Tests with C-built stage3: native 119/119, full suite 105/105,
  security 20/20, differential 537/537. Bootstrap stage1/2/3
  generated C identical, stage2/3 binaries identical.
- Native website (2 lines) serves /, /features, /about, /contact,
  /docs, /api, /api/status, 404. Native game headless runs and
  saves PPM. Native SQLite create/insert/select verified.
  Native HTTPS example.com verified (577 bytes body).
- Compiler itself compiles natively: stage3 --native-only builds
  compiler.scargox in 11.8s to a 1.8MB native compiler; that native
  compiler builds+runs hello (936B).
- BLOCKER for N4: native-built compiler is far too slow on large
  files (check compiler.scargox >2min vs seconds for C-built;
  self-build segfaulted after 5m9s, RSS ~500MB). Native runtime
  dict/string/array/arena performance must be fixed before
  launcher switch or deleting C/Python. C NOT removed yet,
  NOT final.
- Remaining: native runtime performance, ARM64/Android native,
  then N4 bootstrap byte-identical + deletion + grep proof.

## Update 2026-12-20 late evening
- Native runtime performance fixed: native compiler check
  compiler.scargox 14.6s (was >120s), self-build ~10s (was
  segfault 5m9s). Matmul/ML packed SSE: LLM train60 15.4s->~3s,
  game 18->32fps headless (C still faster).
- Float parsing made exact (0.6931471805599453 bits match C).
- REGRESSION: current native-built compiler prints
  "Oops! err_line" on check/build hello and OOMs on self-build.
  C-built stage3 + native programs still pass native 119/119.
  Native bootstrap byte-identical NOT yet proven. Do not switch
  launcher, do not delete C/Python, not final.

## Update 2026-12-20 21:53 IST order — anti-template composition
- The 2-line website generator is no longer one fixed template.
  `website(name, tagline)` infers purpose (restaurant, clinic, gym,
  salon, shop, portfolio, software, school, real estate, hotel,
  generic) and composes palette (3 variants/purpose), typography,
  hero style, section order, pages, offerings, testimonials, FAQ,
  stats, gallery and booking/pricing forms per purpose + a
  deterministic seed. Implemented in the C runtime (scargox.py
  WEB_HELPER), templates.scargox and the native runtime
  (selfhost/native_web.scargox). Proof: benchmarks/anti-template/
  (7 industries, screenshots + HTML + README). Design knowledge
  lives inside Scargox; never claim template-free magic.
- The 5-line game world is composed per title/seed in both the
  native runtime (selfhost/native_game.scargox) and the C helper
  (GAME_HELPER): 8 biomes by keyword/seed, palette, tree/house/
  coin layouts, objectives (collect / visit houses / timed).
  Spec: benchmarks/anti-template/GAME-VARIATION.md.
- Also fixed: C theme wrap emitted `<style` without `>` (off-by-one
  length), so base CSS never applied in a browser.
- Native proof: CarePoint Clinic 2-line site built --native-only
  serves /, /services, /book, /about, /contact, /thanks, /docs,
  /api, /api/info (purpose=clinic), /api/features, /api/status,
  404 — with SCARGOX_NO_OPT=1. BLOCKER (optimizer worker's area):
  with the LLVM-style optimizer ON, native website binaries
  segfault (even a plain custom page() site; restaurant happens to
  survive). SCARGOX_NO_OPT=1 restores correct behaviour, so the bug
  is in the optimizer/codegen, not the website runtime. Do not
  ship optimizer-on native websites until fixed.
- Gates after composition: suite 105/105, security 20/20,
  native 119/119, bootstrap stage1/2/3 generated C identical +
  stage2/3 binaries identical (when tree quiet).

## Update 2026-12-20 late evening — LLVM-style optimizer

Design: LLVM-STYLE-OPTIMIZER.md. Scoreboard/Windows plan:
RUST-SCOREBOARD.md. Implemented in Scargox itself, native path
only, C fallback untouched, SCARGOX_NO_OPT=1 (and per-pass
SCARGOX_NO_INLINE / NO_TAIL / NO_REGALLOC / NO_ASTOPT) restores
pre-optimizer codegen:

- selfhost/optimizer.scargox (393 lines): constant folding
  (instcombine-style, never folds an operation whose runtime
  friendly error must fire), short-circuit identities,
  SCCP/simplifycfg safe subset, DCE of pure literal statements.
- Register allocation (mem2reg equivalent): first 5 locals in
  rbx/r12-r15, rest spill to slots; direct-register compound
  assign and condition compare.
- Small-function inlining (single return/expr, <=24 nodes, no
  user calls inside), tail calls, while-loop rotation,
  single-arg call fast path, frame sized by slot count.
- Lazy heap arena: mmap on first allocation, not at startup.
- Bug found by native-compiler test and fixed (with concurrent
  worker): local slots overlapped saved callee registers in the
  prologue; slot base now accounts for pushed registers. This
  also fixed optimizer-on native website segfaults reported
  above — verified: 2-line CarePoint site native, optimizer ON,
  home 200, /api/status JSON correct.

Measured (shared machine, medians; rerun when quiet):
- Startup hello native 0.52-0.54 ms, 1,240 B; Zig 0.54 ms,
  C 1.17, Rust 1.47 ms / 289,760 B, Go 2.6 ms.
- Native build hello ~6-8 ms vs C backend ~86-121 ms.
- fib(28) native ~4.0-4.7 ms vs C backend ~2.2-3.9 ms;
  loop 10M native ~11-13 ms vs C ~6.9-7.6 ms (overflow checks,
  no range proof yet — stated loss, LICM/GVN/range-proof next).
- Native-built compiler works: builds hello, check
  compiler.scargox ok in ~15-24 s under load; self-build runs
  (byte-identical native bootstrap is the N4 gate, not yet
  claimed while sources are being edited concurrently).
- Gates: suite 105/105, security 20/20, native 119/119,
  bootstrap generated-C identical stage1/2/3 (quiet tree).

## Update 2026-12-20 night: native bootstrap identical
- Register-frame bug fixed; float parsing exact.
- Verified by coordinator: bootstrap stage1/2/3 generated C
  identical; stage3 native-builds compiler (11.3s); native
  compiler self-builds twice (17.9s, 18.2s); gen1/gen2/gen3
  binaries byte-identical (2,932,208B).
- Gates: native 119/119, full 105/105, security 20/20,
  differential 537/537.
- Still NOT final: launcher/default still Python/C path,
  Android still Kotlin template + external tools, ARM64 not
  done, C/Python not deleted. Next: switch default to native
  compiler with fallback, ARM64/Android, then deletion+grep.

## Update 2026-12-20 night — N5 ARM64 subset + NativeActivity prototype

- New file `selfhost/native_arm64.scargox` (2,029 lines, not yet
  wired into `compiler.scargox`): AArch64 code generator in
  Scargox, same AST/frontend. Entry points
  `compile_native_arm64_source(g, src, out)` (Linux ET_EXEC
  ELF, syscall-only write=64/exit=93) and
  `compile_native_arm64_so(g, src, out)` (ET_DYN .so exporting
  `ANativeActivity_onCreate` + `scargox_run`, fully PIC, no
  DT_NEEDED, no relocations, GNU-hash dynsym, 16KB-aligned
  RX/RW PT_LOAD segments). Friendly non-fatal error outside
  the subset (`g["na_fatal"]=0`, caller falls back); real
  program errors set `na_fatal=1`, mirroring native.scargox.
- Subset: i64/bool/str, arithmetic/comparison/logic/bitwise/
  shifts with the same friendly overflow/div-zero/bad-shift
  messages, if/elif/else, while/for-range/repeat,
  break/continue, functions <=8 inputs + recursion + implicit
  return, const, string concat/compare/len/str_of_int,
  print/println/write/print_err/exit, plain-English mode.
  Not yet: floats, lists, dict/JSON, records, tensors/LLM,
  website/game, files, input, env/args. Heap is a 64MB BSS
  bump arena; ADR/conditional-branch range caps program size
  at ~1MB of code+rodata (range-checked, friendly error).
- Proof (no qemu-aarch64 on this machine): instruction
  encodings verified against `llvm-mc -triple aarch64`;
  emitted ELF/.so bytes executed in a purpose-written AArch64
  emulator. Hello/fib/battery/English/heap programs produce
  stdout+stderr byte-identical to the x86_64 native backend;
  div-zero/overflow/shift/exit-code behaviour matches (ARM
  mul-overflow check also fires on a constant product where
  the x86 path currently wraps). Backend itself compiles
  under `--native-only` and then emits byte-identical ARM64
  hello. Android lld links against the .so and resolves
  `scargox_run` via its GNU hash. NOT run on real ARM64
  hardware or qemu yet — emulator + linker proof only.
- Direct APK prototype (in /tmp, not committed): NativeActivity
  manifest (`android:hasCode="false"`, no dex, no Kotlin),
  aapt2 link + stored `lib/arm64-v8a/libscargox.so` padded to
  16KB zip alignment + apksigner (existing debug keystore):
  56KB APK, v2/v3 signature verifies, `native-code:
  'arm64-v8a'`. onCreate runs top-level/main; print goes to
  stdout (discarded by Android) — load-and-run prototype,
  no ANativeWindow/EGL drawing yet. Existing Kotlin APK path
  (`android.scargox`, `dist/scargox-life.apk`) untouched.
  Install test on Vihan's Redmi 9 still pending; do not claim
  tested.
- Next integration: import in `compiler.scargox` + `--arm64` /
  `--arm64-so` flags with fallback, tests/arm64_test.py
  (emulator or qemu when available), then ANativeWindow/EGL
  drawing runtime + callbacks/lifecycle, input, and the
  declarative app/tab/card UI rendered natively to replace
  the Kotlin template.

## Update 2026-12-20 23:53 IST — ARM64 wired, gates re-verified, game bug found
- Coordinator re-verification (benchmarks/gate-verify-2026-12-20-night.md):
  native 119/119, suite 105/105, security 20/20, differential 537/537.
  Native-only (no cc): dict/JSON/records/>6-arg, SQLite, LLM 3-line
  (loss 0.165), HTTPS 577B, 2-line clinic website all routes 200/404,
  optimizer ON. Hello native 1,240B.
- DEFICIENCY: native 5-line game renders valid PPM then segfaults
  rc=139 under env/subprocess launch (env-layout stack bug; bash-direct
  ok). Fix in progress; N2/N3 not checked off until fixed + regression
  test covers subprocess-launched game.
- ARM64 wired into compiler.scargox/cli.scargox: --arm64 / --arm64-so /
  check --arm64, friendly subset error (no wrong-arch fallback), real
  errors unmasked. tests/arm64_test.py 41/41. Bootstrap regenerated:
  generated C identical stage1/2/3, stage2/3 identical 1,726,736B;
  native 119/119, suite 105/105, security 20/20 after rebuild.
  No qemu/hardware run yet — structural + prior emulator proof only.
- In progress: game segfault fix, ARM64 parity extension
  (env/args/input/files/floats/lists), launcher switch to
  self-hosted/native with Python fallback. Still NOT final:
  C/Python not deleted, Android UI still Kotlin template.

## Update 2026-12-21 00:10 IST — game segfault root-caused + fixed
- Root cause was rt_strlen (native.scargox): 64B SSE unroll read up to
  ~63B past NUL; env() strings at stack-page top faulted into unmapped
  page. Fix: page-guard unroll ((rax&4095)<=4032 else aligned blocks);
  rt_strcmp qword loads page-guarded too.
- Proof: game subprocess 10/10 rc=0 varied env, bash/env -i ok,
  env sweep PAD 0..299 crashes 160 -> 0, 1M-char strings ok.
  tests/native_test.py now 123/123 with fix (119+4 regression checks;
  old stage3 fails exactly the 2 new sweep checks).
- Fix in source; stage1/2/3 rebuild pending ARM64-parity/launcher
  workers, then full gates re-run before checking N2/N3.

## Update 2026-12-21 00:13 IST — launcher defaults to self-hosted/native
- ./scargox now prefers selfhost/scargox-stage3 (run/build/check/bare/
  voice/playground/pack/libs/add/fmt/apk/arm64), auto --native for
  plain run/build (stage3 C-fallback preserved), SCARGOX_PYTHON=1 or
  missing stage3 = old Python path byte-identical tail. Shell cache
  kept (key: stage3 stat, env, source + sibling imports); cache-hit
  ~3ms slower, cold hello 13.2ms vs ~85ms, check 3.7ms vs 87ms,
  hello binary 2,184B, default build works cc-absent.
- Matrix 60/60 incl website serve, arm64 ELF, apk build; security
  via launcher native default 20/20; suite 105/105 via Python
  fallback (native-default suite pending stage rebuild with game fix).
- Python/C still present as rollback — deletion is final-gate step,
  not done. Docs stale lines (help text, AGENTS/README launcher
  default) to fix at final gate.

## Update 2026-12-21 00:30 IST — ARM64 parity, N2/N3 checked
- ARM64 subset extended (native_arm64.scargox 3,870 lines): env/args,
  input, files, time/sleep, glibc-exact random, f64 floats (checked
  float->int), fixed lists + string index + list params. Verified:
  llvm-mc encodings, AArch64 emulator differential ~35 programs vs
  x86 native, arm64_test 89/89 (qemu runs pending availability),
  bootstrap identical stage3 1,767,696B, native 123/123, suite
  105/105, security 20/20. Game strlen fix included in this rebuild
  (native 123 passes). Still no dict/JSON/records/tensors/website/
  game/text builtins on ARM64; no hardware run.
- N2 and N3 checklist items checked with above proof.
- x86 bugs found by ARM64 work (arg OOB segfault, NaN compares,
  time_ms negative): fix in progress. Android native UI + deletion
  audit in progress. N4/N5 remain unchecked; NOT final.

## Update 2026-12-21 00:40 IST — deletion audit: NO-GO yet
- Audit benchmarks/deletion-audit-2026-12-21.md. Verified: native-only
  battery all rc=0 no fallback (dict/records/JSON/tensors/LLM/SQLite/
  HTTPS/TCP/pack/zip/fork/website/game/English/libs), native bootstrap
  gen1/gen2 md5-identical (3,077,640B), cc+python-absent launcher ok.
- Blockers to deleting C/Python: dense-custom primitives (21) C-only;
  voice --run + playground /run call C compile_file; check validates
  via C codegen, check --native-only ignored; last-statement exit-code
  parity bug; --emit-c/--small/--timings silent under --native;
  Android Kotlin+SDK; selfhost/ untracked in git (fresh-clone
  bootstrap); tests use scargox.py as oracle.
- Fixes dispatched: dense native port, voice/playground/check/exit
  parity. Deletion sequence in audit report. NOT final.

## Update 2026-12-21 00:52 IST — x86 parity bugs fixed in source
- Coordinator restarted after timeout cancellations. Verified bugs in
  stage3, then fixed in source: last-statement exit code (synthetic
  main implicit-return; native.scargox nt_emit_fn), arg OOB segfault,
  NaN IEEE compares, time_ms imm8 truncation (last three already in
  source from 19:08 UTC edits, stage3 predated them).
- Private compiler from current source: native_test 143/143.
  Old stage3: 137/143, failures exactly these bugs. Stage rebuild
  + full gates pending after voice/playground/check/dense fixes.
  N4/N5 still unchecked; NOT final.

## Update 2026-12-21 01:12 IST — voice/playground/check/flags parity
- Voice --run and playground POST /run now native-first with C
  fallback note; cc-absent gates pass (voice prints 95, playground
  hello ok). check --native-only now really validates native subset
  (dense fails friendly, hello ok, cache key v2); plain check still
  validates via C codegen transpile() — native-only plain check
  would lose exact errors, kept honestly. --native --emit-c now
  friendly rc=1 (no silent no-.c); --timings prints real native
  timings; --small documented no-op. Native unknown-var errors keep
  "Did you mean" suggestion.
- Private compiler: native_test 154/154. Differential 536/537
  (1 timeout under load, rerun byte-identical). Stage rebuild +
  gates pending dense port. N4/N5 unchecked; NOT final.

## Update 2026-12-21 01:30 IST — dense-custom primitives native
- All 20 named dense primitives (brand cards menu pricing gallery
  quotes faq stats table chart steps checklist strip searchbox tabs
  paginate form cta block store) ported to native_web.scargox by
  Claude, mirroring C runtime logic. Dense site builds
  --native-only, routes/store round-trip byte-identical HTML vs C
  (except steps(): C truncates at 128B buffer, native emits full
  markup — C fix pending). native_test 169/169 private compiler.
- Remaining N4: steps C fix, stage rebuild + full gates, git-track
  selfhost, test-oracle replacement, then deletion gate. Android
  Kotlin + ARM64 parity = N5. NOT final.

## Update 2026-12-21 01:35 IST — bootstrap rebuilt, gates passing
- steps() C truncation fixed (tmp 128->512 in templates.scargox +
  scargox.py, copy synced). Bootstrap rebuilt: generated C identical
  stage1/2/3 (md5 554cb414...), stage2=stage3 1,804,560B
  (md5 6eb52e8b...). Native bootstrap gen1=gen2 byte-identical
  3,153,424B (md5 afa7311b...), 13.4s/19.6s.
- Gates on new stage3: native 169/169, arm64 89/89 (no qemu),
  security 20/20, suite 105/105. Differential running.
  N4/N5 unchecked; NOT final.
- Differential 537/537 on new stage3. Cc+python-absent launcher
  matrix: hello build+run, dense build, voice --run (95),
  check --native-only dense — all rc=0. Remaining: Android native
  UI (Kotlin fallback kept), ARM64 parity (dict/JSON/records/
  tensors/web/game/text, qemu/hardware), git-track selfhost,
  test-oracle replacement, plain-check codegen, then deletion.

## Update 2026-12-21 01:45 IST — Android native design captured
- Worker timed out in exploration, no files edited. Design: new
  selfhost/native_android.scargox (no native_arm64 edits), DT_NEEDED
  libandroid+liblog, GLOB_DAT relocations to fn-pointer slots,
  ANativeWindow software render (gradient/glass/5x7 font), looper
  input, state file in internalDataPath, --apk-native flag,
  Kotlin stays default. SDK build-tools 34 present; Kotlin APK
  4,669,843B. Redmi 9 install test = Vihan blocker, pending.
  ARM64 text/math worker running. NOT final.

## Update 2026-12-21 02:03 IST — ARM64 text/math builtins done
- All 16 missing builtins added to native_arm64.scargox only
  (+983/-6, 3,870->4,847 lines): upper lower trim replace count
  count_words str_contains substr index_of starts_with ends_with
  chr; pow log exp tanh (line-for-line port of x86 series, no
  libm). Semantics matched incl empty-needle rules, substr
  clamping, log(0)=-inf, pow NaN rules.
- Proof: Unicorn AArch64 emulator (no qemu), private compiler in
  /tmp: 3 differential programs vs x86 native byte-identical
  stdout/stderr/exit; 9 arity/type error cases friendly rc=1, no
  output file; --arm64-so builds. arm64_test.py 87/89 on private
  compiler — 2 failures are its obsolete "upper outside subset"
  case, to update at integration.
- Still ARM64-missing: dict/JSON/records/tensors/web/game.
  Android native UI + test-oracle workers running. NOT final.

## Update 2026-12-21 02:05 IST — test oracle: scargox.py no longer needed by default
- tests/*.py default to self-hosted stage3/launcher; Python oracle
  opt-in via SCARGOX_TEST_PYTHON=1 (parity proof kept until deletion).
  Differential default: 332 self-hosted checks pass, 332 Python-vs-
  stage3 comparisons counted SKIP with reason; Python mode 537/537.
- Verified with scargox.py+scargox_compiler.py absent (/tmp copy):
  suite 105/105, native 169/169, security 20/20, arm64 89/89,
  differential 332 pass/332 skip. Same counts in tree both modes.
- Integration TODO after bootstrap rebuild: arm64_test.py obsolete
  "upper outside subset" case (passes now only vs old stage3).
  Android native UI worker still running. NOT final.

## Update 2026-12-21 02:26 IST — ARM64 dict + JSON done
- native_arm64.scargox 4,847->6,408 lines: dict()/set_key/get_num/
  get_str/has_key/len(d), json_parse/json_num/json_str, x86
  semantics mirrored (missing key 0.0/""/false, kind flip, flat
  JSON parse, dotted paths, escapes, hex/inf/NaN numbers).
- Proof (Unicorn emulator, no qemu/hardware): differential vs x86
  native 31/31 byte-identical; error cases 20/20 friendly rc=1
  (15 byte-identical to x86; 5 deliberate: x86 garbage vs ARM64
  friendly error). arm64_test 84/89 private compiler — 5 obsolete
  out-of-subset cases (upper x2, dict x3) to update at integration;
  cli.scargox ARM64 message still says no dict/JSON, fix then too.
- ARM64 remaining: records/tensors/LLM/web/game. Android native
  UI worker still running. NOT final.

## Update 2026-12-21 02:33 IST — Android native UI v1 done (not device-tested)
- New selfhost/native_android.scargox (2,705 lines) + compiler.scargox
  --apk-native flag (+37/-2). Kotlin APK stays default, verified
  byte-size unchanged 4,669,843B with dex.
- Native APK 41,450B (~113x smaller): NativeActivity hasCode=false,
  no dex, DT_NEEDED libandroid+liblog only, 14 GLOB_DAT relocs,
  .so stored 16KB-aligned, apksigner v2+v3 verifies, badging
  native-code arm64-v8a.
- Emulator-executed emitted .so at 720x1600: draw, tab tap switch,
  toggle flip + state file persist/restore, resize/destroy/recreate
  all pass; screenshots in /tmp/ndwork/. Form = render only (no
  keyboard v1), uppercase 5x7 font, <=9 tabs/<=64 toggles.
- NOT device-tested: Redmi 9 install = Vihan blocker, pending.
  ARM64 records worker running; integration (arm64_test obsolete
  cases, cli message, bootstrap rebuild, gates) next. NOT final.

## Update 2026-12-21 02:40 IST — ARM64 records done
- native_arm64.scargox 6,408->6,756 lines: record types, ctor arity
  errors, typed fields, value semantics (copy on assign/param/
  return, x86 parity), records in lists, fn param/return.
- Proof (Unicorn emulator): differential 38/39 + edge 13/16 match
  x86 native byte-identical; 4 non-matches ARM runs where x86
  errors. Errors 30/31 friendly rc=1. arm64_test 82/89 private —
  all 7 failures obsolete out-of-subset cases (upper/dict/record).
- ARM64 remaining: tensors/LLM, web, game. Integration next:
  update arm64_test obsolete cases + cli message, bootstrap
  rebuild, full gates. NOT final.

## Update 2026-12-21 03:39 IST — check codegen-free, ARM64 tensors/LLM, Android v2
- Plain `check` verified codegen-free (validate.scargox 3,493 lines):
  differential vs old transpile-check 250/250 byte-identical
  (stdout/stderr/exit, plain+--json) + mutation fuzz 240/240.
  Bug fixed in compiler.scargox: plain check now accepts valid
  Android apps (validate-first, Android parser fallback; cache
  check-v4); check --native-only rejects apps friendly.
  Validate check compiler.scargox 4.92s vs transpile 5.43s (C-built).
- ARM64 tensors/LLM done (native_arm64.scargox 6,756->9,230 lines):
  full tensor builtin set + attention/embed/adam + llm/train/
  generate/llm_params/llm_loss. Unicorn emulator differential vs
  x86 native 17/17 byte-identical incl default-dims LLM train(3)
  (loss 0.196570007210521); 3-line LLM form train(3) identical;
  full train(300) NOT emulator-run (~50min Unicorn). Errors
  26/27 rc=1. ARM64 remaining: website, game. No qemu/hardware.
- x86 BUG found by ARM64 work: rand_fill clobbers numerator
  (native2.scargox nb_movsd_label 2^53 into xmm0); ARM64 matches
  C backend element-for-element. x86 fix dispatched.
- Android native UI v2 (native_android.scargox 2,705->3,969):
  form soft-keyboard input (showSoftInput + key events, persist
  per keystroke), lowercase font, limits 16 tabs/128 toggles/
  16 forms friendly errors, item/button/drag-scroll parity.
  APK still 41,450B, emulator 36/36; Kotlin APK unchanged
  4,669,843B. NOT device-tested: Redmi 9 install + Gboard key
  events = Vihan blocker; do not flip default until tested.
- Deletion audit refresh: selfhost/ now git-tracked (31 files);
  validate/native_android untracked, edits uncommitted. Remaining
  blockers: commit + shipped native binary, compiler-internal
  default still C, fallback nt_err error parity, enrich_native_
  error depends on codegen cg_suggest, --emit-c decision (delete
  output, friendly rc=1), Android Kotlin default+SDK, ARM64
  web/game. Bootstrap rebuild + full gates pending integration.
  N4/N5 unchecked; NOT final.

## Update 2026-12-21 03:52 IST — rand_fill fixed, native default, ARM64 web in progress
- x86 rand_fill fixed (native2.scargox +5/-2): two xmm0-clobber
  sites in nx_emit_vec_rand_fill (2^53 denominator, total-2.0);
  other 5 nb_movsd_label sites audited correct. f32 elements
  bit-identical to C, ARM64 emulator byte-identical to fixed
  x86; tiny-llm steps=2 loss 12.76 -> 3.3740449761322 (C
  3.37404497099352). llm() builtin unaffected (own init).
- N4 prep landed (compiler/cli/launcher): enrich_native_error
  uses validate val_suggest (codegen dep gone); build validate-
  first + native default (--native alias), fallback only valid
  out-of-subset; --emit-c friendly rc=1 removed everywhere,
  --small no-op, --timings native; launcher auto-native +
  withholding removed, cache v2. Error corpus 42/42 byte-
  identical + json 14/14; hello default 1,296B (was C 6,416B);
  website/dense/game/LLM/voice/cc-absent matrix verified
  private compiler. Bootstrap identity + full gates pending.
- ARM64 website INCOMPLETE: dispatch + >8-arg calls landed in
  native_arm64.scargox but na_emit_web_runtime missing — file
  does not build yet. Continuation worker dispatched with
  exact remaining steps (runtime emit, syscall translation,
  merge, Unicorn HTTP proof). Tests/bootstrap update worker
  also running. N4/N5 unchecked; NOT final.

## Update 2026-12-21 04:22 IST — watchdog restart, coordinator resumed
- Previous coordinator stalled ~30min (no active worker); watchdog
  restarted coordination. Verified: N2/N3 checked, N4/N5 unchecked,
  NOT final. native_arm64.scargox (9,523 lines) has website dispatch
  + >8-arg calls + header describing the design, but
  na_emit_web_runtime / rt_syscall6 are missing and na_compile does
  not merge nx_web_runtime_source() yet, so the compiler does not
  build from current source. Resume order: (1) finish ARM64 website
  runtime emit + syscall translation + merge + Unicorn HTTP proof;
  (2) bootstrap rebuild + full gates + arm64_test/cli message fix;
  (3) ARM64 game parity; (4) commit locally; (5) deletion gate.
  Android native UI v2 still NOT device-tested (Redmi 9 = Vihan
  blocker; Kotlin stays default).

## Update 2026-12-21 04:55 IST — ARM64 website done (emulator), docs/gate prep
- ARM64 website finished (native_arm64.scargox 9,523->10,480 lines,
  Claude worker): na_emit_web_runtime (rt_state/array/tcp/fork +
  rt_syscall6 translating every x86_64 number native_web issues,
  open->openat, fstat st_mode patch, fork->clone SIGCHLD, unknown
  -> -38 ENOSYS), na_compile merges nx_web_runtime_source() only
  when needed. Compiler builds from current source again (private
  compiler 2,169,104B). Hello --arm64 41,632B (no DCE in this
  backend); 2-line restaurant --arm64 197,160B.
- Unicorn proof (no qemu/hardware): restaurant + clinic 2-liners,
  dense-custom site, static files, keep-alive, 20 concurrent —
  status/Content-Type/body byte-identical vs x86 native incl.
  POST /thanks store file; array/slice/tcp/fork/dict/JSON/LLM+web
  regressions identical; friendly arity/type errors rc=1.
  arm64_test 94 pass / 8 fail, all test-side (5 obsolete
  out-of-subset incl. website, 3 dict_json escaping bug in test).
- Docs stale lines fixed (AGENTS/README/PROMPT/SELF-HOSTING);
  benchmarks/deletion-gate-checklist-2026-12-21.md written — new
  finding: selfhost/bootstrap.sh still calls removed --emit-c 3x,
  must rewrite to native gen1/gen2 proof. ARM64 game plan:
  benchmarks/arm64-game-plan-2026-12-21.md (only codegen gap
  __f32/__f64_at/set; syscalls connect/fcntl/clock_gettime new).
- Next: ARM64 game implementation, arm64_test + cli message +
  bootstrap.sh fixes, then bootstrap rebuild + full gates + local
  commit. N4/N5 unchecked; NOT final. Android UI v2 still not
  device-tested (Redmi 9 blocker, Kotlin default).

## Update 2026-12-21 05:14 IST — ARM64 game done, integration fixes, gates next
- ARM64 game implemented (native_arm64.scargox 10,480->10,649,
  Claude worker): __f32/__f64_at/set, na_call_game arity+type
  friendly errors, need_game merge; rt_syscall6 already covered
  connect/fcntl/clock_gettime. Pre-existing float->i64 negative
  range bug fixed. Sizes: hello 41,608B, game 215,800B, web
  197,120B, web+game 371,432B, web+llm+game 441,048B (cap ~1MB).
- Unicorn proof: 5-line game PPM byte-identical vs x86 native
  (320x240 frames 1/30/120, English form, 2nd title, seed,
  zero-counts, default 960x540, fake-DISPLAY fallback 180 frames,
  web+game, llm+game). Real X11 session + qemu/hardware unproven;
  Android .so builds-only, not an Android game.
- Integration: arm64_test fixed (obsolete tensors/website/game
  cases -> positive, dict_json escaping) 116/116 private compiler;
  cli/compiler ARM64 messages updated (website+game yes, run_cmd
  remaining gap); bootstrap.sh rewritten to native gen1/gen2/gen3
  byte-compare (sh -n ok; provisional manual gen1=gen2 identical
  3,920,168B, gen3 differed only due mid-run source edits).
- Next: quiet-tree bootstrap.sh + full gates (native/arm64/suite/
  security/differential both modes) + cc/python-absent matrix,
  stage3 binary refresh decision (size/speed measured), local
  commit, then N4 deletion per checklist (Kotlin template split
  out and kept until Redmi 9 test). N4/N5 unchecked; NOT final.

## Update 2026-12-21 05:21 IST — bootstrap PASS, gates found 3 native bugs
- bootstrap.sh PASS quiet tree: gen1=gen2=gen3 byte-identical
  3,920,632B sha256 0508f98c..., 87s. Old stage3 default is still
  C backend (cc-absent rc=1); current-source compiler defaults
  native (hello 2,224B static; AGENTS 1,296B stale), builds
  compiler.scargox cc-absent byte-identical to native-only gen.
- run_tests 102/105 (twice, deterministic), security 20/20.
  3 native bugs (old C backend correct): INT_MIN/-1 crashes
  SIGFPE rc=136 instead of friendly overflow rc=1; 1.0e30 as i64
  silently prints INT64_MIN instead of friendly cast error;
  matmul+softmax sum 0.999999992549419 vs expected 1.
- Gates interrupted (worker timeout) during native_test; arm64/
  differential/matrix/stage3-timings not run. differential_test
  still uses removed --emit-c (test-side update needed).
- Deletion gate NO-GO until 3 bugs fixed + gates complete.
  N4/N5 unchecked; NOT final.

## Update 2026-12-21 05:45 IST — 3 native bugs fixed, stage3 refreshed
- INT_MIN/-1 SIGFPE fixed (native.scargox nt_emit_divmod: / friendly
  overflow rc=1, % returns 0 like C); float->i64 cast checked
  (nt_emit_float_to_i64: 1.0e30/-1.0e30/NaN/inf friendly
  "does not fit in a whole number" rc=1, -2^63 exact ok; implicit
  conversions checked too). Softmax residual correction
  (native2.scargox, <=1ulp one element/row): matmul+softmax sum
  prints exactly 1 (root cause was f32 stored-sum, C only masked
  it via f32 addition typing). Regression cases added to
  tests/run_tests.py (negative/NaN cast).
- Gates vs current-source compiler: suite 107/107, security
  20/20, arm64 116/116 (no qemu), native 169/169.
  differential_test.py rewritten off removed --emit-c (native
  determinism + run parity + honest skips): default 351 pass/
  380 skip-with-reason, SCARGOX_TEST_PYTHON=1 602 pass/29 skip.
- Bootstrap: old C-built seed gen1 3,932,392B differed, gen2=gen3
  byte-identical 4,057,272B sha256 67fc9683... (fixed point).
  Stage3 refreshed on disk to gen2 native-default (hello build
  8.3ms median = old stage3; hello bin 2,256B); old C-built
  stage3 archived ~/workspace/projects/scargox-rollback/
  (sha256 209c5e16...). Shipped-binary-in-git decision still open.
- cc+python-absent matrix (PATH coreutils only, launcher):
  hello build+run, check, voice --run 95, --emit-c friendly rc=1,
  --arm64 hello, 2-line website home 200 + /api/status, 5-line
  game headless 30 frames 46fps PPM, LLM 3-line train(300)
  loss 0.158647280523654 — all rc=0, no C fallback note.
- In progress: ARM64 run_cmd + softmax/% parity mirror,
  native_test oracle rework (C oracle gone), then local commit,
  N4 deletion per checklist. Android native UI v2 still NOT
  device-tested (Redmi 9 = Vihan blocker; Kotlin default).
  N4/N5 unchecked; NOT final.

## Update 2026-12-21 06:35 IST — watchdog restart, uncommitted verified, audits
- Coordinator restarted by watchdog. Uncommitted diff (compound
  &= |= ^= <<= >>= native parity, text -= friendly fatal, fmod
  NaN sign, list-elem convert, validate decimal-bitwise friendly
  errors, native_test float_bitand invalid) verified correct:
  private compiler native_test 261 pass/0 fail/45 skip, fallback
  0 success/0 friendly-error/2 invalid-rejected; 111 probes.
- Gaps dispatched: arm64_test float_bitand stale (2 fail),
  unary ~/- on text/bool/dict leaks garbage (pre-existing),
  --arm64 not validate-gated (~1.5 builds). Mixed-type untyped
  param compound bitwise still C-fallback (known, post-deletion
  friendly error).
- ARM64 audit: run_cmd + softmax residual + INT_MIN%-1 done in
  bae7b49 (emulator proof; arm64_test execution needs qemu,
  absent). 20 builtins still missing on ARM64: http_get,
  https_get, db_open/exec/query, copy/rename/make_dir/is_dir/
  list_dir/current_dir/file_size/file_mtime/make_executable/
  write_bytes, pack/unpack/zip_append, join_parts, text_hash.
  15 fs/archive/misc port dispatched; netdb next.
- Deletion audit: NO-GO until dirty edits gated+committed,
  bootstrap/gates/matrix rerun on final tree, rollback tag;
  hidden dep native.scargox cg_is_builtin (codegen) -> val_is_builtin
  one-line fix in D2; Android split tpl_android_kotlin feasible
  (247 lines, android.scargox:189 sole caller), Kotlin default
  kept (Redmi 9 blocker). Shipped-binary decision blocks D6:
  coordinator will force-add native stage3 locally (no publish)
  unless gates say otherwise. N4/N5 unchecked; NOT final.

## Update 2026-12-21 07:45 IST — watchdog restart, dirty tree gated
- Coordinator restarted (previous cancelled ~07:27). Dirty tree
  (compiler/native/native_arm64/validate + arm64/native tests)
  built private compiler gen1 4,642,288B sha256 35f21dbc...;
  gen1 self-build gen2 byte-identical (native bootstrap fixed
  point on dirty source).
- Gates vs gen1: arm64_test 140/140 (no qemu; build+ELF only),
  run_tests 107/107, native_test 261 pass/0 fail/45 skip,
  security 20/20. Differential: 2 fails — android-app native-build
  determinism (test bug: APK program correctly friendly rc=1;
  test fixed to accept identical friendly APK error) and
  check-json compiler.scargox timeout under parallel load (rerun
  pending quiet tree, both modes).
- Workers running: ARM64 http/https/db + unary/compound error-path
  verification; N4 deletion-prep audit (cg_is_builtin, template
  split, fallback inventory). Next: differential rerun, cc+python-
  absent matrix, local commit + rollback tag, then N4 deletion
  D1-D7. Android Kotlin default kept (Redmi 9 blocker). NOT final.
- Verification worker (gen1, read-only): 194/205. ARM64 http/https/
  db valid builds 5/5, arity 10/10 friendly, list-type 5/5 friendly;
  int/bool args convert to text (x86 parity, intended, not garbage).
  x86 http/https example.com + SQLite round-trip run rc=0. Unary
  ~/- invalid 18/18, compound bitwise invalid 135/135, valid ok,
  --arm64 validate gating 7/7. Gap: check accepts s-="l" (builds
  reject friendly) — validate fix dispatched with perf worker.
- Deletion audit worker: cg_is_builtin->val_is_builtin exact
  (172 names identical, native.scargox:5669 sole external caller);
  tpl_android_kotlin templates.scargox:4868-5113 split verbatim
  (preserve chunk-split Kotlin imports); fallback valid-program
  list empty as probed; launcher cc cache-key + Python tail mapped.
- Perf deficiency: check compiler.scargox 42.8s (gen1; old stage3
  43.4s) vs 4.92s at 03:39 — tree now ~70k lines. Differential
  350 pass/1 fail (that timeout)/380 skip after android-APK test
  fix. Perf worker profiling quadratic vs linear.
- Perf fix verified by coordinator: val_c_escape/json_escape/
  cg_c_escape quadratic (len+s[i] rescan per byte on giant runtime
  literals) -> hoisted len + byte_at. check compiler.scargox
  42.8s -> 2.02s. s-="l" check gap fixed (all non-+= compound ops).
  Residual: long + concat chains quadratic in validate, segfault
  >=3200 terms — follow-up dispatched.
- Rebuilt gen1 4,641,792B sha256 d5b5b9a6...; gen1=gen2 identical.
  Differential default 352 pass/0 fail/382 skip. Python-oracle
  differential running (last before deletion).
- Python-oracle differential (last before deletion): 601 pass/
  1 fail/29 skip — sole fail android-app check (Python lacks
  app(); self-hosted correctly ok, intentional). Committed
  2e05e15, rollback tag pre-n4-deletion-2026-12-21. Deletion
  D1-D7 dispatched; concat-segfault fix dispatched in parallel.

## Update 2026-12-21 ~09:00 IST — N4 DONE: C + Python deleted
- Watchdog restart audited the dirty D1-D7 tree (deletions staged,
  launcher/cli/compiler/native/native_arm64/validate modified,
  android_template.scargox split out, stage3 untracked) against
  benchmarks/deletion-gate-checklist-2026-12-21.md. Long-concat
  fix verified landed in validate.scargox (iterative walks):
  5,000-term and 20,000-term "+" chains check/run rc=0 in
  <0.3s (was segfault >=3,200 terms).
- Deleted: scargox.py, scargox_compiler.py, selfhost/codegen.scargox,
  templates.scargox, codegen_test/tpl_test.scargox,
  extract_templates.py, generated stage*.c. Kotlin template kept
  alone in selfhost/android_template.scargox (default APK stays
  Kotlin+SDK until Redmi 9 native-APK test). cg_is_builtin ->
  val_is_builtin. Launcher: no Python tail, friendly error if
  stage3 missing, .py SCARGOX_COMPILER rejected friendly.
  Shipped-binary decision: native selfhost/scargox-stage3
  committed in git (.gitignore un-ignored it), local only.
- Proof on final tree: bootstrap.sh gen1=gen2=gen3 byte-identical
  4,196,768B sha256 99f13205...; suite 107/107, security 20/20,
  native 261 pass/0 fail/45 skip (no C oracle), arm64 140/140
  (no qemu: build+ELF only), differential 347 pass/0 fail/375
  skip-with-reason (count down from 352: deleted codegen/tpl
  test files left the corpus). Grep proof G1-G4 clean in code
  (tests keep opt-in SCARGOX_TEST_PYTHON wording; it now errors
  friendly since scargox.py is gone).
- cc+python-absent matrix (coreutils-only PATH, launcher): hello
  build+run 2,256B, check ok, voice --run 95, --emit-c friendly
  rc=1, --arm64 hello 45,384B, 2-line website home 200 +
  /api/status JSON, dense site home/plans 200, 5-line game
  headless 30 frames 46fps PPM, LLM 3-line train(300) loss
  0.158647280523654. Android: Kotlin APK 4,669,843B unchanged,
  native APK 41,450B, neither device-tested this run.
- Docs/help updated (AGENTS/README/PROMPT/SELF-HOSTING/
  CONTRIBUTING/bootstrap.sh/compiler --help). Rollback: tag
  pre-n4-deletion-2026-12-21 + archived binaries.
- N4 checked. N5 still unchecked, NOT final: ARM64 is
  emulator-proven only (no qemu/hardware run), native APK not
  tested on Vihan's Redmi 9 (his blocker; Kotlin stays default
  until then). Nothing published.

## Update 2026-12-21 ~09:50 IST — N5: only device/qemu proof left
- qemu route attempted, blocked honestly: no qemu-aarch64 on
  this machine, apt has no candidate (lists empty; Ubuntu
  archive 403 via proxy, apt update hung and was killed).
  A Debian pool qemu-user-static .deb download then failed
  the execution-risk security check, so it was NOT extracted
  or run and was deleted — no bypass attempted. ARM64 stays
  emulator-proven only; qemu/hardware run still pending.
  If Vihan approves that download in plain words, or qemu
  becomes available by an approved route, arm64_test.py
  already runs its corpus under qemu automatically.
- ARM64 parity audit (source, not old list): all 172
  validate builtins are dispatched in native_arm64.scargox;
  the 06:35 missing list (fs/archive/misc, http/https,
  SQLite) landed in 2e05e15. Build probes rc=0 --arm64:
  http_get 739,496B, pack/zip 108,648B, tcp/fork, array_*,
  float_bits/bits_float, rename/list_dir/write_bytes,
  3-line LLM 117,928B, dense site, English website,
  5-line game 220,880B, 2-line website 205,792B, attention
  (correct sizes). Known ARM64 differences, by design:
  Android app programs are outside --arm64 (use
  --apk-native), min binary ~45KB (no dead-runtime
  elimination in this backend), ~1MB code+rodata cap,
  https in .so unproven (no CA/permission guarantee).
- Redmi 9 test package ready: dist/scargox-life-native.apk
  41,450B sha256 eb7fc1b6..., apksigner v2+v3 verifies,
  badging com.scargox.app / Scargox Life / minSdk 26 /
  targetSdk 34 / native-code arm64-v8a / NativeActivity,
  no dex. Kotlin default unchanged 4,669,843B. One-tap
  instructions: benchmarks/redmi9-native-apk-test-2026-12-21.md
  (install, tabs, toggles, form keyboard, persist, rotate).
  Default does NOT flip until Vihan's device test passes.
- Gates rerun, no source change: arm64 140/140 (no qemu),
  suite 107/107, security 20/20.
- Remaining N5 = only proof Vihan/approval can unlock:
  (1) Redmi 9 native APK install test, (2) qemu or real
  ARM64 hardware run. N5 stays unchecked, NOT final,
  nothing published. Watchdog: do not respawn build work
  for N5 until one of those two unlocks.

## Update 2026-12-21 ~16:00 IST — N5: real ARM64 execution under qemu
- Vihan approved by voice 2026-12-21 ~15:53 IST ("haan kar lo
  jo pass nahi hua hai") after the qemu download safety-check
  block was explained plainly. qemu obtained free: Ubuntu noble
  pool qemu-user-static 1:8.2.2+ds-0ubuntu1 amd64 .deb
  (14,696,804B, sha256 83ad62bf...), extracted only (no install
  scripts run); qemu-aarch64-static kept at
  ~/workspace/tools/qemu/ + ~/.local/bin symlink so
  arm64_test.py picks it up automatically.
- arm64_test.py WITH qemu: 161 passed, 0 failed (was 140/140
  build+ELF only; +21 checks are real qemu executions of the
  corpus: hello, fib(20)=6765, English, strings/loops,
  div-zero + list-OOB friendly errors, floats, dict/JSON,
  records, tensors, files, run_cmd, fs misc, args/env/input).
- Extra real-program proof under qemu-aarch64 (rc=0 each):
  2-line website server (205,808B) served HTTP: home 200
  (12,274B), /api/status 200 JSON, unknown route 404;
  SQLite create/insert/select round-trip ("vihan|95", 8,192B
  db file); 5-line game headless 120 frames, PPM screenshot
  960x540 saved (3 fps is qemu emulation speed, not hardware);
  3-line LLM train(300)+generate produced coherent text
  (4m19s under emulation; native x86 is seconds).
- Gates rerun after: suite 107/107, security 20/20. No source
  change was needed — ARM64 backend was already correct.
- N5 STILL unchecked, NOT final: the one remaining gate is
  Vihan's Redmi 9 native APK install + Gboard test
  (dist/scargox-life-native.apk 41,450B). Kotlin APK stays
  default until that passes. Nothing published.

## Update 2026-12-21 ~16:10 IST — ARM32 (armeabi-v7a) native APK, universal
- Vihan's Redmi 9 rejected the arm64-only native APK ("app not
  installed"); diagnosis: India Redmi 9 (cattail, Helio G35) is
  32-bit userspace, INSTALL_FAILED_NO_MATCHING_ABIS. Fix ordered
  by Vihan 2026-12-21.
- selfhost/native_android.scargox now emits BOTH ABIs from the
  same UI emitter: arch64 AArch64 as before, arch32 ARM32
  (armeabi-v7a, softfp) via a translation layer in the nd_*
  encoder helpers — virtual regs x0-x30 in a memory register
  file at nd_g+12544, r11 = nd_g+12288 set at every framework
  entry, AAPCS import calls (x4 on stack), softfp float return
  in r0, ARM EABI syscall numbers, 32-bit ANativeActivity /
  callbacks struct offsets, ELF32 ET_DYN EM_ARM with
  R_ARM_GLOB_DAT relocs. sdiv emitted directly (ARMv7ve;
  Cortex-A53 in the Redmi 9 has IDIV, older v7a without it
  would fault — documented limit).
- Universal APK: lib/arm64-v8a + lib/armeabi-v7a, both stored
  16KB-aligned, versionCode 3 / versionName 1.2, same debug
  key, apksigner v2+v3 verify, zipalign clean, aapt2 badging
  native-code 'arm64-v8a' 'armeabi-v7a'.
  dist/scargox-life-native.apk 107,132B sha256
  2a7aa35047c1593fcf257d6203facf8f4452daaa74312453dfd74031203f016d
- ARM32 execution proof (not phone proof): qemu-arm-static
  (same approved qemu-user-static .deb, sha256 83ad62bf...)
  + freestanding harness with stub libandroid/liblog drove
  the shipped armeabi-v7a .so: onCreate, callbacks registered,
  window-created draw (1,152,000 nonzero px), tab touch,
  Settings form focus -> showSoftInput, typed "ab" persisted
  to state file, destroy save. Harness caught 2 encoder bugs
  before the phone did (sdiv operand fields, movw imm4 field).
- Bootstrap after source change: gen1=gen2=gen3 byte-identical
  (4,230,000B, sha256 d9dd174d...), shipped stage3 updated.
  Gates: suite 107/107, security 20/20, native 261/0/45skip,
  arm64 161/161 with qemu.
- N5 STILL unchecked, NOT final: remaining gate is Vihan's
  Redmi 9 install + Gboard test of the universal APK.
  Kotlin APK stays default until that passes. Nothing
  published, no money spent.

### 2026-12-21 ~16:10 IST — universal APK black-screen crash report, hardening fix

Vihan: universal APK installs, tapping it shows a black
screen for milliseconds, then returns home (early
NativeActivity crash on 32-bit Redmi 9). Local audit found
real defects, fixed in selfhost/native_android.scargox:
- ARM32 nd_pop/nd_pop2 popped into r0/r1, clobbering the
  return value in r0: the input-queue looper callback
  returned garbage instead of 1 (looper would unregister
  it after the first event). Pops now use r2/r3.
- Callback slots onStart/onResume/onSaveInstanceState/
  onPause/onStop/onLowMemory were left NULL; all 16 slots
  are now filled (no-ops, onResume redraws,
  onSaveInstanceState returns NULL with *size=0).
- onCreate now null-guards activity/callbacks; log lines
  added at window-created and after first frame so a
  future logcat shows how far startup got.
- Both ELF writers now emit PT_GNU_STACK (RW), which
  bionic expects; previously absent.
- versionCode 4 / versionName 1.3. APK rebuilt:
  dist/scargox-life-native.apk 107,132B sha256
  38e28d82ef8353ba2d1fafd495b1aaee7417082c4892b3a23847a7e45adfae17
  (identical copy at dist/Scargox-Life.apk, simple name).
  aapt2 badging native-code arm64-v8a+armeabi-v7a,
  apksigner v2+v3 verify, zipalign clean.
- Harness kept in repo: tests/android_native_harness.c
  (freestanding, maps .so segments RX/RW with unmapped
  gap like the Android linker, applies GLOB_DAT relocs,
  drives onCreate + all callbacks + touch/key/resize/
  destroy/relaunch under qemu-arm). It now asserts every
  callback slot is non-NULL and the input callback
  returns 1. ALL PASS on the rebuilt .so.
- Bootstrap re-proven on a clean tree (HEAD + this fix,
  parallel RAM work untouched): gen1=gen2=gen3
  byte-identical 4,232,032B sha256 1f3290d6...; shipped
  stage3 updated from that tree. Gates: suite 107/107,
  security 20/20.
- Honest limit: root cause of the phone crash is not
  proven — the old .so also passed the harness, so the
  crash is Android/MIUI-specific and only the phone (or
  logcat) can confirm the fix. N5 still unchecked, Kotlin
  default unchanged, nothing published.

### 2026-12-21 ~16:39 IST — v1.3 still crashes on Redmi 9, round-2 fix (v1.4)

Vihan: v1.3 universal APK installs, black screen for
milliseconds, back home — same crash. Round-1 hardening
was not the root cause. Systematic re-audit found a real
AAPCS violation the qemu harness could not see:

- ARM32 backend used r11 as its globals base and r7 as
  the syscall number at every framework entry, without
  saving/restoring them. Both are callee-saved; the
  framework caller (libandroid NativeActivity glue / JNI
  bridge) may keep live pointers in them across
  onCreate/callbacks. Proven with a sentinel harness:
  old v1.3 .so clobbers both (mask=0), new .so preserves
  both (mask=3). Harness now asserts this permanently
  (tests/android_native_harness.c call_sentinel).
- ELF hardening both ABIs: PT_PHDR added, SysV DT_HASH
  added next to GNU hash, RW PT_LOAD now file-backed
  (filesz=memsz, zeros in file) instead of BSS-at-EOF.
  Verified: readelf PHDR/LOAD/DYNAMIC/GNU_STACK,
  DT_NEEDED libandroid+liblog only, onCreate exported
  and GNU-hash + SysV-hash lookup simulated OK,
  relocations GLOB_DAT into RW slots, both .so stored
  16KB-aligned in the APK, apksigner v2+v3, zipalign ok.
- Crash bisect built in: boot log appended at each
  startup stage to <externalDataPath>/scargox-boot.log
  (Android/data/com.scargox.app/files/, file-manager
  readable; internal fallback), plus a solid green
  plain frame posted before the full draw. No boot log
  at all = crash before onCreate (load/symbol); last
  boot line = how far startup got; green flash = window
  path works, fault in full draw.
- versionCode 5 / versionName 1.4.
  dist/Scargox-Life-v1.4.apk 156,284B sha256
  e3108f6aec759af9fedfa55767101a873bcb3a2f6dc9609ed6bff256d7aa4a5c
  (copied over dist/scargox-life-native.apk and
  dist/Scargox-Life.apk). Minimal variant:
  dist/Scargox-Hello-v1.4.apk 123,516B sha256
  bcde23b8c23ab137c283434b0db0a398c51e01fa56117dc4a5e87c0715aa6f7b
  from examples/android-hello.scargox.
- Tests: qemu-arm harness ALL PASS at 720x1600 (sentinel
  mask=3, boot log boot1..boot6, draw/touch/keys/
  persist/relaunch), suite 107/107, security 20/20.
  Bootstrap gen1=gen2 byte-identical (4,759,456B) on the
  tree as built; gen3 differed because a concurrent
  Windows-stage edit landed mid-bootstrap, so shipped
  stage3 was NOT replaced in this round — rebuild it on
  a quiet tree before relying on ./scargox --apk-native.
- Honest limit: emulator proof is not phone proof. The
  r7/r11 clobber is a proven defect and a plausible
  crash cause, but only Vihan's Redmi 9 test confirms
  the fix. N5 still unchecked, Kotlin default unchanged,
  nothing published, no money spent.

### 2026-12-21 ~16:49 IST — v1.4 still crashes, round-3 fix (v1.5)

Vihan: v1.4 same black flash, back home, no green flash
seen, boot log not found. Load-stage audit first:
APK zip stored+16KB-aligned .so entries, extractNativeLibs
true, hasCode false, lib_name meta-data, exported
NativeActivity, apksigner v2+v3, zipalign clean; ELF32
flags 0x5000200 (EABI5 softfp, matches clang reference),
PT_LOAD RX+RW 16KB align, GLOB_DAT relocs only, GNU+SysV
hash lookup of ANativeActivity_onCreate correct, dynsym
export defined. A clang-built reference NativeActivity
.so (armv7a-linux-androideabi26, stub libandroid/liblog)
diffed clean except: reference also NEEDs libc/libm/libdl
and has section headers/RELRO/EXIDX (linker-optional).
So load stage was probably NOT the fault, and two real
defects explained the evidence better:

- ROOT-CAUSE CANDIDATE: onInputQueueCreated called
  AInputQueue_attachLooper(queue, looper, ident=0,
  callback=nd_input_cb, NULL). NDK looper docs: ident
  must be ALOOPER_POLL_CALLBACK (-2) when a callback is
  given; ident >= 0 with a non-NULL callback is a fatal
  libandroid error. That aborts during startup, before
  the queued green frame can present -- exactly the
  reported black flash. The qemu stub ignored ident;
  harness stub now FAILS unless ident == -2 with a
  callback (permanent regression test). Fixed to -2.
- Boot log could silently never appear: external files
  dir (Android/data/com.scargox.app/files) does not exist
  until created, and v1.4 only fell back to internal
  when externalDataPath was null/empty, not when open
  failed. So "no boot log" proved nothing. Now boot log
  mkdirs parent+dir (mkdirat; ARM32 nr 323 -- caught by
  qemu strace after two wrong numbers), retries internal
  on open failure. Verified: harness variant with a
  nonexistent external dir now creates it and writes
  boot1..boot6 there.
- Load-stage hardening bundled anyway: DT_NEEDED now
  libandroid+liblog+libc+libm+libdl (both ABIs, like the
  clang reference), targetSdk 34 -> 29 (Redmi 9 is
  Android 10/API 29; fewer behavior-change variables),
  real adaptive launcher icon (was icon=''), callbacks
  registered before the first boot-log write in onCreate.
- versionCode 6 / versionName 1.5.
  dist/Scargox-Life-v1.5.apk 156,444B sha256
  de2be24147738da7ca675883ebefef8b51c2e9db1693c761f2629a58e220fba2
  (copied over dist/Scargox-Life.apk and
  dist/scargox-life-native.apk). Minimal variant:
  dist/Scargox-Hello-v1.5.apk 123,676B sha256
  0158b392651fe91e81e9f9ec41191c3f44d4f75bf3ce1f7be3d2b8c50fae9599
- Built with a compiler built from a clean HEAD snapshot
  + only selfhost/native_android.scargox changes (other
  workers' uncommitted compiler edits untouched);
  shipped stage3 NOT replaced.
- Tests: qemu-arm harness ALL PASS (attachLooper
  ident=-2 asserted, sentinel mask=3, boot1..boot6,
  draw/touch/keys/persist/relaunch), external-dir
  creation variant pass, suite 107/107, security 20/20,
  apksigner v2+v3 verify, zipalign -c -p clean, aapt2
  badging targetSdk 29 + icon present, both ABIs stored.
- Honest limit: ident=-2 is a documented-contract fix
  and the best explanation, but phone proof is still
  Vihan's test. If v1.5 still dies: green flash? and
  Android/data/com.scargox.app/files/scargox-boot.log last
  line (now it should exist if onCreate ran at all).
  N5 unchecked, Kotlin default unchanged, nothing
  published, no money spent.

### 2026-12-21 — Windows PE32+ (W1+W2) + macOS Mach-O attempt

New files only plus minimal CLI wiring; Android/APK,
libraries and the Linux backend untouched by this worker:

- `selfhost/windows.scargox`: own PE32+ writer + x86-64
  emitter in Scargox (DOS stub, COFF/optional header, .text
  RX + .data RW, import directory/ILT/IAT, empty ABSOLUTE
  base-reloc block, NX + DYNAMIC_BASE; all references
  rip-relative). No C/MinGW/linker in the path.
  - Console subset: print/println/write/print_err of
    constant text + exit(n) via kernel32
    SetConsoleOutputCP(65001)/GetStdHandle/WriteFile/
    ExitProcess. examples/windows-hello.scargox ->
    dist/windows-hello.exe 1,536B sha256 d5edfb59...
  - GUI subset: the 15-line Android app DSL
    (app/tab/card/item/toggle/form/button/make_app) ->
    Win32 window via user32 W APIs (UTF-16, Hindi-safe),
    STATIC/EDIT/BUTTON/checkbox controls, GUI font,
    message loop, button -> MessageBoxW.
    examples/windows-app.scargox -> dist/windows-app.exe
    5,120B sha256 a79505f4... Tabs stack vertically; no
    tab control yet.
  - Anything else (variables, loops, functions): friendly
    subset error with line+solution, nothing built. The
    full Win64-ABI runtime stage is not done/claimed.
- `selfhost/macos.scargox`: own Mach-O 64 x86_64 writer
  (LC_SEGMENT_64 __TEXT/__LINKEDIT, LC_LOAD_DYLINKER,
  LC_UUID, LC_MAIN, LC_LOAD_DYLIB libSystem,
  LC_SOURCE_VERSION, PIE), console print subset as raw
  write syscalls returning the exit code to dyld.
  examples/macos-hello.scargox -> dist/macos-hello 4,096B
  sha256 48202b7c... Unsigned, Intel only, no GUI yet.
- CLI: `--windows` / `--macos` flags, `-o name.exe` alone
  selects Windows, check validates the subset, run gives a
  friendly cannot-run-here error, flag conflicts are
  friendly rc=1. Launcher never shell-caches .exe outputs
  (a cached Linux ELF must never land in a .exe).
  Validate-first like ARM64, so real program errors keep
  their exact friendly messages.
- Verification, honestly: no Wine, no Mac on this VM
  (checked 2026-12-21, no money spent), so EXE/Mach-O are
  STRUCTURE-VERIFIED ONLY: tests/windows_macos_test.py
  33/33 (PE/Mach-O parse, imports, UTF-16 incl. Hindi,
  entry-code audit -- caught sub rsp,168 imm8 bug),
  file/objdump agree. UNVERIFIED on real Windows/macOS
  until real hardware runs dist/windows-app.exe /
  dist/macos-hello (Mac may need right-click -> Open or
  codesign -s -). No "works on Windows/Mac" claim, no
  Windows startup number claimed.
- Gates with a compiler built from this source (isolated
  snapshot incl. concurrent workers): windows_macos 33/33,
  security 20/20, native 261/0/45skip, suite 105/107
  (2 fails = validate worker's new error wording vs old
  suite expectations), bootstrap gen2=gen3 byte-identical
  (4,916,392B; gen1 differed, seed lags concurrent source).
  Shipped selfhost/scargox-stage3 NOT replaced by this
  worker -- integration rebuilds it on a quiet tree.

### 2026-12-21 ~21:00 IST — evening tree integrated, gates green, list_dir rope regression fixed

Coordinator integration of the dirty evening tree (Windows
PE32+/macOS Mach-O, 26 libraries/197 fns, validate safety
pass, rope strings, diag v17-v19, launch video) on a quiet
tree. Found and fixed a real regression the suite missed:

- `list_dir` (and therefore `./scargox libs`) segfaulted /
  OOMed on any non-empty directory. Root cause: rope
  strings tag nodes as pointer|1 and `rt_strlen` treats any
  odd pointer as a node; `rt_list_dir` passed the
  getdents64 name pointer (entry+19, odd) to `rt_strlen`,
  which read a garbage node length. Fix: `rt_strlen_raw`
  entry point (skips the rope test, warning comment at
  `rt_strlen`) called from `rt_list_dir`. Regression
  snippet `list_dir` added to tests/native_test.py;
  libraries_test libs-listing check covers it too.
- tests/arm64_test.py divzero/list_oob updated to
  argc()-derived values (known-constant forms are now
  compile-time rejected by the validate safety pass, same
  as native_test); runtime errors still exercised.

Gates on shipped stage3 rebuilt from this tree
(5,138,512B, sha256 e26ceb09...):
- bootstrap gen1=gen2=gen3 byte-identical (seed replaced
  with the fixed-point gen3 first; first run gen2=gen3
  with gen1 lagging the pre-fix seed, as expected)
- suite 107/107, security 20/20, native 266/0/46skip,
  arm64 161/161 under qemu-aarch64-static, libraries
  72/72, safety 58/58, windows_macos 36/36 (structure;
  real Windows already passed 2026-12-21, real Mac
  retest still pending), differential 402/0/449skip
- cc+python-absent spot matrix (env -i, no PATH):
  hello build+run, windows PE32+ 1,536B, macos arm64
  Mach-O 16,548B, arm64 ELF, android-app check ok
- qemu-arm Android harness ALL PASS on the armeabi-v7a
  .so from a fresh --apk-native build by this stage3
  (sentinel mask=3, attachLooper ident=-2, boot log ok)

N5 STILL unchecked, NOT final: pure NativeActivity APK
opening on Vihan's Redmi 9 is the remaining gate (Java
shell v1.8 proven opening, v1.9 Java-route untested;
neither is pure Scargox). Kotlin APK stays default.
Nothing published, no money spent. Local commit only;
launch-video/ media + node_modules and 3d-animation-demo
binaries left uncommitted on disk (not discarded).

### 2026-12-21 ~21:40 IST — Mac Killed:9 round 2 fix (retest pending)

Real macOS 26 arm64 runner (run #3, commit a9308fd on the
private test repo) Killed: 9 the arm64+signed binary
before any stdout. Diagnosis vs a local ld64.lld
reference Mach-O (diagnosis only, never shipped): our
writer had NO __PAGEZERO, NO LC_DYLD_INFO_ONLY /
LC_SYMTAB / LC_DYSYMTAB / LC_FUNCTION_STARTS /
LC_DATA_IN_CODE, and its CodeDirectory hashed 16 KiB
pages (pageSize=14). Code-signing hash pages are 4 KiB
(pageSize=12) independent of the 16 KiB VM page -- ld64
and Apple codesign both emit 12. Fix in
selfhost/macos.scargox only: PAGEZERO segment, dyld-info
(empty), symtab (_main + __mh_execute_header) + strtab,
dysymtab, function-starts, data-in-code, LINKEDIT
vmsize=filesize, 88-byte CD header, SuperBlob CD at
offset 24, codeLimit64=0, pageSize=12 with 5 hash slots.
New dist/macos-hello 16,752B sha256 feed5055...;
benchmarks/real-os-test-prepared/macos-hello.b64
sha256 4c5724cc... (decodes to the same binary).
Bootstrap gen1=gen2=gen3 byte-identical (5,145,264B,
sha256 8ed630da...), shipped stage3 refreshed. Gates:
suite 107/107, security 20/20, native 266/0/46skip,
safety 58/58, windows_macos 36/36. Real Mac retest on
the private repo is the gate -- NOT claimed passing
until the runner prints the hello lines. Repo delete
only after Mac passes (Vihan's order).

### 2026-12-22 — pure APK v2.0 verified + committed; phone gate remains

Watchdog-restart coordinator re-verified the uncommitted
v2.0 tree independently (diff audit of
selfhost/native_android.scargox + LICENSE-MIT Vihan Labs;
details in benchmarks/pure-apk-v20-2026-12-21.md):
log-first onCreate (boot0..boot7), .dynamic in RW under
PT_GNU_RELRO with DF_1_NOW, true section headers +
.note.android.ident + .ARM.attributes, fullscreen theme
pinned on application+activity (aapt2: theme @0x0103022f,
versionCode 20, minSdk 26/targetSdk 29, hasCode=false,
lib_name=scargox), ANativeWindow_Buffer moved to +13056.

Re-ran everything on the shipped stage3
(5,176,544B, sha256 4aec6da5...): suite 107/107,
security 20/20, safety 58/58, native 266/0/46skip,
libraries 72/72, windows_macos 36/36, arm64 161/161
under qemu-aarch64; bootstrap gen1=gen2=gen3
byte-identical. Fresh --apk-native rebuild is
byte-identical to dist/Scargox-Life-v2.0.apk (156,444B,
sha256 7d24819c...); apksigner v2+v3 verify, zipalign
clean, both .so stored at 16KB offsets. readelf both
ABIs: PHDR/RX/RW/DYNAMIC(RW)/GNU_RELRO/NOTE/GNU_STACK,
no DT_TEXTREL, 19 undefined imports all pre-API-26
libandroid/liblog symbols. qemu-arm harness against the
shipped armeabi-v7a .so: ALL PASS, boot0 first log line,
sentinel mask=3, full lifecycle + relaunch.

Further Android-10/Redmi-9 audit found NO further
provable local defect: boot-log path handling is
null-safe with internal fallback, RELRO page cannot
freeze globals/import slots/window buffer, callback
table is the full 16, configChanges decodes to the
intended set, signature/alignment/manifest all clean.
No speculative v2.1 was churned out. Emulator (API 25)
and qemu passes are NOT a Redmi 9 pass.

N5 STILL unchecked, NOT final, Kotlin APK stays
default. Remaining gate is solely Vihan's phone test:
uninstall old Scargox Life, install
dist/Scargox-Life-v2.0.apk on the Redmi 9, report green
frame / full UI / last scargox-boot.log line. Nothing
published, no money spent. Local commit only; unrelated
untracked media/demo binaries left uncommitted on disk
(not discarded).

## Update 2026-12-22 ~16:44 IST — N5 DONE: pure APK opens on Redmi 9
Vihan sent three screenshots from his Redmi 9 proving pure
Scargox Life APK v2.0 (156,444B, dist/Scargox-Life-v2.0.apk)
opens and works on the real phone: Home ("Good evening,
Vihan", Focus/Health/Money cards), Tasks, and Settings
(name field, Dark glass ON toggle, Daily reminder OFF,
Save button) all render and the tabs work. N5 phone gate
PASSED; N1-N5 checklist complete. Nothing published —
publishing/open-sourcing still waits for Vihan saying final.

Honest remaining limits (not launch blockers, stated plainly):
libraries 40 / 314 functions vs Rust ~150k crates; no
borrow checker (safety 58/58 compile-time checks, Rust
lifetimes/moves/thread proof still ahead); render
per-triangle ~1.4x behind Rust/C++ on the same scene.
