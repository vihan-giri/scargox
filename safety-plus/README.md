# Scargox safety-plus (opt-in strict safety, in the compiler)

Additions-only. Syntax and plain-English mode are unchanged, and
default behaviour is preserved: unannotated programs without a flag
compile exactly as before. The checks are now enforced by the
compiler binary itself (`sp_strict` in `selfhost/validate.scargox`,
wired by `--strict-safety` / `--strict-bounds` in
`selfhost/compiler.scargox`), not only by the Python prototype:

```sh
scargox check file.scargox --strict-safety   # ownership/borrow/thread + proven bounds
scargox check file.scargox --strict-bounds   # proven bounds (annotations still enforced)
scargox build file.scargox -o file --strict-safety
scargox run file.scargox --strict-safety
scargox check file.scargox --strict-proof    # fail-closed proof mode (below)
scargox build/run file.scargox --strict-proof
```

## Proof mode (`--strict-proof` / `// safety: proof`)

The fail-closed level, in the compiler binary and in the Python
checker (`--proof`). Nothing is trusted and anything unproven fails:

- **Lifetime inference (NLL-style):** a borrow ends at its borrower's
  last use — no `release` annotation needed. Plain heap aliases
  (`view = w`) become inferred shared borrows for that inferred
  lifetime: changing the owner, or changing through the borrow
  (SP021), during the lifetime is rejected; after the last use the
  owner may change again. Inference is textual last-use, a
  conservative over-approximation (same name in another scope only
  lengthens a lifetime; loops/branches never shorten it).
- **Inferred Send/Sync** (Blood's Portable/Shareable, Rust's
  Send/Sync): scalar/text/record are Send+Sync; heap list/dict/llm
  are Send only when uniquely held and unborrowed, never Sync;
  `shared_zeros` is Send, not Sync; tcp/db handles are neither
  (thread-affine); shared borrow is Send+Sync iff its owner is Sync,
  exclusive borrow is Send iff its owner is Send; unknown values are
  neither (fail closed). `share` of a non-Sync value is SP022,
  `send` of a non-Send value is SP023.
- **Trusted annotations removed:** `thread_safe`, `disjoint`,
  `locked`/`unlocked` are rejected (SP024), not believed. An
  `assert` is accepted only when the interval solver (Python) or an
  existing guard (compiler) proves it. `requires` is checked at
  every call site by the Python checker (SP025) and rejected by the
  compiler in proof mode until it checks call sites there too.
- **Formal discharge where possible (Python checker):** an interval
  solver discharges bounds and `assert`/`ensures`/`requires`
  obligations (`w[i+2]` inside `for i in 0..5` over a size-10 list
  is proved; a false `ensures` is SP026, not a warning), and
  disjoint `shared_zeros` writes are proved from constant write
  indices (child writes 0,1 / parent writes 2,3 passes with no
  annotation; overlapping or unknown indices fail SP011). The
  compiler proves the same disjoint-constant-index case.
- Certificates (`--certificate`) record inferred lifetimes,
  Send/Sync classifications, and — in proof mode — an empty
  assumptions list.

Annotations are ordinary `//` comments. A program carrying any
`safety:` annotation opts itself in even without a flag (the
annotation is the request for the stricter discipline), and
`// safety: strict` in the source turns on bounds proof too.
Unproven-bounds rejection (SP014) needs `--strict-safety`,
`--strict-bounds`, or that strict annotation; definite errors were
already rejected for every program by the core validator. Strict
safety is not enforced for Android app programs yet — asking for it
there is a plain error, never a silent pass.

The Python checker remains for proof-obligation certificates and
hints, which the compiler does not emit:

```sh
python3 safety-plus/safety_plus.py file.scargox
python3 safety-plus/safety_plus.py --strict file.scargox        # warnings + unproven bounds fail
python3 safety-plus/safety_plus.py --strict-bounds file.scargox # only unproven bounds fail
python3 safety-plus/safety_plus.py --json file.scargox
python3 safety-plus/safety_plus.py --certificate cert.json file.scargox
python3 safety-plus/test_safety_plus.py                          # 85 tests
python3 safety-plus/safety_plus.py --proof file.scargox          # proof mode
```

Why opt-in: the core validator (`selfhost/validate.scargox`, see
`benchmarks/borrow-checker-2026-12-22.md`) already rejects definite
errors — known out-of-bounds indices, mutate-while-iterating, alias-group
size errors, same handle changed+read in one call, use-after-close —
without forcing ownership syntax on beginners. Safety-plus covers the
remaining gap for code that wants it: explicit ownership/move, borrow
conflicts, thread sharing, and proof obligations for bounds. The
compiler port enforces the same SP rules on the AST (branch/loop
merging is conservative: a move on only one branch is maybe-moved
and is not rejected after the branch); the Python checker is the
reference implementation and certificate tool.

## Annotations (comments only)

```rust
// safety: own data            data is uniquely owned; aliasing it moves it
owner = data                   // move; using data afterwards is SP001

view = w
// safety: borrow w as view    shared borrow (the alias line is real code)
print(view[0])
// safety: release view        after this, w may be changed again

ed = w
// safety: borrow_mut w as ed  exclusive borrow: no other borrow, no owner use

// safety: share w             w goes to other threads (must be thread-safe)
// safety: send w              ownership moves to another thread; w is consumed
// safety: thread_safe w       you claim every access is synchronised (trusted)
// safety: locked w  ...  // safety: unlocked w
// safety: disjoint shared     parent/child write disjoint ranges (trusted)
// safety: assert i < len(w)    trusted fact, recorded as an assumption
// safety: requires i < len(w)  precondition: caller must prove it
// safety: ensures x < 5       postcondition obligation
```

