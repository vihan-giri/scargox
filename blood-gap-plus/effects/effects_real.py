"""Effects checker + service-swap runner for real Scargox source.

What this is (additions-only prototype, stdlib only):
  * Parses actual .scargox files (tokenizer-aware: calls inside strings
    and comments do NOT count, unlike a regex scan).
  * Infers per-function `needs` (services) and `fails` (error kinds),
    transitively through user functions, to a fixpoint (recursion-safe).
  * Compares inference against declarations written as comments, which
    the existing Scargox compiler already accepts:
        // needs: Fs, Clock
        // fails: IoError
        fn greet(path) { ... }
    The checker also accepts the future signature form
    `fn greet(path) needs {Fs} fails {IoError} { ... }`, but that form
    is checker-only today: it is NOT claimed to parse in the native
    compiler (native build/run was not executed for this change).
  * Runs a Scargox program (documented subset, see scargox_subset in
    this file) with services swapped via a provide{}-style registry:
    the same source runs against MemFs+FixedClock in tests and against
    real disk+system clock in production, with no source change.

Honest limits: this is tooling, not compiler integration. Inference is
name-based over known builtins; calls through values, library imports
and the plain-English sentence form are reported as unknown, not
guessed. The runner compiles a subset (fn/if/elif/else/while/for,
assignment, arithmetic, string concat, calls, print) to Python; it is
not the native Scargox compiler and does not prove native behaviour.
"""
import argparse
import json
import os
import re
import sys
import time

# ---------------------------------------------------------------- effects map
# builtin name -> (service, error kind it can raise or None)
BUILTIN_EFFECTS = {}
def _reg(service, fails, names):
    for n in names.split():
        BUILTIN_EFFECTS[n] = (service, fails)

_reg("Fs", "IoError",
     "read read_file save write_file append_file delete_file list_dir "
     "file_exists make_dir is_dir file_size rename_file copy_file "
     "file_mtime write_bytes write_packed_bytes_at make_executable "
     "pack_file unpack_file zip_append static_files store")
_reg("Clock", None, "time_ms sleep_ms")
_reg("Net", "NetError",
     "https_get tcp_listen tcp_accept tcp_read tcp_write tcp_close start")
_reg("Random", None, "random_range seed_random rand_fill")
_reg("Env", None, "env arg argc current_dir")
_reg("Process", "ProcessError",
     "run_cmd fork_process process_id reap_children wait_children exit")
_reg("Console", None, "print println write print_err")
_reg("Console", "IoError", "input input_int ask")
_reg("Db", "DbError", "db_open db_exec db_query")
_reg("Web", None, "website page api theme feature not_found brand hero "
     "section grid statband cards menu pricing gallery quotes faq stats "
     "table chart steps checklist strip searchbox tabs paginate form cta "
     "block")
_reg("Game", None, "game trees coins houses play engine engine_game engine_play")
_reg("Anime", "IoError",
     "anime episode scene shot character act rig keyframe ik expression "
     "outfit mocap camera camera_key lens focus particles weather vfx rain "
     "steam transition place layer grade dialogue subtitle music sound "
     "voice title_card credits fps export_video export_frames turnaround "
     "quality_check auto_anime")
_reg("Ai", None, "llm train generate llm_params llm_loss")

PURE_BUILTINS = set(
    "len upper lower trim replace count count_words str_contains substr "
    "index_of starts_with ends_with parse_int parse_float str_of_int "
    "str_of_float chr sqrt pow abs min max floor ceil log exp tanh "
    "text_hash float_bits bits_float cpu_count join_parts zeros ones fill "
    "zeros32 ones32 fill32 push pop sum dot matmul matmul_at matmul_bt "
    "relu softmax adam zero add_to copy_to scale attention attention_grad "
    "embed embed_grad add_bias bias_grad relu_grad shared_zeros copy_range "
    "zero_range raster_spans downsample_pack array_new array_push_int "
    "array_push_str array_get_int array_get_str array_set_int "
    "array_set_str array_len array_clear array_resize array_join byte_at "
    "slice dict set_key get_num get_str has_key json_parse json_num "
    "json_str".split())

KEYWORDS = set("fn if elif else while for in to repeat times return break "
               "continue let mut true false and or not import use the "
               "library record needs fails".split())

