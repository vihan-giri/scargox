#!/usr/bin/env python3
"""Stable-code diagnostics over the real compiler's `check --json`.

The compiler already emits friendly line:column + solution, but no stable
code an agent can match on, and its `fix` field is null. This layer runs
the real `./scargox check <file> --json` on real source files and maps
each compiler message to a stable code (table below, grounded in actual
compiler output), preserving file/line/column/span/line_text/solution
verbatim. Unknown messages become code `scargox_error` — never dropped,
never invented. A `machine_fix` is emitted only where the edit is exact
and mechanical (appending the missing `}` the compiler itself asks for);
everything else is a human/agent hint, labelled as such.

Honest limit: the compiler reports its first error per file, so this
reports at most one compiler diagnostic per file. It aggregates across
files. Contract/refinement diagnostics (contracts.py) use the same shape
and can be merged with these.

Usage: python3 scargox_diagnostics.py [--json] <file.scargox>...
Exit 0 = all files ok, 1 = at least one diagnostic.
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

# (regex over compiler message, stable code) — order matters, first wins.
CODE_TABLE = [
    (r"don't know the function", "unknown_function"),
    (r"don't know the variable", "unknown_variable"),
    (r"cannot find the library", "unknown_library"),
    (r"needs \d+ value\(s\)", "wrong_argument_count"),
    (r"Dividing by zero|divide by zero", "division_by_zero"),
    (r"index .* is outside this list", "index_out_of_bounds"),
    (r"has no field", "unknown_record_field"),
    (r"only a record has fields", "field_on_non_record"),
    (r"never closed", "unclosed_brace"),
    (r"cannot be used with|type mismatch", "type_mismatch"),
    (r"I expected a value|expected .* but found", "syntax_error"),
    (r"marked -> void", "void_return_value"),
]


def code_for(message: str) -> str:
    for pattern, code in CODE_TABLE:
        if re.search(pattern, message or ""):
            return code
    return "scargox_error"


def diagnostic(code, message, file=None, line=None, column=None, span=None,
               line_text=None, fix_text=None, machine_fix=None):
    return {"code": code, "severity": "error", "message": message,
            "file": file, "line": line, "column": column, "span": span,
            "line_text": line_text,
            "fix": {"kind": "hint", "text": fix_text} if fix_text else None,
            "machine_fix": machine_fix}


def from_compiler(verdict: dict, file: str):
    """Map one compiler --json verdict to a diagnostic (or None if ok)."""
    if verdict.get("ok"):
        return None
    msg = verdict.get("error", "unknown compiler error")
    code = code_for(msg)
    machine_fix = None
    if code == "unclosed_brace":
        # The compiler's own solution is "Add a } at the end of this
        # block" — appending one closing brace at EOF is that exact edit.
        machine_fix = {"kind": "append_text", "text": "\n}\n",
                       "why": "compiler reports a { that is never closed"}
    return diagnostic(code, msg, file=verdict.get("file") or file,
                      line=verdict.get("line"), column=verdict.get("column"),
                      span=verdict.get("span"), line_text=verdict.get("line_text"),
                      fix_text=verdict.get("solution"), machine_fix=machine_fix)


def check_files(files, root=ROOT, timeout=120):
    """Run the real compiler check on each file; return (ok, diagnostics)."""
    diags = []
    for f in files:
        r = subprocess.run([str(root / "scargox"), "check", str(f), "--json"],
                           capture_output=True, text=True, timeout=timeout, cwd=root)
        try:
            verdict = json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            verdict = {"ok": False, "error": (r.stdout + r.stderr).strip()[:500]}
        d = from_compiler(verdict, str(f))
        if d:
            diags.append(d)
    return (not diags), diags


def apply_machine_fix(path, diag) -> bool:
    """Apply diag's machine_fix to the file in place. False if none."""
    fix = diag.get("machine_fix")
    if not fix or fix["kind"] != "append_text":
        return False
    p = pathlib.Path(path)
    p.write_text(p.read_text() + fix["text"])
    return True


def render(d) -> str:
    loc = d["file"] or "<input>"
    if d["line"]:
        loc += f":{d['line']}" + (f":{d['column']}" if d["column"] else "")
    out = f"error[{d['code']}] {loc}: {d['message']}"
    if d["line_text"]:
        out += f"\n  {d['line']} | {d['line_text']}"
        if d["column"]:
            out += "\n  " + " " * (len(str(d['line'])) + 2 + d["column"] - 1) \
                   + "^" * max(1, d["span"] or 1)
    if d["fix"]:
        out += f"\n  fix: {d['fix']['text']}"
    if d["machine_fix"]:
        out += f"\n  machine_fix: {d['machine_fix']['kind']} {d['machine_fix']['text']!r}"
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    files = [a for a in argv if a != "--json"]
    if not files:
        print(__doc__); return 2
    ok, diags = check_files(files)
    if as_json:
        print(json.dumps({"ok": ok, "diagnostics": diags}, indent=1))
    elif ok:
        print(f"ok: {len(files)} file(s), no diagnostics")
    else:
        for d in diags:
            print(render(d))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
