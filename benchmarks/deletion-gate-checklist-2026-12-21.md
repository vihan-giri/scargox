# Cargox N4 deletion-gate checklist — 2026-12-21

Plan only. Nothing in this file authorizes deleting today, and no
deletion was done while writing it. Basis:
`benchmarks/deletion-audit-2026-12-21.md` (NO-GO at ~01:10 IST) plus
NATIVE-BACKEND.md updates through 2026-12-21 04:22 IST. Several audit
blockers have since landed (see "Already resolved"); the rest are the
preconditions below. Hard rules: spend no money, publish nothing,
honest measured claims only, friendly errors, local git only until
Vihan says final.

## Already resolved since the audit (do not redo, do re-verify)

- Dense-custom primitives, voice/playground compile, exit-code parity:
  native path verified on private compiler (03:52 website/dense/game/
  LLM/voice/cc-absent matrix; error corpus 42/42 + json 14/14).
- `check` is codegen-free: validate.cargox, validate-first, Android
  parser fallback; differential 250/250 + fuzz 240/240 (03:39).
- `--emit-c` removed everywhere (friendly rc=1), `--small` native
  no-op, `--timings` native; launcher auto-native/withholding removed,
  launcher prefers `selfhost/cargox-stage3`, cache v2 (03:52).
- `enrich_native_error` uses validate `val_suggest` (codegen dep gone).
- Test oracle: tests default to stage3/launcher; Python oracle opt-in
  `CARGOX_TEST_PYTHON=1`; verified with cargox.py absent in /tmp copy:
  suite 105/105, native 169/169, security 20/20, arm64 89/89,
  differential 332 pass / 332 skip (Python mode 537/537) (02:05).
  Counts predate later changes — re-verify, do not quote as current.
- `selfhost/` sources git-tracked (31 files, commit fa77b10), except
  `validate.cargox` + `native_android.cargox` still untracked and
  current edits uncommitted (see git section).
- x86 `rand_fill` xmm0-clobber fixed (03:52).

## Preconditions — ALL must pass, in this order, before any deletion

1. **Tree builds from source again.** Currently it does not:
   `native_arm64.cargox` has website dispatch but
   `na_emit_web_runtime`/`rt_syscall6` missing and `na_compile` does
   not merge `nx_web_runtime_source()` (04:22). Finish ARM64 website
   runtime + syscall translation + merge + Unicorn HTTP proof first.
   Owner: ARM64 website worker/coordinator.
2. **ARM64 game parity** (remaining ARM64 gap after website), emulator
   differential vs x86. Owner: ARM64 worker. ARM64 stays
   emulator-proven only — no qemu/hardware claim.
3. **Integration fixes**: update `tests/arm64_test.py` obsolete
   out-of-subset cases (upper/dict/record now pass), fix cli.cargox
   ARM64 subset message (still says no dict/JSON), re-check
   fallback `nt_err` error parity. Owner: integration worker.
4. **Bootstrap rebuild (native, not C)**: rewrite `selfhost/bootstrap.sh`
   — it still calls `--emit-c` three times, which now returns friendly
   rc=1, so the script as-is cannot pass. New proof: shipped/stage3
   compiler builds compiler.cargox `--native-only` → gen1; gen1 builds
   compiler.cargox `--native-only` → gen2; `cmp gen1 gen2` must be
   byte-identical. Record sizes + sha256. Owner: coordinator.
5. **Full gates re-verified on the rebuilt compiler** (fresh numbers,
   not the 02:05 ones): suite (expect ≥105/105), native (≥169/169),
   security 20/20, arm64 (≥89/89 after obsolete-case fix),
   differential default (332 pass / Python comparisons SKIP) AND one
   last Python-oracle run `CARGOX_TEST_PYTHON=1` (537/537) before
   cargox.py deletion. Any count drop = stop, investigate, no deletion.
6. **cc+python-absent matrix**: PATH with coreutils only (no cc/gcc/
   clang/python3), via launcher AND stage3 directly: hello build+run,
   2-line website serve, dense-custom site serve + form/store
   round-trip, 5-line game headless, LLM 3-line, `check` + `check
   --json`, voice `--run`, playground `/run`, fmt/libs/add(local)/
   pack+run-packed, `--emit-c` friendly rc=1, `--arm64` hello.
   Every row rc as expected; no "using the proven C backend" note.
