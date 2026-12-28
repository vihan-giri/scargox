# verify — stable-code diagnostics, refinement types, contracts

## Diagnostics (`scargox_diagnostics.py`)
Runs the real `./scargox check --json` on real files and maps each
compiler message to a stable code agents can match on
(`unknown_function`, `index_out_of_bounds`, `division_by_zero`,
`unknown_record_field`, `unclosed_brace`, …), preserving
file/line/column/span/line_text/solution verbatim. Unknown messages
become `scargox_error`, never dropped. A `machine_fix` is emitted only
where the edit is exact (appending the missing `}`); the test applies
it and the compiler then accepts the file.

```sh
python3 scargox_diagnostics.py [--json] <file.scargox>...
```

Limit: the compiler reports its first error per file, so at most one
compiler diagnostic per file (aggregated across files).

## Refinement + contracts (`contracts.py`)
Annotations in comments over real Scargox source:

```scargox
// @type Month = i64 where self >= 1 && self <= 12
// @param set_month.m: Month
// @requires withdraw(balance, amount): amount > 0 && amount <= balance
// @ensures withdraw(balance, amount): result >= 0
```

- **Static:** literal arguments are evaluated at check time —
  `set_month(13)` and `withdraw(100, 0 - 5)` are rejected with
  `refinement_out_of_range` / `contract_requires_violated` diagnostics
  and line numbers, before anything runs (`example_bad.scargox`).
- **Runtime:** `build` emits an instrumented program (generated
  `check_Month(v)` boundary guard + wrappers checking
  @param/@requires/@ensures, exit 2 naming the violated contract)
  which the real compiler compiles and runs (`example.scargox`:
  month 12/balance 70 ok; month 13 and overdraw exit 2).
- Annotation expressions are restricted to comparisons/arithmetic/
  &&/||/! and len/abs/min/max — arbitrary calls are rejected, so an
  annotation cannot smuggle code into the generated program.
- Value-returning contracted fns without a `-> type` are assumed to
  return i64; declare otherwise with `// @returns label(n): str`.

```sh
python3 contracts.py check example_bad.scargox
python3 contracts.py run example.scargox -- 12 30
python3 test_verify.py   # proof suite
```

Honest limits: not proof, not compiler-integrated refinement typing —
non-literal values are caught at runtime only, and `m: Month` cannot be
written as a parameter type (the compiler treats Month as a record),
hence `@param`. Note `example.scargox` calls the generated
`check_Month`, so it runs via `contracts.py run/build`, not bare
`./scargox run`. `diagnostics.py`/`refinement.py` are the earlier
demos, kept untouched.
