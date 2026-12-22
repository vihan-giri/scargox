# ARM64 game parity plan — 2026-12-21

Investigation only. Nothing in this file is implemented or proven.
Snapshot investigated: `selfhost/native_game.cargox` 2,533 lines,
`selfhost/native2.cargox` 3,420 lines, `selfhost/native_arm64.cargox`
9,523 lines (mid-edit by the website worker: website dispatch +
`na_call_web` + header design present, `na_emit_web_runtime` /
`rt_syscall6` definitions and the web merge in `na_compile` still
missing, tree does not build from source). Line numbers below are
from that snapshot and will shift when the website work lands —
re-grep the named functions before editing.

**Prerequisite:** finish ARM64 website first (runtime emit +
`rt_syscall6` + merge + Unicorn HTTP proof), bootstrap rebuild, full
gates. Game then reuses three things website lands: `rt_syscall6`
translation, the >8-arg call path, and the runtime-source merge
pattern. Do not start game on top of the broken tree.

## 1. What the game runtime is (native_game.cargox)

- `nx_game_runtime_source()` (line 25) returns one big string of
  Cargox source: 53 `cgxrt_*` functions, no top-level statements,
  all params/returns typed. The backend parses and compiles it into
  the user program. No C template, no libX11/libm/pthread.
- User-facing entry points (lines 1605–1617, 2160):
  `cgxrt_game(title:str)`, `cgxrt_trees(n:i64)`, `cgxrt_coins(n)`,
  `cgxrt_houses(n)`, `cgxrt_play()`. State block pointer + title
  live in the `__state()` dict (`cgx_game_st`, `cgx_game_title`);
  state/ctx are fixed-offset `__alloc` blocks (512B / 1024B).
- `nx_game_runtime_needs(name)` (line 2484) is true for
  `game trees coins houses play` and the five `cgxrt_*` spellings.
- Internal builtins the runtime source calls: `__alloc`, `__mem8/
  __mem_set8`, `__mem32/__mem_set32`, `__mem64/__mem_set64`,
  `__f32_at/__f32_set`, `__f64_at/__f64_set`, `__syscall6`,
  `__state`, `__ptr`, plus ordinary `env parse_int print sleep_ms
  str_of_int substr index_of lower len byte_at chr abs min max
  floor ceil sqrt get_num get_str has_key set_key`.
- Trig is own Taylor sin/cos/atan2 (lines 78–141); scene math is
  f64; the z-buffer is f32 (`__f32_at/__f32_set` at lines 542–543,
  the only f32 sites). `__f64_at/__f64_set` index is an **element**
  index, not a byte offset (e.g. `__f64_set(st, 15, focal)` writes
  byte 120; `__f64_set(ctx, 22, ...)` writes byte 176).
- Threading: none. Single-threaded rasterizer;
  `CARGOX_GAME_THREADS` is read by the C template only and ignored
  here (documented deviation, line 2502). No clone/mmap/pipe.
- Env vars actually read: `CARGOX_GAME_W` / `CARGOX_GAME_H`
  (clamped 320..1920 / 240..1080, defaults 960x540),
  `CARGOX_GAME_FRAMES` (>0 = headless autopilot for exactly that
  many frames, fixed dt=1/60), `CARGOX_GAME_SHOT` (binary P6 PPM
  written after the loop), `CARGOX_GAME_SEED` (xor into title
  seed), plus `DISPLAY`, `XAUTHORITY`, `HOME` for the X11 path.
  Empty string = unset. If `FRAMES` is unset/0 it tries X11; on
  connect failure it runs 180 headless frames and prints
  `No display found: running 180 headless frames.`
- Windowed mode is a raw X11 wire-protocol client over a unix
  socket (`/tmp/.X11-unix/X<n>`) or TCP 6000+n for
  localhost/dotted-IPv4 `DISPLAY`, MIT-MAGIC-COOKIE-1 from
  `$XAUTHORITY`/`~/.Xauthority`, PutImage chunked to the setup
  max request (cap 256 KiB), GetKeyboardMapping + evdev fallback,
  non-blocking event poll, `sleep_ms(16)` per frame. Root depth
  must be 24/32 else headless fallback.
- Final stdout line: `Game over: score S/N, F frames in T s (P
  fps)` (half-up rounding, `clock_gettime(CLOCK_MONOTONIC)`), and
  `Screenshot saved: <path>` / `Goal complete: ...` when they
  fire. Everything else is silent.
