# Property testing — generate / shrink / replay on Scargox code

Additions-only. Existing `property_test.py` prototype is untouched;
`property_real.py` is the working version.

## What it does

- Loads `property_demo.scargox`, compiles its functions, and runs
  generated inputs against the Scargox property functions themselves
  (`prop_pages_fit`, `prop_clamp_in_range`, `prop_reverse_twice`) —
  not Python re-implementations.
- Generators: `ints`, `bools`, `text`, `lists`, `tuples` (multi-arg),
  `one_of`. Seeded and deterministic; a crash counts as a failure.
- Shrinking: ints toward 0 (sign-aware), text/lists by chunk removal +
  element shrink, tuples element-wise. Result is locally minimal and
  re-verified to still fail.
- Replay token: `replay:<base64 JSON>` carrying name, seed, trial,
  shrunk value and the source SHA-256. `replay()` re-runs that exact
  value and refuses if the source changed since the failure.
- `check_executable(argv, ...)` property-tests any compiled program
  (generated ints as argv, result on stdout) — the shape in
  `harness_arg.scargox` for a natively built Scargox binary.

## Run

```sh
python3 property_real.py            # demo below
python3 test_property_real.py       # 12 tests
```

Verified output (2026-12-26):

```
buggy page_count: found rows=864 at trial 0 (seed 0), shrunk to 1
replay token -> failure reproduced at value 1
fixed page_count: 500 trials pass (rows up to 100000)
clamp in range:   500 trials pass (3 generated args)
reverse twice:    300 trials pass (generated text)
```

## Honest limits

- Functions are compiled by the documented subset compiler in
  `../effects/effects_real.py`, not the native Scargox compiler.
  Integer division follows Scargox semantics (`rows / 25` truncates).
- The executable adapter is tested with a stand-in executable only.
  No native Scargox binary was built or run in this change; doing so
  still needs an explicit go-ahead, then `harness_arg.scargox` is the
  binary to test.
- Generators cover int/bool/text/list/tuple; no records, dicts or
  floats yet. Shrinking is greedy local-minimum, not a proof of
  global minimality. Passing = evidence over N generated cases,
  not a proof.
- Real closure = generator/shrink/replay in the Scargox test runner.