7. **Shipped native binary decision** (open, owner: coordinator+Vihan):
   `.gitignore` excludes `selfhost/cargox-stage{1,2,3}` and `*.c`, so a
   fresh clone has sources but no compiler binary (chicken-and-egg).
   Decide and document one: (a) commit a native-built stage3 binary
   (force-add past .gitignore, with sha256 in docs), or (b) release
   artifact procedure, or (c) accept source-only + documented seed
   binary step. Deleting cargox.py before this is decided leaves a
   fresh clone unable to build anything. Do not publish anything
   without Vihan's say-so — local commit/tag only.
8. **Android decision** (owner: Vihan, blocker): Kotlin APK
   (4,669,843 B) stays default; native APK (41,450 B, v2 keyboard/
   scroll, emulator 36/36) is NOT device-tested. Either (a) Redmi 9
   install + Gboard test passes → flip default, then Kotlin template
   may be deleted in step D3; or (b) keep Kotlin default → split
   `tpl_android_kotlin` out of templates.cargox into its own file
   (e.g. `selfhost/android_template.cargox`) BEFORE deleting
   templates.cargox, and state honestly that Android still uses
   Kotlin+SDK. Never claim Android is Cargox-native before (a).
9. **Rollback snapshot** (before first deletion commit): local git
   tag (e.g. `pre-n4-deletion-2026-12-21`) on the last green commit,
   plus copy stage3 + gen1 binaries with sha256 outside the tree
   (e.g. `~/workspace/projects/cargox-rollback/`). No push/publish.

## Deletion order (each step: delete → rebuild native twice → gates)

D1. **C fallback wiring first** (so failures surface while code still
    exists to inspect): remove fallback branch in compiler.cargox
    `build_maybe_native` (valid out-of-subset → friendly error, not C),
    remove `find_cc`/`compile_file` from cli.cargox (currently
    cli.cargox:514/573), remove launcher C/cc references.
    Gate: precondition 5+6 rerun; grep proof G1 clean.
D2. **codegen.cargox**: remove `import "codegen"` (compiler.cargox:10),
    delete `selfhost/codegen.cargox`, delete/replace
    `selfhost/codegen_test.cargox` (imports codegen). Confirm nothing
    else calls `codegen(`/`transpile(` (validate.cargox must stay —
    it is the codegen-free checker).
    Gate: bootstrap gen1=gen2 byte-identical, gates, `check` corpus.
D3. **templates.cargox**: first split `tpl_android_kotlin`
    (templates.cargox:4868, used android.cargox:189) per Android
    decision 8; remove `import "templates"` (compiler.cargox:9,
    codegen.cargox:60 already gone, android_test.cargox:7,
    tpl_test.cargox:1 — delete/replace those two test files);
    delete `selfhost/templates.cargox`.
    Gate: bootstrap identity, gates, Android APK build (Kotlin or
    native per decision) still succeeds.
D4. **extract_templates.py**: delete `selfhost/extract_templates.py`
    (only regenerated templates.cargox from cargox.py; dies with D3).
D5. **Generated C artifacts**: delete `selfhost/cargox-stage{1,2,3}.c`
    from disk (already gitignored/untracked); keep stage binaries
    only per shipped-binary decision 7. Update .gitignore if the
    binary is committed; keep ignoring `*.c` build outputs.
D6. **Python compiler**: last `CARGOX_TEST_PYTHON=1` oracle run
    recorded (precondition 5), then delete `cargox.py` and
    `cargox_compiler.py`, remove launcher `py()`/Python tail +
    `CARGOX_PYTHON` handling, remove test-oracle opt-in code or keep
    it erroring friendly ("Python oracle removed at N4 gate").
    Update CONTRIBUTING.md sync rule (dies here) and bootstrap.sh
    header (native gen1/gen2 proof, no Python stage-0 claim).
    Gate: fresh-clone simulation — copy only git-tracked files (+
    shipped binary if decision 7a) to /tmp, build+run hello/website/
    game/LLM, self-build compiler gen1=gen2, full gates, cc+python-
    absent matrix. This is the N4 exit proof.
D7. **Docs/help in same commits**: compiler `--help` text (still says
    "Transpiles to C … Python 3"), AGENTS.md, README.md,
    SELF-HOSTING.md, PROMPT-FOR-ANY-AI.md, NATIVE-BACKEND.md N4
    checkbox. Only claim what the gates just proved.