# ---------------------------------------------------------------- tokenizer
TOKEN_RE = re.compile(r"""
    (?P<ws>\s+)
  | (?P<comment>//[^\n]*|\#[^\n]*)
  | (?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
  | (?P<number>\d+\.\d+|\d+)
  | (?P<ident>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<op>\.\.=|\.\.|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|/=|<<|>>|->|[{}()\[\],;:=+\-*/%<>!&|^.])
""", re.VERBOSE)

class Token:
    __slots__ = ("kind", "text", "line")
    def __init__(self, kind, text, line):
        self.kind, self.text, self.line = kind, text, line
    def __repr__(self):
        return f"<{self.kind} {self.text!r} @{self.line}>"

def tokenize(src):
    toks, pos, line = [], 0, 1
    while pos < len(src):
        m = TOKEN_RE.match(src, pos)
        if not m:
            raise SyntaxError(f"line {line}: cannot tokenize {src[pos:pos+20]!r}")
        kind = m.lastgroup
        text = m.group()
        if kind not in ("ws",):
            toks.append(Token(kind, text, line))
        line += text.count("\n")
        pos = m.end()
    toks.append(Token("eof", "", line))
    return toks

ANN_RE = re.compile(r"(needs|fails)\s*:\s*([A-Za-z][A-Za-z0-9_, ]*)")

def _parse_annotations(toks):
    """comment token index -> (kind, set) ; also returns code tokens."""
    ann = {}
    code = []
    for t in toks:
        if t.kind == "comment":
            m = ANN_RE.search(t.text)
            if m:
                vals = {s.strip() for s in m.group(2).split(",") if s.strip()}
                ann.setdefault(len(code), []).append((m.group(1), vals, t.line))
        else:
            code.append(t)
    return code, ann

# ---------------------------------------------------------------- parsing fns
class FnInfo:
    def __init__(self, name, line, params, body_toks, decl_needs, decl_fails):
        self.name, self.line, self.params = name, line, params
        self.body = body_toks
        self.decl_needs, self.decl_fails = decl_needs, decl_fails
        self.calls = []          # (name, line)
        self.inferred_needs, self.inferred_fails = set(), set()
        self.unknown_calls = set()

def _match(toks, i, open_t, close_t):
    depth = 0
    while i < len(toks):
        if toks[i].text == open_t:
            depth += 1
        elif toks[i].text == close_t:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SyntaxError(f"unbalanced {open_t}{close_t}")

def parse_program(src):
    """Return (functions dict, top-level body tokens)."""
    toks, ann = _parse_annotations(tokenize(src))
    fns, toplevel = {}, []
    pending = {"needs": set(), "fails": set()}
    i = 0
    while i < len(toks) and toks[i].kind != "eof":
        for kind, vals, _line in ann.get(i, []):
            pending[kind] = vals
        t = toks[i]
        if t.text == "fn" and i + 2 < len(toks) and toks[i + 1].kind == "ident":
            name, line = toks[i + 1].text, t.line
            j = i + 2
            params = []
            if toks[j].text == "(":
                k = _match(toks, j, "(", ")")
                params = [x.text for x in toks[j + 1:k]
                          if x.kind == "ident" and x.text not in
                          ("i64", "i32", "f64", "f32", "bool", "str")]
                j = k + 1
            # optional return type, optional needs{}/fails{} signature form
            decl_needs, decl_fails = set(pending["needs"]), set(pending["fails"])
            while j < len(toks) and toks[j].text != "{":
                if toks[j].text in ("needs", "fails") and toks[j + 1].text == "{":
                    k = _match(toks, j + 1, "{", "}")
                    vals = {x.text for x in toks[j + 2:k] if x.kind == "ident"}
                    (decl_needs if toks[j].text == "needs" else decl_fails).update(vals)
                    j = k + 1
                else:
                    j += 1
            if j >= len(toks) or toks[j].text != "{":
                raise SyntaxError(f"line {line}: fn {name} has no body")
            k = _match(toks, j, "{", "}")
            fns[name] = FnInfo(name, line, params, toks[j + 1:k],
                               decl_needs, decl_fails)
            pending = {"needs": set(), "fails": set()}
            i = k + 1
        else:
            toplevel.append(t)
            i += 1
    if toplevel:
        fns["<toplevel>"] = FnInfo("<toplevel>", toplevel[0].line, [],
                                   toplevel, set(), set())
    for fn in fns.values():
        body = fn.body
        for idx, tok in enumerate(body):
            if tok.kind == "ident" and idx + 1 < len(body) \
                    and body[idx + 1].text == "(" and tok.text not in KEYWORDS:
                fn.calls.append((tok.text, tok.line))
    return fns