- Heap use: fb+zb `gw*gh*4*2` + tris `65536*80` = ~9.4 MB at
  960x540, ~21.8 MB at 1920x1080, + shot RGB `gw*gh*3` (~6.2 MB
  max). Fits the 64 MB ARM64 bump arena; repeated `play()` leaks
  per call (same as x86).

## 2. How x86 dispatches it, how ARM64 rejects it today

x86 (`native2.cargox`, call dispatch ~line 3004):

- `game` → `nx_call_rt(g,e,"fn_cgxrt_game","str","void")`
  (grouped with theme/static_files/not_found)
- `trees|coins|houses` → `fn_cgxrt_<name>`, `"i64"`, `"void"`
  (grouped with start)
- `play` → `fn_cgxrt_play`, `""`, `"void"`
- Type guess table (~line 2457): all five are `"void"`;
  `__f32_at/__f64_at` guess `"f64"`, `__f32_set/__f64_set` guess
  `"void"` (~line 2470).
- Merge (`native.cargox` `compile_native_source`, ~line 6615):
  scan user AST call nodes; if any `nx_all_runtime_needs(name)`
  (runtime+llm+web+game+netdb), parse `nx_all_runtime_source()`
  with `parse_append`, register runtime fns before user fns.
  Dead-runtime elimination then drops unused chunks.

ARM64 today: `game/trees/coins/houses/play` appear **only** in
`na_is_builtin_name` (~line 2943), so a game program gets the
friendly `na_err` ("does not support 'game()' yet", non-fatal,
fallback) — correct current behaviour, and `tests/arm64_test.py`
line 129 still lists game in `OUT_OF_SUBSET`. There is no
`na_call_game`, no merge, and — the one real codegen gap —
**`__f32_at/__f32_set/__f64_at/__f64_set` do not exist in the
ARM64 backend at all** (0 occurrences; the tensor/LLM/web
runtimes never needed them). Everything else the game runtime
calls already exists: `__alloc/__mem*/__ptr` in `na_call_tensor`
(~lines 1960–2052), `__state/__syscall6` in `na_call_web`
(~lines 2172–2189), `byte_at` (~line 1955), and the ordinary
builtins in `na_call`. English forms need no work: the parser
already lowers `make a game called "X"` / `add N trees` /
`start the game` to the same call nodes (parser.cargox ~847–904).

## 3. Exact dispatch additions (mirror na_call_web)

New `fn na_call_game(g, e, name, line) -> i64` next to
`na_call_web` (~line 2054), same 0 / -1 / -2 contract, arity
checked with `na_need` (x86 does not arity-check these and would
pass garbage; ARM64 web precedent is a friendly fatal error):

```text
game            na_need 1  game("Coin World")   -> na_call_rt fn_cgxrt_game   "str" "void"
trees/coins/houses na_need 1  trees(24) etc.    -> na_call_rt fn_cgxrt_<name> "i64" "void"
play            na_need 0  play()               -> na_call_rt fn_cgxrt_play   ""    "void"
else return -2
```

Wire into the `na_call` chain (~line 2854, currently
web → tensor → llm → record → user fn), e.g. after `na_call_web`:

```text
tr = na_call_game(g, e, name, line)
if tr == 0 { return 0 }
if tr == 0 - 1 { return 0 - 1 }
```

`na_guess` additions (~lines 719–820): add
`game trees coins houses play` to the `"void"` list (with
website/start/brand/store), `__f32_at __f64_at` to the `"f64"`
list, `__f32_set __f64_set` to the `"void"` list. Without the
guess entries, binop/return type inference around
`depth > __f32_at(zb, idx)` defaults to i64 and miscompiles.

