# Losing categories fixed — 2026-12-21

Workstream: the four categories where Cargox was documented as
losing (loop vs C, string vs Bun, safety vs Rust borrow
checker, compiler self-build RAM). All numbers below were
measured 2026-12-21 ~12:00–12:35 UTC on this VM (4 cores,
shared with other workers; load average noted per run).
Timings are interleaved medians (alternating order), process
wall time including startup. Peak RSS via Python
`resource.getrusage(RUSAGE_CHILDREN)` (no `/usr/bin/time` on
this VM). Nothing here is a hard-coded benchmark answer; the
optimizations are general codegen/runtime changes, and
`CARGOX_NO_OPT=1` keeps the old loop codegen.

## 1. Loop speed vs C — now ahead on the runtime-bound loop

Workload (the documented ~7ms vs 11–13ms comparison; bound
comes from argv so neither compiler can closed-form it):

```rust
n=parse_int(arg(1))
s=0
for i in 0..n { s+=i }
print(s)
```
vs the equivalent C, `gcc -O3`, n=10,000,000, result
49999995000000 both. 21 interleaved rounds, load avg
2.37/2.91/2.79:

| binary | median | min |
|---|---|---|
| Cargox before | 11.25 ms | 10.91 ms |
| C (gcc -O3) | 6.47 ms | 6.20 ms |
| Cargox after | **5.89 ms** | 5.65 ms |

What changed (`selfhost/native.cargox`): rotated for-range
and repeat loops (pre-test, body, one conditional jump back;
`continue` semantics preserved, including repeat-continue
not decrementing), bound kept in its register when the body
never assigns it (LICM; slot snapshot otherwise), and
loop-versioned overflow-check elision for the accumulator
shape `acc += i` / `acc = acc + i`: a one-time runtime guard
(`|start|,|end| <= 4e9`, `|acc| <= 1e18`) proves partial sums
stay inside i64, so the fast loop drops the per-iteration
`jno`; outside the guard the checked loop runs unchanged.
Overflow friendly errors still fire where overflow is
possible — verified: accumulator starting at
9223372036854775800 and bound 5,000,000,000 both produce
"Oops! Number became too big (overflow) at line 3", rc=1.
Inclusive ranges, break/continue, and bound mutation in the
body (snapshot semantics) verified identical to before.

Honest remaining gap: with a compile-time-constant bound
(`for i in 0..10000000 { s+=i }`) GCC closed-forms the sum
to startup time (median 1.06 ms) while Cargox still runs the
loop (6.04 ms). Cargox does not yet do closed-form summation;
on any loop whose bound is not a compile-time constant it is
now at parity or ahead (xorshift kernel was already parity:
33.93 vs 35.12 ms before this change).

## 2. String doubling vs Bun — rope, now far ahead

Workload: `s="x"; repeat 27 times { s=s+s }; print(len(s))`
→ 134217728 (same as `benchmarks/multilang/string.*`).
21 interleaved rounds, load avg 2.08/2.83/2.76, Bun 1.4.4:

| binary | median | min |
|---|---|---|
| Cargox before | 232.43 ms (65.5 ms documented earlier, quieter machine) | 213.68 ms |
| Bun 1.4.4 | 7.41 ms | 5.81 ms |
| Cargox after | **0.55 ms** | 0.41 ms |

What changed (`selfhost/native.cargox`, `native2.cargox`,
`native_sys.cargox`): lazy rope concatenation. A string
pointer with the low bit set is a 48-byte rope node
`{len,left,right,flat_cache,depth}`; flat strings are always
even (16-aligned arena/rodata — string constants are now
16-aligned in the ELF writer; argv/env values are copied
into the arena). `rt_strcat` above 8192 total bytes links
children instead of copying; `rt_strlen` is O(1) on ropes.
Every consumer materializes at entry via `rt_str_flat`
(iterative flatten with explicit stack, cached in the node):
print/eprint, compare, substr, slice, byte_at, index,
index_of, starts_with (codegen; the runtime helper stays
flat-free for its interior-pointer caller), ends_with,
upper/lower, trim, replace, count, count_words, parse_int,
parse_float, dict hash/slot, join_parts, array_join,
env/read/write/append/delete/list/stat/rename/copy/run_cmd
and other path consumers, tcp_write, and `__ptr` (covers all
cgxrt byte access in web/game/llm/netdb). Differential test
program exercising these consumers on 32KB ropes produced
byte-identical output before/after; file save/read/append
with rope path+text verified.

Repeated concatenation stall fixed: `s=s+"x"` ×200,000 now
completes in 0.17 s at 42.5 MB peak (previously documented
OOM-killed at 5.5 GB). Each append past 8KB is one 48-byte
node instead of a full copy.