# ---------------------------------------------------------------- checker
def check_source(src, filename="<source>"):
    fns = parse_program(src)
    for fn in fns.values():
        for call, _line in fn.calls:
            if call in BUILTIN_EFFECTS:
                svc, fails = BUILTIN_EFFECTS[call]
                fn.inferred_needs.add(svc)
                if fails:
                    fn.inferred_fails.add(fails)
            elif call not in PURE_BUILTINS and call not in fns \
                    and call != fn.name:
                fn.unknown_calls.add(call)
    # transitive closure through user functions (fixpoint; recursion-safe)
    changed = True
    while changed:
        changed = False
        for fn in fns.values():
            for call, _ in fn.calls:
                if call in fns:
                    before = (len(fn.inferred_needs), len(fn.inferred_fails))
                    fn.inferred_needs |= fns[call].inferred_needs
                    fn.inferred_fails |= fns[call].inferred_fails
                    if before != (len(fn.inferred_needs), len(fn.inferred_fails)):
                        changed = True
    errors, warnings, report = [], [], {}
    for name, fn in fns.items():
        report[name] = {
            "line": fn.line,
            "declared_needs": sorted(fn.decl_needs),
            "inferred_needs": sorted(fn.inferred_needs),
            "declared_fails": sorted(fn.decl_fails),
            "inferred_fails": sorted(fn.inferred_fails),
            "unknown_calls": sorted(fn.unknown_calls),
        }
        if name == "<toplevel>":
            continue  # entry point may use anything; still reported above
        for svc in sorted(fn.inferred_needs - fn.decl_needs):
            errors.append({
                "code": "effect_undeclared", "file": filename, "fn": name,
                "service": svc, "line": fn.line,
                "message": f"{name} needs {svc} but does not declare it",
                "fix": f"add '// needs: {svc}' above fn {name}"})
        for err in sorted(fn.inferred_fails - fn.decl_fails):
            errors.append({
                "code": "fails_undeclared", "file": filename, "fn": name,
                "error": err, "line": fn.line,
                "message": f"{name} can fail with {err} but does not declare it",
                "fix": f"add '// fails: {err}' above fn {name}"})
        for svc in sorted(fn.decl_needs - fn.inferred_needs):
            warnings.append({
                "code": "effect_unused", "file": filename, "fn": name,
                "service": svc, "line": fn.line,
                "message": f"{name} declares {svc} but never uses it"})
        for call in sorted(fn.unknown_calls):
            warnings.append({
                "code": "unknown_call", "file": filename, "fn": name,
                "call": call, "line": fn.line,
                "message": f"{name} calls unknown {call}(); effects not inferred "
                           f"(library import or value call?)"})
    return {"file": filename, "ok": not errors, "functions": report,
            "errors": errors, "warnings": warnings}

def check_file(path):
    with open(path, encoding="utf-8") as fh:
        return check_source(fh.read(), filename=path)

# ------------------------------------------------- subset compiler + runner
class ScargoxError(Exception):
    """Raised by a service; `kind` is the declared fails{} error kind."""
    def __init__(self, kind, message):
        super().__init__(message)
        self.kind = kind

def _sdiv(a, b):
    if isinstance(a, float) or isinstance(b, float):
        return a / b
    if b == 0:
        raise ScargoxError("DivByZero", "division by zero")
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q

def _smod(a, b):
    if b == 0:
        raise ScargoxError("DivByZero", "modulo by zero")
    return a - _sdiv(a, b) * b

def _fmt(v):
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v)

def _sadd(a, b):
    if isinstance(a, str) or isinstance(b, str):
        return _fmt(a) + _fmt(b)
    return a + b

