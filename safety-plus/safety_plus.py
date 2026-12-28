#!/usr/bin/env python3
"""Scargox safety-plus: opt-in static checker (additions-only prototype).

This does NOT change the Scargox compiler, syntax, or plain-English mode.
It reads Scargox source text and checks a stricter ownership / borrow /
thread-share / bounds discipline that the core validator
(selfhost/validate.scargox) deliberately does not impose on beginner code.

Opt-in annotations are ordinary Scargox comments, so annotated programs
still compile and run exactly as before:

    // safety: own w                 w is uniquely owned; aliasing moves it
    view = w  // safety: borrow w as view   shared borrow, live until release
    ed = w    // safety: borrow_mut w as ed exclusive borrow
    (the alias line is real Scargox; the annotation gives it borrow rules)
    // safety: release view
    // safety: share w               w will be shared between threads
    // safety: send w                w moves to another thread (consumes w)
    // safety: thread_safe w         w is synchronised (lock/atomic/shared)
    // safety: locked w  /  unlocked w
    // safety: disjoint w            writers touch disjoint ranges of w
    // safety: assert i < len(w)     trusted fact (recorded as an assumption)
    // safety: requires i < len(w)   precondition obligation
    // safety: ensures i < len(w)    postcondition obligation

Proof mode (`--proof`, or a `// safety: proof` annotation; compiler:
`--strict-proof`) is the fail-closed level: borrow lifetimes are
inferred from last use (NLL-style, no release annotation needed), plain
heap aliases become inferred shared borrows for their inferred
lifetime, Send/Sync classes are inferred from the value kind and
alias/borrow state (unknown = neither), trusted annotations
(thread_safe/disjoint/locked/assert) are rejected instead of believed,
`requires` is checked at every call site, shared_zeros disjointness is
proved from constant write indices, and bounds/contracts are discharged
by an interval solver. Anything unproven fails.

Without annotations it still infers: heap alias groups (lists, tensors,
dict, array_new, shared_zeros), known lengths (literal / zeros*(n) /
push / pop / clear / resize / array_push_*), constant indices, loop and
guard bounds proofs, tcp_close use-after-close, fork_process roles, and
shared_zeros writes from both parent and child.

Plain-English programs are understood well enough to not be rejected:
set/add/for-each/define/if-then-otherwise-end lines are recognised, and
only identifiers the checker actually knows are ever flagged.

Honest limits (see README.md): this is a linear-scan analyser with
conservative branch/loop merging, not a CFG dataflow solver and not a
proof-assistant-verified formal proof. Outside proof mode annotations
are trusted; in proof mode they are rejected or checked. Lifetime
inference is textual last-use (conservative: same name in another
scope only lengthens a lifetime). Unknown aliasing (through call
results, records, dict values) is forgotten outside proof mode and
fails closed for Send/Sync inside it. It is not Rust- or Blood-equal.
"""
import argparse
import ast
import copy
import hashlib
import json
import re
import sys

VERSION = "0.2.0"

KEYWORDS = {
    "if", "elif", "else", "for", "in", "while", "repeat", "times", "fn",
    "return", "break", "continue", "let", "mut", "true", "false", "and",
    "or", "not", "to", "as", "import", "use", "the", "library", "set",
    "add", "subtract", "multiply", "divide", "increase", "decrease",
    "print", "println", "then", "otherwise", "end", "each", "from",
    "define", "with", "is", "greater", "less", "than", "equal", "at",
    "least", "most", "length", "of", "word", "count", "number", "sum",
    "list", "stop", "skip", "make", "page", "heading", "text",
    "start", "website", "on", "port", "game", "called", "trees", "coins",
    "houses", "play", "record", "struct", "match", "when",
}
HEAP_CTORS = {  # ctor -> (kind, shared?)
    "zeros": ("heap", False), "ones": ("heap", False), "fill": ("heap", False),
    "zeros32": ("heap", False), "ones32": ("heap", False),
    "fill32": ("heap", False), "zeros8": ("heap", False),
    "ones8": ("heap", False), "fill8": ("heap", False),
    "zerosbf16": ("heap", False), "onesbf16": ("heap", False),
    "fillbf16": ("heap", False), "shared_zeros": ("heap", True),
    "array_new": ("heap", False), "dict": ("heap", False),
    "llm": ("heap", False),
}
HANDLE_CTORS = {"tcp_listen", "tcp_accept", "db_open"}
# builtin -> index of argument it mutates (others are read)
MUTATING_CALLS = {
    "push": 0, "pop": 0, "array_push_int": 0, "array_push_str": 0,
    "array_clear": 0, "array_resize": 0, "array_set_int": 0,
    "array_set_str": 0, "set_key": 0, "relu": 0, "zero": 0, "scale": 0,
    "rand_fill": 0, "softmax": 0, "add_to": 0, "copy_to": 0,
    "copy_range": 0, "zero_range": 0, "matmul": 0, "matmul_at": 0,
    "matmul_bt": 0, "embed": 0, "embed_grad": 0, "add_bias": 0,
    "bias_grad": 0, "relu_grad": 0, "adam": 0, "attention": 0,
    "raster_spans": 0, "downsample_pack": 0,
}
# same object in mutated slot and another slot is defined-safe for these
ALIAS_SAFE_CALLS = {"copy_to", "add_to"}
CLOSE_CALLS = {"tcp_close", "db_close"}
BUILTINS = set(MUTATING_CALLS) | set(HEAP_CTORS) | set(HANDLE_CTORS) | {
    "print", "println", "write", "ask", "input", "input_int", "argc",
    "arg", "sqrt", "pow", "abs", "min", "max", "floor", "ceil", "log",
    "exp", "tanh", "parse_int", "parse_float", "str_of_int",
    "str_of_float", "chr", "len", "upper", "lower", "trim", "replace",
    "count", "count_words", "str_contains", "env", "exit", "substr",
    "index_of", "starts_with", "ends_with", "run_cmd", "print_err",
    "append_file", "delete_file", "make_dir", "list_dir", "current_dir",
    "is_dir", "file_size", "rename_file", "read", "save", "read_file",
    "write_file", "file_exists", "seed_random", "random_range", "time_ms",
    "sleep_ms", "dot", "sum", "byte_at", "slice", "array_get_int",
    "array_get_str", "array_len", "array_join", "get_num", "get_str",
    "has_key", "fork_process", "process_id", "wait_children",
    "reap_children", "cpu_count", "tcp_read", "tcp_write", "tcp_close",
    "website", "start", "theme", "page", "api", "game", "play",
    "json_parse", "json_num", "json_str", "https_get", "db_exec",
    "db_query", "train", "generate", "llm_params", "llm_loss",
}
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def split_args(text):
    """Split a call argument list on top-level commas."""
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


