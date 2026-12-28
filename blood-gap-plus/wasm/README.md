# Scargox → WebAssembly (working subset compiler)

`scargox_wasm.py` parses **real .scargox source** and emits a `.wasm`
binary module by hand (no external toolchain). It is a standalone
additions-only prototype: it does not modify or integrate with the
compiler core in `selfhost/` yet. The older hand-encoded expression demo
(`wasm_emit.py`, `demo.wasm`, `run_demo.mjs`) is untouched.

## Run it

```sh
python3 scargox_wasm.py ../../examples/fibonacci.scargox -o build/fibonacci.wasm
node run_wasm.mjs build/fibonacci.wasm
python3 test_wasm.py   # full test suite
```

## Proof (test_wasm.py)

- Compiles `examples/fibonacci.scargox` (201 B), `examples/game_score.scargox`
  (404 B) and `programs/collatz.scargox` (987 B); all pass
  `WebAssembly.validate` and run in Node.
- **Wasm output is byte-identical to native `./scargox run` output** for
  all three programs (15/11/7 lines).
- Direct export calls from JS: `fib(20) = 6765n`, `level_for(825) = 4n`,
  `collatz_steps(27) = 111n` (i64 crosses as BigInt).
- Unsupported constructs (arrays, string values, f64, unknown names,
  `break` outside a loop) fail with a clear line-numbered error — never a
  silent miscompile.

## Supported subset

`fn` (typed or untyped params, optional `-> i64`), top-level statements
and/or `fn main()`, `let`/`let mut`/compact assignment, `+= -= *= /= %=`,
`if/elif/else if/else`, `while`, `for i in A..B | A..=B | A to B`,
`repeat N times`, `break`/`continue`, `return` + implicit return,
recursion, i64 arithmetic/comparison/bitwise ops, `&&`/`||`/`!` and
`and`/`or`/`not`, `print`/`println`/`write` with integer expressions and
string literals, builtins `abs`/`min`/`max`.

Host imports required: `env.print_i64(i64)`, `env.print_str(ptr,len)`,
`env.print_newline()`. String literals live in the exported linear memory.

## Honest limits

Not yet: f64, strings as values/concatenation, arrays/lists, records,
dicts, imports/libraries, website/game/android DSL, plain-English
sentences, overflow/div-zero friendly errors (wasm traps instead).
A production backend belongs in `selfhost/`; this proves the
parse→codegen→run path end to end on real source.