`na_is_builtin_name`: no change (names already listed; they stay
listed so a typo'd arity still errors as a known builtin).

Header comment (~lines 54–82): move game from "Not yet" into the
subset description, add the new syscall translations (below).

### 3a. The missing __f32/__f64 cell builtins

Add to `na_call_tensor` beside `__mem8/__mem32/__mem64` (same
internal-builtin block), reusing existing FP helpers
(`na_elem_load/na_elem_store` lines ~430–444 already compute
`[xn + xm*kind]`; `na_fpromote/na_fdemote` lines ~416–421 are
fcvt d<->s):

- `__f64_at(ptr, idx)` arity 2, both i64: eval, push/pop like
  `__mem64`, `na_elem_load(g, 8, 0, base, idx)`,
  `na_fmov_xd(g, 0, 0)`, type f64.
- `__f32_at(ptr, idx)`: `na_elem_load(g, 4, 0, base, idx)`,
  `na_fpromote(g, 4, 0)`, `na_fmov_xd`, type f64 (widen, like
  x86 `nx_load_elem_xmm0` kind 4).
- `__f64_set(ptr, idx, val:f64)` arity 3: `na_fmov_dx(g, 0,
  val_reg)`, `na_elem_store(g, 8, 0, base, idx)`, type void.
- `__f32_set`: same with kind 4 + `na_fdemote(g, 4, 0)` before
  the store (narrow f64->f32, round-to-nearest, like x86).

Watch register clobber order: evaluate all args and push first
(the `__mem_set*` pattern), then pop into regs that survive the
fmov. No bounds checks (x86 has none; runtime-internal only).

### 3b. Merge condition in na_compile

Mirror the LLM merge already in `na_compile` (~line 9444) and
whatever shape the website merge lands in — ideally one shared
scan. Game-specific part:

- Scan user AST call nodes (before registering user fns) for
  `game trees coins houses play` **and** `cgxrt_game cgxrt_trees
  cgxrt_coins cgxrt_houses cgxrt_play` (exactly
  `nx_game_runtime_needs`, so direct `cgxrt_play()` behaves like
  x86). If none, merge nothing — hello stays tiny.
- If needed: `gsets(g,"src",nx_game_runtime_source())`, lex,
  `parse_append=1`, parse, restore src, `na_register` the runtime
  root **before** `na_register(g, root)` for the user program
  (same order as LLM/web; `cgxrt_g_` prefix cannot collide with
  user or other runtime names). Lex/parse failure = non-fatal
  `na_fatal=0` "native runtime source failed to ..." like LLM.
- No dead-function elimination on ARM64 (x86 has it, ARM64 emits
  every registered fn): merging game always emits all 53
  `cgxrt_*` fns even for `game("X")` without `play()`. Acceptable
  (same for LLM/web today); note it in the size check below.
- Combined programs (website + game, LLM + game) must merge each
  runtime once; if the website worker generalised the merge into
  flags, add `need_game` there instead of a second scan.

## 4. Syscall translation (rt_syscall6)

Every x86_64 number `native_game.cargox` issues (24 call sites,
9 distinct numbers). AArch64 = asm-generic numbering. Raw
`-errno` returns on both; the runtime's `-4` EINTR / `-11`
EAGAIN checks are arch-independent.

| x86 | call (args as issued) | AArch64 | arg-shape change |
|---|---|---|---|
| 0 | read(fd, buf, count) | 63 | none |
| 1 | write(fd, buf, count) | 64 | none |
| 2 | open(path, flags, mode) | 56 openat | insert AT_FDCWD=-100 as arg1, shift path/flags/mode right. Flags identical (O_RDONLY=0; O_WRONLY\|O_CREAT\|O_TRUNC=577), mode 420 |
| 3 | close(fd) | 57 | none |
| 41 | socket(family, 1, 0) | 198 | none (AF_UNIX=1, AF_INET=2, SOCK_STREAM=1) |
| 42 | connect(fd, addr, addrlen) | 203 | none; sockaddr_un/sockaddr_in layout is arch-independent (u16 family LE on both) |
| 54 | setsockopt(fd, 1, 20/21, tv, 16) | 208 | none (SOL_SOCKET=1, SO_RCVTIMEO=20, SO_SNDTIMEO=21; timeval = 2×i64 both) |
| 72 | fcntl(fd, 3/4, flags\|2048) | 25 | none (F_GETFL=3, F_SETFL=4, O_NONBLOCK=2048 both) |
| 228 | clock_gettime(1, ts) | 113 | none (CLOCK_MONOTONIC=1; timespec = 2×i64 both) |

Beyond the website table: the web runtime already issues
0, 1, 2, 3, 41, 54 (via `cgxrt_web_sys`), so a correct website
`rt_syscall6` already translates those six — **verify, don't
assume**: if the landed table passes unknown numbers through
unchanged, 0/1/3 would silently hit wrong AArch64 calls
(io_setup / io_destroy / io_submit territory) and must be added
explicitly. Genuinely new for game: **42→203 connect,
72→25 fcntl, 228→113 clock_gettime**. No mmap, fork/clone, pipe,
stat, termios, poll/select, nanosleep (sleep is the `sleep_ms`
builtin), no struct-offset patching of the fstat kind. Unknown
numbers should return -ENOSYS (-38), never pass through.

X11 note: connect is the only windowed-mode-only addition;
headless proof (below) never reaches socket/connect/fcntl/
setsockopt. Those four translations can be verified by syscall
number observation in the emulator with a fake `DISPLAY` (see
proof step 5), but a real X server round-trip on AArch64 cannot
be proven here (no qemu/hardware) — claim only that.

## 5. Risks

- **Code+rodata vs ±1 MB ADR / conditional-branch cap.**
  `na_write_elf` range-checks: ADR (strings, heap globals) and
  b.cond/cbz are ±1,048,576 bytes; b/bl is ±128 MB. Heap globals
  sit right after code+rodata (ET_EXEC) or after the 16 KB-aligned
  RX segment (.so), strings right after code — so total
  code+rodata must stay ≲1 MB or early code cannot ADR late
  strings/globals and the build fails with the friendly
  "text/heap too far" error (never truncation). Game adds 53
  fns / ~90 KB of source on top of the always-emitted runtime
  (core+tensor+math+dict/json+web). First build must measure
  `code_len + ro` for game-only, web-only, and web+game+LLM
  combined; if combined crosses ~1 MB the fix is ADRP+add
  addressing (bigger change, separate task), not game-specific
  hacks. Raster/scene/play are the largest fns — b.cond targets
  are intra-function, so single-fn size is not the binding
  constraint; total size is.
- **>8-arg functions:** `cgxrt_g_quad` 14 params, `cgxrt_g_tri`
  11, `cgxrt_g_box`/`cgxrt_g_limb` 9, cone/ball/blob 8. The
  website work landed stack args (`na_finish_pushed` +
  `na_emit_fn` reading `[x29, 32+(p-8)*8]`); game is the first
  runtime with f64 stack params, so the PPM proof doubles as the
  f64-stack-arg proof. If pixels differ, suspect this first.
- **Float determinism:** both backends are IEEE f64 (SSE2 vs
  AArch64 FP), values travel as bit patterns in integer regs, no
  FMA contraction in either codegen (no fmadd emitted), trig is
  the same Taylor series in source, z-buffer narrowing is
  round-to-nearest f32 on both. PPM should therefore be
  **byte-identical**, not merely close. Known divergence risks:
  f64->i64 conversion edge behaviour (raster bounds
  `min(...) as i64`), min/max NaN handling (fminnm/fmaxnm vs
  x86), sqrt of negative (already special-cased), integer
  overflow traps in the xorshift/title-seed (kept 32-bit in
  source precisely because overflow traps). Any PPM byte diff is
  a bug to chase, not noise to tolerate.
- **Unicorn performance:** software rasterizer, per-pixel inner
  loop with several f64 ops + `__f32_at` call overhead inlined
  as builtin. 960x540x180 frames under Unicorn is likely minutes
  to tens of minutes (LLM train(300) was ~50 min and skipped).
  Proof must use small W/H and few frames (below) and scale up
  only as far as time allows; never claim default-size emulator
  proof that was not run.
- **.so / Android:** `na_compile` is shared, so game would also
  compile into the NativeActivity .so. There `DISPLAY`/env are
  absent, so `play()` runs 180 headless frames at 960x540 inside
  onCreate and prints to discarded stdout — compiles, but it is
  not an Android game. Either accept-and-document (website
  `start()` has the same shape) or gate game to ET_EXEC with a
  friendly error; decide explicitly, claim Android game never.
- **Arity strictness divergence:** x86 accepts `play(1)` /
  `trees()` garbage-register style; ARM64 `na_need` rejects.
  Same deliberate divergence as website — document, don't
  "fix" toward x86.

## 6. Proof plan (Unicorn headless PPM vs x86 native)

Reuse the website worker's Unicorn harness (private, not in
repo; Unicorn is not importable from the system python3 here and
there is no qemu-aarch64 — the harness location/env must come
from that worker). Extend its syscall hook to the table in §4
with a virtual FS (capture openat/write/close for the PPM path),
captured fd-1 writes, and a fake `clock_gettime` (deterministic
increment). Env/argv on the initial stack as the harness already
does for `env()` tests.