Costs, honestly: hello binary grew 1,328 → 2,096 bytes
(rope flatten is reachable from print; still under the
previously documented 2,256 B shipped hello). ARM64/ARM32/
Android/Windows/macOS runtimes do not have rope yet (old
copying strcat, correct but slower there).

## 3. Safety proof vs Rust — 42/42 → 58/58, still not a borrow checker

`tests/safety_test.py`: **58 passed, 0 failed** (was 42).
New compile-time rejections in `selfhost/validate.cargox`
(`val_safety`), each with friendly error + solution, plus
accept-cases proving no over-rejection:

- `chr` with known code outside 0..255 (was wrapping into a
  wrong character).
- `abs` of the smallest i64 (was returning itself).
- `parse_int` of a literal that definitely overflows (was
  wrapping to garbage); exact i64 min/max still accepted.
- Index past the known end of derived text: `upper("hi")[5]`,
  `("ab"+"cd")[9]`, `substr("hello",0,2)[5]` — known-size
  derivation now covers zeros/fill size, `array_new` (0),
  upper/lower (same length), substr clamping, slice count,
  chr (1), trim of a literal, str_of_int of a known number,
  and concatenation of known lengths. This also strengthens
  byte_at/slice checks.
- Definite out-of-memory allocations: `zeros(2000000000)`
  and friends beyond the 8GB arena, `array_resize` likewise.
- Unreachable code after return/break/continue/exit in the
  same block (fn/const/record declarations exempt).
- Borrow-lite extension: handing a list a loop is reading to
  a user function that changes that parameter (push/pop/
  clear/resize/compound, transitively) is rejected like a
  direct mutation. Note: today validate already forbids
  passing dynamic lists to user functions at all, so this is
  defense for when parameter types loosen; the callee-body
  walk only runs when a loop is actually reading the handle
  (running it for every call made checking the compiler
  itself quadratic — caught and fixed during this work).

Defined-safe defaults are still not rejected (array_get
outside = 0, pop empty = 0, substr/slice clamp, negative
repeat = no-op, etc.). Honest limit unchanged: this is a
definite-error + borrow-lite pass, **not** a Rust-style
borrow checker — no lifetimes, moves, thread-safety, or
loop-carried/interprocedural proof.

## 4. Compiler self-build RAM — 1,046 MB → 399 MB

Building `selfhost/compiler.cargox --native-only`, peak RSS:

| compiler | peak RSS | wall |
|---|---|---|
| shipped stage3 before (baseline, load 3.97/5.72/2.82) | 1045.6 MB | 152.6 s |
| transition build (new source, old dict ELF writer) | 1054.5 MB | 100.6 s |
| after (array ELF writer), gen2 build | **398.7 MB** | 70.4 s |
| after, gen3 build | **398.8 MB** | 60.0 s |

Root cause: `nt_write_elf` stored every output byte in a
dict keyed by `str_of_int(pos)` — millions of string keys
and hash entries for a ~5MB binary. Output bytes now live
in an int array written by the new `write_bytes_arr(path,
array, count)` builtin (same open/truncate/buffered-write
semantics as `write_bytes`; byte i is the low byte of
element i, 0 past the end). Output bytes are unchanged
(bootstrap below is byte-identical). The bump arena still
never reclaims, so ~399 MB is the remaining floor from AST
storage, runtime inclusion, and dead-runtime elimination.

Bootstrap: the new builtin is used by the compiler source
itself, so the old seed could not build it directly
(its validator rejected `write_bytes_arr`). Transition was
one intermediate build (new source with only the ELF writer
reverted to the dict form), then gen1 from that, gen2, gen3.
**gen1 = gen2 = gen3 byte-identical** (5,108,208 bytes,
sha256 0b86462c…), shipped `selfhost/cargox-stage3`
refreshed to gen3, and `sh selfhost/bootstrap.sh` re-run
from the refreshed seed: BOOTSTRAP OK, same hash all three
generations, hello smoke passes.

## Gates (new compiler, 2026-12-21)

- `tests/safety_test.py`: 58 passed, 0 failed
- `tests/run_tests.py`: 107 passed, 0 failed
- `tests/security_test.py`: 20 passed, 0 failed
- `tests/native_test.py`: 261 passed, 0 failed, 45 skipped
  (optional Python C-backend oracle not set; hardcoded
  EXPECTED is the gate)

Files changed: `selfhost/native.cargox`,
`selfhost/native2.cargox`, `selfhost/native_sys.cargox`,
`selfhost/validate.cargox`, `tests/safety_test.py`,
`selfhost/cargox-stage3` (refreshed binary), this note.
No Claude code/advice was used in this workstream.
