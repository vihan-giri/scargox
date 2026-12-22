#!/usr/bin/env python3
"""Differential + fuzz gate: self-hosted compiler, Python optional.

Release gate (Vihan, 2026-12-20): no error may reach the user.
Every malformed/fuzz input must end in a friendly Scargox error
(or success), never a crash, signal, or raw internal error.

--emit-c is removed (friendly rc=1), so the old "identical
generated C" comparison is replaced, not dropped, by native-path
comparisons of at least the same reach:

* every corpus file that checks clean must build with stage3
  --native-only twice, with identical exit code, stdout (output
  path normalised), stderr and byte-identical non-empty
  executable output (native determinism);
* in Python-oracle mode scargox.py must also build every such
  file successfully (its C/cc binary cannot byte-compare with a
  direct native binary, so build success plus the run parity
  below is the cross-compiler equivalent), and
* a curated safe-to-run subset (SAFE_RUN: deterministic, no
  stdin/server/game/network/file-writing) must produce identical
  run stdout/stderr/exit code -- Python-built vs stage3-native
  in Python mode, stage3-native twice (determinism) by default.
  Run parity for the remaining check-clean corpus files is
  counted SKIP with its reason, never silently omitted; their
  check and build comparisons above still run and count.

Default mode (no scargox.py needed): the self-hosted stage3
compiler alone -- friendly check --json for every corpus file,
native determinism + safe-run determinism as above, and a
friendly stage3 answer for every edge/fuzz input. The
Python-vs-selfhosted comparisons are counted and reported as
SKIPPED with reasons, never silently dropped.

SCARGOX_TEST_PYTHON=1 (and scargox.py present): the full parity
gate -- identical check --json output from scargox.py and
stage3, Python build success + stage3 native determinism,
safe-run parity, and every edge/fuzz input friendly from both.
This is the parity proof to run before scargox.py is deleted.
If scargox.py is absent, this mode falls back to the default
checks with a clear SKIP message (not a failure, and not a
silent pass of the comparison).

Usage: python3 tests/differential_test.py [stage3-binary]
"""
import glob
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE3 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, "selfhost", "scargox-stage3")
ENV = dict(os.environ, SCARGOX_NO_CACHE="1")
passed = failed = skipped = 0
failures = []
skip_reasons = {}


