# Concise syntax sugar — proposal + working prototype

**Status: proposal, not compiler syntax.** Nothing here changes the
compiler, existing docs, or existing `.scargox` files. `sugar.py` in
this folder is an opt-in, additions-only transpiler prototype that
turns `.sgx` sugar into *existing* Scargox syntax (as documented in
`AGENTS.md` and `LEARN-IN-1-DAY.md`). Generated code still needs
`./scargox check` / `./scargox run` before anyone claims it compiles —
that step was **not** run for this proposal (see "Honest limits").

## The problem, precisely

Scargox already has two faces, and both are fine at small scale:

- **Plain English** (`set score to 95`, `print "Score is" and score`)
  is the beginner face. It is *supposed* to be verbose — that is the
  point of it. Do not "fix" it by making it cryptic.
- **Compact** (`x=95`, `fn sq(n) { n*n }`, no `let`/semicolons/types)
  is already short for small programs, and the generators
  (`website(...)` in 2 lines, game in 5) are shorter than anything
  proposed here. Use those first, always.

The verbosity gap appears **at scale, in hand-written logic** — the
code between the generators. The repeated patterns are:

1. Nested calls read inside-out: `upper(trim(replace(s, "a", "b")))`.
2. Long `if / elif / elif / else` chains re-testing one subject:
   `elif score >= 75 && score < 90 { ... }` again and again.
3. Guard clauses spelled as full `if !(...) { return ... }` blocks.
4. String building by concatenation: `"Score " + score + " for " + name`.
5. Dict setup boilerplate: `d = dict()` + one `set_key(...)` per field.
6. `print(...)` and `fn name(a) { return expr }` ceremony on every
   one-liner, hundreds of times in a big file.
7. Swap/temp-variable dance and `x = x + 1`-style counters.

None of these need new *semantics*. They need sugar that expands to
what already exists — which is why a transpiler prototype is the
right first step: if people use it, the popular rules can graduate
into the compiler; if not, nothing was broken.

## The sugar (every rule maps 1:1 to existing syntax)

| Sugar (`.sgx`) | Expands to (existing Scargox) |
|---|---|
| `p "hi", x` | `print("hi", x)` |
| `sq(n) = n * n` | `fn sq(n) { return n * n }` |
| `guard x > 0 else return 0` | `if !(x > 0) { return 0 }` |
| `return 1 if x < 2` | `if x < 2 { return 1 }` |
| `count++` / `lives--` | `count += 1` / `lives -= 1` |
| `for i < 10 {` | `for i in 0..10 {` |
| `each s in scores {` | `for s in scores {` |
| `use math, strings` | `import "math"` + `import "strings"` |
| `record Point(x, y)` | `record Point { x, y }` |
| `d = {score: 95, level: 3}` | `d = dict()` + `set_key(d, "score", 95)` + … |
| `a, b = b, a` | temp variables, then assign (any arity) |
| `assert x > 0, "msg"` | `if !(x > 0) { print("msg"); exit(1) }` |
| `label = score >= 50 ? "pass" : "fail"` | `if score >= 50 { label = "pass" } else { label = "fail" }` |
| `when score { 90..=100 => p "A"  _ => p "retry" }` | `if/elif/else` chain on `score` |
| `"Score {score} for {name}"` | `"Score " + (score) + " for " + (name)` |
| `name \|> trim \|> upper` | `upper(trim(name))` |
| `s.trim().upper()`, `s.contains("x")`, `xs.len()` | `upper(trim(s))`, `str_contains(s, "x")`, `len(xs)` |

`when` patterns: a value (`"A"`, `42`), alternatives (`"B" | "C"`),
inclusive ranges (`90..=100`), exclusive ranges (`50..90`), and `_`
for the default arm (must be last). Arms are single statements —
call a function for anything bigger; that constraint is deliberate,
it keeps `when` a dispatch table, not a second block syntax.