1. Build reference: 5-line game (`examples/easy/13-game.cargox`
   shape, plus compact form) with x86 `--native-only`; build
   same source `--arm64` (and `--arm64-so` builds-only check).
2. Byte-compare PPM + normalised stdout (strip only the
   `in T s (P fps)` timing tail; score/frames/goal/screenshot
   lines exact) for, in order, stopping/scaling by emulator
   time: `W=320 H=240 FRAMES=1`, `FRAMES=30`, `FRAMES=120`;
   a second title (different biome/layout), `CARGOX_GAME_SEED`
   set, `trees(0) coins(0) houses(0)`, English-form source.
   One default-size run `960x540 FRAMES=5` if time allows.
3. No-`FRAMES`, no `DISPLAY`: 180-frame fallback line + PPM
   compare at 320x240 (proves connect is not attempted without
   DISPLAY and the fallback path matches).
4. Error cases: `play(1)`, `trees()`, `game(5)`, `coins("x")`
   → friendly rc=1, no output file. Game+website and game+LLM
   combined sources build (merge-once + size check, §5).
5. Fake `DISPLAY=:0` (and `DISPLAY=127.0.0.1:0`): harness
   records svc numbers; assert socket=198, connect=203,
   setsockopt=208, fcntl=25 are what reach the hook, return -1
   from connect, assert headless fallback. This proves
   translation numbers only — not a real X11 session.