## What must stay

- `selfhost/validate.cargox` (codegen-free check), all
  `selfhost/native*.cargox` (native, native2, native_arm64,
  native_android, native_web/game/llm/netdb/rt/sys/attn),
  lexer/parser/common/optimizer/cli/compiler/tools/voice/playground/
  android.cargox, libraries/, examples/.
- Android Kotlin template + kotlinc/d8/aapt2 path until decision 8(a)
  passes on Redmi 9.
- `tests/*.py` harness (Python test runner ≠ Python compiler; porting
  optional, not part of N4). Benchmarks/docs history mentioning C/
  Python is fine — grep proof applies to code, not history.
- Rollback tag + archived binaries (precondition 9) until N5 closes.

## Grep proof commands (run after D1–D6; expect no hits in code)

```sh
cd ~/workspace/projects/cargox
# G1: no cc invocation / C codegen in compiler sources or launcher
grep -rn -E 'find_cc|compile_file|codegen\(|transpile\(' selfhost/*.cargox
grep -rn -E '"cc"|"gcc"|"clang"|CARGOX_CC' selfhost/*.cargox cargox
# G2: no templates/codegen files or imports
ls selfhost/templates.cargox selfhost/codegen.cargox   # expect: No such file
grep -rn 'import "templates"\|import "codegen"' selfhost/
# G3: no Python compiler / launcher fallback / template extractor
ls cargox.py cargox_compiler.py selfhost/extract_templates.py  # expect: No such file
grep -n 'python3\|CARGOX_PYTHON' cargox
grep -rn 'cargox\.py' tests/ selfhost/bootstrap.sh
# G4: no generated C artifacts shipped
ls selfhost/*.c                                       # expect: No such file
# G5: behavioural proof (cc+python-absent PATH dir prepared beforehand)
env PATH=/tmp/nocc-bin ./cargox build examples/two-line-website.cargox -o /tmp/site
env PATH=/tmp/nocc-bin ./cargox voice "set score to ninety five print score" --run
./cargox build examples/hello.cargox -o /tmp/hello --emit-c   # expect friendly rc=1
./selfhost/cargox-stage3 build selfhost/compiler.cargox -o /tmp/gen1 --native-only
/tmp/gen1 build selfhost/compiler.cargox -o /tmp/gen2 --native-only
cmp /tmp/gen1 /tmp/gen2 && echo NATIVE BOOTSTRAP IDENTICAL
# Android honesty check (non-empty until Redmi 9 native-APK test passes):
grep -rn 'kotlinc\|aapt2\|tpl_android' selfhost/
```

Comments/docs mentioning historical C/Python are acceptable; hits in
`selfhost/*.cargox` code or the launcher are not.

## Rollback plan

- Any gate failure at D1–D6: stop, `git revert` the deletion commit
  (or reset to tag `pre-n4-deletion-2026-12-21`), restore archived
  stage3/gen1 binary, rerun gates to confirm green. Local only —
  nothing pushed, so rollback is a local git operation.
- Keep `CARGOX_PYTHON=1` rollback working until D6; after D6 rollback
  is the tag + archived binaries only. Say so in the D6 commit message.
- Never delete the rollback archive in the same session as D6.

## Open blockers (owner)

| Blocker | Owner | Unblocks |
|---|---|---|
| ARM64 website runtime missing; tree does not build | ARM64 worker | everything |
| ARM64 game parity | ARM64 worker | precondition 2 |
| arm64_test obsolete cases + cli ARM64 message | integration | gate counts |
| bootstrap.sh still uses removed `--emit-c` | coordinator | precondition 4 |
| Bootstrap rebuild + full gates after integration | coordinator | D1 |
| Shipped native binary vs .gitignore (fresh clone) | coordinator + Vihan | D6 |
| Native APK Redmi 9 + Gboard test; Kotlin default flip | Vihan (device) | D3 variant / N5 |
| Test-oracle final Python run, then opt-in removal | coordinator | D6 |
| Fallback `nt_err` error parity re-check | integration | D1 |

N4/N5 remain unchecked until D6 fresh-clone proof passes. Not final,
not published, no faster/AAA claim without fresh measurement.