Method sugar only rewrites *known builtins* (`upper lower trim len
contains replace count_words`). Unknown methods and record fields
(`p.x = p.x + 1`) pass through untouched.

Existing Scargox passes through unchanged — compact **and plain
English** (`set score to 95`, `use the modern dark theme`,
`make a page at home …`, website `{name|friend}` placeholders are
all regression-tested byte-identical) — so sugar mixes with both in
one file, and transpiling the output again is a no-op (idempotent,
also tested). Plain English is never broken or renamed by this
proposal; that is a hard rule, not a preference.

## Try it

```sh
cd docs/concise-syntax
python3 sugar.py examples/02-when-guard.sgx            # -> stdout
python3 sugar.py examples/02-when-guard.sgx -o /tmp/out.scargox
python3 sugar.py examples/02-when-guard.sgx --line-comments
python3 -m unittest test_sugar -v                      # 35 tests
./scargox check /tmp/out.scargox                       # from repo root:
                                                       # the real gate
```

`--line-comments` emits `// sgx:<line>` before transformed lines so a
compiler error in generated code maps back to the `.sgx` source.
Without source mapping, sugar makes errors *harder* to find at scale —
any compiler graduation of these rules must solve that properly.

Examples: `examples/01-basics.sgx`, `02-when-guard.sgx`,
`03-records-dicts.sgx`, each with its generated `.scargox` beside it.
Measured on those three files: sugar source is 60 lines / 1,365
chars vs 64 lines / 1,683 chars generated — about **19% fewer
characters than its own expansion**, before counting that hand-written
equivalents usually spread guards and `elif` chains over more lines.
That is a modest, honest number, not a "10x" claim. The real win at
scale is readability (subject tested once, pipelines read left to
right), not raw size.

## What is deliberately NOT proposed

These have **no existing syntax to map to**, so sugar would be lying:

- **Closures / lambdas / higher-order functions** — no closures yet
  (`AGENTS.md`). A `map(xs, fn)` sugar would need compiler work first.
- **Classes, generics, interfaces** — none exist; records + functions
  are the current answer (see `../large-codebase-guide.md`).
- **Exceptions / try-catch** — no exception mechanism documented;
  `assert` + early `return` is the honest subset.
- **List comprehensions** — dynamic lists are numeric-only and
  function parameters cannot be dynamic lists yet, so a general
  comprehension cannot expand safely. Revisit if that changes.
- **`defer`, async/await, pattern destructuring** — no target
  semantics; proposing syntax for them now would be decoration.

## Risks and adoption path

1. **Dialect fragmentation.** A third face (English / compact / sugar)
   can confuse beginners. Mitigation: sugar is opt-in (`.sgx`),
   never required, and tutorials keep teaching compact first.
2. **Error locations.** Generated-code errors point at generated
   lines. `--line-comments` is a stopgap, not a solution.
3. **Tooling.** No formatter/LSP/highlighter knows `.sgx` yet.
4. **Graduation rule.** A sugar rule should enter the compiler only
   after real use shows it is wanted, with tests in `tests/` and the
   same friendly line:column errors as the rest of the language.
   Until then this folder is the whole feature — deletable in one go.

## Honest limits of this prototype

- Line-oriented transpiler, not a parser. Multi-line expressions,
  nested `when`, and interpolation containing `}` or quotes are out
  of scope; it errors instead of guessing where it can.
- Method receiver must be a simple identifier, string literal, or
  simple call. `(expr).upper()` is not rewritten.
- Ternary assignment expands to branch assignments — pre-declare the
  target (`result = ""`) if the compiler needs a prior declaration;
  the examples do this.
- Dict-literal keys must be plain names; string values go through
  `set_key`, whose string behaviour should be verified with
  `./scargox check` + a run before relying on it.
- **Not compiled in this change.** The 35 unit tests prove the
  textual mapping and idempotence only. First follow-up for whoever
  picks this up: run `./scargox check` and `./scargox run` on all
  three generated examples and fix anything the compiler rejects.
