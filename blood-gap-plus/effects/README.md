# Effects — real-source checker + service-swap runner

Additions-only. Existing `effects_check.py` prototype is untouched;
`effects_real.py` is the working version.

## What it does

- Parses actual `.scargox` files with a tokenizer (calls inside strings
  and comments do not count — the regex prototype false-positived there).
- Infers per-function `needs` (services: Fs, Clock, Net, Random, Env,
  Process, Console, Db, Web, Game, Anime, Ai) and `fails` (IoError,
  NetError, ProcessError, DbError), transitively through user functions
  to a fixpoint, recursion-safe. Unknown calls are reported as warnings,
  never silently treated as pure.
- Declarations are comments, so today's compiler still parses the file:

  ```scargox
  // needs: Fs, Clock, Console
  // fails: IoError
  fn greet(path) { ... }
  ```

  The checker also accepts `fn greet(path) needs {Fs} fails {IoError} { }`,
  but that form is checker-only; it is not claimed to parse natively.
- Runs the program with services swapped (`Provide` registry): same
  `demo.scargox` source, MemFs+FixedClock vs DiskFs+RealClock.

## Run

```sh
python3 effects_real.py check ../../examples/file_tool.scargox
python3 effects_real.py check demo.scargox --json
python3 effects_real.py demo
python3 test_effects_real.py        # 16 tests
```

Verified output (2026-12-26):

```
file_tool.scargox: EFFECT ERRORS
  main (line 2): needs=['Console', 'Fs'] fails=['IoError']
fibonacci.scargox:  fib needs=[] fails=[]   main needs=['Console']
libraries/strings.scargox: OK  (every fn pure: needs=[] fails=[])
demo, MemFs+FixedClock(1234): ['hello from-memory at 1234']   (zero disk I/O)
demo, DiskFs+RealClock:       ['hello from-disk at <epoch ms>']
```

The runner refuses to run undeclared effects, refuses missing service
implementations, and a raised error kind no function declared in
`fails{}` is reported as an effect violation.

## Honest limits

- Tooling, not compiler integration: inference is name-based over known
  builtins. Library imports, calls through values, and the plain-English
  sentence form are reported unknown, not guessed.
- The runner compiles a documented Scargox subset (fn/if/elif/else/
  while/for, assignment, arithmetic with integer division, string
  concat, calls, print) to Python. It is not the native compiler and
  does not prove native behaviour. Native build/run was not executed
  for this change; that validation still needs an explicit go-ahead.
- `print` counts as Console (no failure); `input`/`ask` can fail IoError.
  Top-level code is reported but not flagged (entry point).
- Real closure = effects in parser+validate with compile-time provide{}
  resolution in `selfhost/`.
