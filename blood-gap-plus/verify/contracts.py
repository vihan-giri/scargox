#!/usr/bin/env python3
"""Refinement types + requires/ensures contracts for real Scargox source.

Annotation syntax (comments, so the source stays plain Scargox):
  // @type Month = i64 where self >= 1 && self <= 12
  // @param set_month.m: Month
  // @requires withdraw(balance, amount): amount > 0 && amount <= balance
  // @ensures  withdraw(balance, amount): result >= 0
  // @returns  label(n): str      (only if a value fn has no -> type
  //                                and does not return i64)

What is real here, on the actual program text:
  * STATIC: literal call arguments are evaluated against @param
    refinements, @requires, and check_<Type>(literal) at check time —
    `set_month(13)` is rejected before anything runs, with a stable-code
    diagnostic (same shape as scargox_diagnostics.py).
  * RUNTIME: `build` emits an instrumented .scargox program: a generated
    check_<Type>(v) boundary guard per refinement, and each contracted
    fn is renamed to __contract_orig_<fn> behind a wrapper with the same
    signature that checks @param/@requires on entry and @ensures on exit,
    printing the violated contract and exiting 2. The instrumented
    program is compiled and run by the real Scargox compiler.
  * Annotation expressions are restricted to comparisons, arithmetic,
    &&/||/!, parentheses, identifiers, numbers and len/abs/min/max —
    anything else is a `contract_invalid` diagnostic, so an annotation
    cannot smuggle arbitrary calls into the generated program.

Honest limits: this is NOT proof (Blood's own caveat for contracts) and
NOT compiler-integrated refinement typing — a non-literal value is only
caught at runtime, and `m: Month` cannot be written as a parameter type
(the compiler would treat Month as a record). Static evaluation covers
literal arguments only. Recursion into a contracted fn goes through the
wrapper, so contracts are re-checked per recursive call.

Usage:
  python3 contracts.py check [--json] <file.scargox>
  python3 contracts.py build <file.scargox> -o <out.scargox>
  python3 contracts.py run <file.scargox> [-- args...]   (build to temp + run)
"""
import ast, json, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from scargox_diagnostics import diagnostic, ROOT

TYPE_RE = re.compile(r"//\s*@type\s+(\w+)\s*=\s*(\w+)\s+where\s+(.+)$", re.M)
PARAM_RE = re.compile(r"//\s*@param\s+(\w+)\.(\w+)\s*:\s*(\w+)\s*$", re.M)
CONTRACT_RE = re.compile(r"//\s*@(requires|ensures)\s+(\w+)\s*\(([^)]*)\)\s*:\s*(.+)$", re.M)
RETURNS_RE = re.compile(r"//\s*@returns\s+(\w+)(?:\([^)]*\))?\s*:\s*(\w+)\s*$", re.M)
FN_RE = re.compile(r"^(\s*)fn\s+(\w+)\s*\(([^)]*)\)\s*(->\s*\w+)?\s*\{", re.M)
ALLOWED_CALLS = {"len", "abs", "min", "max"}
EXPR_OK = re.compile(r"^[\w\s\.\+\-\*/%<>=!&|(),]+$")


def _expr_problem(expr):
    if not EXPR_OK.match(expr) or ";" in expr:
        return "only comparisons/arithmetic/&&/||/!/parens allowed"
    for name in re.findall(r"(\w+)\s*\(", expr):
        if name not in ALLOWED_CALLS:
            return f"call to {name}() not allowed in a contract expression"
    return None


