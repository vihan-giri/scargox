#!/usr/bin/env python3
"""Scargox concise-syntax sugar transpiler (PROTOTYPE, additions-only).

Translates opt-in `.sgx` sugar into *existing* Scargox syntax documented
in AGENTS.md / LEARN-IN-1-DAY.md. It adds no semantics: every rule below
is a 1:1 textual mapping to a construct the compiler already accepts
(print, fn, if/elif/else, for, import, record, dict/set_key, exit).

This is NOT part of the compiler and does not modify it. Generated
`.scargox` still needs `./scargox check|run` by a human/CI before anyone
claims it compiles -- this prototype only proves the textual mapping.

Usage:
    python3 sugar.py in.sgx [-o out.scargox] [--line-comments]
    python3 sugar.py - < in.sgx          # stdin -> stdout
    python3 sugar.py in.sgx --check      # transpile only, print nothing

Sugar (see README.md in this folder for the full proposal):
    p expr, expr                 -> print(expr, expr)
    name(a, b) = expr            -> fn name(a, b) { return expr }
    guard cond else stmt         -> if !(cond) { stmt }
    return expr if cond          -> if cond { return expr }
    x++ / x--                    -> x += 1 / x -= 1
    for i < 10 {                 -> for i in 0..10 {
    each s in xs {               -> for s in xs {
    use math, strings            -> import "math" / import "strings"
    record Point(x, y)           -> record Point { x, y }
    d = {score: 95, level: 3}    -> d = dict(); set_key(d, "score", 95); ...
    a, b = b, a                  -> temp-var swap (any arity)
    assert cond, "msg"           -> if !(cond) { print(...); exit(1) }
    label = cond ? "a" : "b"     -> if cond { label = "a" } else { label = "b" }
    when x { 1 => stmt; _ => s } -> if/elif/else chain (see README)
    "Score {x} for {name}"       -> "Score " + x + " for " + name
    name |> trim |> upper        -> upper(trim(name))
    s.trim().upper()             -> upper(trim(s))   (known builtins only)
    s.contains("x")              -> str_contains(s, "x")

Known limits (honest): line-oriented; no closures/generics/classes/
exceptions (no existing syntax to map to); interpolation expressions
may not contain `}` or quotes; method sugar only for a simple receiver
(identifier or string literal); `when` arms are single statements.
"""
import argparse
import re
import sys

IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
KEYWORDS = {
    "if", "elif", "else", "for", "while", "repeat", "fn", "return",
    "print", "println", "write", "import", "record", "when", "guard",
    "each", "use", "assert", "break", "continue", "true", "false",
}
# method name -> existing builtin (AGENTS.md "Builtins")
METHODS = {
    "upper": "upper", "lower": "lower", "trim": "trim", "len": "len",
    "contains": "str_contains", "replace": "replace",
    "count_words": "count_words",
}


class SugarError(Exception):
    def __init__(self, line_no, message):
        super().__init__(f"line {line_no}: {message}")
        self.line_no = line_no


# ---------------------------------------------------------------- helpers
def split_top_level(text, sep=","):
    """Split on `sep` not inside strings/brackets. Returns stripped parts."""
    parts, buf, depth, quote, esc = [], [], 0, None, False
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            buf.append(ch)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth -= 1
            buf.append(ch)
        elif depth == 0 and text.startswith(sep, i):
            parts.append("".join(buf).strip())
            buf = []
            i += len(sep)
            continue
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return parts


