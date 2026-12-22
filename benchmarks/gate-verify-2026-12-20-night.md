# Cargox N2/N3 gate re-verification — 2026-12-20 night

Verifier run 23:43–23:52 IST (18:13–18:22 UTC), verification only,
no source edits. Compiler: `selfhost/cargox-stage3` as documented.
Machine: 4 cores, load average 0.47–0.95 during the run (quiet CPU;
~6.5/8 GB RAM used, ~1.5 GB available at start).

Caveat — concurrent work: another worker rebuilt the bootstrap
during this verification. `cargox-stage3` changed at 18:17:07 UTC
(1,661,200 B, 17:24 → 1,726,736 B; stage1/2/3 all 1,726,736 B,
generated `.c` 2,355,871 B). native/run/security suites ran on the
earlier binary; differential_test straddled the swap (ended
18:17:27 UTC, so only its last ~20 s used the new binary); all
spot-checks below used the new binary. native_test was re-run
afterwards on the current stage3: 119/119 again (30 s).

## Test suites (exact counts)

Invocation: `python3 tests/native_test.py selfhost/cargox-stage3`,
`python3 tests/differential_test.py selfhost/cargox-stage3`,
`CARGOX_COMPILER=$PWD/selfhost/cargox-stage3 python3
tests/run_tests.py` and same env for `tests/security_test.py`.
Per-suite times derived from log mtimes (±1 s; total wall 258.5 s).

| Suite | Result | Exit | Time |
|---|---|---|---|
| tests/native_test.py | **119 passed, 0 failed** | 0 | ~21 s (+30 s rerun on new stage3, 119/119) |
| tests/run_tests.py | **105 passed, 0 failed** | 0 | ~24 s |
| tests/security_test.py | **20 passed, 0 failed** | 0 | ~13 s |
| tests/differential_test.py | **537 passed, 0 failed** | 0 | ~201 s |

Zero `FAIL` lines in any log. Counts match NATIVE-BACKEND.md's
latest gate claim (119/105/20/537).

## Native-only spot-checks (cc absent)

All built with `cargox-stage3 build f.cargox -o f --native-only`
under a shim PATH containing no `cc`/`gcc`/`clang` (verified:
`command -v cc gcc clang` empty). Optimizer left ON (default).

| Program | Build | Binary | Run result |
|---|---|---|---|
| dict/JSON/records/>6-arg fn | 1.05 s | 273,128 B | rc=0: `95 Vihan true 2` / `42 Delhi` / `4 4` (Point 3,4 then p.x+1) / `36` (sum8 1..8) |
| SQLite create/insert/select | 1.19 s | 535,424 B | rc=0: `1\|vihan` `2\|cargox`; db file 8,192 B |
| LLM 3 lines (examples/llm/llm-3-lines.cargox) | 0.90 s | 321,328 B | rc=0 in 13.43 s: `params 40535 loss 0.165289502027413`, generated text starts `vihan cargllm banata hai. …` |
| HTTPS https://example.com | 1.36 s | 472,288 B | rc=0 in 1.00 s: body 577 B, starts `<!doctype html><html lang=en>…` (matches doc's 577) |
| Game 5 lines, headless 120 frames | 1.13 s | 372,336 B | PPM written (see deficiency); direct shell run rc=0, 46–54 fps at 120–300 frames |
| Website 2 lines (CarePoint Clinic) | 1.21 s | 334,632 B | all endpoints below |
| hello (size check) | — | **1,240 B** | rc=0 `hello` (matches optimizer doc) |

Website endpoints (native binary, port 18097, raw HTTP):
`/` 200 10,332 B · `/services` 200 8,924 B · `/book` 200 8,681 B ·
`/about` 200 8,797 B · `/contact` 200 7,980 B · `/thanks` 200
7,606 B · `/docs` 200 8,100 B · `/api` 200
`{"ok": true, "name": "CarePoint Clinic", …, "purpose": "clinic"}` ·
`/api/info` 200 151 B · `/api/features` 200 131 B · `/api/status`
200 `{"status": "online", "name": "CarePoint Clinic"}` ·
`/no-such-page` **404** 7,618 B. Matches the anti-template proof
claim in NATIVE-BACKEND.md, now with optimizer ON.

Game PPM: 1,555,215 B, `P6 960 540 255`, 229 unique colours
(non-blank render).

## Deficiency found: native game segfaults depending on launch environment

The `--native-only` 5-line game binary renders and writes the PPM,
then segfaults (rc=139 / -11, stdout empty — final
"Screenshot saved / Game over" lines never appear) when launched
via Python `subprocess` or via `env …`, but exits 0 when launched
directly from bash with the same variables. Deterministic:

- bash direct: 8/8 rc=0 (`CARGOX_GAME_FRAMES=120 … ./game`)
- `env CARGOX_GAME_FRAMES=120 … ./game`: 8/8 rc=139
- Python subprocess, normal PATH: rc=-11; shim PATH: rc=-11;
  no PATH at all: rc=-11 (so it is NOT cc/PATH related)
- Python subprocess + extra env var `PAD=` of ≥18 chars: rc=0;
  PAD length 0–17: rc=-11 (swept 0..64, threshold at 18)
- Crash is after rendering: run time scales with frames
  (5 frames 0.14 s, 120 frames 2.40 s), PPM file is written,
  stdout empty. strace: `SIGSEGV, si_code=SEGV_MAPERR,
  si_addr=0x7ffef5aed000` (stack-adjacent address).
- Reproduced on a fresh rebuild with the current stage3
  (`game2`): subprocess rc=-11, direct rc=0.
- Other native binaries (core dict/JSON, SQLite, HTTPS, website,
  hello) run fine via subprocess — game-runtime specific.
  native_test.py does not cover the game runtime (only
  `examples/game_score.cargox`), which is why 119/119 still passes.

Repro:
```sh
printf 'game("Coin World")\ntrees(24)\ncoins(12)\nhouses(5)\nplay()\n' > g.cargox
selfhost/cargox-stage3 build g.cargox -o g --native-only
env CARGOX_GAME_FRAMES=5 CARGOX_GAME_SHOT=/tmp/g.ppm ./g   # segfault, rc=139
CARGOX_GAME_FRAMES=5 CARGOX_GAME_SHOT=/tmp/g.ppm ./g       # rc=0 (bash direct)
```
Looks like an env/argv-layout-dependent stack bug in the native
game runtime's exit/final-print path. Per the hard gate ("no error
may reach the user"), this should block calling the native game
path gate-clean until fixed and covered by a subprocess-launched
test. Not fixed here (verification only, no source edits).

## Verdict

N2/N3 gates re-verified with fresh proof: 119/119 native,
105/105 suite, 20/20 security, 537/537 differential; dict/JSON/
records/>6-arg, SQLite, LLM, HTTPS, 2-line website (all routes +
404), and headless game PPM all work `--native-only` with cc
absent and optimizer on. One deficiency: native game segfaults
after rendering when launched via `env`/subprocess (above).
C/Python still present by design; nothing here claims "final".
