# Contributing to Scargox

Scargox is Vihan's language: plain English (~90%), very few lines,
fast native binaries, self-hosted (no Scargox cloud, ever).

## Rules that must not break
- Website in 2 lines, 3D game in 5 lines, LLM in 3-4 lines,
  Android app in 10-15 lines.
- Easy English first; compact mode for agents (few tokens).
- Small binary, fast build, fast runtime, low server load.
- Honest numbers only: measure, show medians, never hardcode
  benchmark answers or slow down rivals.
- No fake work: a feature counts only when built and tested.

## Before sending a change
```sh
python3 tests/run_tests.py
python3 tests/security_test.py
```
Both must pass. Add a test for every fix. The compiler is
self-hosted in `selfhost/*.scargox` (no Python/C compiler in the
tree since the N4 deletion, 2026-12-21); after changing it,
rebuild `selfhost/scargox-stage3` natively and re-run
`sh selfhost/bootstrap.sh` (gen1=gen2=gen3 byte-identical).

## Licence
Dual MIT + Apache-2.0, same as Rust. By contributing you agree
your contribution is licensed under both.
