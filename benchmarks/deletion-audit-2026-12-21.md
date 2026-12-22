# Cargox deletion-readiness audit — 2026-12-21

Scope: can C (`templates.cargox`, `codegen.cargox`, cc invocation) and
Python (`cargox.py`, launcher fallback) be deleted from the normal
path today, per Vihan's final-gate order (only Cargox underneath,
nothing broken outside)? Audit only — no source was deleted or
edited. Evidence: file:line greps + live battery runs against
`selfhost/cargox-stage3` on 2026-12-21 (IST, ~00:31–01:10), programs
in `/tmp/cargox-audit/`. Full suite/security/differential were NOT
re-run in this audit; last recorded gates are in NATIVE-BACKEND.md
(2026-12-20 23:53 / 2026-12-21 00:10–00:13 updates).

## Verdict

**NO-GO for deleting C or Python today.** The native backend is much
further than the N1 text at the top of NATIVE-BACKEND.md suggests —
website/game/LLM/SQLite/HTTPS/TCP/pack/zip/fork/dict/records/
tensors/JSON all build `--native-only` and run (battery below), and
the native bootstrap is byte-identical (verified fresh in this
audit). But four things still route real user programs to C/cc, one
parity bug changes exit codes, `check` still validates through the C
codegen, Android is still Kotlin+SDK, and there is no from-source
bootstrap without Python because `selfhost/` (including the stage3
binary) is not in git. Deleting today breaks the dense-custom
website, voice `--run`, playground run, `--emit-c`, Android APK, and
any fresh clone.

## Go / no-go per item

| Item | Verdict | Why (evidence below) |
|---|---|---|
| `selfhost/templates.cargox` (5,619 lines, 67 fns) | NO-GO | C fallback runtime + Kotlin template live here |
| `selfhost/codegen.cargox` (3,689 lines) | NO-GO | `check`, `--emit-c`, fallback, voice/playground all call it |
| cc invocation (`cli.cargox` find_cc/compile_file) | NO-GO | Still reached by fallback, voice, playground, stage3 default |
| `cargox.py` (9,330 lines) + `cargox_compiler.py` copy | NO-GO | Only from-source bootstrap; launcher rollback; test oracle |
| Launcher Python tail (`cargox:248-325`) | NO-GO | Same as above; delete together with cargox.py, later |
| `selfhost/extract_templates.py` | NO-GO (with templates) | Regenerates templates from cargox.py; dies with them |
| `selfhost/cargox-stage{1,2,3}.c` (2.46 MB each) | GO after native binary ships | Generated C artifacts; keep until bootstrap script is native |
| `tests/*.py` harness | GO to keep (not a compiler dep) | Python test runner ≠ Python compiler; porting is optional |
| Android Kotlin template + kotlinc/d8/aapt2 | NO-GO | Only APK path; ARM64 .so is load-and-run prototype, no UI |
| Dense-custom web primitives native port | BLOCKER | 21 builtins fall back to C (brand/cards/store/…) |
| Voice `--run` / playground `/run` native switch | BLOCKER | Both hard-call C `compile_file` |
| `check` without codegen | BLOCKER | Validates via `transpile()` = C codegen |
| `--emit-c` / `--small` / `--timings` semantics | DECISION NEEDED | Silently ignored under `--native`; C-only meanings today |
| Native-built compiler as shipped binary | GO (proven) | gen1/gen2 byte-identical in this audit; not yet the launcher binary |
| Docs/help stale claims | FIX AT GATE | Listed below; several contradict current behaviour |

## What still depends on C/cc in the normal path

1. **Fallback in `build_maybe_native`** (`selfhost/compiler.cargox:422-444`):
   `native == 0` → `compile_file` (C) at :426-428; native failure
   with `nt_fatal == 0` → prints "using the proven C backend" and
   calls `compile_file` at :440-443. The launcher adds `--native`
   for plain run/build (`cargox:151-154`), so normal-path C use =
   exactly the non-fatal native failures. Non-fatal triggers are
   `nt_err(...)` "native backend does not support … yet"
   (`selfhost/native.cargox:17-22`, call sites :3429, :3673, :3690,
   :3996, :4046, :4130, :4357, :4485, :4500, :4834, :5543, :5596,
   :5617) plus native-runtime-source parse failure (:6513, :6522).
2. **cc invocation**: `find_cc` (`selfhost/cli.cargox:495-514`,
   `$CARGOX_CC` then cc/gcc/clang via `command -v`) and
   `compile_file` (`cli.cargox:529-637`): flags :542-554
   (`--small` = `-Os … -Wl,-s`, `--fast` = `-O1`, default `-O3
   -march=native …`), libs by scanning generated C (:585-601,
   `-lm/-lX11/-pthread/-lssl -lcrypto/-l:libsqlite3.so.0/-lz`),
   writes `.c` (:603-612), runs cc (:614-617), `--timings` prints
   frontend/cc split (:629-634). No cc → friendly error :537-539.