def find_top_level(text, needle):
    """Index of first `needle` outside strings/brackets, or -1."""
    depth, quote, esc, i = 0, None, False, 0
    while i < len(text):
        ch = text[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif depth == 0 and text.startswith(needle, i):
            return i
        i += 1
    return -1


def split_comment(line):
    """Return (code, comment-or-'') splitting on // or # outside strings."""
    quote, esc, i = None, False, 0
    while i < len(line):
        ch = line[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif line.startswith("//", i) or ch == "#":
            return line[:i].rstrip(), line[i:]
        i += 1
    return line, ""


# ------------------------------------------------------- expression sugar
def expand_interpolation(expr):
    """ "Score {x}!" -> "Score " + x + "!"  ({{ and }} are literal braces)."""
    out, i = [], 0
    while i < len(expr):
        ch = expr[i]
        if ch not in "\"'":
            out.append(ch)
            i += 1
            continue
        quote, j, buf = ch, i + 1, []
        while j < len(expr):
            c = expr[j]
            if c == "\\" and j + 1 < len(expr):
                buf.append(expr[j:j + 2])
                j += 2
            elif c == quote:
                break
            else:
                buf.append(c)
                j += 1
        body = "".join(buf)
        if "<" in body and ">" in body:  # HTML: placeholders stay literal
            out.append(expr[i:j + 1])
            i = j + 1
            continue
        if "{" not in body and "}}" not in body:
            out.append(expr[i:j + 1])
            i = j + 1
            continue
        pieces, pos = [], 0
        for m in re.finditer(r"\{\{|\}\}|\{([^{}|]+)\}", body):
            if m.start() > pos:
                pieces.append('"' + body[pos:m.start()] + '"')
            if m.group(0) == "{{":
                pieces.append('"{"')
            elif m.group(0) == "}}":
                pieces.append('"}"')
            else:
                pieces.append("(" + expand_expr(m.group(1).strip()) + ")")
            pos = m.end()
        if pos < len(body):
            pieces.append('"' + body[pos:] + '"')
        pieces = [p for p in pieces if p != '""']
        out.append(" + ".join(pieces) if pieces else '""')
        i = j + 1
    return "".join(out)


def expand_methods(expr):
    """s.trim().upper() -> upper(trim(s)); s.contains(x) -> str_contains(s, x).
    Receiver: identifier or string literal. Loops for chains; unknown
    methods (record fields etc.) are left untouched."""
    pattern = re.compile(
        r'(?P<recv>' + IDENT + r'\((?:[^()]|\([^()]*\))*\)'
        r'|' + IDENT + r'|"(?:[^"\\]|\\.)*")'
        r'\.(?P<m>' + "|".join(METHODS) + r')\((?P<args>(?:[^()]|\([^()]*\))*)\)'
    )
    for _ in range(20):  # bounded chain unwinding
        m = pattern.search(expr)
        if not m:
            break
        # do not touch a.b where a is a number-ish / member of a call result
        if m.start() > 0 and (expr[m.start() - 1].isalnum() or expr[m.start() - 1] in "._)"):
            break
        recv, args = m.group("recv"), m.group("args").strip()
        fn = METHODS[m.group("m")]
        call = f"{fn}({recv}, {args})" if args else f"{fn}({recv})"
        expr = expr[:m.start()] + call + expr[m.end():]
    return expr


def expand_pipeline(expr):
    """a |> trim |> replace("x", "y") -> replace(trim(a), "x", "y").
    `|> p` is print. Value is inserted as the first argument."""
    if find_top_level(expr, "|>") < 0:
        return expr
    stages = split_top_level(expr, "|>")
    value = stages[0]
    for stage in stages[1:]:
        if stage == "p":
            value = f"print({value})"
        elif re.fullmatch(IDENT, stage):
            value = f"{stage}({value})"
        else:
            m = re.fullmatch(r"(" + IDENT + r")\((.*)\)", stage, re.S)
            if not m:
                raise SugarError(0, f"bad pipeline stage: {stage!r}")
            args = m.group(2).strip()
            value = f"{m.group(1)}({value}, {args})" if args else f"{m.group(1)}({value})"
    return value


def expand_expr(expr):
    expr = expr.strip()
    expr = expand_interpolation(expr)
    expr = expand_methods(expr)
    expr = expand_pipeline(expr)
    return expr


# -------------------------------------------------------- statement sugar
def transpile_line(code, indent, line_no, tmp_counter):
    """One non-`when` source line -> list of output lines (no trailing \\n)."""
    s = code.strip()
    if not s:
        return []

    # use math, strings
    m = re.fullmatch(r"use\s+(" + IDENT + r"(?:\s*,\s*" + IDENT + r")*)", s)
    if m:
        names = [n.strip() for n in m.group(1).split(",") if n.strip()]
        if not names or any(not re.fullmatch(IDENT, n) for n in names):
            raise SugarError(line_no, f"bad use list: {s!r}")
        return [f'{indent}import "{n}"' for n in names]

    # record Point(x, y)   /   record User(name: str, score)
    m = re.fullmatch(r"record\s+(" + IDENT + r")\(([^)]*)\)", s)
    if m:
        return [f"{indent}record {m.group(1)} {{ {m.group(2).strip()} }}"]

    # name(a, b) = expr   (one-line function; existing: fn sq(n) { n*n })
    m = re.fullmatch(r"(" + IDENT + r")\(([^)]*)\)\s*=\s*(.+)", s)
    if m and m.group(1) not in KEYWORDS and not m.group(3).startswith("="):
        return [f"{indent}fn {m.group(1)}({m.group(2).strip()}) "
                f"{{ return {expand_expr(m.group(3))} }}"]

    # guard cond else stmt
    m = re.fullmatch(r"guard\s+(.+?)\s+else\s+(.+)", s)
    if m:
        inner = transpile_line(m.group(2), "", line_no, tmp_counter)
        if len(inner) != 1:
            raise SugarError(line_no, "guard body must be one statement")
        return [f"{indent}if !({expand_expr(m.group(1))}) {{ {inner[0].strip()} }}"]

    # return expr if cond
    m = re.fullmatch(r"return\s+(.+?)\s+if\s+(.+)", s)
    if m and find_top_level(m.group(1), "?") < 0:
        return [f"{indent}if {expand_expr(m.group(2))} "
                f"{{ return {expand_expr(m.group(1))} }}"]

    # assert cond [, "msg"]
    m = re.fullmatch(r"assert\s+(.+)", s)
    if m:
        parts = split_top_level(m.group(1))
        cond = expand_expr(parts[0])
        msg = expand_expr(parts[1]) if len(parts) > 1 else '"assertion failed"'
        return [f"{indent}if !({cond}) {{ print({msg}); exit(1) }}"]

    # p expr   (print shorthand; `p` alone prints an empty line)
    if s == "p":
        return [f'{indent}print("")']
    m = re.fullmatch(r"p\s+(.+)", s)
    if m:
        args = ", ".join(expand_expr(a) for a in split_top_level(m.group(1)))
        return [f"{indent}print({args})"]

    # x++ / x-- / obj.field++
    m = re.fullmatch(r"(" + IDENT + r"(?:\." + IDENT + r")?)(\+\+|--)", s)
    if m:
        op = "+=" if m.group(2) == "++" else "-="
        return [f"{indent}{m.group(1)} {op} 1"]

    # for i < 10 {   /   each s in xs {
    m = re.fullmatch(r"for\s+(" + IDENT + r")\s*<\s*(.+?)\s*\{", s)
    if m:
        return [f"{indent}for {m.group(1)} in 0..{expand_expr(m.group(2))} {{"]
    m = re.fullmatch(r"each\s+(" + IDENT + r")\s+in\s+(.+?)\s*\{", s)
    if m:
        return [f"{indent}for {m.group(1)} in {expand_expr(m.group(2))} {{"]

    # a, b = b, a   (tuple assignment via temps)
    m = re.fullmatch(r"((?:\s*" + IDENT + r"\s*,)+\s*" + IDENT + r")\s*=(?!=)\s*(.+)", s)
    if m:
        targets = [t.strip() for t in m.group(1).split(",")]
        values = split_top_level(m.group(2))
        if len(targets) != len(values):
            raise SugarError(line_no, "tuple assignment arity mismatch: "
                             f"{len(targets)} targets, {len(values)} values")
        tmp_counter[0] += 1
        n = tmp_counter[0]
        lines = [f"{indent}__sgx{n}_{i} = {expand_expr(v)}"
                 for i, v in enumerate(values)]
        lines += [f"{indent}{t} = __sgx{n}_{i}" for i, t in enumerate(targets)]
        return lines

    # d = {score: 95, name: "Vihan"}   (dict literal)
    m = re.fullmatch(r"(" + IDENT + r")\s*=\s*\{(.*)\}", s)
    if m and ":" in m.group(2):
        entries = split_top_level(m.group(2))
        lines = [f"{indent}{m.group(1)} = dict()"]
        for e in entries:
            if not e:
                continue
            k, sep, v = e.partition(":")
            k = k.strip().strip("\"'")
            if not sep or not re.fullmatch(IDENT, k):
                raise SugarError(line_no, f"bad dict entry: {e!r} "
                                 "(keys must be plain names in sugar v1)")
            lines.append(f'{indent}set_key({m.group(1)}, "{k}", {expand_expr(v)})')
        return lines

    # label = cond ? a : b   (ternary assignment)
    m = re.fullmatch(r"(" + IDENT + r"(?:\." + IDENT + r")?)\s*=(?!=)\s*(.+)", s)
    if m:
        rhs = m.group(2)
        q = find_top_level(rhs, "?")
        if q >= 0:
            rest = rhs[q + 1:]
            colon = find_top_level(rest, ":")
            if colon < 0:
                raise SugarError(line_no, "ternary needs `cond ? a : b`")
            cond, yes, no = rhs[:q], rest[:colon], rest[colon + 1:]
            return [
                f"{indent}if {expand_expr(cond)} {{ {m.group(1)} = {expand_expr(yes)} }} "
                f"else {{ {m.group(1)} = {expand_expr(no)} }}",
            ]

    # return <pipeline/method/interpolated expr>
    m = re.fullmatch(r"return\s+(.+)", s)
    if m:
        expanded = expand_expr(m.group(1))
        if expanded == m.group(1).strip():
            return [indent + s]  # untouched existing syntax, byte-identical
        return [f"{indent}return {expanded}"]

    # target = <expr>  (expand sugar in the RHS only, not the target)
    m = re.fullmatch(r"(" + IDENT + r"(?:\." + IDENT + r")?(?:\[[^\]]+\])?)"
                     r"\s*=(?!=)\s*(.+)", s)
    if m:
        expanded = expand_expr(m.group(2))
        if expanded == m.group(2).strip():
            return [indent + s]  # untouched existing syntax, byte-identical
        return [f"{indent}{m.group(1)} = {expanded}"]

    # pass-through existing Scargox, with expression sugar applied
    return [indent + expand_expr(s)]


def transpile_when(lines, start, indent, subject, tmp_counter):
    """lines[start:] begins after `when subject {`. Returns (out, next_index)."""
    arms, i = [], start
    while i < len(lines):
        raw = lines[i]
        code, _ = split_comment(raw.strip())
        i += 1
        if code == "}":
            break
        if not code:
            continue
        arrow = find_top_level(code, "=>")
        if arrow < 0:
            raise SugarError(i, f"when arm needs `pattern => statement`: {code!r}")
        arms.append((code[:arrow].strip(), code[arrow + 2:].strip(), i))
    else:
        raise SugarError(start, "unterminated `when` block (missing `}`)")
    if not arms:
        raise SugarError(start, "empty `when` block")

    out = []
    for idx, (pattern, stmt, arm_line) in enumerate(arms):
        body = transpile_line(stmt, "", arm_line, tmp_counter)
        if len(body) != 1:
            raise SugarError(arm_line, "when arm body must be one statement "
                             "(call a function for more)")
        body = body[0].strip()
        if pattern == "_":
            if idx != len(arms) - 1:
                raise SugarError(arm_line, "`_` arm must be last in `when`")
            out.append(f"{indent}}} else {{ {body} }}" if idx else
                       f"{indent}if true {{ {body} }}")
            continue
        conds = []
        for alt in split_top_level(pattern, "|"):
            rng = re.fullmatch(r"(-?\d+(?:\.\d+)?)\.\.=(-?\d+(?:\.\d+)?)", alt)
            rng2 = re.fullmatch(r"(-?\d+(?:\.\d+)?)\.\.(-?\d+(?:\.\d+)?)", alt)
            if rng:
                conds.append(f"({subject} >= {rng.group(1)} && {subject} <= {rng.group(2)})")
            elif rng2:
                conds.append(f"({subject} >= {rng2.group(1)} && {subject} < {rng2.group(2)})")
            else:
                conds.append(f"{subject} == {expand_expr(alt)}")
        cond = " || ".join(conds)
        kw = "if" if idx == 0 else "} elif"
        out.append(f"{indent}{kw} {cond} {{ {body}")
    if arms[-1][0] != "_":
        out[-1] += " }"
    return out, i


def transpile(source, line_comments=False):
    lines = source.splitlines()
    out, tmp_counter, i = [], [0], 0
    while i < len(lines):
        raw = lines[i]
        line_no = i + 1
        i += 1
        if not raw.strip():
            out.append("")
            continue
        indent = raw[:len(raw) - len(raw.lstrip())]
        code, comment = split_comment(raw.strip())
        if not code:  # comment-only line: pass through
            out.append(indent + comment)
            continue
        m = re.fullmatch(r"when\s+(.+?)\s*\{", code)
        if m:
            subject = expand_expr(m.group(1))
            if line_comments:
                out.append(f"{indent}// sgx:{line_no}")
            block, i = transpile_when(lines, i, indent, subject, tmp_counter)
            out.extend(block)
            continue
        try:
            produced = transpile_line(code, indent, line_no, tmp_counter)
        except SugarError as e:
            if e.line_no == 0:
                raise SugarError(line_no, str(e).split(": ", 1)[-1])
            raise
        if line_comments and produced != [raw.rstrip()]:
            out.append(f"{indent}// sgx:{line_no}")
        if comment and produced:
            produced[-1] = produced[-1] + "  " + comment
        out.extend(produced)
    return "\n".join(out) + ("\n" if out else "")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", help=".sgx file, or - for stdin")
    ap.add_argument("-o", "--output", help="output .scargox (default stdout)")
    ap.add_argument("--check", action="store_true",
                    help="transpile only; exit non-zero on sugar errors")
    ap.add_argument("--line-comments", action="store_true",
                    help="emit // sgx:<line> before transformed lines "
                         "(maps compiler errors back to the .sgx source)")
    args = ap.parse_args(argv)
    source = sys.stdin.read() if args.input == "-" else \
        open(args.input, encoding="utf-8").read()
    try:
        result = transpile(source, line_comments=args.line_comments)
    except SugarError as e:
        print(f"sugar: {args.input}:{e}", file=sys.stderr)
        return 1
    if args.check:
        return 0
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(result)
    else:
        sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
