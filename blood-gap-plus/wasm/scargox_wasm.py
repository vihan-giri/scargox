#!/usr/bin/env python3
"""Scargox -> WebAssembly compiler (subset, additions-only prototype).

Parses REAL .scargox source (the same syntax as examples/fibonacci.scargox
and the compact form in AGENTS.md) and emits a .wasm binary module by hand
(no external toolchain). This is a standalone prototype in blood-gap-plus/;
it does NOT modify or integrate with the compiler core in selfhost/.

Supported subset (everything else is a clear compile error, never a guess):
  fn name(a, b) { ... }          fn name(a: i64) -> i64 { ... }
  top-level statements (run as main) and/or fn main()
  x = expr    let x = expr    let mut x: i64 = expr    x += -= *= /= %=
  if / elif / else if / else { }     while cond { }     break / continue
  for i in A..B { }  for i in A..=B { }  for i in A to B { } (inclusive)
  repeat N times { }
  return expr        implicit return (last expression statement in a fn)
  print/println/write with integer expressions and string literals
  integers (i64), true/false, + - * / % == != < <= > >= && || ! & | ^ << >>
  and/or/not keywords, function calls (recursion included)
  builtins: abs(x), min(a,b), max(a,b)
NOT supported yet: f64, strings as values/concatenation, arrays/lists,
records, dicts, imports, website/game/android DSL, plain-English sentences.

Host imports the module needs (env.*):
  print_i64(i64)          print_str(ptr: i32, len: i32)   print_newline()
String literals live in the exported linear memory (data segment).
All user functions are exported by name; i64 values cross the JS boundary
as BigInt.

Usage: python3 scargox_wasm.py input.scargox [-o output.wasm]
"""
import re
import sys
from pathlib import Path


class CompileError(Exception):
    def __init__(self, msg, line=None):
        super().__init__(f"line {line}: {msg}" if line else msg)
        self.line = line


# ---------------------------------------------------------------- lexer
TOKEN_RE = re.compile(r"""
    (?P<ws>[ \t\r]+)
  | (?P<comment>//[^\n]*|\#[^\n]*)
  | (?P<nl>\n)
  | (?P<num>\d[\d_]*)
  | (?P<str>"(?:[^"\\]|\\.)*")
  | (?P<op>\.\.=|\.\.|->|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|/=|%=|<<|>>|[(){}<>=+\-*/%!&|^,;:.\[\]])
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
""", re.VERBOSE)

KEYWORDS = {"fn", "let", "mut", "if", "elif", "else", "while", "for", "in",
            "to", "repeat", "times", "return", "break", "continue",
            "true", "false", "and", "or", "not", "as"}


class Tok:
    __slots__ = ("kind", "val", "line")

    def __init__(self, kind, val, line):
        self.kind, self.val, self.line = kind, val, line

    def __repr__(self):
        return f"Tok({self.kind},{self.val!r},L{self.line})"


def lex(src):
    toks, line, pos = [], 1, 0
    while pos < len(src):
        m = TOKEN_RE.match(src, pos)
        if not m:
            raise CompileError(f"unexpected character {src[pos]!r}", line)
        pos = m.end()
        kind = m.lastgroup
        text = m.group()
        if kind == "nl":
            line += 1
        elif kind in ("ws", "comment"):
            pass
        elif kind == "num":
            toks.append(Tok("num", int(text.replace("_", "")), line))
        elif kind == "str":
            body = text[1:-1]
            body = (body.replace("\\n", "\n").replace("\\t", "\t")
                    .replace('\\"', '"').replace("\\\\", "\\"))
            toks.append(Tok("str", body, line))
        elif kind == "id":
            toks.append(Tok("kw" if text in KEYWORDS else "id", text, line))
        else:
            toks.append(Tok("op", text, line))
    toks.append(Tok("eof", "", line))
    return toks


