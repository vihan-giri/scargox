#!/usr/bin/env python3
"""Proof: stable-code diagnostics from the real compiler + refinement/
contract static rejection and runtime guards in instrumented programs."""
import pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from scargox_diagnostics import check_files, apply_machine_fix, ROOT
import contracts

HERE = pathlib.Path(__file__).parent
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not cond: fails.append(name)

CASES = {
    "unknown_function": "print(nosuchfn(1))\n",
    "unknown_variable": "print(undefined_var)\n",
    "unknown_library": 'import "nosuchlib_xyz"\nprint(1)\n',
    "wrong_argument_count": "fn f(a) { return a }\nprint(f(1, 2))\n",
    "division_by_zero": "y = 1 / 0\nprint(y)\n",
    "index_out_of_bounds": "x = [1, 2, 3]\nprint(x[9])\n",
    "unknown_record_field": "record P { x, y }\np = P(1, 2)\nprint(p.z)\n",
    "type_mismatch": 'x = "a" - 1\nprint(x)\n',
    "unclosed_brace": "if true { print(1)\n",
}
with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    for code, src in CASES.items():
        f = td / f"{code}.scargox"; f.write_text(src)
        ok, diags = check_files([f])
        d = diags[0] if diags else {}
        check(f"diagnostic code {code}", not ok and d.get("code") == code
              and bool(d.get("message")), str(d)[:200])
        if code == "index_out_of_bounds":
            check("diagnostic carries line/column/span/line_text/fix",
                  d["line"] == 2 and d["column"] == 1 and d["span"] == 11
                  and d["line_text"] == "print(x[9])" and "0 to 2" in d["fix"]["text"])
        if code == "unclosed_brace":
            check("unclosed_brace has exact machine_fix", bool(d["machine_fix"]))
            check("applying machine_fix makes compiler accept the file",
                  apply_machine_fix(f, d) and check_files([f])[0])

    ok, diags = check_files([ROOT / "examples/hello.scargox"])
    check("real repo example: ok, no diagnostics", ok and diags == [])

    # --- contracts: static ---
    bad = contracts.static_check((HERE / "example_bad.scargox").read_text(), "example_bad.scargox")
    check("static: set_month(13) refinement + withdraw(-5) requires, with lines",
          [d["code"] for d in bad] == ["refinement_out_of_range", "contract_requires_violated"]
          and [d["line"] for d in bad] == [11, 12], str(bad))
    good = contracts.static_check((HERE / "example.scargox").read_text(), "example.scargox")
    check("static: good example (non-literal args) has no violations", good == [])
    lit = contracts.static_check(
        "// @type Month = i64 where self >= 1 && self <= 12\nprint(check_Month(13))\n")
    check("static: check_Month(13) literal rejected",
          len(lit) == 1 and lit[0]["code"] == "refinement_out_of_range")
    evil = contracts.static_check(
        "// @requires f(x): exit(1) == 0\nfn f(x) { return x }\nprint(f(1))\n")
    check("annotation cannot smuggle arbitrary calls",
          any(d["code"] == "contract_invalid" for d in evil), str(evil))

    # --- contracts: runtime, via real compiler on instrumented program ---
    def run_example(*args):
        built = td / "instrumented.scargox"
        built.write_text(contracts.instrument((HERE / "example.scargox").read_text()))
        return subprocess.run([str(ROOT / "scargox"), "run", str(built), "--", *args],
                              capture_output=True, text=True, cwd=ROOT, timeout=60)
    r = run_example("12", "30")
    check("runtime good path: month 12, balance 70, exit 0",
          r.returncode == 0 and "month 12" in r.stdout and "balance 70" in r.stdout,
          r.stdout + r.stderr)
    r = run_example("13", "30")
    check("runtime refinement: month 13 exits 2 naming Month",
          r.returncode == 2 and "not a valid Month" in r.stderr, r.stderr)
    r = run_example("5", "500")
    check("runtime requires: overdraw exits 2 naming @requires",
          r.returncode == 2 and "@requires withdraw" in r.stderr, r.stderr)

    # ensures catches a buggy implementation that passes requires
    src = ("// @requires buggy(balance, amount): amount > 0\n"
           "// @ensures buggy(balance, amount): result >= 0\n"
           "fn buggy(balance, amount) { return balance - amount - 1000 }\n"
           "print(buggy(100, 10))\n")
    built = td / "buggy.scargox"; built.write_text(contracts.instrument(src))
    r = subprocess.run([str(ROOT / "scargox"), "run", str(built)],
                       capture_output=True, text=True, cwd=ROOT, timeout=60)
    check("runtime ensures: buggy result exits 2 naming @ensures",
          r.returncode == 2 and "@ensures buggy" in r.stderr, r.stderr)

    # @returns for a str-returning contracted fn
    src = ("// @requires label(n): n > 0\n// @returns label(n): str\n"
           "fn label(n) { return \"n=\" + n }\nprint(label(7))\n")
    built = td / "label.scargox"; built.write_text(contracts.instrument(src))
    r = subprocess.run([str(ROOT / "scargox"), "run", str(built)],
                       capture_output=True, text=True, cwd=ROOT, timeout=60)
    check("@returns str wrapper compiles and runs",
          r.returncode == 0 and "n=7" in r.stdout, r.stdout + r.stderr)

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