## What it checks (inferred, no annotation needed)

- **Ownership/move (SP001/SP007/SP020):** use after move, move while
  borrowed, reassigning an owner while borrowed, owned value moved into
  a user function. A move on only one branch is a *maybe-moved* warning,
  not a false definite error (conservative branch/loop merging).
- **Borrow conflicts (SP003–SP006/SP008/SP009):** exclusive borrow while
  shared borrows live, shared borrow while exclusive borrow lives, second
  exclusive borrow, mutating the owner (or an alias) while borrowed,
  using the owner while exclusively borrowed, returning a borrow,
  using a borrow after release, mutating a list while a `for` loop
  iterates it (element writes `w[0]=9` stay allowed — defined behaviour).
- **Thread-share (SP010–SP012):** sharing a mutable non-thread-safe heap
  value, sending/sharing a borrow or a borrowed value, and
  `shared_zeros` written by both the `fork_process()` child and parent
  with no lock/disjoint-range annotation. Ordinary heap mutated in the
  child and read in the parent warns (parent copy never sees it).
- **Bounds (SP013/SP014):** known lengths tracked through literal lists,
  `zeros*`/`fill*`/`shared_zeros`, `array_new`, and
  push/pop/clear/resize through any alias. Constant out-of-bounds is an
  error. An index is *proved* by a loop range (`for i in 0..len(w)`), a
  guard (`if i >= 0 && i < len(w)`), or an early-exit guard
  (`if i < 0 || i >= len(w) { exit(0) }`). Anything else is an
  unproven-bounds **hint** (error only under `--strict-bounds`), with the
  guard to add. Runtime bounds checks in Scargox still apply either way.
- **Handles/aliasing (SP016/SP017):** double-close and use-after-close
  of tcp/db handles; same object changed and read in one mutating call
  (`matmul(a,a,b)`), with defined-safe `copy_to(x,x)`/`add_to(x,x)`
  allowed.
- **Formal-ish obligations (SP018 + certificate):** every bounds,
  borrow, ownership, thread, and `requires`/`ensures` check becomes an
  obligation — `discharged` (with the evidence: constant, loop range,
  guard), `failed`, or `unknown`. `--certificate` writes them as JSON
  with the file's SHA-256 and every trusted assumption listed.

Plain-English programs are recognised (`set … to`, `add … to`,
`for each … from … to`, `if … then / otherwise / end`, `define … with`)
and are never rejected for being English; only variables the checker
actually knows are flagged. Verified clean on
`examples/easy/10-english.scargox` and `examples/hello.scargox` /
`arrays.scargox`, and the good examples run on the real compiler.

## Honest limits — not Rust/Blood-equal

- **Opt-in only.** Without a flag or a `safety:` annotation the
  compiler does not enforce any of this; forgetting both means no
  protection beyond the core definite-error validator. The shipped
  `selfhost/scargox-stage3` binary only enforces it once rebuilt
  from current source. Android app programs are not covered yet
  (asking is an error). An annotation after the last statement of
  a user function is applied to the script instead — put it before
  a statement there. `requires` is a trusted precondition, not
  checked at call sites.
- **Outside proof mode, annotations are trusted.** `thread_safe`,
  `disjoint`, `locked`, and `assert` are claims recorded as
  assumptions. In proof mode they are rejected or proved (above).
- **Lifetime inference is textual, Send/Sync is kind-based.** No
  lifetime parameters or region variables in signatures, no
  user-defined Send/Sync, no data-race-freedom proof for the website
  server's worker threads (not modelled at all). Thread safety is
  checked at share/send/fork points only.
- **Not a proof-assistant formal proof.** The interval solver is
  sound for the arithmetic it models (constants, intervals, `len`,
  `+ - *`, min/max/abs) but there is no complete CFG dataflow and
  no verified compiler. `unknown` means unproven; in proof mode
  unproven fails. `discharged` means proved in this checker's model.
- **Unknown aliasing is forgotten, never guessed:** values flowing
  through call results, record fields, or dict values lose tracking, so
  real conflicts there are missed (false negatives), by design — the
  alternative would false-positive on beginner code.
- String/record/scalar copies follow Scargox semantics (arena, no
  use-after-free to check); ownership here is about aliasing discipline,
  not memory reclamation.

## Examples

`examples/good-*.scargox` pass clean (and run on the real compiler),
including `good-proof-lifetime` / `good-proof-disjoint` /
`good-proof-contract`; `examples/bad-*.scargox` each fail with one
named rule, including `bad-proof-trusted` (SP024),
`bad-proof-lifetime` (SP006), `bad-proof-send-handle` (SP023) and
`bad-proof-assert` (SP024) —
`bad-unproven-bounds` is a hint by default in the Python checker
and fails under `--strict` there and `--strict-safety` /
`--strict-bounds` in the compiler. Compiler enforcement is tested
by `test_compiler_safety.py` against a compiler built from current
source; the Python checker by `test_safety_plus.py` (85 tests); compiler
proof mode by the same compiler test file (75 tests total).