3. **Templates**: `selfhost/templates.cargox` — 64 C runtime helpers
   (`helper_https:319`, `helper_db:477`, `helper_llm:524`,
   `helper_web:759`, `helper_game:3067`, dict/vec/tcp/pack/zip/…)
   + Kotlin `tpl_android_kotlin:4868`. Imported by
   `compiler.cargox:9` and `codegen.cargox:60`; Android calls it at
   `android.cargox:189`. Even a `--native-only` build of the
   compiler parses this file (import expansion), so deleting the
   file breaks the compiler build itself, not just fallback.
4. **Codegen**: `transpile()` (`cli.cargox:516-527`) = lex+parse+
   `codegen()`. Callers: `compile_file` (`cli.cargox:582`) and
   **`check`** (`compiler.cargox:310`). So `check` — including
   `check --json` used by agents — validates by generating C.
   `check --native-only` is silently ignored (verified: dense
   program passes `check --native-only` rc=0 but fails
   `build --native-only`). Deleting codegen without a native
   validator breaks `check` semantics.
5. **Voice `--run`** (`compiler.cargox:175`) and **playground
   `POST /run`** (`playground.cargox:74`) hard-call `compile_file`
   (C path, no native attempt). Verified cc-absent: `voice … --run`
   fails "no C compiler found" even for a trivial program.
   `voice_to_code` itself is stage3 (`voice.cargox:295`, 409 lines)
   and playground server/voice route are stage3
   (`playground.cargox:127-154`, fork-per-connection) — only the
   compile step is C.
6. **Stage3 binary itself is C-built**: `file selfhost/cargox-stage3`
   = dynamically linked PIE, 1,767,696 B; `cargox-stage2` and
   `stage3` md5-identical, `stage{1,2,3}.c` md5-identical
   (2,463,067 B generated C). The launcher default binary is this
   C-built stage3 (`cargox:67`), with `--native` auto-added.
   Stage3 invoked directly with no flag still defaults to C
   (verified: hello 6,416 B dynamic PIE; cc-absent rc=1).
7. **Android**: `android.cargox:189-295` — Kotlin template +
   hardcoded toolchain paths (`~/workspace/tools/scooper-toolchain/`
   kotlinc :202, android.jar/build-tools 34.0.0 :233-250, aapt2
   :235, kotlinc :242, d8 :252, zipalign :269, keytool/apksigner
   :286-293; `ANDROID_HOME` override :198-201). Launcher never
   auto-natives `make_app` sources (`cargox:141-154`). ARM64
   `--arm64/--arm64-so` exists (`cli.cargox:647-673`, no fallback,
   friendly subset error) but the .so is a load-and-run
   NativeActivity prototype — no window/UI/input (NATIVE-BACKEND.md
   2026-12-20 N5 update), and dict/JSON/records/tensors/website/
   game are outside the ARM64 subset (verified: dict `--arm64`
   rc=1 friendly error; hello `--arm64` ELF + `--arm64-so` build
   rc=0). APK build in this audit timed out at 60 s (kotlinc under
   shared load) — APK path not re-verified here; last proof is
   SELF-HOSTING.md spot-check (4.67 MB signed APK).
8. **`--emit-c` / `--small` / `--timings`**: launcher withholds
   auto-`--native` when these are present (`cargox:151-154`), so
   via launcher they keep exact C meanings. But explicit
   `--native --emit-c` silently writes **no** `.c` (verified rc=0,
   no file), `--native --small --timings` silently ignores both
   (hello 1,832 B, no timings line) because `build_maybe_native`
   drops `emit_c/timings/small` on native success
   (`compiler.cargox:433-435`). C `--small` hello = 6,416 B (same
   as default here; strip already in default flags), C `--timings`
   prints frontend/cc/total. Native hello (1,832 B) is already
   smaller than C `--small`, so `--small` can be redefined, but
   `--emit-c` is a real feature (bootstrap.sh, differential test,
   users inspecting C) that needs an explicit remove/replace
   decision — silently ignoring it is the worst option.

## Fallback battery (stage3, 2026-12-21, this audit)

`--native-only` build + run unless noted. No fallback note printed
for any rc=0 row under `--native` either.