class Checker:
    def __init__(self, source, filename="<input>", proof=False):
        # proof mode also opts in from the source itself
        self.proof = proof or bool(re.search(
            r"(?://|#)\s*safety:\s*proof\b", source))
        self.source = source
        self.filename = filename
        self.diags = []        # {line, code, severity, message, hint}
        self.obligations = []  # formal-ish proof obligations
        self.assumptions = []
        self.vars = {}         # name -> state dict
        self.groups = {}       # gid -> group dict
        self.consts = {}       # name -> int/float constant
        self.guards = set()    # (index_var, container) or (index_var, '*', bound)
        self.next_gid = 1
        self.blocks = []       # frames
        self.user_fns = set()
        self.fork_pids = set()
        self.role = None       # None | 'child' | 'parent' (inside fork branch)
        self.shared_writes = {}   # gid -> {role: line}
        self.child_mutated = {}   # gid -> line (ordinary heap mutated in child)
        self.pending_own = False
        # --- proof-mode state ---
        self.intervals = {}      # name -> [lo, hi] (None = unbounded)
        self.lifetimes = []      # inferred borrow regions, for certificate
        self.send_sync = {}      # name -> classification, for certificate
        self.fn_requires = {}    # fn -> [(params, expr, line)]
        self.fn_params = {}      # fn -> [param names]
        self.current_fn = None
        self.shared_write_idx = {}  # gid -> {role: set(const idx)|None}
        self.last_use = {}
        for lineno, raw in enumerate(source.splitlines(), 1):
            code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', raw)
            code = re.sub(r"//.*$", "", code)
            for m in IDENT.finditer(code):
                self.last_use[m.group(0)] = lineno

    # ---------- diagnostics / obligations ----------
    def diag(self, line, code, severity, message, hint=""):
        # de-duplicate identical findings (branch re-scans etc.)
        key = (line, code, message)
        if any((d["line"], d["code"], d["message"]) == key for d in self.diags):
            return
        self.diags.append({"line": line, "code": code, "severity": severity,
                           "message": message, "hint": hint})

    def obligation(self, line, kind, subject, status, evidence):
        self.obligations.append({"line": line, "kind": kind,
                                 "subject": subject, "status": status,
                                 "evidence": evidence})

    # ---------- state helpers ----------
    def new_group(self, kind="heap", known_len=None, shared=False):
        gid = self.next_gid
        self.next_gid += 1
        self.groups[gid] = {"kind": kind, "known_len": known_len,
                            "shared": shared, "thread_safe": shared,
                            "borrows": {}, "locked": False,
                            "disjoint": False, "closed": False}
        return gid

    def declare(self, name, kind="scalar", gid=None, line=0):
        # an annotation may precede creation (// safety: own data, then
        # data = zeros32(3)); keep that ownership across the declaration
        was_own = self.vars.get(name, {}).get("own", False)
        self.vars[name] = {
            "kind": kind, "gid": gid, "moved": False, "maybe_moved": False,
            "closed": False, "maybe_closed": False, "own": was_own,
            "borrow_of": None, "borrow_kind": None, "released": False,
            "line": line, "depth": len(self.blocks),
        }
        return self.vars[name]

    def ensure(self, name, line=0):
        if name not in self.vars:
            self.declare(name, "unknown", None, line)
        return self.vars[name]

    def group_of(self, name):
        v = self.vars.get(name)
        if v and v["gid"] is not None:
            return self.groups.get(v["gid"])
        return None

    def snapshot(self):
        return (copy.deepcopy(self.vars), copy.deepcopy(self.groups),
                copy.deepcopy(self.consts), set(self.guards),
                self.next_gid, self.role, set(self.fork_pids),
                copy.deepcopy(self.intervals))

    def restore(self, snap):
        (self.vars, self.groups, self.consts, self.guards,
         self.next_gid, self.role, self.fork_pids) = (
            copy.deepcopy(snap[0]), copy.deepcopy(snap[1]),
            copy.deepcopy(snap[2]), set(snap[3]), snap[4], snap[5],
            set(snap[6]))
        self.intervals = copy.deepcopy(snap[7]) if len(snap) > 7 else {}

    def merge_conservative(self, snap_a, snap_b):
        """Merge two branch states: definite only if true in both."""
        va, ga, ca, gua = snap_a[0], snap_a[1], snap_a[2], snap_a[3]
        vb, gb, cb, gub = snap_b[0], snap_b[1], snap_b[2], snap_b[3]
        vars_ = {}
        for name in set(va) | set(vb):
            if name not in va:
                v = copy.deepcopy(vb[name]); v["maybe_moved"] = True
                vars_[name] = v; continue
            if name not in vb:
                v = copy.deepcopy(va[name]); v["maybe_moved"] = True
                vars_[name] = v; continue
            v = copy.deepcopy(vb[name])
            v["moved"] = va[name]["moved"] and vb[name]["moved"]
            v["maybe_moved"] = (va[name]["moved"] or vb[name]["moved"]
                                or va[name]["maybe_moved"]
                                or vb[name]["maybe_moved"]) and not v["moved"]
            v["closed"] = va[name]["closed"] and vb[name]["closed"]
            v["maybe_closed"] = (va[name]["closed"] or vb[name]["closed"]
                                 or va[name]["maybe_closed"]
                                 or vb[name]["maybe_closed"]) and not v["closed"]
            v["own"] = va[name]["own"] or vb[name]["own"]
            if va[name]["gid"] != vb[name]["gid"]:
                v["gid"] = None; v["kind"] = "unknown"
            vars_[name] = v
        groups = copy.deepcopy(gb)
        for gid, g in ga.items():
            if gid not in groups:
                groups[gid] = copy.deepcopy(g); continue
            other = groups[gid]
            if g["known_len"] != other["known_len"]:
                other["known_len"] = None
            # a borrow released in only one branch is still live
            for borrower, kind in g["borrows"].items():
                other["borrows"].setdefault(borrower, kind)
            other["closed"] = g["closed"] and other["closed"]
        consts = {k: v for k, v in cb.items() if ca.get(k) == v}
        self.vars, self.groups, self.consts = vars_, groups, consts
        # interval merge: hull of both branches (sound over-approx);
        # a var known on only one side becomes unbounded
        ia = snap_a[7] if len(snap_a) > 7 else {}
        ib = snap_b[7] if len(snap_b) > 7 else {}
        merged = {}
        for name in set(ia) | set(ib):
            if name in ia and name in ib:
                lo = None if ia[name][0] is None or ib[name][0] is None \
                    else min(ia[name][0], ib[name][0])
                hi = None if ia[name][1] is None or ib[name][1] is None \
                    else max(ia[name][1], ib[name][1])
                merged[name] = [lo, hi]
        self.intervals = merged
        self.guards = set(gua) & set(gub)
        self.next_gid = max(snap_a[4], snap_b[4]) + 1000  # avoid gid reuse

    # ---------- expression helpers ----------
    def eval_const(self, expr):
        """Evaluate a constant integer expression, or None. Whitelist AST."""
        expr = expr.strip()
        # len(x) with known length, array_len(x)
        def len_sub(m):
            g = self.group_of(m.group(1))
            if g and g["known_len"] is not None:
                return str(g["known_len"])
            return "None"
        expr2 = re.sub(r"\b(?:len|array_len)\s*\(\s*([A-Za-z_]\w*)\s*\)",
                       len_sub, expr)
        try:
            tree = ast.parse(expr2, mode="eval")
        except SyntaxError:
            return None
        def ev(node):
            if isinstance(node, ast.Expression):
                return ev(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            if isinstance(node, ast.Name):
                return self.consts.get(node.id)
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
                v = ev(node.operand)
                return -v if v is not None and isinstance(node.op, ast.USub) else v
            if isinstance(node, ast.BinOp) and isinstance(
                    node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)):
                a, b = ev(node.left), ev(node.right)
                if a is None or b is None:
                    return None
                if isinstance(node.op, ast.Add): return a + b
                if isinstance(node.op, ast.Sub): return a - b
                if isinstance(node.op, ast.Mult): return a * b
                if b == 0: return None
                if isinstance(node.op, ast.FloorDiv): return a // b
                return a % b
            return None
        v = ev(tree)
        return int(v) if isinstance(v, (int, float)) and float(v).is_integer() else None

    def idents_in(self, text):
        """Known-variable identifiers used in text (not fields/callees)."""
        out = []
        for m in IDENT.finditer(text):
            name = m.group(0)
            if name in KEYWORDS or name in BUILTINS or name in self.user_fns:
                continue
            before = text[:m.start()].rstrip()
            after = text[m.end():].lstrip()
            if before.endswith("."):
                continue                      # field name
            if after.startswith("("):
                continue                      # callee name
            if name in self.vars:
                out.append(name)
        return out


    # ---------- proof mode: intervals, lifetimes, Send/Sync ----------
    def interval_of(self, expr):
        """Interval [lo,hi] for an arithmetic expr, or None if unknown.

        Sound over-approximation: constants, known intervals, len() of a
        known-size container, + - * (bounded), unary -, min/max/abs.
        None bounds inside mean unbounded on that side."""
        expr = expr.strip()
        c = self.eval_const(expr)
        if c is not None:
            return [c, c]
        if IDENT.fullmatch(expr):
            iv = self.intervals.get(expr)
            return list(iv) if iv else None
        m = re.fullmatch(r"(?:len|array_len)\s*\(\s*([A-Za-z_]\w*)\s*\)", expr)
        if m:
            g = self.group_of(m.group(1))
            if g and g["known_len"] is not None:
                return [g["known_len"], g["known_len"]]
            return [0, None]
        try:
            tree = ast.parse(expr.replace("&&", " and ").replace("||", " or "),
                             mode="eval")
        except SyntaxError:
            return None
        def iv(node):
            if isinstance(node, ast.Expression):
                return iv(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return [node.value, node.value]
            if isinstance(node, ast.Name):
                if node.id in self.consts:
                    v = self.consts[node.id]; return [v, v]
                got = self.intervals.get(node.id)
                return list(got) if got else None
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                a = iv(node.operand)
                if a is None: return None
                return [None if a[1] is None else -a[1],
                        None if a[0] is None else -a[0]]
            if isinstance(node, ast.BinOp) and isinstance(
                    node.op, (ast.Add, ast.Sub, ast.Mult)):
                a, b = iv(node.left), iv(node.right)
                if a is None or b is None: return None
                if isinstance(node.op, ast.Add):
                    return [None if a[0] is None or b[0] is None else a[0]+b[0],
                            None if a[1] is None or b[1] is None else a[1]+b[1]]
                if isinstance(node.op, ast.Sub):
                    return [None if a[0] is None or b[1] is None else a[0]-b[1],
                            None if a[1] is None or b[0] is None else a[1]-b[0]]
                if None in a or None in b:
                    # bounded only if one side is exactly zero
                    if a == [0, 0] or b == [0, 0]: return [0, 0]
                    return [None, None]
                prods = [a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1]]
                return [min(prods), max(prods)]
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id in ("min", "max", "abs", "len") \
                    and node.args:
                if node.func.id == "len" and len(node.args) == 1 \
                        and isinstance(node.args[0], ast.Name):
                    g = self.group_of(node.args[0].id)
                    if g and g["known_len"] is not None:
                        return [g["known_len"], g["known_len"]]
                    return [0, None]
                parts = [iv(a) for a in node.args]
                if any(x is None for x in parts): return None
                if node.func.id == "abs" and len(parts) == 1:
                    lo, hi = parts[0]
                    if lo is not None and lo >= 0: return [lo, hi]
                    if hi is not None and hi <= 0:
                        return [-hi, None if lo is None else -lo]
                    return [0, None if lo is None or hi is None
                            else max(-lo, hi)]
                if node.func.id == "min":
                    lo = None if any(x[0] is None for x in parts) \
                        else min(x[0] for x in parts)
                    hi = None if any(x[1] is None for x in parts) \
                        else min(x[1] for x in parts)
                    return [lo, hi]
                lo = None if any(x[0] is None for x in parts) \
                    else max(x[0] for x in parts)
                hi = None if any(x[1] is None for x in parts) \
                    else max(x[1] for x in parts)
                return [lo, hi]
            return None
        return iv(tree)

    def prove(self, expr):
        """(status, evidence): discharged | failed | unknown.

        Interval-arithmetic discharge of comparisons joined by && / ||.
        'failed' means the interval proves the negation (a real bug);
        'unknown' means unproven, never silently believed in proof mode."""
        expr = expr.strip()
        for part in re.split(r"&&|\band\b", expr):
            if part.strip() != expr:
                results = [self.prove(x) for x in
                           re.split(r"&&|\band\b", expr) if x.strip()]
                if all(r[0] == "discharged" for r in results):
                    return "discharged", "all conjuncts: " + \
                        "; ".join(r[1] for r in results)
                bad = [r for r in results if r[0] == "failed"]
                if bad:
                    return "failed", bad[0][1]
                return "unknown", "a conjunct is unproven"
        if "||" in expr or re.search(r"\bor\b", expr):
            results = [self.prove(x) for x in
                       re.split(r"\|\||\bor\b", expr) if x.strip()]
            good = [r for r in results if r[0] == "discharged"]
            if good:
                return "discharged", "a disjunct holds: " + good[0][1]
            if results and all(r[0] == "failed" for r in results):
                return "failed", "every disjunct is false"
            return "unknown", "no disjunct is proven"
        m = re.fullmatch(r"(.+?)\s*(<=|>=|==|!=|<|>)\s*(.+)", expr)
        if not m:
            return "unknown", "not a comparison the solver understands"
        a = self.interval_of(m.group(1))
        b = self.interval_of(m.group(3))
        if a is None or b is None:
            return "unknown", "an operand has no known interval"
        op = m.group(2)
        # discharged: holds for every pair; failed: holds for no pair
        def holds(x, y):
            return {"<": x < y, "<=": x <= y, ">": x > y,
                    ">=": x >= y, "==": x == y, "!=": x != y}[op]
        alo, ahi, blo, bhi = a[0], a[1], b[0], b[1]
        if op == "<":
            if ahi is not None and blo is not None and ahi < blo:
                return "discharged", f"interval {a} < {b}"
            if alo is not None and bhi is not None and alo >= bhi:
                return "failed", f"interval {a} is never < {b}"
        elif op == "<=":
            if ahi is not None and blo is not None and ahi <= blo:
                return "discharged", f"interval {a} <= {b}"
            if alo is not None and bhi is not None and alo > bhi:
                return "failed", f"interval {a} is never <= {b}"
        elif op == ">":
            if alo is not None and bhi is not None and alo > bhi:
                return "discharged", f"interval {a} > {b}"
            if ahi is not None and blo is not None and ahi <= blo:
                return "failed", f"interval {a} is never > {b}"
        elif op == ">=":
            if alo is not None and bhi is not None and alo >= bhi:
                return "discharged", f"interval {a} >= {b}"
            if ahi is not None and blo is not None and ahi < blo:
                return "failed", f"interval {a} is never >= {b}"
        elif op == "==":
            if None not in (alo, ahi, blo, bhi) and alo == ahi == blo == bhi:
                return "discharged", f"both sides are {alo}"
            if (ahi is not None and blo is not None and ahi < blo) or \
               (bhi is not None and alo is not None and bhi < alo):
                return "failed", f"intervals {a} and {b} are disjoint"
        elif op == "!=":
            if (ahi is not None and blo is not None and ahi < blo) or \
               (bhi is not None and alo is not None and bhi < alo):
                return "discharged", f"intervals {a} and {b} are disjoint"
            if None not in (alo, ahi, blo, bhi) and alo == ahi == blo == bhi:
                return "failed", f"both sides are {alo}"
        return "unknown", f"intervals {a} {op} {b} do not decide it"

    def classify_send_sync(self, name):
        """Inferred Send/Sync class. Fail-closed: unknown is neither.

        scalar/text: Send+Sync (copies). heap list/dict/llm: Send only
        when uniquely held (own or sole alias) and unborrowed, never
        Sync (interior mutation, no synchronisation in the language).
        shared_zeros: Send, not Sync (raw shared writes race; disjoint
        constant-index writes are proved separately at fork points).
        tcp/db handle: neither (thread-affine, close-once). Shared
        borrow: Send+Sync iff owner is Sync. Exclusive borrow: Send
        iff owner is Send, never Sync."""
        v = self.vars.get(name)
        if v is None:
            return {"send": False, "sync": False, "why": "unknown value"}
        if v["borrow_of"]:
            owner = self.classify_send_sync(v["borrow_of"]) \
                if v["borrow_of"] != name else \
                {"send": False, "sync": False, "why": "borrow cycle"}
            if v["borrow_kind"] in ("shared", "inferred"):
                return {"send": owner["sync"], "sync": owner["sync"],
                        "why": "shared borrow of " +
                               ("Sync" if owner["sync"] else "non-Sync") +
                               " owner"}
            return {"send": owner["send"], "sync": False,
                    "why": "exclusive borrow"}
        kind = v["kind"]
        if kind in ("scalar", "string"):
            return {"send": True, "sync": True, "why": kind + " copies"}
        if kind == "handle":
            return {"send": False, "sync": False,
                    "why": "tcp/db handle is thread-affine"}
        if kind == "heap":
            g = self.group_of(name)
            if g and g["shared"]:
                return {"send": True, "sync": False,
                        "why": "shared_zeros: raw shared writes race"}
            aliases = [n for n, x in self.vars.items()
                       if x["gid"] is not None and x["gid"] == v["gid"]
                       and not x["borrow_of"] and not x["moved"]]
            borrowed = bool(g and g["borrows"])
            unique = v["own"] or len(aliases) <= 1
            return {"send": bool(unique and not borrowed),
                    "sync": False,
                    "why": "heap: " + ("uniquely held" if unique
                                       else f"{len(aliases)} aliases") +
                           (", borrowed" if borrowed else "") +
                           ", interior-mutable so not Sync"}
        return {"send": False, "sync": False,
                "why": f"kind '{kind}' is unclassified (fail closed)"}

    def expire_lifetimes(self, line):
        """NLL: a borrow whose borrower is never used again has ended.

        Textual last-use is a conservative over-approximation of the
        true region (loops/branches only lengthen it), so expiring at
        last use never ends a borrow early."""
        if not self.proof:
            return
        for name, v in list(self.vars.items()):
            if v["borrow_of"] and not v["released"]:
                end = self.last_use.get(name, 0)
                if end < line:
                    g = self.group_of(name)
                    if g:
                        g["borrows"].pop(name, None)
                    v["released"] = True
                    self.lifetimes.append(
                        {"borrower": name, "owner": v["borrow_of"],
                         "kind": v["borrow_kind"], "ends_at_last_use": end})
                    self.obligation(line, "lifetime", name, "discharged",
                                    f"inferred lifetime ended at last "
                                    f"use (line {end})")

    # ---------- core checks ----------
    def check_use(self, name, line, mutating=False, element=False):
        v = self.vars.get(name)
        if not v:
            return
        if v["moved"]:
            self.diag(line, "SP001", "error",
                      f"'{name}' is used after it was moved",
                      "Use the new owner, or copy it before the move.")
            self.obligation(line, "ownership", name, "failed", "use after move")
            return
        if v["maybe_moved"]:
            self.diag(line, "SP001", "warning",
                      f"'{name}' may have been moved on an earlier branch",
                      "Move it on every path, or not at all.")
        if v["released"]:
            self.diag(line, "SP009", "error",
                      f"borrow '{name}' is used after it was released",
                      "Borrow it again, or move the use before the release.")
            return
        if v["closed"]:
            self.diag(line, "SP016", "error",
                      f"'{name}' is used after it was closed",
                      "Reopen it before use; a closed handle number can be reused.")
            return
        if v["maybe_closed"]:
            self.diag(line, "SP016", "warning",
                      f"'{name}' may have been closed on an earlier branch")
        g = self.group_of(name)
        if g and g["borrows"] and v["borrow_of"] is None:
            kinds = set(g["borrows"].values())
            if mutating and element and all(
                    k.startswith("<loop:") for k in g["borrows"]):
                pass  # w[0]=9 while iterating w: defined behaviour
            elif mutating:
                self.diag(line, "SP006", "error",
                          f"'{name}' is changed while it is borrowed by "
                          f"{', '.join(sorted(g['borrows']))}",
                          "Release the borrow first, then change it.")
                self.obligation(line, "borrow", name, "failed",
                                "mutation while borrowed")
            elif "mut" in kinds:
                self.diag(line, "SP003", "error",
                          f"'{name}' is used while exclusively borrowed by "
                          f"{', '.join(sorted(g['borrows']))}",
                          "Use the borrower, or release it first.")

    def check_mutation(self, name, line, element=False, index_expr=None):
        self.check_use(name, line, mutating=True, element=element)
        v0 = self.vars.get(name)
        if self.proof and v0 and v0["borrow_of"] and \
                v0["borrow_kind"] in ("shared", "inferred"):
            self.diag(line, "SP021", "error",
                      f"shared borrow '{name}' of '{v0['borrow_of']}' is "
                      "changed during its inferred lifetime",
                      "Change the owner after the borrow's last use, or "
                      "take an exclusive borrow (borrow_mut).")
            self.obligation(line, "lifetime", name, "failed",
                            "mutation through shared borrow")
        v = self.vars.get(name)
        if not v or v["gid"] is None:
            return
        g = self.groups.get(v["gid"])
        if g is None:
            return
        if self.role in ("child", "parent"):
            if g["shared"]:
                # proof mode: record constant write indices so disjoint
                # ranges are proved, not annotated
                rec = self.shared_write_idx.setdefault(v["gid"], {})
                idx_const = self.eval_const(index_expr) \
                    if index_expr is not None else None
                if idx_const is None:
                    rec[self.role] = None  # unknown range: unprovable
                elif rec.get(self.role, set()) is not None:
                    rec.setdefault(self.role, set()).add(idx_const)
                if not (g["locked"] or g["disjoint"] or g["thread_safe"] and g["locked"]):
                    self.shared_writes.setdefault(v["gid"], {})[self.role] = line
            elif self.role == "child":
                self.child_mutated.setdefault(v["gid"], line)

    def check_bounds(self, container, index_expr, line):
        g = self.group_of(container)
        v = self.vars.get(container)
        if v is None or (v["kind"] not in ("heap", "string") and g is None):
            return
        known = g["known_len"] if g else None
        idx = self.eval_const(index_expr)
        subject = f"{container}[{index_expr.strip()}]"
        if idx is not None:
            if known is not None and not (0 <= idx < known):
                self.diag(line, "SP013", "error",
                          f"index {idx} is outside '{container}' (size {known})",
                          f"Use an index from 0 to {known - 1}." if known
                          else f"'{container}' is empty; add items first.")
                self.obligation(line, "bounds", subject, "failed",
                                f"known size {known}")
            elif known is not None:
                self.obligation(line, "bounds", subject, "discharged",
                                f"constant index, known size {known}")
            elif idx < 0:
                self.diag(line, "SP013", "error",
                          f"index {idx} is negative for '{container}'")
                self.obligation(line, "bounds", subject, "failed", "negative")
            return
        # len(w)-1 style
        m = re.fullmatch(r"len\s*\(\s*([A-Za-z_]\w*)\s*\)\s*-\s*1",
                         index_expr.strip())
        if m and m.group(1) == container:
            if known == 0:
                self.diag(line, "SP013", "error",
                          f"'{container}' is empty, so len({container})-1 "
                          "is not a valid index")
                self.obligation(line, "bounds", subject, "failed", "empty")
            elif known:
                self.obligation(line, "bounds", subject, "discharged",
                                f"len-1 with known size {known}")
            else:
                self.obligation(line, "bounds", subject, "unknown",
                                "len-1 needs a non-empty proof")
                self.diag(line, "SP014", "hint",
                          f"cannot prove '{container}' is non-empty for "
                          f"{subject}",
                          f"Guard with: if len({container}) > 0 {{ ... }}")
            return
        # guarded index variable
        name = index_expr.strip()
        if IDENT.fullmatch(name):
            if (name, container) in self.guards:
                self.obligation(line, "bounds", subject, "discharged",
                                "loop range or guard proves the index")
                return
            for guard in self.guards:
                if len(guard) == 3 and guard[0] == name and guard[1] == "*":
                    if known is not None and guard[2] <= known:
                        self.obligation(line, "bounds", subject, "discharged",
                                        f"index < {guard[2]} <= size {known}")
                        return
        iv = self.interval_of(index_expr)
        if iv is not None and known is not None:
            if iv[0] is not None and iv[0] >= 0 and \
                    iv[1] is not None and iv[1] < known:
                self.obligation(line, "bounds", subject, "discharged",
                                f"interval {iv} inside size {known}")
                return
            if (iv[1] is not None and iv[1] < 0) or \
                    (iv[0] is not None and iv[0] >= known):
                self.diag(line, "SP013", "error",
                          f"index interval {iv} is outside "
                          f"'{container}' (size {known})")
                self.obligation(line, "bounds", subject, "failed",
                                f"interval {iv} vs size {known}")
                return
        self.obligation(line, "bounds", subject, "unknown",
                        "no constant, loop range, guard, or interval proof")
        self.diag(line, "SP014", "hint",
                  f"cannot prove {subject} is in bounds"
                  + (f" (size {known})" if known is not None else ""),
                  f"Guard with: if {name} >= 0 && {name} < len({container}) "
                  "{ ... }  (or iterate the list directly)")

    def check_index_uses(self, text, line):
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\[([^\[\]]+)\]", text):
            self.check_bounds(m.group(1), m.group(2), line)
        for m in re.finditer(r"\bbyte_at\s*\(\s*([A-Za-z_]\w*)\s*,\s*([^)]+)\)", text):
            self.check_bounds(m.group(1), m.group(2), line)

    # ---------- annotations ----------
    def annotation(self, text, line):
        parts = text.strip().split()
        if not parts:
            return
        cmd = parts[0].lower()
        rest = text.strip()[len(parts[0]):].strip()
        if cmd == "proof":
            self.proof = True
            self.obligation(line, "proof-mode", "program", "discharged",
                            "fail-closed proof mode requested")
            return
        if self.proof and cmd in ("thread_safe", "disjoint", "locked",
                                  "unlocked"):
            self.diag(line, "SP024", "error",
                      f"trusted annotation '{cmd}' is not accepted in "
                      "proof mode",
                      "Prove it instead: disjoint constant-index writes "
                      "to shared_zeros are proved automatically; heap "
                      "values are never Sync; handles never cross threads.")
            self.obligation(line, "thread", rest, "failed",
                            "trusted annotation rejected in proof mode")
            return
        if cmd == "own":
            if rest and IDENT.fullmatch(rest):
                self.ensure(rest, line)["own"] = True
                self.obligation(line, "ownership", rest, "discharged",
                                "declared uniquely owned (annotation)")
            else:
                self.pending_own = True
        elif cmd in ("borrow", "borrow_mut"):
            m = re.fullmatch(r"([A-Za-z_]\w*)\s+as\s+([A-Za-z_]\w*)", rest)
            if not m:
                self.diag(line, "SP000", "warning",
                          f"malformed annotation: safety: {text.strip()}")
                return
            owner, borrower = m.group(1), m.group(2)
            kind = "mut" if cmd == "borrow_mut" else "shared"
            self.check_use(owner, line)
            ov = self.ensure(owner, line)
            if ov["gid"] is None:
                ov["gid"] = self.new_group("heap")
                ov["kind"] = "heap"
            g = self.groups[ov["gid"]]
            existing = g["borrows"]
            if kind == "mut" and existing:
                code = "SP005" if "mut" in existing.values() else "SP003"
                self.diag(line, code, "error",
                          f"'{owner}' gets an exclusive borrow '{borrower}' "
                          f"while already borrowed by {', '.join(sorted(existing))}",
                          "Release the earlier borrow first.")
                self.obligation(line, "borrow", owner, "failed",
                                "exclusive borrow conflicts")
            elif kind == "shared" and "mut" in existing.values():
                self.diag(line, "SP004", "error",
                          f"'{owner}' gets a shared borrow '{borrower}' while "
                          "exclusively borrowed",
                          "Release the exclusive borrow first.")
                self.obligation(line, "borrow", owner, "failed",
                                "shared borrow conflicts with exclusive")
            else:
                self.obligation(line, "borrow", owner, "discharged",
                                f"{kind} borrow '{borrower}', no conflict")
            g["borrows"][borrower] = kind
            if borrower not in self.vars:
                self.diag(line, "SP000", "warning",
                          f"borrow '{borrower}' is not a real variable yet",
                          f"Add '{borrower} = {owner}' before the annotation "
                          "so the program also runs unchanged.")
            bv = self.declare(borrower, ov["kind"], ov["gid"], line)
            bv["borrow_of"] = owner
            bv["borrow_kind"] = kind
        elif cmd == "release" and IDENT.fullmatch(rest):
            v = self.vars.get(rest)
            if v and v["borrow_of"]:
                g = self.group_of(rest)
                if g:
                    g["borrows"].pop(rest, None)
                v["released"] = True
                self.obligation(line, "borrow", rest, "discharged", "released")
            else:
                self.diag(line, "SP009", "warning",
                          f"release of '{rest}', which is not a live borrow")
        elif cmd in ("share", "send") and IDENT.fullmatch(rest):
            name = rest
            v = self.ensure(name, line)
            g = self.group_of(name)
            self.check_use(name, line)
            if v["borrow_of"]:
                self.diag(line, "SP012", "error",
                          f"borrow '{name}' cannot be sent/shared to another thread",
                          f"{cmd} the owner instead, after releasing borrows.")
                self.obligation(line, "thread", name, "failed", "borrow escapes")
                return
            if g and g["borrows"]:
                self.diag(line, "SP012", "error",
                          f"'{name}' is shared/sent while borrowed by "
                          f"{', '.join(sorted(g['borrows']))}",
                          "Release all borrows before sharing/sending.")
                self.obligation(line, "thread", name, "failed",
                                "shared while borrowed")
                return
            if self.proof:
                cls = self.classify_send_sync(name)
                self.send_sync[name] = cls
                need = "sync" if cmd == "share" else "send"
                label = "Sync (shareable)" if cmd == "share" \
                    else "Send (portable)"
                if not cls[need]:
                    code = "SP022" if cmd == "share" else "SP023"
                    self.diag(line, code, "error",
                              f"'{name}' is not {label}: {cls['why']}",
                              "Send a uniquely-held value instead of "
                              "sharing it, or share only scalar/text.")
                    self.obligation(line, "thread", name, "failed",
                                    f"not {label}: {cls['why']}")
                    return
                self.obligation(line, "thread", name, "discharged",
                                f"inferred {label}: {cls['why']}")
                if cmd == "send":
                    v["moved"] = True
                return
            if cmd == "share" and v["kind"] in ("heap", "handle") and not (
                    g and (g["shared"] or g["thread_safe"])):
                self.diag(line, "SP010", "error",
                          f"'{name}' is shared between threads but is not "
                          "thread-safe (not shared_zeros, no lock/atomic)",
                          "Use shared_zeros, or annotate thread_safe only "
                          "if every access is really synchronised.")
                self.obligation(line, "thread", name, "failed",
                                "mutable share without synchronisation")
                return
            self.obligation(line, "thread", name, "discharged",
                            "shared_zeros/thread-safe" if cmd == "share"
                            else "ownership moves to the other thread")
            if cmd == "send":
                v["moved"] = True
        elif cmd == "thread_safe" and IDENT.fullmatch(rest):
            v = self.ensure(rest, line)
            if v["gid"] is None:
                v["gid"] = self.new_group("heap"); v["kind"] = "heap"
            self.groups[v["gid"]]["thread_safe"] = True
            self.assumptions.append(
                f"line {line}: '{rest}' declared thread_safe (trusted)")
        elif cmd in ("locked", "unlocked", "disjoint") and IDENT.fullmatch(rest):
            v = self.ensure(rest, line)
            if v["gid"] is None:
                v["gid"] = self.new_group("heap", shared=True); v["kind"] = "heap"
            g = self.groups[v["gid"]]
            if cmd == "disjoint":
                g["disjoint"] = True
                self.assumptions.append(
                    f"line {line}: writers to '{rest}' declared disjoint (trusted)")
            else:
                g["locked"] = cmd == "locked"
        elif cmd in ("assert", "requires", "ensures"):
            self.contract(cmd, rest, line)
        else:
            self.diag(line, "SP000", "warning",
                      f"unknown safety annotation: {text.strip()}")

    def contract(self, cmd, expr, line):
        """Formal-ish obligation: discharge from guards/constants if possible."""
        if self.proof and cmd == "requires" and self.current_fn:
            # not trusted: recorded and checked at every call site
            self.fn_requires.setdefault(self.current_fn, []).append(
                (list(self.fn_params.get(self.current_fn, [])), expr, line))
            self.obligation(line, "contract", expr, "unknown",
                            "precondition: checked at call sites, "
                            "not assumed")
            m = re.fullmatch(r"([A-Za-z_]\w*)\s*<\s*len\s*\(\s*"
                             r"([A-Za-z_]\w*)\s*\)", expr)
            if m:
                # inside the body the precondition may be used only
                # because every call site is checked (SP025)
                self.guards.add((m.group(1), m.group(2)))
            return
        status, evidence = self.prove(expr)
        if self.proof and cmd in ("assert", "ensures", "requires"):
            if status == "discharged":
                self.obligation(line, "contract", expr, "discharged",
                                "interval solver: " + evidence)
                m = re.fullmatch(r"([A-Za-z_]\w*)\s*<\s*len\s*\(\s*"
                                 r"([A-Za-z_]\w*)\s*\)", expr)
                if m and cmd == "assert":
                    self.guards.add((m.group(1), m.group(2)))
                return
            code = "SP026" if status == "failed" else "SP024"
            self.diag(line, code, "error",
                      f"'{cmd}: {expr}' is "
                      + ("false" if status == "failed"
                         else "not proven")
                      + f" in proof mode ({evidence})",
                      "Add a guard/constant the interval solver can "
                      "use; trusted asserts are not accepted here.")
            self.obligation(line, "contract", expr,
                            "failed" if status == "failed" else "unknown",
                            evidence)
            return
        proved = False
        evidence = "no guard or constant proof found"
        m = re.fullmatch(r"([A-Za-z_]\w*)\s*<\s*len\s*\(\s*([A-Za-z_]\w*)\s*\)", expr)
        if m and (m.group(1), m.group(2)) in self.guards:
            proved, evidence = True, "guard/loop range proves it"
        elif status == "discharged":
            proved, evidence = True, "interval solver: " + evidence
        else:
            # constant comparison a < b / a <= b / a == b
            m2 = re.fullmatch(r"(.+?)\s*(<=|>=|==|!=|<|>)\s*(.+)", expr)
            if m2:
                a, b = self.eval_const(m2.group(1)), self.eval_const(m2.group(3))
                if a is not None and b is not None:
                    op = m2.group(2)
                    proved = {"<": a < b, "<=": a <= b, ">": a > b,
                              ">=": a >= b, "==": a == b, "!=": a != b}[op]
                    evidence = f"constants {a} {op} {b}"
        if cmd == "assert":
            # trusted fact: record assumption, add guard if it is a bounds fact
            self.assumptions.append(f"line {line}: assert {expr} (trusted)")
            if m:
                self.guards.add((m.group(1), m.group(2)))
            self.obligation(line, "contract", expr,
                            "discharged" if proved else "unknown",
                            evidence if proved else "trusted assert annotation")
        elif proved:
            self.obligation(line, "contract", expr, "discharged", evidence)
        else:
            self.obligation(line, "contract", expr, "unknown", evidence)
            self.diag(line, "SP018", "warning",
                      f"cannot prove '{cmd}: {expr}' here",
                      "Add a guard the checker can see, or an assert "
                      "annotation if you have proved it yourself.")
            if cmd == "requires" and m:
                # precondition is assumed inside the function, but recorded
                self.guards.add((m.group(1), m.group(2)))
                self.assumptions.append(
                    f"line {line}: requires {expr} (caller must prove it)")

    # ---------- guards ----------
    def guard_facts(self, cond, negated=False):
        """Bounds facts from `i >= 0 && i < len(w)` style conditions."""
        facts = set()
        cond = cond.strip()
        if negated:
            # if i < 0 || i >= len(w) { exit }  ==>  i in range afterwards
            m = re.search(r"([A-Za-z_]\w*)\s*<\s*0\s*\|\|\s*\1\s*>=\s*"
                          r"len\s*\(\s*([A-Za-z_]\w*)\s*\)", cond)
            if m:
                facts.add((m.group(1), m.group(2)))
            return facts
        for m in re.finditer(r"([A-Za-z_]\w*)\s*<\s*len\s*\(\s*([A-Za-z_]\w*)\s*\)", cond):
            # also need a non-negative fact, unless loop var (added separately)
            if re.search(rf"\b{m.group(1)}\s*>=\s*0\b", cond) or \
               re.search(rf"\b0\s*<=\s*{m.group(1)}\b", cond):
                facts.add((m.group(1), m.group(2)))
        for m in re.finditer(r"([A-Za-z_]\w*)\s*<\s*(\d+)\b", cond):
            if re.search(rf"\b{m.group(1)}\s*>=\s*0\b", cond):
                facts.add((m.group(1), "*", int(m.group(2))))
        return facts

    # ---------- statements ----------
    def process_call_effects(self, text, line):
        """Mutating/closing/aliasing call checks inside an expression.

        Every call occurrence is visited, including nested ones
        (print(get(data, 1)) must still check get's precondition)."""
        calls = []
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", text):
            depth, j = 1, m.end()
            while j < len(text) and depth:
                if text[j] == "(":
                    depth += 1
                elif text[j] == ")":
                    depth -= 1
                j += 1
            if depth == 0:
                calls.append((m.group(1), text[m.end():j - 1]))
        for fn, argtext in calls:
            args = split_args(argtext)
            bare = [a if IDENT.fullmatch(a) else None for a in args]
            if fn in CLOSE_CALLS and bare and bare[0]:
                name = bare[0]
                v = self.vars.get(name)
                if v and v["closed"]:
                    self.diag(line, "SP016", "error",
                              f"'{name}' is closed twice",
                              "Close it once; the number can be reused.")
                elif v:
                    g = self.group_of(name)
                    if g and g["borrows"]:
                        self.diag(line, "SP007", "error",
                                  f"'{name}' is closed while borrowed by "
                                  f"{', '.join(sorted(g['borrows']))}")
                    v["closed"] = True
                    if g:
                        g["closed"] = True
                continue
            if fn in MUTATING_CALLS and bare:
                idx = MUTATING_CALLS[fn]
                if idx < len(bare) and bare[idx]:
                    target = bare[idx]
                    self.check_mutation(target, line)
                    # same object read + changed in one call
                    tg = self.vars.get(target, {}).get("gid")
                    if tg is not None and fn not in ALIAS_SAFE_CALLS:
                        for j, other in enumerate(bare):
                            if j != idx and other and \
                                    self.vars.get(other, {}).get("gid") == tg:
                                self.diag(line, "SP017", "error",
                                          f"'{target}' is both changed and "
                                          f"read in one {fn}() call",
                                          f"Give {fn} a separate list for "
                                          "the part it changes.")
                    self.apply_size_effect(fn, target, args)
            if fn in self.user_fns:
                if self.proof and fn in self.fn_requires:
                    for params, expr, rline in self.fn_requires[fn]:
                        sub = expr
                        for pname, aval in zip(params, args):
                            sub = re.sub(rf"\b{pname}\b",
                                         f"({aval})", sub)
                        status, evidence = self.prove(sub)
                        # len(container) facts via guards on bare args
                        if status != "discharged":
                            mm = re.fullmatch(
                                r"\(?([A-Za-z_]\w*)\)?\s*<\s*len\s*"
                                r"\(\s*\(?([A-Za-z_]\w*)\)?\s*\)", sub)
                            if mm and (mm.group(1), mm.group(2)) in self.guards:
                                status, evidence = "discharged", "guard"
                        if status == "discharged":
                            self.obligation(line, "contract", sub,
                                            "discharged",
                                            f"call to {fn}(): {evidence}")
                        else:
                            self.diag(line, "SP025", "error",
                                      f"call to {fn}() does not prove "
                                      f"its precondition '{expr}' "
                                      f"({evidence})",
                                      "Guard the argument before the call "
                                      "so the solver can prove it.")
                            self.obligation(line, "contract", sub,
                                            "failed" if status == "failed"
                                            else "unknown", evidence)
                for a in bare:
                    if not a:
                        continue
                    v = self.vars.get(a)
                    if v and v["own"] and v["kind"] == "heap":
                        # passing an owned value to a user function moves it
                        g = self.group_of(a)
                        if g and g["borrows"]:
                            self.diag(line, "SP007", "error",
                                      f"'{a}' is moved into {fn}() while borrowed")
                        v["moved"] = True
                        self.obligation(line, "ownership", a, "discharged",
                                        f"moved into {fn}()")
                    elif v and v["gid"] is not None:
                        g = self.group_of(a)
                        if g:
                            g["known_len"] = None  # callee may resize it

    def apply_size_effect(self, fn, target, args):
        g = self.group_of(target)
        if not g or g["known_len"] is None and fn not in ("array_clear",):
            if g and fn == "array_clear":
                g["known_len"] = 0
            return
        if fn in ("push", "array_push_int", "array_push_str"):
            g["known_len"] += 1
        elif fn == "pop":
            g["known_len"] = max(0, g["known_len"] - 1)
        elif fn == "array_clear":
            g["known_len"] = 0
        elif fn == "array_resize" and len(args) > 1:
            n = self.eval_const(args[1])
            g["known_len"] = n

    def assign(self, lhs, rhs, line, string_len=None):
        rhs = rhs.strip()
        # RHS uses first (excluding a bare alias source handled below)
        bare_rhs = rhs if IDENT.fullmatch(rhs) else None
        if bare_rhs and bare_rhs != lhs:
            src = self.vars.get(bare_rhs)
            self.check_use(bare_rhs, line)
            if src and src["kind"] in ("heap", "handle") and src["gid"] is not None:
                g = self.groups[src["gid"]]
                if src["own"]:
                    if g["borrows"]:
                        self.diag(line, "SP007", "error",
                                  f"'{bare_rhs}' is moved while borrowed by "
                                  f"{', '.join(sorted(g['borrows']))}",
                                  "Release borrows before moving it.")
                    nv = self.declare(lhs, src["kind"], src["gid"], line)
                    nv["own"] = True
                    src["moved"] = True
                    self.obligation(line, "ownership", bare_rhs, "discharged",
                                    f"moved to '{lhs}'")
                elif self.proof and src["kind"] == "heap":
                    # inferred shared borrow for its inferred lifetime
                    # (until lhs's last use); no annotation needed
                    if "mut" in g["borrows"].values():
                        self.diag(line, "SP004", "error",
                                  f"'{bare_rhs}' gets an inferred shared "
                                  f"borrow '{lhs}' while exclusively "
                                  "borrowed",
                                  "Wait for the exclusive borrow's last use.")
                    nv = self.declare(lhs, src["kind"], src["gid"], line)
                    nv["borrow_of"] = bare_rhs
                    nv["borrow_kind"] = "inferred"
                    g["borrows"][lhs] = "inferred"
                    self.obligation(line, "lifetime", lhs, "discharged",
                                    f"inferred shared borrow of "
                                    f"'{bare_rhs}', ends at last use "
                                    f"(line {self.last_use.get(lhs, line)})")
                else:
                    # Scargox semantics: plain assignment aliases the object
                    self.declare(lhs, src["kind"], src["gid"], line)
                self.consts.pop(lhs, None)
                self.drop_guards_for(lhs)
                return
            if src and src["kind"] == "string":
                self.declare(lhs, "string", src["gid"], line)
                self.consts.pop(lhs, None)
                return
        # general RHS
        for name in self.idents_in(rhs):
            if name != lhs:
                self.check_use(name, line)
        self.check_index_uses(rhs, line)
        self.process_call_effects(rhs, line)
        old = self.vars.get(lhs)
        if old:
            g = self.group_of(lhs)
            if g and g["borrows"] and old["borrow_of"] is None:
                self.diag(line, "SP020", "error",
                          f"'{lhs}' is reassigned while borrowed by "
                          f"{', '.join(sorted(g['borrows']))}",
                          "Release the borrow before rebinding the owner.")
        # classify the new value
        m = re.match(r"([A-Za-z_]\w*)\s*\((.*)\)\s*$", rhs, re.S)
        if rhs.startswith("[") and rhs.endswith("]"):
            items = split_args(rhs[1:-1]) if rhs[1:-1].strip() else []
            gid = self.new_group("heap", known_len=len(items))
            self.declare(lhs, "heap", gid, line)
        elif m and m.group(1) in HEAP_CTORS:
            kind, shared = HEAP_CTORS[m.group(1)]
            args = split_args(m.group(2))
            n = self.eval_const(args[0]) if args else None
            if m.group(1) in ("fill", "fill32", "fill8", "fillbf16",
                              "array_new", "dict", "llm"):
                known = 0 if m.group(1) in ("array_new", "dict") else n
            else:
                known = n
            gid = self.new_group(kind, known_len=known, shared=shared)
            self.declare(lhs, kind, gid, line)
        elif m and m.group(1) in HANDLE_CTORS:
            gid = self.new_group("handle")
            self.declare(lhs, "handle", gid, line)
        elif m and m.group(1) == "fork_process":
            self.declare(lhs, "scalar", None, line)
            self.fork_pids.add(lhs)
            self.consts.pop(lhs, None)
            self.finish_assign(lhs, line)
            return
        elif string_len is not None:
            gid = self.new_group("string", known_len=string_len)
            self.declare(lhs, "string", gid, line)
        elif re.match(r"len\s*\(|array_len\s*\(", rhs):
            self.declare(lhs, "scalar", None, line)
            n = self.eval_const(rhs)
            if n is not None:
                self.consts[lhs] = n
            else:
                self.consts.pop(lhs, None)
            self.finish_assign(lhs, line)
            return
        else:
            # scalar / unknown result: copies, never aliases a heap object
            kind = "scalar"
            self.declare(lhs, kind, None, line)
            iv = self.interval_of(rhs)
            if iv is not None:
                self.intervals[lhs] = iv
            else:
                self.intervals.pop(lhs, None)
            n = self.eval_const(rhs)
            if n is not None:
                self.consts[lhs] = n
            else:
                self.consts.pop(lhs, None)
            self.finish_assign(lhs, line)
            return
        self.consts.pop(lhs, None)
        self.intervals.pop(lhs, None)
        self.finish_assign(lhs, line)

    def finish_assign(self, lhs, line):
        if self.pending_own:
            self.vars[lhs]["own"] = True
            self.pending_own = False
            self.obligation(line, "ownership", lhs, "discharged",
                            "declared uniquely owned (annotation)")
        self.drop_guards_for(lhs)

    def drop_guards_for(self, name):
        self.guards = {g for g in self.guards if g[0] != name}

    def statement(self, text, line, string_len=None):
        text = text.strip().rstrip(";").strip()
        if not text:
            return
        # plain English forms (must never be rejected for being English)
        m = re.match(r"set\s+([A-Za-z_]\w*)\s+to\s+(.+)$", text)
        if m:
            self.assign(m.group(1), m.group(2), line, string_len)
            return
        m = re.match(r"(add|subtract|multiply|divide|increase|decrease)\s+"
                     r"(.+?)\s+(?:to|from|by)\s+([A-Za-z_]\w*)$", text)
        if m:
            for name in self.idents_in(m.group(2)):
                self.check_use(name, line)
            target = m.group(3)
            if target in self.vars and self.vars[target]["kind"] == "heap":
                self.check_mutation(target, line)
            self.consts.pop(target, None)
            self.drop_guards_for(target)
            return
        if re.match(r"(print|println)\b", text) and "(" not in text:
            for name in self.idents_in(text):
                self.check_use(name, line)
            return
        # return
        m = re.match(r"return\b\s*(.*)$", text)
        if m:
            expr = m.group(1)
            for name in self.idents_in(expr):
                v = self.vars.get(name)
                if v and v["borrow_of"]:
                    self.diag(line, "SP008", "error",
                              f"borrow '{name}' escapes by being returned",
                              "Return the owner or a copy, not a borrow.")
                    self.obligation(line, "borrow", name, "failed",
                                    "borrow outlives its owner")
                else:
                    self.check_use(name, line)
            self.check_index_uses(expr, line)
            self.process_call_effects(expr, line)
            for frame in reversed(self.blocks):
                if frame["kind"] in ("if", "else", "loop", "while"):
                    frame["early_exit"] = True
                    break
            return
        if text in ("break", "continue"):
            for frame in reversed(self.blocks):
                if frame["kind"] in ("if", "else"):
                    frame["early_exit"] = True
                    break
            return
        # index / field assignment: w[i] = v, w[i] += v, p.x = v
        m = re.match(r"([A-Za-z_]\w*)\s*\[([^\]]+)\]\s*(\+|-|\*|/)?=(?!=)\s*(.+)$", text)
        if m:
            target, index, rhs = m.group(1), m.group(2), m.group(4)
            self.check_mutation(target, line, element=True, index_expr=index)
            self.check_bounds(target, index, line)
            for name in self.idents_in(rhs):
                self.check_use(name, line)
            self.check_index_uses(rhs, line)
            self.process_call_effects(rhs, line)
            return
        m = re.match(r"([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s*(\+|-|\*|/)?=(?!=)\s*(.+)$", text)
        if m:
            self.check_mutation(m.group(1), line)
            for name in self.idents_in(m.group(4)):
                self.check_use(name, line)
            self.process_call_effects(m.group(4), line)
            return
        # compound assignment x += expr
        m = re.match(r"(?:let\s+|mut\s+|let\s+mut\s+)?([A-Za-z_]\w*)"
                     r"(?:\s*:\s*[A-Za-z_]\w*)?\s*(\+|-|\*|/)=(?!=)\s*(.+)$", text)
        if m:
            name, rhs = m.group(1), m.group(3)
            if name in self.vars and self.vars[name]["kind"] in ("heap", "handle"):
                self.check_mutation(name, line)
            else:
                self.check_use(name, line)
            for n in self.idents_in(rhs):
                self.check_use(n, line)
            self.check_index_uses(rhs, line)
            self.process_call_effects(rhs, line)
            iv = self.interval_of(f"{name} {m.group(2)} ({rhs})")
            if iv is not None:
                self.intervals[name] = iv
            else:
                self.intervals.pop(name, None)
            n = self.eval_const(f"{name} {m.group(2)} ({rhs})") \
                if name in self.consts else None
            if n is not None:
                self.consts[name] = n
            else:
                self.consts.pop(name, None)
            self.drop_guards_for(name)
            return
        # plain assignment
        m = re.match(r"(?:let\s+mut\s+|let\s+|mut\s+)?([A-Za-z_]\w*)"
                     r"(?:\s*:\s*[A-Za-z_][\w\[\]]*)?\s*=(?!=)\s*(.+)$", text)
        if m and m.group(1) not in KEYWORDS:
            self.assign(m.group(1), m.group(2), line, string_len)
            return
        # expression statement (call, print, exit, ...)
        if re.match(r"exit\s*\(", text):
            for frame in reversed(self.blocks):
                if frame["kind"] in ("if", "else"):
                    frame["early_exit"] = True
                    break
        for name in self.idents_in(text):
            # mutating-call targets are checked in process_call_effects
            self.check_use(name, line)
        self.check_index_uses(text, line)
        self.process_call_effects(text, line)
        # reading an ordinary heap in the parent after a child mutated it
        if self.role == "parent":
            for name in self.idents_in(text):
                v = self.vars.get(name)
                if v and v["gid"] in self.child_mutated:
                    self.diag(line, "SP010", "warning",
                              f"'{name}' was changed in the forked child; "
                              "the parent copy does not see that change",
                              "Use shared_zeros for data both sides must see.")

    # ---------- blocks ----------
    def push_block(self, kind, line, cond="", extra=None):
        frame = {"kind": kind, "line": line, "cond": cond,
                 "snapshot": self.snapshot(), "early_exit": False,
                 "brace": True, "extra": extra or {}}
        self.blocks.append(frame)
        return frame

    def pop_block(self, line):
        if not self.blocks:
            return None
        frame = self.blocks.pop()
        kind = frame["kind"]
        if kind == "fn":
            outer = frame["extra"].get("outer")
            if outer:
                self.restore(outer)
            self.current_fn = None
            return frame
        if kind in ("if", "loop", "while", "repeat"):
            current = self.snapshot()
            self.merge_conservative(frame["snapshot"], current)
            if kind == "if" and frame["early_exit"]:
                # if <bad> { return/exit/break }  ==>  good facts hold now
                self.guards |= self.guard_facts(frame["cond"], negated=True)
            if kind in ("loop", "while", "repeat"):
                # size may have changed an unknown number of times
                for g in self.groups.values():
                    pass  # merge already nulled differing known_len
        elif kind == "else":
            then_state = frame["extra"].get("then_state")
            if then_state:
                current = self.snapshot()
                self.merge_conservative(then_state, current)
        self.role = frame["snapshot"][5]
        return frame

    def open_block(self, header, line):
        """Handle if/for/while/fn/repeat headers. Returns True if handled."""
        h = header.strip()
        has_brace = h.endswith("{")
        if has_brace:
            h = h[:-1].strip()
        m = re.match(r"fn\s+([A-Za-z_]\w*)\s*\(([^)]*)\)", h)
        if m:
            self.user_fns.add(m.group(1))
            self.current_fn = m.group(1)
            self.fn_params[m.group(1)] = [
                q.split(":")[0].strip() for q in split_args(m.group(2))
                if IDENT.fullmatch(q.split(":")[0].strip())]
            frame = self.push_block("fn", line)
            frame["extra"]["outer"] = self.snapshot()
            # top-level vars are not visible inside functions in Scargox
            self.vars, self.groups, self.consts, self.guards = {}, {}, {}, set()
            for param in split_args(m.group(2)):
                name = param.split(":")[0].strip()
                if IDENT.fullmatch(name):
                    self.declare(name, "unknown", None, line)
            return True
        m = re.match(r"define\s+([A-Za-z_]\w*)(?:\s+with\s+(.+))?$", h)
        if m:
            self.user_fns.add(m.group(1))
            self.current_fn = m.group(1)
            frame = self.push_block("fn", line)
            frame["brace"] = False
            frame["extra"]["outer"] = self.snapshot()
            self.vars, self.groups, self.consts, self.guards = {}, {}, {}, set()
            if m.group(2):
                for name in IDENT.findall(m.group(2)):
                    if name not in KEYWORDS:
                        self.declare(name, "unknown", None, line)
            return True
        m = re.match(r"(?:if|elif)\s+(.+)$", h)
        if m or re.match(r"if\s+.+\s+then$", h):
            cond = (m.group(1) if m else h[2:]).strip()
            cond = re.sub(r"\s+then$", "", cond)
            # plain-English comparisons: normalise for guard purposes only
            cond_n = (cond.replace(" is greater than ", " > ")
                      .replace(" is less than ", " < ")
                      .replace(" is equal to ", " == ")
                      .replace(" and ", " && ").replace(" or ", " || "))
            for name in self.idents_in(cond_n):
                self.check_use(name, line)
            self.check_index_uses(cond_n, line)
            frame = self.push_block("if", line, cond=cond_n)
            if not has_brace:
                frame["brace"] = False
            self.guards |= self.guard_facts(cond_n)
            # interval refinement from simple comparisons in the guard
            for gm in re.finditer(
                    r"([A-Za-z_]\w*)\s*(<=|>=|<|>)\s*"
                    r"(-?\d+|len\s*\(\s*[A-Za-z_]\w*\s*\))", cond_n):
                bound = self.eval_const(gm.group(3))
                if bound is None:
                    continue
                cur = self.intervals.get(gm.group(1), [None, None])
                lo, hi = cur
                op = gm.group(2)
                if op == "<": hi = bound - 1 if hi is None else min(hi, bound - 1)
                elif op == "<=": hi = bound if hi is None else min(hi, bound)
                elif op == ">": lo = bound + 1 if lo is None else max(lo, bound + 1)
                elif op == ">=": lo = bound if lo is None else max(lo, bound)
                self.intervals[gm.group(1)] = [lo, hi]
            # fork role: if pid == 0 { child } / if pid > 0 { parent }
            for pid in self.fork_pids:
                if re.search(rf"\b{pid}\s*==\s*0\b", cond_n):
                    self.role = "child"
                elif re.search(rf"\b{pid}\s*>\s*0\b", cond_n):
                    self.role = "parent"
            return True
        m = re.match(r"for\s+(?:each\s+)?([A-Za-z_]\w*)\s+in\s+(.+)$", h) or \
            re.match(r"for\s+each\s+([A-Za-z_]\w*)\s+from\s+(.+)$", h)
        if m:
            var, rest = m.group(1), m.group(2).strip()
            frame = self.push_block("loop", line)
            if not has_brace:
                frame["brace"] = False
            self.declare(var, "scalar", None, line)
            self.consts.pop(var, None)
            rng = re.fullmatch(r"(.+?)\s*\.\.=?\s*(.+)", rest)
            if rng:
                lo = self.eval_const(rng.group(1))
                hi_iv = self.interval_of(rng.group(2))
                inclusive = "..=" in rest
                if lo is not None and hi_iv is not None and \
                        hi_iv[1] is not None:
                    self.intervals[var] = [lo, hi_iv[1] if inclusive
                                           else hi_iv[1] - 1]
                elif lo is not None:
                    self.intervals[var] = [lo, None]
            to_rng = re.fullmatch(r"(.+?)\s+to\s+(.+)", rest)
            if rng:
                hi = rng.group(2).strip()
                if re.fullmatch(r"len\s*\(\s*[A-Za-z_]\w*\s*\)", hi):
                    container = re.search(r"\(([A-Za-z_]\w*)\)", hi).group(1)
                    self.guards.add((var, container))
                else:
                    bound = self.eval_const(hi)
                    if bound is not None:
                        self.guards.add((var, "*", bound))
            elif to_rng:
                bound = self.eval_const(to_rng.group(2))
                if bound is not None:
                    self.guards.add((var, "*", bound + 1))
            elif IDENT.fullmatch(rest):
                # iterating a list borrows it for the loop body
                self.check_use(rest, line)
                v = self.vars.get(rest)
                if v and v["gid"] is not None:
                    g = self.groups[v["gid"]]
                    g["borrows"][f"<loop:{line}>"] = "shared"
                    frame["extra"]["iter_gid"] = v["gid"]
                    frame["extra"]["iter_key"] = f"<loop:{line}>"
            return True
        m = re.match(r"while\s+(.+)$", h)
        if m:
            cond = m.group(1).strip()
            for name in self.idents_in(cond):
                self.check_use(name, line)
            frame = self.push_block("while", line, cond=cond)
            if not has_brace:
                frame["brace"] = False
            self.guards |= self.guard_facts(cond)
            return True
        if re.match(r"repeat\s+.+\s+times$", h) or re.match(r"repeat\s+\d+", h):
            frame = self.push_block("repeat", line)
            if not has_brace:
                frame["brace"] = False
            return True
        return False

    def segment(self, text, line, string_len=None):
        text = text.strip()
        if not text:
            return
        # leading closers, possibly followed by else/elif
        while text.startswith("}"):
            frame = self.pop_block(line)
            text = text[1:].strip()
            m = re.match(r"(else|elif)\b\s*(.*)$", text)
            if m and frame is not None:
                then_state = frame.get("_then_state") or self.snapshot()
                # restore pre-if state to scan the other branch cleanly
                self.restore(frame["snapshot"])
                if m.group(1) == "elif":
                    cond = m.group(2).strip().rstrip("{").strip()
                    new = self.push_block("if", line, cond=cond)
                    new["extra"]["then_state"] = then_state
                    new["kind"] = "else"  # merge with then-branch at pop
                    self.guards |= self.guard_facts(cond)
                    for pid in self.fork_pids:
                        if re.search(rf"\b{pid}\s*==\s*0\b", cond):
                            self.role = "child"
                    rest = m.group(2)
                    brace = rest.find("{")
                    if brace >= 0 and rest[brace + 1:].strip():
                        self.segment(rest[brace + 1:], line)
                    return
                new = self.push_block("else", line)
                new["extra"]["then_state"] = then_state
                if self.role is None and frame["extra"].get("fork_child"):
                    self.role = "parent"
                rest = m.group(2)
                brace = rest.find("{")
                if brace >= 0 and rest[brace + 1:].strip():
                    self.segment(rest[brace + 1:], line)
                elif rest.strip() and rest.strip() != "{":
                    self.segment(rest, line)
                return
            if not text:
                return
        if text in ("otherwise", "else"):
            # plain-English else
            frame = self.pop_block(line)
            if frame is not None:
                then_state = self.snapshot()
                self.restore(frame["snapshot"])
                new = self.push_block("else", line)
                new["brace"] = False
                new["extra"]["then_state"] = then_state
            return
        if text == "end":
            self.pop_block(line)
            return
        # block header with a brace
        brace = text.find("{")
        if brace > 0 and not text.startswith("["):
            header, rest = text[:brace].strip(), text[brace + 1:]
            # a dict/record literal or list is not a block
            if re.match(r"(fn|if|elif|for|while|repeat|define)\b", header):
                # remember state at end of then-branch for else merging:
                # pop_block merges, so stash pre-merge state via frame hook
                self.open_block(header + " {", line)
                if self.blocks and self.role == "child":
                    self.blocks[-1]["extra"]["fork_child"] = True
                # wrap pop to capture then-state: handled in segment closer
                orig_pop = None
                if rest.strip():
                    # inline body, possibly with its own closer
                    self.segment(rest, line, string_len)
                return
        # plain-English block headers without braces
        if re.match(r"(if\s+.+\s+then|for\s+each\s+.+|define\s+.+|"
                    r"repeat\s+.+\s+times|while\s+.+)$", text):
            self.open_block(text, line)
            return
        # trailing closer after a statement:  print(x) }
        if text.endswith("}") and "{" not in text:
            self.statement(text[:-1], line, string_len)
            self.pop_block(line)
            return
        self.statement(text, line, string_len)

    # ---------- driver ----------
    def run(self):
        # first pass: user function names (for move-into-call checks)
        for m in re.finditer(r"^\s*fn\s+([A-Za-z_]\w*)\s*\(", self.source, re.M):
            self.user_fns.add(m.group(1))
        for m in re.finditer(r"^\s*define\s+([A-Za-z_]\w*)", self.source, re.M):
            self.user_fns.add(m.group(1))
        for lineno, raw in enumerate(self.source.splitlines(), 1):
            self.expire_lifetimes(lineno)
            line = raw
            # annotations live in comments
            ann = re.search(r"(?://|#)\s*safety:\s*(.+)$", line)
            code = re.sub(r"//.*$", "", line)
            code = re.sub(r"(?<![\"'])\s#.*$", "", code)
            string_len = None
            sm = re.search(r'=\s*"([^"]*)"\s*$', code.strip())
            if sm:
                string_len = len(sm.group(1).encode())
            # blank out string contents (keep structure)
            code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
            code = re.sub(r"'(?:[^'\\]|\\.)*'", "''", code)
            if ann:
                self.annotation(ann.group(1), lineno)
            if not code.strip():
                continue
            # capture then-branch state before an else merge: the segment
            # closer needs it, so stash it on the frame it is about to pop
            for seg in code.split(";"):
                seg = seg.strip()
                if seg.startswith("}") and self.blocks:
                    self.blocks[-1]["_then_state"] = self.snapshot()
                self.segment(seg, lineno, string_len)
        while self.blocks:
            self.pop_block(len(self.source.splitlines()))
        # shared_zeros written from both sides without synchronisation
        for gid, roles in self.shared_writes.items():
            if "child" in roles and "parent" in roles:
                g = self.groups.get(gid, {})
                # proof mode: disjoint constant write indices prove it
                idx_rec = self.shared_write_idx.get(gid, {})
                child_idx = idx_rec.get("child")
                parent_idx = idx_rec.get("parent")
                if self.proof and child_idx is not None and \
                        parent_idx is not None and \
                        not (child_idx & parent_idx):
                    self.obligation(max(roles.values()), "thread",
                                    f"shared#{gid}", "discharged",
                                    f"disjoint constant write indices "
                                    f"child {sorted(child_idx)} vs "
                                    f"parent {sorted(parent_idx)}")
                    continue
                if not (g.get("locked") or g.get("disjoint")):
                    names = [n for n, v in self.vars.items() if v["gid"] == gid]
                    label = names[0] if names else f"shared#{gid}"
                    self.diag(max(roles.values()), "SP011", "error",
                              f"shared '{label}' is written by both parent "
                              "and child with no lock or disjoint-range proof",
                              "Write disjoint ranges and annotate "
                              f"'// safety: disjoint {label}', or guard "
                              "writes with locked/unlocked annotations.")
                    self.obligation(max(roles.values()), "thread", label,
                                    "failed", "unsynchronised shared writes")
        return self

    def verdict(self, strict=False, strict_bounds=False):
        if self.proof:
            strict = True
        bad = 0
        for d in self.diags:
            if d["severity"] == "error":
                bad += 1
            elif strict and d["severity"] == "warning":
                bad += 1
            elif (strict or strict_bounds) and d["code"] == "SP014":
                bad += 1
        return bad

    def certificate(self):
        counts = {"discharged": 0, "failed": 0, "unknown": 0}
        for o in self.obligations:
            counts[o["status"]] = counts.get(o["status"], 0) + 1
        return {
            "checker": f"scargox safety-plus {VERSION}",
            "file": self.filename,
            "sha256": hashlib.sha256(self.source.encode()).hexdigest(),
            "obligation_counts": counts,
            "obligations": self.obligations,
            "diagnostics": self.diags,
            "assumptions": self.assumptions,
            "proof_mode": self.proof,
            "inferred_lifetimes": self.lifetimes,
            "send_sync": self.send_sync,
            "not_a_formal_proof": (
                "Proof mode discharges obligations with interval "
                "arithmetic, inferred last-use lifetimes, inferred "
                "Send/Sync classes, call-site precondition checks and "
                "constant-index disjointness; trusted annotations are "
                "rejected there. Still no proof assistant, no CFG "
                "completeness, and unknown aliasing through call "
                "results/records/dicts is not modelled. Discharged "
                "means this checker proved it in its model, not that "
                "a proof assistant verified the compiler."),
        }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Scargox safety-plus opt-in ownership/borrow/thread/"
                    "bounds checker (additions-only; compiler untouched)")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--strict", action="store_true",
                    help="warnings and unproven-bounds hints fail")
    ap.add_argument("--strict-bounds", action="store_true",
                    help="unproven index bounds fail")
    ap.add_argument("--proof", action="store_true",
                    help="fail-closed proof mode: inferred lifetimes, "
                         "inferred Send/Sync, trusted annotations "
                         "rejected, interval-solver discharge")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--certificate", metavar="PATH",
                    help="write proof-obligation certificate JSON (1 file)")
    ap.add_argument("--quiet-hints", action="store_true")
    args = ap.parse_args(argv)
    if args.certificate and len(args.files) != 1:
        ap.error("--certificate needs exactly one file")
    exit_code = 0
    report = []
    for path in args.files:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                source = f.read()
        except OSError as e:
            print(f"{path}: cannot read: {e}", file=sys.stderr)
            exit_code = 2
            continue
        chk = Checker(source, path, proof=args.proof).run()
        bad = chk.verdict(args.strict, args.strict_bounds)
        if bad:
            exit_code = 1
        if args.certificate:
            with open(args.certificate, "w", encoding="utf-8") as f:
                json.dump(chk.certificate(), f, indent=2)
                f.write("\n")
        if args.json:
            report.append({"file": path, "ok": bad == 0,
                           "diagnostics": chk.diags,
                           "obligations": chk.obligations,
                           "assumptions": chk.assumptions, "proof_mode": chk.proof, "inferred_lifetimes": chk.lifetimes, "send_sync": chk.send_sync})
        else:
            shown = [d for d in chk.diags
                     if not (args.quiet_hints and d["severity"] == "hint")]
            for d in sorted(shown, key=lambda d: (d["line"], d["code"])):
                print(f"{path}:{d['line']}: {d['severity']} {d['code']}: "
                      f"{d['message']}")
                if d["hint"]:
                    print(f"    hint: {d['hint']}")
            counts = chk.certificate()["obligation_counts"]
            print(f"{path}: {'OK' if bad == 0 else 'FAILED'} "
                  f"({len([d for d in chk.diags if d['severity']=='error'])} errors, "
                  f"{len([d for d in chk.diags if d['severity']=='warning'])} warnings, "
                  f"{len([d for d in chk.diags if d['severity']=='hint'])} hints; "
                  f"obligations discharged={counts['discharged']} "
                  f"unknown={counts['unknown']} failed={counts['failed']})")
    if args.json:
        print(json.dumps(report, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