class _Parser:
    """Recursive-descent parser for the documented Scargox subset."""
    def __init__(self, toks):
        self.toks = [t for t in toks if t.kind != "comment"]
        self.i = 0
    def peek(self):
        return self.toks[self.i]
    def next(self):
        t = self.toks[self.i]; self.i += 1; return t
    def expect(self, text):
        t = self.next()
        if t.text != text:
            raise SyntaxError(f"line {t.line}: expected {text!r}, got {t.text!r}")
        return t
    def accept(self, text):
        if self.peek().text == text:
            self.next(); return True
        return False

    def program(self):
        items = []
        while self.peek().kind != "eof":
            if self.peek().text == "fn":
                items.append(self.fn_def())
            else:
                items.append(("stmt", self.statement()))
        return items

    def fn_def(self):
        self.expect("fn")
        name = self.next().text
        self.expect("(")
        params = []
        while self.peek().text != ")":
            p = self.next()
            if p.kind == "ident":
                params.append(p.text)
            if self.peek().text == ":":
                self.next(); self.next()  # skip type
            self.accept(",")
        self.expect(")")
        if self.peek().text == "->":
            self.next(); self.next()
        while self.peek().text in ("needs", "fails"):  # checker-only form
            self.next()
            depth = 0
            while True:
                t = self.next()
                if t.text == "{":
                    depth += 1
                elif t.text == "}":
                    depth -= 1
                    if depth == 0:
                        break
        body = self.block()
        return ("fn", name, params, body)

    def block(self):
        self.expect("{")
        stmts = []
        while self.peek().text != "}":
            if self.peek().kind == "eof":
                raise SyntaxError("unterminated block")
            if self.accept(";"):
                continue
            stmts.append(self.statement())
        self.expect("}")
        return stmts

    def statement(self):
        t = self.peek()
        if t.text == "return":
            self.next()
            if self.peek().text in ("}", ";") or self.peek().kind == "eof":
                self.accept(";")
                return ("return", None)
            e = self.expr(); self.accept(";")
            return ("return", e)
        if t.text == "if":
            self.next()
            cond = self.expr()
            then = self.block()
            elifs = []
            while self.peek().text == "elif":
                self.next(); c = self.expr(); elifs.append((c, self.block()))
            els = self.block() if self.accept("else") else []
            return ("if", cond, then, elifs, els)
        if t.text == "while":
            self.next(); cond = self.expr()
            return ("while", cond, self.block())
        if t.text == "for":
            self.next(); var = self.next().text
            self.expect("in")
            lo = self.expr()
            if self.accept("..="):
                hi = self.expr(); return ("for_range", var, lo, hi, True, self.block())
            if self.accept(".."):
                hi = self.expr(); return ("for_range", var, lo, hi, False, self.block())
            if self.accept("to"):
                hi = self.expr(); return ("for_range", var, lo, hi, True, self.block())
            return ("for_each", var, lo, self.block())
        if t.text in ("break", "continue"):
            self.next(); self.accept(";")
            return (t.text,)
        if t.text in ("let", "mut"):
            self.next()
            if self.peek().text == "mut":
                self.next()
            return self.statement()
        # assignment or expression statement
        save = self.i
        if t.kind == "ident" and self.toks[self.i + 1].text in \
                ("=", "+=", "-=", "*=", "/="):
            name = self.next().text
            op = self.next().text
            e = self.expr(); self.accept(";")
            return ("assign", name, op, e)
        self.i = save
        e = self.expr(); self.accept(";")
        return ("expr", e)

    # expressions, lowest precedence first
    def expr(self):
        return self._bin(self._and, ("||",))
    def _and(self):
        return self._bin(self._eq, ("&&",))
    def _eq(self):
        return self._bin(self._cmp, ("==", "!="))
    def _cmp(self):
        return self._bin(self._add, ("<", "<=", ">", ">="))
    def _add(self):
        return self._bin(self._mul, ("+", "-"))
    def _mul(self):
        return self._bin(self._unary, ("*", "/", "%"))
    def _bin(self, sub, ops):
        left = sub()
        while self.peek().text in ops:
            op = self.next().text
            left = ("bin", op, left, sub())
        return left
    def _unary(self):
        if self.peek().text in ("!", "-"):
            op = self.next().text
            return ("un", op, self._unary())
        return self._postfix()
    def _postfix(self):
        e = self._atom()
        while True:
            if self.peek().text == "(" and e[0] == "name":
                self.next()
                args = []
                while self.peek().text != ")":
                    args.append(self.expr())
                    if not self.accept(","):
                        break
                self.expect(")")
                e = ("call", e[1], args)
            elif self.peek().text == "[":
                self.next(); idx = self.expr(); self.expect("]")
                e = ("index", e, idx)
            elif self.peek().text == ".":
                self.next(); field = self.next().text
                e = ("attr", e, field)
            else:
                return e
    def _atom(self):
        t = self.next()
        if t.kind == "number":
            return ("lit", float(t.text) if "." in t.text else int(t.text))
        if t.kind == "string":
            return ("lit", _unquote(t.text))
        if t.text == "(":
            e = self.expr(); self.expect(")")
            return e
        if t.text == "[":
            items = []
            while self.peek().text != "]":
                items.append(self.expr())
                if not self.accept(","):
                    break
            self.expect("]")
            return ("list", items)
        if t.kind == "ident":
            if t.text == "true":
                return ("lit", True)
            if t.text == "false":
                return ("lit", False)
            return ("name", t.text)
        raise SyntaxError(f"line {t.line}: unexpected {t.text!r}")