| Program | native-only | Run result |
|---|---|---|
| hello / dict / records / JSON | rc=0 | correct output |
| tensors (zeros/push/sum) | rc=0 | `5 4` |
| LLM 3-line (train 60) | rc=0 | loss 0.0357 |
| tiny-llm example (attention/embed/matmul/adam) | rc=0 | built (not run) |
| SQLite create/insert/select | rc=0 | `a\|95` |
| HTTPS example.com | rc=0 | 577 bytes |
| TCP listen/close | rc=0 | **exit code differs (below)** |
| pack/unpack round-trip | rc=0 | `true true hello pack` |
| zip_append | rc=0 | returns `false` — same in C build (arg semantics, not parity) |
| fork/reap | rc=0 | parent+child both print |
| 2-line website (clinic) | rc=0 | `/` 200, `/api/status` JSON correct |
| 5-line game headless | rc=0 | PPM saved, 30 frames, rc=0 |
| float `%`, 8-arg function | rc=0 | `1.5`, `36` (old N1 limits gone) |
| plain-English mode, `import "math"` | rc=0 | `95`, `10` |
| run_cmd/text_hash/array_*/byte_at/slice | rc=0 | correct |
| **dense-custom website** (brand/cards/faq/store) | **rc=1 fallback** | `--native` rc=0 via C, note printed |
| **Android app source** (app/tab/card/make_app) | **rc=1 fallback** | APK path is Kotlin; `-o x` non-APK fallback then fails "I don't know the function 'app'" in C codegen |
| print whole list | rc=1 fatal | identical friendly error in C build (not fallback) |

Dense-custom gap, exact: `brand cards menu pricing gallery quotes
faq stats table chart steps checklist strip searchbox tabs paginate
form cta block store` exist in `codegen.cargox:180,197,1669-1756,
2209` + templates, with zero dispatch in `native_web.cargox`
(hero/section/grid/statband/page/api/theme/feature/website/start/
static_files/not_found ARE native). This is the flagship
9-line-vs-384-lines feature (AGENTS.md dense section,
benchmarks/dense-custom/) — deleting C today deletes it.
Cc-absent proof (coreutils present, no cc/gcc/clang/python3 in
PATH): launcher hello build+run rc=0; launcher dense rc=1
(fallback → "no C compiler found"); launcher voice `--run` rc=1;
launcher `check` rc=0 (no cc needed, but codegen still runs).