6. Regression: `tests/arm64_test.py` — move `game` out of
   `OUT_OF_SUBSET` into a build-only (qemu-run if present) case
   with `CARGOX_GAME_FRAMES=1` env; update its docstring.
   Full gates + bootstrap identity per NATIVE-BACKEND.md resume
   order. Update AGENTS.md/NATIVE-BACKEND.md honest-limits lines
   only with what was actually proven (headless PPM parity;
   windowed X11 unproven on AArch64; no hardware/qemu).

## 7. Ordered steps for the follow-up worker

1. Confirm website ARM64 landed and tree builds; re-grep
   `na_call_web`, `na_compile`, `rt_syscall6`, `na_guess`,
   `na_call` chain for current line numbers.
2. Add `__f32_at/__f32_set/__f64_at/__f64_set` to the internal
   block in `na_call_tensor` (§3a) + `na_guess` entries.
   Unit-proof via a tiny program printing round-tripped values
   under Unicorn vs x86 before touching game dispatch.
3. Add `na_call_game` + chain entry + `na_guess` void entries
   (§3).
4. Add merge: `need_game` scan + parse/register
   `nx_game_runtime_source()` in `na_compile` (§3b).
5. Extend `rt_syscall6`: verify 0/1/2/3/41/54 translations,
   add 42→203, 72→25, 228→113, unknown → -38 (§4).
6. Build game-only `--arm64`; record code+rodata size vs 1 MB
   cap; build web+game and LLM+game combined, record again.
7. Unicorn proof §6 steps 2–5; chase any PPM byte diff
   (suspect order: f64 stack args >8, `__f32` narrowing,
   f64->i64 edges, min/max NaN).
8. Tests + docs updates (§6 step 6); header comment subset text.
9. Bootstrap rebuild + full gates; report sizes, frame counts
   actually emulator-run, and the unproven X11/Android limits
   plainly. Publish nothing, spend nothing.

Estimated size: ~120–180 new lines in `native_arm64.cargox`
(na_call_game ~30, __f* cells ~45, merge ~35, rt_syscall6
additions ~15–45 depending on its landed shape, guess/header
~10) + ~15 lines in `tests/arm64_test.py`. No changes needed in
`native_game.cargox`, `native2.cargox`, parser, or validate.

## Done criteria (for that worker, not claimed here)

- 5-line game (compact + English) builds `--arm64`; headless PPM
  byte-identical to x86 native for the §6 cases actually run.
- Combined web+game build under the ADR cap or the cap breach
  reported with measurements.
- Friendly errors for wrong arity/types; hello/website/LLM
  sizes and gates unregressed.
- Claims limited to: headless parity proven under Unicorn;
  windowed X11 translation numbers observed, real X session and
  Android/hardware unproven.