# ---------------------------------------------------------------- parser
# AST nodes are tuples: (tag, line, ...)
class Parser:
    def __init__(self, toks):
        self.toks, self.i = toks, 0

    def peek(self, k=0):
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def next(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def at_op(self, v):
        t = self.peek()
        return t.kind == "op" and t.val == v

    def at_kw(self, v):
        t = self.peek()
        return t.kind == "kw" and t.val == v

    def expect_op(self, v):
        t = self.next()
        if t.kind != "op" or t.val != v:
            raise CompileError(f"expected {v!r}, got {t.val!r}", t.line)
        return t

    def expect_id(self):
        t = self.next()
        if t.kind != "id":
            raise CompileError(f"expected a name, got {t.val!r}", t.line)
        return t

    def skip_semis(self):
        while self.at_op(";"):
            self.next()

    # program := (fn_def | stmt)*
    def parse_program(self):
        fns, top = [], []
        while self.peek().kind != "eof":
            self.skip_semis()
            if self.peek().kind == "eof":
                break
            if self.at_kw("fn"):
                fns.append(self.parse_fn())
            else:
                top.append(self.parse_stmt())
        return fns, top

    def parse_fn(self):
        line = self.next().line  # fn
        name = self.expect_id().val
        self.expect_op("(")
        params = []
        if not self.at_op(")"):
            while True:
                p = self.expect_id()
                if self.at_op(":"):
                    self.next()
                    ty = self.next()
                    if ty.val not in ("i64", "i32", "bool"):
                        raise CompileError(
                            f"wasm subset: param type {ty.val!r} not supported "
                            "(i64 only)", ty.line)
                params.append(p.val)
                if self.at_op(","):
                    self.next()
                    continue
                break
        self.expect_op(")")
        ret = None
        if self.at_op("->"):
            self.next()
            ty = self.next()
            if ty.val not in ("i64", "i32", "bool"):
                raise CompileError(
                    f"wasm subset: return type {ty.val!r} not supported "
                    "(i64 only)", ty.line)
            ret = "i64"
        body = self.parse_block()
        return ("fn", line, name, params, ret, body)

    def parse_block(self):
        self.expect_op("{")
        stmts = []
        while not self.at_op("}"):
            if self.peek().kind == "eof":
                raise CompileError("missing closing }", self.peek().line)
            self.skip_semis()
            if self.at_op("}"):
                break
            stmts.append(self.parse_stmt())
        self.expect_op("}")
        return stmts

    def parse_stmt(self):
        t = self.peek()
        if t.kind == "kw":
            if t.val == "let":
                self.next()
                if self.at_kw("mut"):
                    self.next()
                name = self.expect_id()
                if self.at_op(":"):
                    self.next()
                    ty = self.next()
                    if ty.val not in ("i64", "i32", "bool"):
                        raise CompileError(
                            f"wasm subset: variable type {ty.val!r} not "
                            "supported (i64 only)", ty.line)
                self.expect_op("=")
                return ("decl", t.line, name.val, self.parse_expr())
            if t.val == "if":
                return self.parse_if()
            if t.val == "while":
                self.next()
                cond = self.parse_expr()
                return ("while", t.line, cond, self.parse_block())
            if t.val == "for":
                self.next()
                var = self.expect_id()
                if not self.at_kw("in"):
                    raise CompileError("expected 'in' after for variable",
                                       self.peek().line)
                self.next()
                start = self.parse_expr()
                if self.at_op("..") or self.at_op("..="):
                    incl = self.next().val == "..="
                elif self.at_kw("to"):
                    self.next()
                    incl = True
                else:
                    raise CompileError(
                        "wasm subset: for needs a range A..B, A..=B or "
                        "'A to B' (list iteration not supported yet)",
                        self.peek().line)
                end = self.parse_expr()
                return ("for", t.line, var.val, start, end, incl,
                        self.parse_block())
            if t.val == "repeat":
                self.next()
                count = self.parse_expr()
                if not self.at_kw("times"):
                    raise CompileError("expected 'times' after repeat count",
                                       self.peek().line)
                self.next()
                return ("repeat", t.line, count, self.parse_block())
            if t.val == "return":
                self.next()
                if self.at_op("}") or self.at_op(";") or \
                        self.peek().kind == "eof":
                    return ("return", t.line, None)
                return ("return", t.line, self.parse_expr())
            if t.val in ("break", "continue"):
                self.next()
                return (t.val, t.line)
            raise CompileError(f"unexpected keyword {t.val!r}", t.line)
        if t.kind == "id":
            n = self.peek(1)
            if n.kind == "op" and n.val in ("=", "+=", "-=", "*=", "/=", "%="):
                self.next()
                op = self.next().val
                return ("assign", t.line, t.val, op, self.parse_expr())
            if n.kind == "op" and n.val == "(":
                return ("callstmt", t.line, self.parse_call())
            raise CompileError(
                f"unexpected name {t.val!r} (expected assignment or call)",
                t.line)
        # bare expression statement (implicit return candidate)
        return ("exprstmt", t.line, self.parse_expr())

    def parse_if(self):
        line = self.next().line  # if / elif handled by caller shape
        cond = self.parse_expr()
        then = self.parse_block()
        els = []
        if self.at_kw("elif"):
            els = [self.parse_if()]
        elif self.at_kw("else"):
            self.next()
            if self.at_kw("if"):
                els = [self.parse_if()]
            else:
                els = self.parse_block()
        return ("if", line, cond, then, els)

    # expressions, lowest to highest precedence
    def parse_expr(self):
        return self.parse_or()

    def _binlevel(self, sub, ops, kws=None):
        left = sub()
        while True:
            t = self.peek()
            op = None
            if t.kind == "op" and t.val in ops:
                op = t.val
            elif kws and t.kind == "kw" and t.val in kws:
                op = kws[t.val]
            if op is None:
                return left
            self.next()
            left = ("bin", t.line, op, left, sub())

    def parse_or(self):
        return self._binlevel(self.parse_and, {"||"}, {"or": "||"})

    def parse_and(self):
        return self._binlevel(self.parse_cmp, {"&&"}, {"and": "&&"})

    def parse_cmp(self):
        return self._binlevel(self.parse_bitor,
                              {"==", "!=", "<", "<=", ">", ">="})

    def parse_bitor(self):
        return self._binlevel(self.parse_bitxor, {"|"})

    def parse_bitxor(self):
        return self._binlevel(self.parse_bitand, {"^"})

    def parse_bitand(self):
        return self._binlevel(self.parse_shift, {"&"})

    def parse_shift(self):
        return self._binlevel(self.parse_add, {"<<", ">>"})

    def parse_add(self):
        return self._binlevel(self.parse_mul, {"+", "-"})

    def parse_mul(self):
        return self._binlevel(self.parse_unary, {"*", "/", "%"})

    def parse_unary(self):
        t = self.peek()
        if t.kind == "op" and t.val in ("-", "!"):
            self.next()
            return ("un", t.line, t.val, self.parse_unary())
        if t.kind == "kw" and t.val == "not":
            self.next()
            return ("un", t.line, "!", self.parse_unary())
        return self.parse_atom()

    def parse_call(self):
        name = self.expect_id()
        self.expect_op("(")
        args = []
        if not self.at_op(")"):
            while True:
                if self.peek().kind == "str":
                    s = self.next()
                    args.append(("strlit", s.line, s.val))
                else:
                    args.append(self.parse_expr())
                if self.at_op(","):
                    self.next()
                    continue
                break
        self.expect_op(")")
        return ("call", name.line, name.val, args)

    def parse_atom(self):
        t = self.next()
        if t.kind == "num":
            return ("num", t.line, t.val)
        if t.kind == "kw" and t.val in ("true", "false"):
            return ("num", t.line, 1 if t.val == "true" else 0)
        if t.kind == "str":
            raise CompileError(
                "wasm subset: strings are only supported as print/println "
                "arguments, not as values", t.line)
        if t.kind == "id":
            if self.at_op("("):
                self.i -= 1
                return self.parse_call()
            if self.at_op("["):
                raise CompileError(
                    "wasm subset: arrays/lists not supported yet", t.line)
            if self.at_op("."):
                raise CompileError(
                    "wasm subset: records/fields not supported yet", t.line)
            return ("var", t.line, t.val)
        if t.kind == "op" and t.val == "(":
            e = self.parse_expr()
            self.expect_op(")")
            return e
        if t.kind == "op" and t.val == "[":
            raise CompileError(
                "wasm subset: arrays/lists not supported yet", t.line)
        raise CompileError(f"unexpected {t.val!r} in expression", t.line)


# ---------------------------------------------------------------- codegen
def uleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def sleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if (n == 0 and not (b & 0x40)) or (n == -1 and (b & 0x40)):
            out.append(b)
            return bytes(out)
        out.append(b | 0x80)


def section(i, payload):
    return bytes([i]) + uleb(len(payload)) + payload


def vec(items):
    return uleb(len(items)) + b"".join(items)


def name_bytes(s):
    b = s.encode()
    return uleb(len(b)) + b


I64, I32 = 0x7E, 0x7F
BINOPS = {"+": 0x7C, "-": 0x7D, "*": 0x7E, "/": 0x7F, "%": 0x81,
          "&": 0x83, "|": 0x84, "^": 0x85, "<<": 0x86, ">>": 0x87}
CMPOPS = {"==": 0x51, "!=": 0x52, "<": 0x53, ">": 0x55, "<=": 0x57, ">=": 0x59}
IMPORTS = [("print_i64", ([I64], [])), ("print_str", ([I32, I32], [])),
           ("print_newline", ([], []))]
PRINT_FNS = {"print", "println", "write"}
BUILTINS = {"abs": 1, "min": 2, "max": 2}


class FnGen:
    """Generates one function body. All values are i64."""

    def __init__(self, compiler, fn):
        _, _, self.name, params, self.ret_decl, self.body = fn
        self.c = compiler
        self.locals = {p: i for i, p in enumerate(params)}
        self.n_params = len(params)
        self.code = bytearray()
        self.labels = []  # stack of 'block'/'loop'/'if' for br depths
        self.loop_stack = []  # (break_label_depth_marker, continue_marker)
        self.scratch = 0

    def new_local(self, name=None):
        idx = len(self.locals)
        self.locals[name if name else f"$s{self.scratch}"] = idx
        self.scratch += 1
        return idx

    def emit(self, *bs):
        for b in bs:
            if isinstance(b, int):
                self.code.append(b)
            else:
                self.code.extend(b)

    def const(self, v):
        self.emit(0x42, sleb(v))

    def local_get(self, idx):
        self.emit(0x20, uleb(idx))

    def local_set(self, idx):
        self.emit(0x21, uleb(idx))

    def var_idx(self, name, line):
        if name not in self.locals:
            raise CompileError(f"unknown variable {name!r}", line)
        return self.locals[name]

    def cond_i32(self):
        """i64 on stack -> i32 truthiness (nonzero)."""
        self.const(0)
        self.emit(0x52)  # i64.ne

    def normalize_bool(self):
        self.cond_i32()
        self.emit(0xAD)  # i64.extend_i32_u

    # ---- statements
    def gen_block(self, stmts, implicit_return=False):
        for j, st in enumerate(stmts):
            last = j == len(stmts) - 1
            if implicit_return and last and st[0] == "exprstmt":
                self.gen_expr(st[2])
                self.emit(0x0F)  # return
            else:
                self.gen_stmt(st)

    def gen_stmt(self, st):
        tag, line = st[0], st[1]
        if tag == "decl":
            _, _, name, expr = st
            self.gen_expr(expr)
            if name in self.locals:
                self.local_set(self.locals[name])
            else:
                self.local_set(self.new_local(name))
        elif tag == "assign":
            _, _, name, op, expr = st
            if op == "=":
                self.gen_expr(expr)
            else:
                idx = self.var_idx(name, line)
                self.local_get(idx)
                self.gen_expr(expr)
                self.emit(BINOPS[op[0]])
            if name in self.locals:
                self.local_set(self.locals[name])
            elif op == "=":
                # compact Scargox: first assignment declares the variable
                self.local_set(self.new_local(name))
            else:
                raise CompileError(f"unknown variable {name!r}", line)
        elif tag == "if":
            _, _, cond, then, els = st
            self.gen_expr(cond)
            self.cond_i32()
            self.emit(0x04, 0x40)  # if (void)
            self.labels.append("if")
            self.gen_block(then)
            if els:
                self.emit(0x05)  # else
                self.gen_block(els)
            self.labels.pop()
            self.emit(0x0B)
        elif tag == "while":
            _, _, cond, body = st
            self.gen_loop(lambda: (self.gen_expr(cond), self.cond_i32()),
                          body)
        elif tag == "for":
            _, _, var, start, end, incl, body = st
            self.gen_expr(start)
            if var in self.locals:
                vi = self.locals[var]
            else:
                vi = self.new_local(var)
            self.local_set(vi)
            self.gen_expr(end)
            ei = self.new_local()
            self.local_set(ei)

            def cond():
                self.local_get(vi)
                self.local_get(ei)
                self.emit(0x57 if incl else 0x53)  # i64.le_s / lt_s
            self.gen_loop(cond, body, step=lambda: (
                self.local_get(vi), self.const(1), self.emit(0x7C),
                self.local_set(vi)))
        elif tag == "repeat":
            _, _, count, body = st
            self.gen_expr(count)
            ci = self.new_local()
            self.local_set(ci)
            ii = self.new_local()
            self.const(0)
            self.local_set(ii)

            def cond():
                self.local_get(ii)
                self.local_get(ci)
                self.emit(0x53)
            self.gen_loop(cond, body, step=lambda: (
                self.local_get(ii), self.const(1), self.emit(0x7C),
                self.local_set(ii)))
        elif tag == "return":
            if st[2] is not None:
                self.gen_expr(st[2])
            elif self.c.returns.get(self.name):
                self.const(0)
            self.emit(0x0F)
        elif tag in ("break", "continue"):
            if not self.loop_stack:
                raise CompileError(f"{tag} outside a loop", line)
            brk, cont = self.loop_stack[-1]
            target = brk if tag == "break" else cont
            self.emit(0x0C, uleb(len(self.labels) - 1 - target))
        elif tag == "callstmt":
            self.gen_call(st[2], want_value=False)
        elif tag == "exprstmt":
            self.gen_expr(st[2])
            self.emit(0x1A)  # drop
        else:
            raise CompileError(f"internal: unknown statement {tag}", line)

    def gen_loop(self, cond_fn, body, step=None):
        # block $exit { loop $cont { cond==0 br_if $exit; body; step; br $cont } }
        self.emit(0x02, 0x40)  # block
        self.labels.append("block")
        exit_pos = len(self.labels) - 1
        self.emit(0x03, 0x40)  # loop
        self.labels.append("loop")
        cont_pos = len(self.labels) - 1
        cond_fn()
        self.emit(0x45)  # i32.eqz
        self.emit(0x0D, uleb(len(self.labels) - 1 - exit_pos))  # br_if exit
        self.loop_stack.append((exit_pos, cont_pos))
        self.gen_block(body)
        self.loop_stack.pop()
        if step:
            step()
        self.emit(0x0C, uleb(len(self.labels) - 1 - cont_pos))  # br cont
        self.labels.pop()
        self.emit(0x0B)  # end loop
        self.labels.pop()
        self.emit(0x0B)  # end block

    # ---- expressions (leave one i64 on the stack)
    def gen_expr(self, e):
        tag, line = e[0], e[1]
        if tag == "num":
            self.const(e[2])
        elif tag == "var":
            self.local_get(self.var_idx(e[2], line))
        elif tag == "un":
            if e[2] == "-":
                self.const(0)
                self.gen_expr(e[3])
                self.emit(0x7D)
            else:  # !
                self.gen_expr(e[3])
                self.const(0)
                self.emit(0x51, 0xAD)  # i64.eq; extend
        elif tag == "bin":
            op = e[2]
            if op == "&&":
                self.gen_expr(e[3])
                self.cond_i32()
                self.emit(0x04, I64)  # if (result i64)
                self.gen_expr(e[4])
                self.normalize_bool()
                self.emit(0x05)
                self.const(0)
                self.emit(0x0B)
            elif op == "||":
                self.gen_expr(e[3])
                self.cond_i32()
                self.emit(0x04, I64)
                self.const(1)
                self.emit(0x05)
                self.gen_expr(e[4])
                self.normalize_bool()
                self.emit(0x0B)
            elif op in CMPOPS:
                self.gen_expr(e[3])
                self.gen_expr(e[4])
                self.emit(CMPOPS[op], 0xAD)
            else:
                self.gen_expr(e[3])
                self.gen_expr(e[4])
                self.emit(BINOPS[op])
        elif tag == "call":
            self.gen_call(e, want_value=True)
        elif tag == "strlit":
            raise CompileError(
                "wasm subset: strings only as print/println arguments", line)
        else:
            raise CompileError(f"internal: unknown expression {tag}", line)

    def gen_call(self, e, want_value):
        _, line, name, args = e
        if name in PRINT_FNS:
            for j, a in enumerate(args):
                if j:
                    self.print_str(" ")
                if a[0] == "strlit":
                    self.print_str(a[2])
                else:
                    self.gen_expr(a)
                    self.emit(0x10, uleb(self.c.import_idx["print_i64"]))
            if name == "println":
                self.emit(0x10, uleb(self.c.import_idx["print_newline"]))
            if want_value:
                self.const(0)
            return
        if name in BUILTINS:
            if len(args) != BUILTINS[name]:
                raise CompileError(
                    f"{name} takes {BUILTINS[name]} argument(s)", line)
            if name == "abs":
                self.gen_expr(args[0])
                ti = self.new_local()
                self.local_set(ti)
                self.const(0)
                self.local_get(ti)
                self.emit(0x7D)  # 0 - x
                self.local_get(ti)
                self.local_get(ti)
                self.const(0)
                self.emit(0x53)  # x < 0
                self.emit(0x1B)  # select
            else:  # min / max via select
                self.gen_expr(args[0])
                ai = self.new_local()
                self.emit(0x22, uleb(ai))
                self.gen_expr(args[1])
                bi = self.new_local()
                self.emit(0x22, uleb(bi))
                self.local_get(ai)
                self.local_get(bi)
                self.emit(0x53 if name == "min" else 0x55)
                self.emit(0x1B)
            if not want_value:
                self.emit(0x1A)
            return
        if name not in self.c.fn_index:
            raise CompileError(
                f"unknown function {name!r} (wasm subset: only functions "
                "defined in this file plus print/println/abs/min/max)", line)
        sig_params, sig_ret = self.c.signatures[name]
        if len(args) != len(sig_params):
            raise CompileError(
                f"{name} takes {len(sig_params)} argument(s), "
                f"got {len(args)}", line)
        for a in args:
            if a[0] == "strlit":
                raise CompileError(
                    "wasm subset: string arguments only for print/println",
                    a[1])
            self.gen_expr(a)
        self.emit(0x10, uleb(self.c.fn_index[name]))
        if sig_ret and not want_value:
            self.emit(0x1A)
        elif not sig_ret and want_value:
            self.const(0)

    def print_str(self, s):
        ptr, ln = self.c.add_string(s)
        self.emit(0x41, sleb(ptr), 0x41, sleb(ln),
                  0x10, uleb(self.c.import_idx["print_str"]))

    def finish(self):
        returns = self.c.returns.get(self.name, False)
        self.gen_block(self.body, implicit_return=returns)
        if returns:
            self.const(0)  # fallthrough default
        self.emit(0x0B)  # end function
        n_locals = len(self.locals) - self.n_params
        local_decls = vec([uleb(n_locals) + bytes([I64])]) if n_locals \
            else uleb(0)
        body = local_decls + bytes(self.code)
        return uleb(len(body)) + body


def fn_returns_value(fn):
    _, _, _, _, ret_decl, body = fn
    if ret_decl:
        return True

    def has_return(stmts):
        for st in stmts:
            if st[0] == "return" and st[2] is not None:
                return True
            for part in st[2:]:
                if isinstance(part, list) and part and \
                        isinstance(part[0], tuple):
                    if has_return(part):
                        return True
        return False

    if has_return(body):
        return True
    # implicit return: last statement is a bare expression
    return bool(body) and body[-1][0] == "exprstmt"


class Compiler:
    def __init__(self, fns, top):
        self.strings = {}
        self.string_data = bytearray()
        self.string_base = 1024
        if top:
            main = next((f for f in fns if f[2] == "main"), None)
            body = list(top)
            if main:
                body.append(("callstmt", main[1],
                             ("call", main[1], "main", [])))
                fns = [f for f in fns if f[2] != "main"]
            fns.append(("fn", 1, "main", [], None, body))
        names = [f[2] for f in fns]
        if len(set(names)) != len(names):
            raise CompileError("duplicate function name")
        self.fns = fns
        self.returns = {f[2]: fn_returns_value(f) for f in fns}
        self.signatures = {
            f[2]: ([I64] * len(f[3]), [I64] if self.returns[f[2]] else [])
            for f in fns}
        self.import_idx = {n: i for i, (n, _) in enumerate(IMPORTS)}
        self.fn_index = {f[2]: len(IMPORTS) + i for i, f in enumerate(fns)}

    def add_string(self, s):
        if s not in self.strings:
            data = s.encode()
            ptr = self.string_base + len(self.string_data)
            self.strings[s] = (ptr, len(data))
            self.string_data.extend(data)
        return self.strings[s]

    def compile(self):
        # generate bodies first (collects string literals)
        bodies = [FnGen(self, f).finish() for f in self.fns]
        types, type_idx = [], {}

        def tidx(sig):
            key = (tuple(sig[0]), tuple(sig[1]))
            if key not in type_idx:
                type_idx[key] = len(types)
                types.append(b"\x60" + vec([bytes([t]) for t in sig[0]])
                             + vec([bytes([t]) for t in sig[1]]))
            return type_idx[key]

        import_entries = [
            name_bytes("env") + name_bytes(n) + b"\x00" + uleb(tidx(sig))
            for n, sig in IMPORTS]
        func_entries = [uleb(tidx(self.signatures[f[2]])) for f in self.fns]
        exports = [name_bytes("memory") + b"\x02\x00"] + [
            name_bytes(f[2]) + b"\x00" + uleb(self.fn_index[f[2]])
            for f in self.fns]
        out = bytearray(b"\x00asm\x01\x00\x00\x00")
        out += section(1, vec(types))
        out += section(2, vec(import_entries))
        out += section(3, vec(func_entries))
        out += section(5, vec([b"\x00\x01"]))  # memory: min 1 page
        out += section(7, vec(exports))
        out += section(10, vec(bodies))
        if self.string_data:
            seg = (b"\x00" + b"\x41" + sleb(self.string_base) + b"\x0b"
                   + uleb(len(self.string_data)) + bytes(self.string_data))
            out += section(11, vec([seg]))
        return bytes(out)


def compile_source(src):
    fns, top = Parser(lex(src)).parse_program()
    if not fns and not top:
        raise CompileError("empty program")
    return Compiler(fns, top).compile()


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    out_path = None
    if "-o" in argv:
        out_path = argv[argv.index("-o") + 1]
        args = [a for a in args if a != out_path]
    if len(args) != 1:
        print(__doc__.split("Usage:")[1].strip(), file=sys.stderr)
        return 2
    src_path = Path(args[0])
    try:
        wasm = compile_source(src_path.read_text())
    except CompileError as e:
        print(f"scargox-wasm: {src_path}: {e}", file=sys.stderr)
        return 1
    out = Path(out_path) if out_path else src_path.with_suffix(".wasm")
    out.write_bytes(wasm)
    print(f"wrote {out} ({len(wasm)} bytes) from {src_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