**Parity bug found**: a program whose last statement is a call
returning non-zero exits with that value natively, 0 in C.
`fn f(){return 7} f()` → native rc=7, C rc=0; `tcp_close(s)` last
→ native rc=1 (true), C rc=0. Literal last expression (`42`) is
rc=0 both. This breaks shell scripts/CI relying on exit 0 and must
be fixed + regression-tested before C deletion (it also means
native ≠ C on exit codes today, differential gate apparently
doesn't cover last-statement-call).

## Python dependencies

- `cargox.py` 9,330 lines (full compiler: lexer/parser, C+Kotlin
  templates `GAME_HELPER:1292`, `WEB_HELPER:2296`, `DICT_HELPER:4606`,
  `HTTPS_HELPER:4824`, `DB_HELPER:4982`, `find_cc:8111`,
  `compile_vl:8152`, voice:8307, playground:8422, pack:8543,
  libs:8652, add:8673, fmt:8746, Android:9087, main:9189) and
  byte-identical copy `cargox_compiler.py` (launcher syncs it,
  `cargox:58-61,298-299`).
- Launcher: stage3 default (`cargox:67`), Python only when
  `CARGOX_PYTHON=1`, `CARGOX_COMPILER=*.py`, or stage3
  missing/non-executable (`cargox:78-85`, `py()` :50-64, old tail
  :248-325 with its own shell cache). So Python is rollback, not
  normal path — **on this machine**.
- **Fresh-clone problem (blocker)**: `git ls-files selfhost` is
  empty — all of `selfhost/` including stage3 binary and sources
  is untracked; tracked tree has `cargox.py` + launcher only.
  A fresh clone's launcher falls back to Python because stage3 is
  absent. Deleting `cargox.py` before selfhost sources + a shipped
  native compiler binary are committed/released leaves no way to
  build Cargox from source at all (chicken-and-egg).
- `selfhost/bootstrap.sh` comment says "Python stage-0 builds
  stage1", but line 11 `./cargox build … --emit-c` now runs stage3
  (launcher withholds auto-native for `--emit-c`), so stage1 is
  stage3-built, not Python-built. The script still proves
  generated-C identity stage1/2/3 + stage2/3 binary identity, but
  it no longer proves Python→selfhost bootstrap, and it depends on
  `--emit-c` + cc.
- Tests: `tests/run_tests.py:11-12` defaults to `cargox.py`
  (override `CARGOX_COMPILER`); `tests/security_test.py:44-45`
  defaults to `./cargox` launcher; `tests/differential_test.py:49`
  and `tests/native_test.py:20` use `cargox.py` as the C-backend
  oracle (check-json + generated-C identity, native-vs-C stdout).
  `tests/arm64_test.py` needs no Python compiler. The harness
  being Python is fine to keep; the oracle role must be replaced
  (golden files / native-vs-recorded) before cargox.py deletion,
  or differential coverage silently dies.
- Stage3 implementations verified present: voice (`voice.cargox`),
  playground (`playground.cargox`), pack/libs/add/fmt
  (`tools.cargox:97,125,226,247`; add uses `git clone` for URLs
  :173 — external git, not Python/C). Spot-verified in audit:
  fmt, libs, pack+run packed, add local folder, voice transcript.
  Only their compile step (voice/playground) is C-bound, above.

## Native bootstrap (verified fresh in this audit)

- `stage3 build selfhost/compiler.cargox -o gen1 --native-only`:
  17.8 s, 3,077,640 B static ELF, no section header.
- `gen1 build selfhost/compiler.cargox -o gen2 --native-only`:
  18.8 s, **gen1/gen2 md5-identical** (`16249c21…`), gen1 builds+
  runs hello, `check` ok. (Doc's 2,932,208 B was pre-ARM64 sources;
  size grew, identity holds.)
- But gen1 still **contains** codegen/templates (imports
  `compiler.cargox:9-10`): gen1 with no flag defaults to C
  (cc-absent rc=1), gen1 dense `--native` falls back to C,
  gen1 `--emit-c` works. Native bootstrap proves the compiler can
  be *built* without C/cc; it does not yet prove the compiler
  *operates* without C. Launcher still points at C-built stage3,
  not gen1.

## What breaks if deleted today

- Delete `templates.cargox`: compiler build fails (import),
  Android APK fails (`tpl_android_kotlin`), every C-fallback
  program fails. Native-only user programs unaffected only if a
  prebuilt compiler binary already exists.
- Delete `codegen.cargox`: compiler build fails (import);
  `check`, `--emit-c`, fallback, voice `--run`, playground `/run`
  all break.
- Delete `cargox.py` (+copy): this machine keeps working via
  stage3 until stage3 binary is lost/stale; fresh clone cannot
  build anything; `CARGOX_PYTHON=1` rollback, run_tests default,
  differential/native oracles break.
- Delete cc from machine: dense website, voice `--run`,
  playground run, `--emit-c/--small/--timings` builds, stage3
  no-flag builds break; launcher plain run/build of native-subset
  programs, check, fmt/libs/add/pack, ARM64 keep working.

## Stale docs/help claims (fix at final gate, not before behaviour)

- Help text `compiler.cargox:33-42` (and `cargox.py:8`): "Transpiles
  to C, compiles … with cc -O3. Original code, Python 3 standard
  library only." + `python3 cargox.py …` usage; error example
  `compiler.cargox:195` same. Stage3 `--help` prints this today.
- `AGENTS.md:28` "Transpiles to C"; `AGENTS.md:205` "launcher still
  defaults to [Python]", "Native backend stage N1 … core subset",
  "Default path still transpiles to C (needs cc)", hello ~6.4 KB —
  all superseded by 2026-12-21 00:13 launcher switch + N2/N3.
- `README.md:43-52` transpile+cc, "Sirf Python 3 aur ek C compiler
  chahiye"; `:64` python3 run; `:381` "86 tests" (suite is 105).
- `SELF-HOSTING.md` final status: launcher defaults to Python
  (:173-176), line counts (templates 4,010 vs 5,619 now), N1 subset.
- `NATIVE-BACKEND.md` top half: N1 subset/fallback list, hello
  sizes, checklist N2/N3 unchecked — dated updates below supersede,
  but a reader stopping early gets the wrong picture. "What C
  remains" inventory (:73-81) is still broadly accurate.
- `selfhost/bootstrap.sh:2-4` Python stage-0 claim (see above).
- `CONTRIBUTING.md:20-21` "Keep cargox.py and cargox_compiler.py
  in sync" — dies with Python deletion.

## Safe deletion sequence (each step gated, rollback kept)

0. **Preserve rollback first**: commit `selfhost/` sources (today
   untracked) + tag; archive stage3 + gen1 binaries with checksums
   outside the tree. Rollback at every step = previous binary +
   `CARGOX_PYTHON=1` / `CARGOX_COMPILER=<old>` until step 7.
1. **Fix parity bug**: last-statement call exit code native=C=0
   (+ regression in native_test; extend differential to exit codes).
2. **Port dense-custom primitives to native_web** (21 builtins
   above incl. `store` file-append + placeholders); gate:
   benchmarks/dense-custom site builds `--native-only`, serves,
   form/store round-trip; native_test additions.
3. **Voice/playground compile via native** (`build_maybe_native`
   or native-only with friendly fallback note); gate: cc-absent
   voice `--run` + playground `/run` rc=0.
4. **`check` without codegen**: native validator (lex/parse +
   native register/typecheck dry-run) preserving exact friendly
   errors/JSON; decide `check` = "valid Cargox" vs "valid native"
   and make `--native-only` on check mean something or error.
   Gate: differential check-json vs recorded goldens, fuzz.
5. **Flag semantics decision (Vihan)**: `--emit-c` remove (with
   friendly error pointing to native) or keep as explicit legacy
   feature — if kept, codegen/templates can never fully delete.
   `--small` → native (already smaller; maybe strip-equivalent
   no-op), `--timings` → native frontend/total timings. No silent
   ignores: unknown/unsupported combo = friendly error.
6. **Flip compiler default to native** inside `build_maybe_native`
   (not just launcher auto-flag), ship gen1-class native binary as
   `selfhost/cargox-stage3` replacement; gate: full suite +
   security + native + differential + arm64 via launcher native
   default (pending per 00:13 update), bootstrap gen1=gen2
   byte-identical, cc-absent + python-absent PATH matrix.
7. **Delete C**: remove fallback branch, `find_cc/compile_file`,
   `codegen.cargox`, C helpers in `templates.cargox`; split
   `tpl_android_kotlin` into `android_template.cargox` first if
   Android stays Kotlin (honest: APK still Kotlin+SDK until N5 UI
   runtime; do not claim Android is Cargox-native). Remove imports
   `compiler.cargox:9-10`, rebuild native compiler twice
   byte-identical, rerun all gates. Rollback: step-0 archive.
8. **Delete Python**: replace test oracles with goldens, point
   run_tests default at launcher/stage3, delete `cargox.py`,
   `cargox_compiler.py`, launcher `py()`+tail, `extract_templates.py`;
   rewrite bootstrap.sh as native gen1/gen2 identity proof.
   Gate: fresh-clone simulation (only tracked files + shipped
   binary) builds hello/website/game/LLM and self-builds.
9. **Android/ARM64 (separate gate, N5)**: ANativeWindow/EGL UI
   runtime replacing Kotlin template, ARM64 subset parity
   (dict/records/tensors/web/game), Redmi 9 install test. Until
   then Android remains the one non-Cargox toolchain — say so.
10. **Docs/help rewrite** in same change as each deletion (help
    text, AGENTS, README, SELF-HOSTING, NATIVE-BACKEND checklist).

## Grep proof commands (run at gate; expect no hits outside docs/history)

```sh
cd ~/workspace/projects/cargox
# no cc invocation / C codegen in compiler sources
grep -rn -E 'find_cc|compile_file|codegen\(|transpile\(' selfhost/*.cargox
grep -rn -E '"cc"|"gcc"|"clang"|CARGOX_CC' selfhost/*.cargox cargox
# no templates/codegen files or imports
ls selfhost/templates.cargox selfhost/codegen.cargox   # expect: No such file
grep -rn 'import "templates"\|import "codegen"' selfhost/
# no Python compiler / launcher fallback
ls cargox.py cargox_compiler.py                       # expect: No such file
grep -n 'python3\|CARGOX_PYTHON' cargox
grep -rn 'cargox\.py' tests/ selfhost/bootstrap.sh
# no generated C artifacts shipped
ls selfhost/*.c                                       # expect: No such file
# behavioural proof
env PATH=/tmp/nocc-bin ./cargox build examples/two-line-website.cargox -o /tmp/site
env PATH=/tmp/nocc-bin ./cargox voice "set score to ninety five print score" --run
./selfhost/cargox-stage3 build selfhost/compiler.cargox -o /tmp/gen1 --native-only
/tmp/gen1 build selfhost/compiler.cargox -o /tmp/gen2 --native-only
cmp /tmp/gen1 /tmp/gen2 && echo NATIVE BOOTSTRAP IDENTICAL
```
(`/tmp/nocc-bin` = coreutils symlinks, no cc/gcc/clang/python3, as
used in this audit. Comments mentioning historical C/Python in
docs are fine; hits in `selfhost/*.cargox` code or launcher are not.
Kotlin/Android grep stays non-empty until step 9:
`grep -rn 'kotlinc\|aapt2\|tpl_android' selfhost/`.)