def _unquote(s):
    body = s[1:-1]
    return (body.replace("\\n", "\n").replace("\\t", "\t")
            .replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\"))

def _gen_expr(e):
    kind = e[0]
    if kind == "lit":
        return repr(e[1])
    if kind == "name":
        return e[1]
    if kind == "list":
        return "[" + ", ".join(_gen_expr(x) for x in e[1]) + "]"
    if kind == "call":
        return f"{e[1]}(" + ", ".join(_gen_expr(a) for a in e[2]) + ")"
    if kind == "index":
        return f"{_gen_expr(e[1])}[{_gen_expr(e[2])}]"
    if kind == "attr":
        return f"{_gen_expr(e[1])}.{e[2]}"
    if kind == "un":
        return f"(not {_gen_expr(e[2])})" if e[1] == "!" else f"(-{_gen_expr(e[2])})"
    if kind == "bin":
        op, l, r = e[1], _gen_expr(e[2]), _gen_expr(e[3])
        if op == "&&":
            return f"({l} and {r})"
        if op == "||":
            return f"({l} or {r})"
        if op == "+":
            return f"_sadd({l}, {r})"
        if op == "/":
            return f"_sdiv({l}, {r})"
        if op == "%":
            return f"_smod({l}, {r})"
        return f"({l} {op} {r})"
    raise SyntaxError(f"bad expression {e!r}")

def _gen_block(stmts, indent, out):
    pad = "    " * indent
    if not stmts:
        out.append(pad + "pass")
        return
    for idx, s in enumerate(stmts):
        kind = s[0]
        if kind == "return":
            out.append(pad + "return" + ("" if s[1] is None
                                         else " " + _gen_expr(s[1])))
        elif kind == "assign":
            _, name, op, e = s
            if op == "=":
                out.append(f"{pad}{name} = {_gen_expr(e)}")
            elif op == "+=":
                out.append(f"{pad}{name} = _sadd({name}, {_gen_expr(e)})")
            elif op == "/=":
                out.append(f"{pad}{name} = _sdiv({name}, {_gen_expr(e)})")
            else:
                out.append(f"{pad}{name} {op} {_gen_expr(e)}")
        elif kind == "expr":
            out.append(pad + _gen_expr(s[1]))
        elif kind == "if":
            _, cond, then, elifs, els = s
            out.append(f"{pad}if {_gen_expr(cond)}:")
            _gen_block(then, indent + 1, out)
            for c, b in elifs:
                out.append(f"{pad}elif {_gen_expr(c)}:")
                _gen_block(b, indent + 1, out)
            if els:
                out.append(pad + "else:")
                _gen_block(els, indent + 1, out)
        elif kind == "while":
            out.append(f"{pad}while {_gen_expr(s[1])}:")
            _gen_block(s[2], indent + 1, out)
        elif kind == "for_range":
            _, var, lo, hi, incl, body = s
            end = f"({_gen_expr(hi)} + 1)" if incl else _gen_expr(hi)
            out.append(f"{pad}for {var} in range({_gen_expr(lo)}, {end}):")
            _gen_block(body, indent + 1, out)
        elif kind == "for_each":
            out.append(f"{pad}for {s[1]} in {_gen_expr(s[2])}:")
            _gen_block(s[3], indent + 1, out)
        elif kind in ("break", "continue"):
            out.append(pad + kind)
        else:
            raise SyntaxError(f"bad statement {s!r}")

def compile_subset(src, builtins):
    """Compile Scargox-subset source to Python callables.

    Returns namespace dict: user functions + '__main__' for top-level
    statements (or fn main if defined and no top-level code)."""
    items = _Parser(tokenize(src)).program()
    lines, toplevel = [], []
    for item in items:
        if item[0] == "fn":
            _, name, params, body = item
            lines.append(f"def {name}({', '.join(params)}):")
            body = list(body)
            if body and body[-1][0] == "expr":
                body[-1] = ("return", body[-1][1])  # implicit return
            _gen_block(body, 1, lines)
        else:
            toplevel.append(item[1])
    if toplevel:
        lines.append("def __main__():")
        _gen_block(toplevel, 1, lines)
    code = compile("\n".join(lines) + "\n", "<scargox-subset>", "exec")
    ns = {"_sadd": _sadd, "_sdiv": _sdiv, "_smod": _smod}
    ns.update(builtins)
    exec(code, ns)  # our own generated code from parsed subset only
    return ns

def pure_builtins():
    import math
    return {
        "len": len, "upper": str.upper, "lower": str.lower,
        "trim": str.strip, "abs": abs, "min": min, "max": max,
        "sqrt": math.sqrt, "pow": lambda a, b: a ** b,
        "floor": math.floor, "ceil": math.ceil,
        "parse_int": lambda s: int(str(s).strip()),
        "parse_float": lambda s: float(str(s).strip()),
        "str_of_int": str, "str_of_float": str,
        "str_contains": lambda s, sub: sub in s,
        "substr": lambda s, start, count: s[start:start + count],
        "index_of": lambda s, sub: s.find(sub),
        "starts_with": lambda s, p: s.startswith(p),
        "ends_with": lambda s, p: s.endswith(p),
        "replace": lambda s, a, b: s.replace(a, b),
        "count_words": lambda s: len(s.split()),
        "chr": chr,
    }

# ---------------------------------------------------------------- services
class MemFs:
    """In-memory Fs service: zero disk I/O, deterministic."""
    def __init__(self, files=None):
        self.files = dict(files or {})
    def builtins(self):
        def read_file(path):
            if path not in self.files:
                raise ScargoxError("IoError", f"no such file: {path}")
            return self.files[path]
        def write_file(path, text):
            self.files[path] = text
            return True
        return {"read": read_file, "read_file": read_file,
                "save": write_file, "write_file": write_file,
                "append_file": lambda p, t: write_file(p, self.files.get(p, "") + t),
                "file_exists": lambda p: p in self.files,
                "delete_file": lambda p: bool(self.files.pop(p, None) is not None),
                "list_dir": lambda p=".": sorted(self.files)}

class DiskFs:
    """Real Fs service rooted at a directory (paths confined to root)."""
    def __init__(self, root):
        self.root = os.path.abspath(root)
    def _path(self, path):
        full = os.path.abspath(os.path.join(self.root, path))
        if not full.startswith(self.root + os.sep) and full != self.root:
            raise ScargoxError("IoError", f"path escapes root: {path}")
        return full
    def builtins(self):
        def read_file(path):
            try:
                with open(self._path(path), encoding="utf-8") as fh:
                    return fh.read()
            except OSError as e:
                raise ScargoxError("IoError", str(e))
        def write_file(path, text):
            try:
                with open(self._path(path), "w", encoding="utf-8") as fh:
                    fh.write(text)
                return True
            except OSError as e:
                raise ScargoxError("IoError", str(e))
        return {"read": read_file, "read_file": read_file,
                "save": write_file, "write_file": write_file,
                "append_file": lambda p, t: write_file(p, read_file(p) + t)
                if os.path.exists(self._path(p)) else write_file(p, t),
                "file_exists": lambda p: os.path.exists(self._path(p)),
                "delete_file": lambda p: (os.remove(self._path(p)), True)[1],
                "list_dir": lambda p=".": sorted(os.listdir(self._path(p)))}

class FixedClock:
    def __init__(self, now_ms):
        self.now_ms = now_ms
        self.slept = []
    def builtins(self):
        return {"time_ms": lambda: self.now_ms,
                "sleep_ms": lambda n: self.slept.append(n)}

class RealClock:
    def builtins(self):
        return {"time_ms": lambda: int(time.time() * 1000),
                "sleep_ms": lambda n: time.sleep(n / 1000.0)}

class CaptureConsole:
    def __init__(self):
        self.lines = []
    def builtins(self):
        def emit(*args):
            self.lines.append(" ".join(_fmt(a) for a in args))
        return {"print": emit, "println": emit,
                "write": lambda s: self.lines.append(_fmt(s)),
                "print_err": emit,
                "input": lambda: (_ for _ in ()).throw(
                    ScargoxError("IoError", "no stdin in this runner")),
                "ask": lambda prompt="": (_ for _ in ()).throw(
                    ScargoxError("IoError", "no stdin in this runner"))}

class Provide:
    """provide{}-style registry: swap service implementations by name."""
    def __init__(self):
        self.impls = {}
    def provide(self, service, impl):
        self.impls[service] = impl
        return self
    def builtins(self):
        out = {}
        for impl in self.impls.values():
            out.update(impl.builtins())
        return out

def run_with_services(src, provide):
    """Check, then run top-level (or main) with swapped services.

    Returns {"output": [...], "check": report}. Raises ScargoxError if a
    needed service was not provided, or if the program raises an error
    kind no function declared in fails{}."""
    report = check_source(src)
    if not report["ok"]:
        raise ScargoxError("EffectError",
                           "undeclared effects: " +
                           "; ".join(e["message"] for e in report["errors"]))
    needed = set()
    for info in report["functions"].values():
        needed |= set(info["inferred_needs"])
    missing = needed - set(provide.impls)
    if missing:
        raise ScargoxError("EffectError",
                           f"no implementation provided for: {sorted(missing)}")
    console = provide.impls.get("Console")
    builtins = pure_builtins()
    builtins.update(provide.builtins())
    ns = compile_subset(src, builtins)
    declared_fails = set()
    for info in report["functions"].values():
        declared_fails |= set(info["declared_fails"])
    try:
        if "__main__" in ns:
            ns["__main__"]()
        elif "main" in ns:
            ns["main"]()
    except ScargoxError as e:
        if e.kind not in declared_fails:
            raise ScargoxError(
                "EffectError",
                f"program failed with {e.kind} ({e}) which no function "
                f"declared in fails{{}}") from e
        raise
    return {"output": list(console.lines) if console else [],
            "check": report}

# ---------------------------------------------------------------- CLI / demo
def _demo():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "demo.scargox"), encoding="utf-8") as fh:
        src = fh.read()
    print("== check demo.scargox ==")
    print(json.dumps(check_source(src, "demo.scargox"), indent=2))
    fake = (Provide().provide("Fs", MemFs({"note.txt": "from-memory"}))
            .provide("Clock", FixedClock(1234))
            .provide("Console", CaptureConsole()))
    print("== run with MemFs + FixedClock(1234) ==")
    print(run_with_services(src, fake)["output"])
    import tempfile
    with tempfile.TemporaryDirectory() as root:
        with open(os.path.join(root, "note.txt"), "w", encoding="utf-8") as fh:
            fh.write("from-disk")
        real = (Provide().provide("Fs", DiskFs(root))
                .provide("Clock", RealClock())
                .provide("Console", CaptureConsole()))
        print("== same source, DiskFs + RealClock ==")
        print(run_with_services(src, real)["output"])
    print("effects demo OK: same .scargox source, services swapped")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["check", "demo"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.command == "demo":
        _demo()
        return 0
    if not args.files:
        ap.error("check needs at least one .scargox file")
    reports = [check_file(f) for f in args.files]
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        for r in reports:
            print(f"{r['file']}: {'OK' if r['ok'] else 'EFFECT ERRORS'}")
            for name, info in r["functions"].items():
                print(f"  {name} (line {info['line']}): "
                      f"needs={info['inferred_needs']} "
                      f"fails={info['inferred_fails']}")
            for e in r["errors"]:
                print(f"  ERROR {e['code']}: {e['message']} -- {e['fix']}")
            for w in r["warnings"]:
                print(f"  warn {w['code']}: {w['message']}")
    return 0 if all(r["ok"] for r in reports) else 1

if __name__ == "__main__":
    sys.exit(main())