def parse(source: str):
    """Return (types, params, contracts, functions, diagnostics)."""
    types = {m.group(1): {"base": m.group(2), "where": m.group(3).strip(),
                          "line": source[:m.start()].count("\n") + 1}
             for m in TYPE_RE.finditer(source)}
    params = [(m.group(1), m.group(2), m.group(3)) for m in PARAM_RE.finditer(source)]
    contracts = {}
    for m in CONTRACT_RE.finditer(source):
        kind, fn, args, expr = m.group(1), m.group(2), m.group(3), m.group(4).strip()
        c = contracts.setdefault(fn, {"requires": [], "ensures": [],
                                      "args": [a.strip() for a in args.split(",") if a.strip()]})
        c[kind].append(expr)
    functions = {}
    for m in FN_RE.finditer(source):
        raw = [p.strip() for p in m.group(3).split(",") if p.strip()]
        functions[m.group(2)] = {
            "params": [p.split(":")[0].strip() for p in raw], "raw_params": raw,
            "ret": (m.group(4) or "").strip(), "line": source[:m.start()].count("\n") + 1,
            "span": m.span()}
    diags = []
    def bad(msg, line=None):
        diags.append(diagnostic("contract_invalid", msg, line=line,
                                fix_text="fix the annotation; see contracts.py header"))
    for name, t in types.items():
        if p := _expr_problem(t["where"]):
            bad(f"@type {name}: {p}", t["line"])
    for fn, param, tname in params:
        if tname not in types:
            bad(f"@param {fn}.{param}: unknown refinement type {tname}")
        if fn not in functions:
            bad(f"@param {fn}.{param}: no fn {fn} in this file")
        elif param not in functions[fn]["params"]:
            bad(f"@param {fn}.{param}: {fn} has no parameter {param}")
    for fn, c in contracts.items():
        if fn not in functions:
            bad(f"contract for unknown fn {fn}")
        elif c["args"] != functions[fn]["params"]:
            bad(f"contract args {c['args']} != {fn} parameters {functions[fn]['params']}")
        for expr in c["requires"] + c["ensures"]:
            if p := _expr_problem(expr):
                bad(f"contract on {fn}: {p}")
    for m in RETURNS_RE.finditer(source):
        if m.group(1) in functions:
            functions[m.group(1)]["declared_ret"] = m.group(2)
        else:
            bad(f"@returns for unknown fn {m.group(1)}")
    return types, params, contracts, functions, diags


