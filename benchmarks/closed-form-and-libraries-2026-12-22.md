# Constant-bound loop closed form + library growth — 2026-12-22

Two remaining behind-areas from
`benchmarks/losing-categories-2026-12-21.md`: the
compile-time-constant-bound loop (GCC closed-formed it,
Cargox ran the loop) and library count (26 libraries /
197 functions). All timings interleaved medians of 21
rounds, alternating order, process wall time including
startup, same VM.

## 1. Closed-form summation — constant loop now ahead of C

Workload (the documented gap):

```rust
s=0
for i in 0..10000000 { s+=i }
print(s)
```
vs the equivalent C, `gcc -O3`, result 49999995000000 both:

| binary | before | after |
|---|---|---|
| C (gcc -O3) | 1.17 ms | 0.99–1.22 ms |
| Cargox | 6.05 ms | **0.44–0.60 ms** |

The runtime-bound form (`n=parse_int(arg(1))`, same n)
also closed-forms, since the transform is not tied to
compile-time constants: Cargox 6.06 → 0.40–0.47 ms vs
C 6.41–6.72 ms.

What changed (`selfhost/native.cargox`, x86_64 native
backend): a for-range loop whose whole body is one
accumulation `acc += Q*i*i + K*i + C` (Q in -1/0/1,
K/C constants; `acc -= term` and `acc = acc +- term`
spellings included) is replaced by the arithmetic-series
closed form `acc += Q*sum(i^2) + K*sum(i) + C*n` when a
one-time runtime guard (start/last within a tier bound B,
|acc| <= 1e18) proves every partial sum stays inside
i64. `sum(i)` halves whichever of n / (first+last) is
even, so the intermediate product is exact; `sum(i^2)`
uses F(m)=m(m+1)(2m+1)/6 with sign cases. Outside the
guard the original checked loop runs unchanged, so the
friendly overflow error still fires exactly where
overflow is possible (verified: accumulator near i64
max, bound 5,000,000,000, term overflow `i*4e18` all
produce the same message/line/rc as before; empty range
with a huge accumulator still succeeds). Break/continue,
bound mutation (snapshot semantics), nested loops,
shadowing and bound-is-accumulator cases verified
identical to the old compiler; `CARGOX_NO_OPT=1` keeps
the old loop codegen. This strictly replaces the earlier
range-proven loop versioning for plain `acc += i`, whose
guard was identical.

Honest limits: only the one-statement accumulation shape
above (no break/continue/multi-statement bodies — those
run the loop as before); coefficients beyond the guard
tiers (|K| > 1e7, |C| > 1e12, squares beyond
|start|,|last| <= 1e6) fall back to the checked loop;
ARM64/ARM32/Android/Windows/macOS backends do not have
the closed form yet (loop still runs there, correct).

Bootstrap: gen1 = gen2 = gen3 byte-identical
(5,191,696 bytes), shipped `selfhost/cargox-stage3`
refreshed, `sh selfhost/bootstrap.sh` re-run OK.

## 2. Libraries 26/197 → 40/314

14 new zero-install libraries, each with an example in
`libraries/examples/` and tests in
`tests/libraries_test.py` (72 → 114 checks, every new
function exercised including edge/invalid inputs):

search (9), graph (10), encoding (11), hash (6),
semver (10), config (8), retry (7), markdown (9),
i18n (7), shapes (9), finance (8), words (8), bits (8),
paths (7) — 117 new functions.

Highlights: binary search/merge/kth-smallest, BFS graph
distance, Caesar/Morse/Roman, real CRC32/FNV-1a/djb2/
Adler-32 (checked against known vectors), numeric
semver compare/bump, INI/TOML-lite config get/set,
exponential backoff + fixed-window rate limiter,
Markdown makers + a labelled-subset markdown_to_html,
English number words + Hindi digits, Heron/shoelace
areas, EMI/SIP/break-even, Levenshtein edit distance,
bit operations, path text splitting.

Honest limits (also in `libraries/README.md`): subsets
are labelled (config has no arrays/nesting, markdown
HTML covers headings/bold/italic/code/links/lists,
semver has no pre-release tags); search/graph/stats
lists hold whole numbers and sorting is insertion sort
for small lists; hash/encoding are fingerprints/puzzles,
not security. Count honesty unchanged: 40 libraries /
314 functions is still far below Rust's ~150k crates or
Python's ~500k packages — the win is zero-install
built-ins, not count parity.

Registered in `./cargox libs` (auto-discovered),
`libraries/README.md`, `AGENTS.md` and
`PROMPT-FOR-ANY-AI.md` counts/lists updated.
