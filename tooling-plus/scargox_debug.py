#!/usr/bin/env python3
"""Scargox debugger helper (Python stdlib only).

Honest mechanism: it writes an instrumented COPY of your program to a
temp folder with `print("[break] line N")` probes inserted before the
lines you choose (plus optional `--watch var` value prints), runs that
copy with the real compiler (`../scargox run`), and reports which
breakpoints were hit, how many times, the program output, exit code
and wall time. Your original file is never modified. It is a
probe/trace helper, not an interactive step debugger — Scargox native
binaries carry no debug-info format yet, so there is nothing for
gdb/lldb to step through at source level.

  scargox_debug.py check FILE                  functions + line map
  scargox_debug.py run FILE --break 3,7 [--watch x] [--json] [-- args...]
  scargox_debug.py trace FILE [--json]         probe every executable line
Compiler: --scargox PATH, else $SCARGOX_BIN, else ../scargox.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FN_RE = re.compile(r"^\s*fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)")
SKIP_RE = re.compile(r"^\s*(\}|\)|\]|else\b|elif\b|otherwise\b|end\b|//|#|$)")


def executable_lines(lines):
    out = []
    for i, raw in enumerate(lines, 1):
        if SKIP_RE.match(raw):
            continue
        if FN_RE.match(raw) or re.match(r"\s*record\b", raw):
            continue  # a probe before a definition would run at load time
        out.append(i)
    return out


def instrument(lines, break_lines, watches):
    """Return (instrumented_text, skipped_lines)."""
    skipped, out = [], []
    for i, raw in enumerate(lines, 1):
        if i in break_lines:
            if SKIP_RE.match(raw) or FN_RE.match(raw):
                skipped.append(i)
            else:
                indent = raw[:len(raw) - len(raw.lstrip())]
                out.append('%sprint("[break] line %d")' % (indent, i))
                for var in watches:
                    out.append('%sprint("[watch] %s =", %s)' % (indent, var, var))
        out.append(raw)
    return "\n".join(out) + "\n", skipped


def find_compiler(explicit):
    for cand in (explicit, os.environ.get("SCARGOX_BIN"),
                 os.path.join(HERE, "..", "scargox")):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return os.path.abspath(cand)
    return None


def run_instrumented(path, break_lines, watches, compiler, prog_args, timeout):
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    text, skipped = instrument(lines, set(break_lines), watches)
    with tempfile.TemporaryDirectory(prefix="scargox-debug-") as tmp:
        probe = os.path.join(tmp, os.path.basename(path))
        with open(probe, "w", encoding="utf-8") as fh:
            fh.write(text)
        start = time.time()
        try:
            proc = subprocess.run([compiler, "run", probe, "--"] + prog_args,
                                  capture_output=True, text=True, timeout=timeout)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            rc = -1
            stdout = (exc.stdout or b"").decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = "timed out after %ss" % timeout
        elapsed = round(time.time() - start, 3)
    hits = {}
    program_out = []
    for line in stdout.split("\n"):
        m = re.match(r"\[break\] line (\d+)$", line)
        if m:
            hits[int(m.group(1))] = hits.get(int(m.group(1)), 0) + 1
        elif line.startswith("[watch] "):
            program_out.append(line)
        elif line or program_out:
            program_out.append(line)
    while program_out and program_out[-1] == "":
        program_out.pop()
    return {"file": os.path.abspath(path), "compiler": compiler,
            "breakpoints": sorted(set(break_lines)),
            "hits": {str(k): v for k, v in sorted(hits.items())},
            "not_hit": sorted(set(break_lines) - set(hits) - set(skipped)),
            "skipped": skipped, "watches": watches,
            "output": program_out, "stderr": stderr.strip(),
            "exit_code": rc, "seconds": elapsed}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scargox", default=None, help="path to the scargox compiler")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check"); p.add_argument("file")
    for name in ("run", "trace"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--json", action="store_true")
        p.add_argument("--timeout", type=int, default=30)
        if name == "run":
            p.add_argument("--break", dest="breaks", default="",
                           help="comma-separated 1-based line numbers")
            p.add_argument("--watch", action="append", default=[],
                           help="variable to print at each breakpoint (repeatable)")
    # Split program arguments at the first bare `--` ourselves:
    # argparse REMAINDER would swallow our own --break/--watch flags.
    raw = list(sys.argv[1:] if argv is None else argv)
    if "--" in raw:
        cut = raw.index("--")
        prog_args, raw = raw[cut + 1:], raw[:cut]
    else:
        prog_args = []
    args = ap.parse_args(raw)
    args.prog_args = prog_args

    if not os.path.isfile(args.file):
        print("error: no such file: %s" % args.file); return 1
    with open(args.file, encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    if args.cmd == "check":
        print("%s: %d lines" % (args.file, len(lines)))
        for i, raw in enumerate(lines, 1):
            m = FN_RE.match(raw)
            if m:
                print("  line %-4d fn %s(%s)" % (i, m.group(1), m.group(2)))
        print("executable lines (traceable): %s"
              % ", ".join(str(n) for n in executable_lines(lines)))
        return 0

    compiler = find_compiler(args.scargox)
    if not compiler:
        print("error: scargox compiler not found (use --scargox PATH or $SCARGOX_BIN)")
        return 1
    prog_args = args.prog_args
    if args.cmd == "trace":
        break_lines, watches = executable_lines(lines), []
    else:
        try:
            break_lines = [int(x) for x in args.breaks.split(",") if x.strip()]
        except ValueError:
            print("error: --break needs comma-separated line numbers, got %r" % args.breaks)
            return 1
        if not break_lines:
            print("error: run needs --break LINE[,LINE...] (or use trace)"); return 1
        for var in args.watch:
            if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", var):
                print("error: invalid --watch name %r" % var); return 1
        watches = args.watch

    result = run_instrumented(args.file, break_lines, watches, compiler,
                              prog_args, args.timeout)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for line in result["output"]:
            print(line)
        if result["stderr"]:
            print("stderr: %s" % result["stderr"])
        print("--- debugger: exit %d in %ss; hits %s; not hit %s; skipped %s"
              % (result["exit_code"], result["seconds"], result["hits"],
                 result["not_hit"], result["skipped"]))
    return 0 if result["exit_code"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