# --- static evaluation of literal arguments -------------------------------
def _literal_value(text):
    """Value of a literal numeric expression like `13`, `0 - 5`, `(2+3)`,
    else None. Whitelist AST walk — no names, no calls."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return None
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand); return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod)):
            a, b = ev(node.left), ev(node.right)
            if a is None or b is None: return None
            return {ast.Add: a+b, ast.Sub: a-b, ast.Mult: a*b,
                    ast.Div: a/b if b else None, ast.Mod: a % b if b else None}[type(node.op)]
        return None
    return ev(tree.body)


def _eval_expr(expr, env):
    """Evaluate a contract expression with literal env, or None if it
    mentions anything not in env / not whitelisted."""
    py = expr.replace("&&", " and ").replace("||", " or ")
    py = re.sub(r"!(?!=)", " not ", py)
    try:
        tree = ast.parse(py, mode="eval")
    except SyntaxError:
        return None
    def ev(node):
        if isinstance(node, ast.Constant): return node.value
        if isinstance(node, ast.Name): return env.get(node.id, _MISSING)
        if isinstance(node, ast.BoolOp):
            vals = [ev(v) for v in node.values]
            if _MISSING in vals: return _MISSING
            return all(vals) if isinstance(node.op, ast.And) else any(vals)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.Not, ast.USub)):
            v = ev(node.operand)
            return _MISSING if v is _MISSING else (not v if isinstance(node.op, ast.Not) else -v)
        if isinstance(node, ast.BinOp):
            a, b = ev(node.left), ev(node.right)
            if _MISSING in (a, b): return _MISSING
            ops = {ast.Add: lambda: a+b, ast.Sub: lambda: a-b, ast.Mult: lambda: a*b,
                   ast.Div: lambda: a/b if b else _MISSING, ast.Mod: lambda: a % b if b else _MISSING}
            fn = ops.get(type(node.op)); return fn() if fn else _MISSING
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            a, b = ev(node.left), ev(node.comparators[0])
            if _MISSING in (a, b): return _MISSING
            ops = {ast.Lt: a < b, ast.LtE: a <= b, ast.Gt: a > b, ast.GtE: a >= b,
                   ast.Eq: a == b, ast.NotEq: a != b}
            return ops.get(type(node.ops[0]), _MISSING)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id in ALLOWED_CALLS:
            vals = [ev(a) for a in node.args]
            if _MISSING in vals: return _MISSING
            return {"len": len, "abs": abs, "min": min, "max": max}[node.func.id](*vals)
        return _MISSING
    out = ev(tree.body)
    return None if out is _MISSING else out

class _Missing: pass
_MISSING = _Missing()


def _split_args(text):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([": depth += 1
        if ch in ")]": depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    if cur.strip(): parts.append(cur)
    return [p.strip() for p in parts]


def _call_sites(source, name):
    """(line, [arg texts]) for calls to name, excluding its definition."""
    sites = []
    for m in re.finditer(rf"(?<!fn )(?<!\w){re.escape(name)}\s*\(", source):
        depth, i = 1, m.end()
        while i < len(source) and depth:
            depth += {"(": 1, ")": -1}.get(source[i], 0); i += 1
        sites.append((source[:m.start()].count("\n") + 1,
                      _split_args(source[m.end():i - 1])))
    return sites


def static_check(source: str, file="<input>"):
    types, params, contracts, functions, diags = parse(source)
    for d in diags:
        d["file"] = file
    param_refine = {(fn, p): t for fn, p, t in params if t in types}
    # check_<Type>(literal)
    for tname, t in types.items():
        for line, args in _call_sites(source, f"check_{tname}"):
            if len(args) == 1 and (v := _literal_value(args[0])) is not None:
                if _eval_expr(t["where"], {"self": v}) is False:
                    diags.append(diagnostic(
                        "refinement_out_of_range",
                        f"{v} is not a valid {tname} (where {t['where']})",
                        file=file, line=line,
                        fix_text=f"pass a value satisfying: {t['where']}"))
    # contracted / refined fn calls with literal args
    for fn, fdef in functions.items():
        c = contracts.get(fn, {"requires": []})
        if not c["requires"] and not any(f == fn for f, _ in param_refine):
            continue
        for line, args in _call_sites(source, fn):
            if len(args) != len(fdef["params"]):
                continue  # arity is the compiler's diagnostic, not ours
            env = {}
            for p, a in zip(fdef["params"], args):
                if (v := _literal_value(a)) is not None:
                    env[p] = v
            for p, v in env.items():
                if (tname := param_refine.get((fn, p))) and \
                        _eval_expr(types[tname]["where"], {"self": v}) is False:
                    diags.append(diagnostic(
                        "refinement_out_of_range",
                        f"argument {p}={v} to {fn} is not a valid {tname} "
                        f"(where {types[tname]['where']})",
                        file=file, line=line,
                        fix_text=f"pass a {tname} value: {types[tname]['where']}"))
            for expr in c["requires"]:
                if _eval_expr(expr, env) is False:
                    diags.append(diagnostic(
                        "contract_requires_violated",
                        f"call to {fn} with {env} violates @requires: {expr}",
                        file=file, line=line,
                        fix_text=f"satisfy the precondition: {expr}"))
    return diags


def _typed_params(fn, fdef, contracts, param_refine, types):
    """Param list with explicit types where guards need them: declared
    types kept, refinement params get their base type, numerically
    compared params get i64. Needed because the compiler infers e.g.
    str for n in `return "n=" + n` and then rejects `n > 0` guards and
    i64 arguments. Applied to BOTH the renamed original and wrapper."""
    c = contracts.get(fn, {"requires": []})
    raw = []
    for param, raw_param in zip(fdef["params"], fdef["raw_params"]):
        if ":" in raw_param:
            raw.append(raw_param)
        elif any(param == pp for pp, _ in param_refine.get(fn, [])):
            raw.append(f"{param}: {types[dict(param_refine[fn])[param]]['base']}")
        elif any(re.search(rf"\b{param}\b\s*(<|>|<=|>=)", e) or
                 re.search(rf"(<|>|<=|>=)\s*{param}\b", e)
                 for e in c["requires"]):
            raw.append(f"{param}: i64")
        else:
            raw.append(raw_param)
    return raw


def instrument(source: str) -> str:
    """Emit runnable Scargox with runtime guards. Raises ValueError on
    invalid annotations (static literal violations are reported by
    static_check; instrumenting still works so runtime behaviour of the
    same program can be shown)."""
    types, params, contracts, functions, diags = parse(source)
    if diags:
        raise ValueError("; ".join(d["message"] for d in diags))
    param_refine = {}
    for fn, p, t in params:
        param_refine.setdefault(fn, []).append((p, t))
    contracted = set(contracts) | set(param_refine)

    out = source
    # rename definitions of contracted fns (last first to keep spans valid)
    for fn in sorted(contracted, key=lambda f: -functions[f]["span"][0]):
        s, e = functions[fn]["span"]
        head = out[s:e]
        typed = _typed_params(fn, functions[fn], contracts, param_refine, types)
        head = re.sub(r"\([^)]*\)", "(" + ", ".join(typed) + ")", head, count=1)
        out = out[:s] + head.replace(f"fn {fn}", f"fn __contract_orig_{fn}", 1) + out[e:]

    gen = ["\n// ---- generated by contracts.py: runtime guards ----"]
    for tname, t in types.items():
        gen.append(f"fn check_{tname}(v) {{")
        gen.append(f"    if !({t['where'].replace('self', 'v')}) {{")
        gen.append(f"        print_err(\"refinement violated: value is not a valid "
                   f"{tname} (where {t['where']})\")")
        gen.append("        exit(2)")
        gen.append("    }")
        gen.append("    return v")
        gen.append("}")
    for fn in sorted(contracted):
        fdef = functions[fn]
        c = contracts.get(fn, {"requires": [], "ensures": []})
        i, depth = fdef["span"][1], 1
        while i < len(source) and depth:
            depth += {"{": 1, "}": -1}.get(source[i], 0); i += 1
        body = source[fdef["span"][1]:i]
        returns_value = bool(re.search(r"return\s+[^\s}]", body)) \
            or any("result" in e for e in c["ensures"])
        raw = _typed_params(fn, fdef, contracts, param_refine, types)
        sig = f"fn {fn}({', '.join(raw)})"
        if fdef["ret"]:
            sig += f" {fdef['ret']}"
        elif returns_value:
            # Compiler infers void for `result = f(); return result`, so the
            # wrapper needs an explicit return type: @returns, else i64.
            sig += f" -> {fdef.get('declared_ret', 'i64')}"
        gen.append(sig + " {")
        for p, tname in param_refine.get(fn, []):
            where = types[tname]["where"]
            gen.append(f"    if !({where.replace('self', p)}) {{")
            gen.append(f"        print_err(\"refinement violated: {p} is not a valid "
                       f"{tname} (where {where})\")")
            gen.append("        exit(2)\n    }")
        for expr in c["requires"]:
            gen.append(f"    if !({expr}) {{")
            gen.append(f"        print_err(\"contract violated: @requires {fn}: {expr}\")")
            gen.append("        exit(2)\n    }")
        call = f"__contract_orig_{fn}({', '.join(fdef['params'])})"
        if returns_value:
            gen.append(f"    result = {call}")
            for expr in c["ensures"]:
                gen.append(f"    if !({expr}) {{")
                gen.append(f"        print_err(\"contract violated: @ensures {fn}: {expr}\")")
                gen.append("        exit(2)\n    }")
            gen.append("    return result")
        else:
            gen.append(f"    {call}")
            for expr in c["ensures"]:
                gen.append(f"    if !({expr}) {{")
                gen.append(f"        print_err(\"contract violated: @ensures {fn}: {expr}\")")
                gen.append("        exit(2)\n    }")
        gen.append("}")
    return out + "\n".join(gen) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    as_json = "--json" in rest
    rest = [a for a in rest if a != "--json"]
    if cmd == "check":
        src = pathlib.Path(rest[0]).read_text()
        diags = static_check(src, rest[0])
        if as_json:
            print(json.dumps({"ok": not diags, "diagnostics": diags}, indent=1))
        elif diags:
            from scargox_diagnostics import render
            for d in diags: print(render(d))
        else:
            print(f"ok: no static contract/refinement violations in {rest[0]}")
        return 1 if diags else 0
    if cmd == "build":
        out = rest[rest.index("-o") + 1]
        pathlib.Path(out).write_text(instrument(pathlib.Path(rest[0]).read_text()))
        print(f"instrumented: {out}")
        return 0
    if cmd == "run":
        file, args = rest[0], rest[1:]
        if args and args[0] == "--": args = args[1:]
        with tempfile.TemporaryDirectory() as td:
            built = pathlib.Path(td) / "instrumented.scargox"
            built.write_text(instrument(pathlib.Path(file).read_text()))
            r = subprocess.run([str(ROOT / "scargox"), "run", str(built), "--", *args],
                               cwd=ROOT, timeout=120)
            return r.returncode
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())