def report(label, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        failures.append(f"{label}: {detail[:300]}")


def skip(reason):
    global skipped
    skipped += 1
    skip_reasons[reason] = skip_reasons.get(reason, 0) + 1


def run(cmd, timeout=30, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL,
                           env=ENV, timeout=timeout,
                           cwd=cwd or ROOT)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -999, "", "TIMEOUT"


def check_json(compiler_cmd, path):
    return run(compiler_cmd + ["check", path, "--json"])


PY_PATH = os.path.join(ROOT, "scargox.py")
PY = [sys.executable, PY_PATH]
SH = [STAGE3]
_want_py = os.environ.get("SCARGOX_TEST_PYTHON", "").strip().lower() \
    not in ("", "0", "false", "no")
USE_PY = _want_py and os.path.exists(PY_PATH)
if USE_PY:
    print("mode: Python-vs-selfhosted differential "
          "(SCARGOX_TEST_PYTHON=1, scargox.py present)")
elif _want_py:
    print("SKIP: SCARGOX_TEST_PYTHON=1 but scargox.py is absent "
          f"({PY_PATH}); the Python-vs-selfhosted comparisons "
          "cannot run. Running the self-hosted checks only; "
          "every skipped comparison is counted below.")
else:
    print("mode: self-hosted only (default; no scargox.py "
          "needed). SKIP: Python-vs-selfhosted comparisons "
          "not run -- set SCARGOX_TEST_PYTHON=1 with scargox.py "
          "present for the parity proof. Every skipped "
          "comparison is counted below.")


def friendly_check(rc, out, err):
    return (rc == 0 and '"ok": true' in out) or (
        rc == 1 and '"ok": false' in out
        and "Traceback" not in err + out)


# ---- corpus: check --json + native build ----
# Python mode: identical check output from both compilers,
# Python build success, stage3 --native-only determinism.
# Default mode: friendly stage3 check + stage3 --native-only
# determinism; the Python comparisons count as skipped.
# (This replaces the removed --emit-c identical-C comparison;
# see the module docstring for the equivalence argument.)
corpus = sorted(
    glob.glob(os.path.join(ROOT, "examples", "**", "*.scargox"),
              recursive=True) +
    glob.glob(os.path.join(ROOT, "libraries", "*.scargox")) +
    glob.glob(os.path.join(ROOT, "libraries", "examples", "*.scargox")) +
    glob.glob(os.path.join(ROOT, "selfhost", "*.scargox")))


def build_native(path, out):
    """One stage3 --native-only build; returns
    (rc, stdout-normalised, stderr, binary-bytes-or-None)."""
    if os.path.exists(out):
        os.unlink(out)
    rc, stdout, stderr = run(
        SH + ["build", path, "-o", out, "--native-only"],
        timeout=120)
    data = None
    if os.path.isfile(out) and os.access(out, os.X_OK):
        with open(out, "rb") as f:
            data = f.read()
    return rc, stdout.replace(out, "<out>"), stderr, data


check_clean = set()
with tempfile.TemporaryDirectory() as tmp:
    for path in corpus:
        rel = os.path.relpath(path, ROOT)
        rc2, out2, err2 = check_json(SH, path)
        if USE_PY:
            rc1, out1, err1 = check_json(PY, path)
            report(f"check-json {rel}",
                   rc1 == rc2 and out1 == out2,
                   f"py rc={rc1} {out1[:150]} | "
                   f"sh rc={rc2} {out2[:150]}")
            if rc1 != 0:
                continue
        else:
            report(f"check-json selfhost {rel}",
                   friendly_check(rc2, out2, err2),
                   f"sh rc={rc2} {out2[:150]} {err2[:100]}")
            skip("py-vs-sh check-json equality (default mode)")
            if rc2 != 0:
                continue
        check_clean.add(rel)
        b1 = build_native(path, os.path.join(tmp, "a"))
        b2 = build_native(path, os.path.join(tmp, "b"))
        same = (b1[0] == b2[0] == 0 and b1[3] and b1[3] == b2[3]
                and b1[1] == b2[1] and b1[2] == b2[2])
        # Android app programs check clean but build an APK, not a
        # native binary: identical friendly rc=1 + no binary is the
        # correct deterministic outcome for them.
        if (b1[0] == b2[0] == 1 and not b1[3] and not b2[3]
                and b1[1] == b2[1] and b1[2] == b2[2]
                and "builds an APK" in b1[2]):
            same = True
        report(f"native-build deterministic {rel}", same,
               f"sh build1 rc={b1[0]} build2 rc={b2[0]} "
               f"bytes {len(b1[3] or b'')}/{len(b2[3] or b'')} "
               f"eq={b1[3] == b2[3]} stdout_eq={b1[1] == b2[1]} "
               f"stderr_eq={b1[2] == b2[2]} {b1[2][:120]}")
        if USE_PY:
            py_out = os.path.join(tmp, "pybin")
            if os.path.exists(py_out):
                os.unlink(py_out)
            rc, stdout, stderr = run(
                PY + ["build", path, "-o", py_out], timeout=180)
            ok = (rc == 0 and os.path.isfile(py_out)
                  and os.access(py_out, os.X_OK)
                  and os.path.getsize(py_out) > 0)
            report(f"python-build {rel}", ok,
                   f"py rc={rc} {stdout[:100]} {stderr[:150]}")
        else:
            skip("py build success (default mode)")

# ---- safe-run parity / determinism ----
# Deterministic programs with no stdin, server, game window,
# network or file writing. Everything else that checks clean
# is counted SKIP for run parity (it may serve/play/read
# stdin/use network or time/write files); its check and build
# comparisons above already ran.
SAFE_RUN = [
    "examples/hello.scargox",
    "examples/fibonacci.scargox",
    "examples/arrays.scargox",
    "examples/strings_math.scargox",
    "examples/table.scargox",
    "examples/game_score.scargox",
    "examples/easy/01-hello.scargox",
    "examples/easy/02-variables.scargox",
    "examples/easy/03-if.scargox",
    "examples/easy/04-loops.scargox",
    "examples/easy/05-list.scargox",
    "examples/easy/06-function.scargox",
    "examples/easy/10-english.scargox",
    "libraries/examples/math.scargox",
    "libraries/examples/strings.scargox",
    "libraries/examples/csv.scargox",
    "libraries/examples/testing.scargox",
]
for rel in sorted(check_clean - set(SAFE_RUN)):
    skip("run parity/determinism not attempted for non-safe "
         "corpus file (may serve/play/read stdin/use "
         "network or time/write files)")
with tempfile.TemporaryDirectory() as tmp:
    for rel in SAFE_RUN:
        path = os.path.join(ROOT, rel)
        if rel not in check_clean:
            skip("safe-run file missing or not check-clean: "
                 + rel)
            continue
        sh_bin = os.path.join(tmp, "shbin")
        b = build_native(path, sh_bin)
        sh_run = run([sh_bin], cwd=tmp) if b[0] == 0 else None
        if USE_PY:
            py_bin = os.path.join(tmp, "pybin")
            if os.path.exists(py_bin):
                os.unlink(py_bin)
            rc, stdout, stderr = run(
                PY + ["build", path, "-o", py_bin], timeout=180)
            py_run = run([py_bin], cwd=tmp) if rc == 0 else None
            report(f"run parity py-vs-sh-native {rel}",
                   sh_run is not None and py_run == sh_run
                   and sh_run[0] == 0,
                   f"py build rc={rc} py run={py_run!r:.200} "
                   f"sh build rc={b[0]} sh run={sh_run!r:.200}")
        else:
            sh_bin2 = os.path.join(tmp, "shbin2")
            b2 = build_native(path, sh_bin2)
            sh_run2 = (run([sh_bin2], cwd=tmp)
                       if b2[0] == 0 else None)
            report(f"run deterministic sh-native {rel}",
                   sh_run is not None and sh_run == sh_run2
                   and sh_run[0] == 0,
                   f"build rc={b[0]}/{b2[0]} "
                   f"run1={sh_run!r:.200} run2={sh_run2!r:.200}")
            skip("py-vs-sh run parity (default mode)")

# ---- malformed / edge inputs: friendly error, never crash ----
EDGE = [
    "", "\n\n\n", " ", "# only a comment\n", "// comment",
    "print(", "print)", "x =", "= 5", "if true {", "fn f( {",
    "fn f() { return }", "print(\"unterminated", "print('x)",
    "x = [1,2", "x = {1:2}", "record { }", "record X { }",
    "print(1/0)", "x = 99999999999999999999999999\nprint(x)",
    "print(unknown_var)", "unknown_fn(1,2)", "print(1,)",
    "for i in { }", "while { }", "repeat times { }",
    "set to 5", "if score is greater than then print",
    "print(\"\\q\")", "x = 1 $ 2", "print(@)", "\x00\x01\x02",
    "print(\"héllo 🌍\")", "नाम = 5\nprint(नाम)",
    "fn f() { return f() }\nprint(f())",
    "x = \"a\" * 3\nprint(x)", "print(1 + \"a\")",
    "a = [1,2,3]\nprint(a[99])", "a = [1,2,3]\nprint(a[-1])",
    "print(len(5))", "website(", "game()", "llm(5)",
    "import \"no-such-lib-xyz\"", "import \"math\"\nprint(nope())",
    "x = " + "1+" * 500 + "1\nprint(x)",
    "print(" + "(" * 200 + "1" + ")" * 200 + ")",
    "if true {\n" * 100 + "print(1)\n" + "}\n" * 100,
    "x = \"" + "a" * 100000 + "\"\nprint(len(x))",
    "\n".join(f"v{i} = {i}" for i in range(3000)) + "\nprint(v2999)",
    "print(9223372036854775807 + 1)",
    "print(-9223372036854775808 - 1)",
    "x = 0\nwhile x < 3 { x = x + 1 }\nprint(x)",
    "tab(\"Home\")\nmake_app()",
    "app(\"X\")\nprint(1)\nmake_app()",
]
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "edge.scargox")
    for idx, src in enumerate(EDGE):
        with open(path, "w", encoding="utf-8", errors="ignore") as f:
            f.write(src)
        if not USE_PY:
            skip("edge input vs Python compiler (default mode)")
        for label, cmd in ((("py", PY), ("sh", SH)) if USE_PY
                           else (("sh", SH),)):
            rc, out, err = check_json(cmd, path)
            report(f"edge[{idx}] {label}",
                   friendly_check(rc, out, err),
                   f"rc={rc} out={out[:150]} err={err[:150]}")

    # random mutations of a real program
    rng = random.Random(20261220)
    base = open(os.path.join(ROOT, "examples", "fibonacci.scargox"),
                encoding="utf-8").read()
    alphabet = list("abcxyz0123(){}[]=+-*/\"' \n<>!.,:;")
    for trial in range(150):
        chars = list(base)
        for _ in range(rng.randint(1, 12)):
            op = rng.random()
            i = rng.randrange(len(chars)) if chars else 0
            if op < 0.4 and chars:
                chars[i] = rng.choice(alphabet)
            elif op < 0.7:
                chars.insert(i, rng.choice(alphabet))
            elif chars:
                del chars[i]
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(chars))
        if not USE_PY:
            skip("fuzz input vs Python compiler (default mode)")
        for label, cmd in ((("py", PY), ("sh", SH)) if USE_PY
                           else (("sh", SH),)):
            rc, out, err = check_json(cmd, path)
            friendly = rc in (0, 1) and "Traceback" not in err + out \
                and "Segmentation" not in err
            report(f"fuzz[{trial}] {label}", friendly,
                   f"rc={rc} out={out[:120]} err={err[:120]}")

print(f"\n{passed} passed, {failed} failed, {skipped} skipped")
for reason in sorted(skip_reasons):
    print(f"SKIP x{skip_reasons[reason]}: {reason}")
if skipped:
    print("Skipped comparisons were counted above with "
          "reasons, never silently dropped; run "
          "SCARGOX_TEST_PYTHON=1 with scargox.py present for "
          "the Python parity proof.")
for f in failures[:30]:
    print("FAIL", f)
sys.exit(1 if failed else 0)
