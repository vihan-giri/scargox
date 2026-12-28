#!/usr/bin/env python3
"""Minimal Scargox Language Server (Python stdlib only, no network).

Speaks LSP over stdio with Content-Length framing:
  initialize / initialized / shutdown / exit
  textDocument/didOpen, didChange (full sync), didClose
      -> textDocument/publishDiagnostics
  textDocument/completion   keywords + builtins + library functions + doc symbols
  textDocument/hover        builtin / library / user-function documentation
  textDocument/definition   user functions defined in the same document
  textDocument/documentSymbol

Library functions are discovered by scanning ../libraries/*.scargox
(relative to this file) for `fn name(...)` definitions, once, lazily.
Diagnostics are deliberately conservative (unbalanced delimiters,
unterminated string at EOF, duplicate fn, unknown import) so valid
Scargox is not flagged; use `./scargox check --json` for full checking.
"""
import json
import os
import re
import sys

KEYWORDS = [
    "fn", "return", "if", "elif", "else", "for", "in", "to", "while",
    "repeat", "times", "break", "continue", "import", "record", "let",
    "set", "define", "print", "end", "otherwise", "each", "from",
    "true", "false", "and", "or", "not", "as",
]
KEYWORD_DOC = {
    "fn": "`fn name(a, b) { ... }` — define a function (types optional).",
    "for": "`for i in 1 to 10 { }` inclusive, `for i in 0..10 { }` exclusive.",
    "repeat": "`repeat 3 times { ... }` — run a block N times.",
    "import": '`import "math"` — import a library (see `./scargox libs`).',
    "record": "`record Point { x, y }` then `p = Point(3, 4)`.",
    "if": "`if cond { } elif cond { } else { }`.",
    "while": "`while cond { ... }` — break/continue work.",
    "return": "Return a value from a function (implicit return also works).",
}
# Builtins documented in ../AGENTS.md (name -> short doc).
BUILTINS = {
    "print": "print(a, b) — space-joined output with newline",
    "println": "println(a) — output with newline",
    "write": "write(s) — output without newline",
    "ask": 'ask("? ") — prompt and read a line',
    "input": "input() — read a line", "input_int": "input_int() — read an integer",
    "argc": "argc() — argument count", "arg": "arg(i) — i-th argument (text)",
    "sqrt": "sqrt(x)", "pow": "pow(a, b)", "abs": "abs(x)", "min": "min(a, b)",
    "max": "max(a, b)", "floor": "floor(x)", "ceil": "ceil(x)", "log": "log(x)",
    "exp": "exp(x)", "tanh": "tanh(x)", "parse_int": "parse_int(s)",
    "parse_float": "parse_float(s)", "str_of_int": "str_of_int(n)",
    "str_of_float": "str_of_float(x)", "chr": "chr(code) — character from code",
    "len": "len(s) / len(list) — string length is bytes",
    "upper": "upper(s)", "lower": "lower(s)", "trim": "trim(s)",
    "replace": "replace(s, a, b)", "count": "count(s, sub)",
    "count_words": "count_words(s)", "str_contains": "str_contains(s, sub)",
    "substr": "substr(s, start, count)", "index_of": "index_of(s, sub)",
    "starts_with": "starts_with(s, prefix)", "ends_with": "ends_with(s, suffix)",
    "env": 'env("HOME")', "exit": "exit(code)",
    "read": "read(path) — read a whole file", "save": "save(path, text)",
    "read_file": "read_file(path)", "write_file": "write_file(path, text)",
    "file_exists": "file_exists(path)", "list_dir": "list_dir(path)",
    "seed_random": "seed_random(42)", "random_range": "random_range(lo, hi)",
    "time_ms": "time_ms()", "sleep_ms": "sleep_ms(n)",
    "zeros": "zeros(n) — growable f64 list", "ones": "ones(n)",
    "fill": "fill(n, v)", "zeros32": "zeros32(n) — f32 list",
    "ones32": "ones32(n)", "fill32": "fill32(n, v)",
    "push": "push(list, v)", "pop": "pop(list)", "sum": "sum(list)",
    "dot": "dot(a, b)", "website": 'website(name, tagline) — full site, then start(port)',
    "start": "start(8080) — start the website server",
    "game": 'game("Title") ... play() — 3D game',
    "json_parse": "json_parse(text)", "json_num": 'json_num(text, "user.score")',
    "json_str": 'json_str(text, "city")',
    "dict": "dict() — with set_key/get_num/get_str/has_key",
}
FN_RE = re.compile(r"^\s*fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)", re.M)
WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

_lib_cache = None


def library_functions():
    """{fn_name: (library_name, signature)} from ../libraries/*.scargox."""
    global _lib_cache
    if _lib_cache is not None:
        return _lib_cache
    _lib_cache = {}
    lib_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "libraries")
    try:
        names = sorted(os.listdir(lib_dir))
    except OSError:
        return _lib_cache
    for name in names:
        if not name.endswith(".scargox"):
            continue
        try:
            with open(os.path.join(lib_dir, name), encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        for m in FN_RE.finditer(text):
            _lib_cache.setdefault(m.group(1), (name[:-8], "fn %s(%s)" % (m.group(1), m.group(2))))
    return _lib_cache


def library_names():
    lib_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "libraries")
    try:
        return {n[:-8] for n in os.listdir(lib_dir) if n.endswith(".scargox")}
    except OSError:
        return set()


def diagnostics(text):
    diags = []
    lines = text.split("\n")

    def add(line, col, end_col, severity, message):
        diags.append({
            "range": {"start": {"line": line, "character": col},
                      "end": {"line": line, "character": max(end_col, col + 1)}},
            "severity": severity, "source": "scargox-lsp", "message": message,
        })

    # Unbalanced delimiters / unterminated string, ignoring strings+comments.
    stack = []  # (char, line, col)
    pairs = {")": "(", "]": "[", "}": "{"}
    in_str = None  # (line, col) where the open string started
    i, line, col = 0, 0, 0
    while i < len(text):
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch == "\n":
            line, col, i = line + 1, 0, i + 1
            continue
        if in_str:
            if ch == "\\":
                i, col = i + 2, col + 2
                continue
            if ch == '"':
                in_str = None
            i, col = i + 1, col + 1
            continue
        if ch == '"' :
            in_str = (line, col)
        elif ch == "/" and nxt == "/":
            while i < len(text) and text[i] != "\n":
                i, col = i + 1, col + 1
            continue
        elif ch == "#":
            while i < len(text) and text[i] != "\n":
                i, col = i + 1, col + 1
            continue
        elif ch in "([{":
            stack.append((ch, line, col))
        elif ch in ")]}":
            if stack and stack[-1][0] == pairs[ch]:
                stack.pop()
            else:
                add(line, col, col + 1, 1, "Unmatched '%s' — no opening '%s'." % (ch, pairs[ch]))
        i, col = i + 1, col + 1
    for ch, ln, cl in stack:
        add(ln, cl, cl + 1, 1, "Unclosed '%s'." % ch)
    if in_str:
        add(in_str[0], in_str[1], in_str[1] + 1, 1, "Unterminated string.")

    # Duplicate function definitions.
    seen = {}
    for m in FN_RE.finditer(text):
        ln = text.count("\n", 0, m.start())
        if m.group(1) in seen:
            add(ln, 0, len(lines[ln]), 2,
                "Duplicate function '%s' (first defined on line %d)." % (m.group(1), seen[m.group(1)] + 1))
        else:
            seen[m.group(1)] = ln

    # Unknown library import (only when the library folder is present).
    libs = library_names()
    if libs:
        for ln, raw in enumerate(lines):
            m = re.match(r'\s*import\s+"([^"]+)"', raw)
            if m and m.group(1) not in libs and not m.group(1).endswith(".scargox"):
                add(ln, m.start(1), m.end(1), 2,
                    "Unknown library '%s' — not in libraries/ (see `./scargox libs`)." % m.group(1))
    return diags


def word_at(text, pos):
    lines = text.split("\n")
    if pos["line"] >= len(lines):
        return "", 0
    line = lines[pos["line"]]
    col = min(pos["character"], len(line))
    start = col
    while start > 0 and (line[start - 1].isalnum() or line[start - 1] == "_"):
        start -= 1
    end = col
    while end < len(line) and (line[end].isalnum() or line[end] == "_"):
        end += 1
    return line[start:end], start


def doc_symbols(text):
    symbols, fns = [], {}
    for m in FN_RE.finditer(text):
        ln = text.count("\n", 0, m.start())
        fns[m.group(1)] = (ln, m.group(2))
        symbols.append({"name": m.group(1), "kind": 12,  # Function
                        "range": {"start": {"line": ln, "character": 0},
                                  "end": {"line": ln, "character": len(m.group(0))}},
                        "selectionRange": {"start": {"line": ln, "character": 0},
                                           "end": {"line": ln, "character": len(m.group(0))}}})
    for m in re.finditer(r"^\s*record\s+([A-Za-z_][A-Za-z0-9_]*)", text, re.M):
        ln = text.count("\n", 0, m.start())
        symbols.append({"name": m.group(1), "kind": 23,  # Struct
                        "range": {"start": {"line": ln, "character": 0},
                                  "end": {"line": ln, "character": len(m.group(0))}},
                        "selectionRange": {"start": {"line": ln, "character": 0},
                                           "end": {"line": ln, "character": len(m.group(0))}}})
    return symbols, fns


class Server:
    def __init__(self, rfile, wfile):
        self.rfile, self.wfile = rfile, wfile
        self.docs = {}
        self.shutdown = False

    def send(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.wfile.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.wfile.flush()

    def reply(self, msg_id, result):
        self.send({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def publish(self, uri):
        self.send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics",
                   "params": {"uri": uri, "diagnostics": diagnostics(self.docs.get(uri, ""))}})

    def read_message(self):
        length = None
        while True:
            line = self.rfile.readline()
            if not line:
                return None
            line = line.strip()
            if not line:
                break
            if line.lower().startswith(b"content-length:"):
                length = int(line.split(b":", 1)[1])
        if length is None:
            return None
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def handle(self, msg):
        method, params, msg_id = msg.get("method", ""), msg.get("params") or {}, msg.get("id")
        if method == "initialize":
            self.reply(msg_id, {
                "capabilities": {
                    "textDocumentSync": 1,  # full
                    "completionProvider": {"triggerCharacters": ["."]},
                    "hoverProvider": True,
                    "definitionProvider": True,
                    "documentSymbolProvider": True,
                },
                "serverInfo": {"name": "scargox-lsp", "version": "0.1.0"},
            })
        elif method == "shutdown":
            self.shutdown = True
            self.reply(msg_id, None)
        elif method == "exit":
            return False
        elif method in ("textDocument/didOpen", "textDocument/didChange"):
            td = params.get("textDocument", {})
            uri = td.get("uri", "")
            if method.endswith("didOpen"):
                self.docs[uri] = td.get("text", "")
            else:
                changes = params.get("contentChanges") or [{}]
                self.docs[uri] = changes[-1].get("text", self.docs.get(uri, ""))
            self.publish(uri)
        elif method == "textDocument/didClose":
            uri = params.get("textDocument", {}).get("uri", "")
            self.docs.pop(uri, None)
            self.send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics",
                       "params": {"uri": uri, "diagnostics": []}})
        elif method == "textDocument/completion":
            uri = params.get("textDocument", {}).get("uri", "")
            text = self.docs.get(uri, "")
            prefix, _ = word_at(text, params.get("position", {"line": 0, "character": 0}))
            items = []
            for kw in KEYWORDS:
                if kw.startswith(prefix):
                    items.append({"label": kw, "kind": 14, "detail": "keyword"})
            for name, doc in BUILTINS.items():
                if name.startswith(prefix):
                    items.append({"label": name, "kind": 3, "detail": doc})
            _, fns = doc_symbols(text)
            for name, (ln, args) in fns.items():
                if name.startswith(prefix):
                    items.append({"label": name, "kind": 3,
                                  "detail": "fn %s(%s) — this file, line %d" % (name, args, ln + 1)})
            for name, (lib, sig) in library_functions().items():
                if name.startswith(prefix):
                    items.append({"label": name, "kind": 3,
                                  "detail": "%s — library %s" % (sig, lib)})
            deduped = {}
            for it in items:  # e.g. `print` is both keyword and builtin
                deduped.setdefault(it["label"], it)
            items = sorted(deduped.values(), key=lambda it: it["label"])
            self.reply(msg_id, {"isIncomplete": len(items) > 200, "items": items[:200]})
        elif method == "textDocument/hover":
            uri = params.get("textDocument", {}).get("uri", "")
            text = self.docs.get(uri, "")
            word, start = word_at(text, params.get("position", {"line": 0, "character": 0}))
            value = None
            _, fns = doc_symbols(text)
            if word in fns:
                ln, args = fns[word]
                value = "**fn %s(%s)** — defined in this file, line %d" % (word, args, ln + 1)
            elif word in BUILTINS:
                value = "**%s** — Scargox builtin" % BUILTINS[word]
            elif word in KEYWORD_DOC:
                value = KEYWORD_DOC[word]
            elif word in library_functions():
                lib, sig = library_functions()[word]
                value = "**%s** — from library `%s` (`import \"%s\"`)" % (sig, lib, lib)
            if value is None:
                self.reply(msg_id, None)
            else:
                line = params.get("position", {}).get("line", 0)
                self.reply(msg_id, {"contents": {"kind": "markdown", "value": value},
                                    "range": {"start": {"line": line, "character": start},
                                              "end": {"line": line, "character": start + len(word)}}})
        elif method == "textDocument/definition":
            uri = params.get("textDocument", {}).get("uri", "")
            text = self.docs.get(uri, "")
            word, _ = word_at(text, params.get("position", {"line": 0, "character": 0}))
            _, fns = doc_symbols(text)
            if word in fns:
                ln = fns[word][0]
                self.reply(msg_id, {"uri": uri, "range": {
                    "start": {"line": ln, "character": 0},
                    "end": {"line": ln, "character": len(word) + 3}}})
            else:
                self.reply(msg_id, None)
        elif method == "textDocument/documentSymbol":
            uri = params.get("textDocument", {}).get("uri", "")
            self.reply(msg_id, doc_symbols(self.docs.get(uri, ""))[0])
        elif msg_id is not None:
            self.send({"jsonrpc": "2.0", "id": msg_id,
                       "error": {"code": -32601, "message": "Method not found: %s" % method}})
        return True

    def serve(self):
        while True:
            msg = self.read_message()
            if msg is None or not self.handle(msg):
                break
        return 0 if self.shutdown else 1


if __name__ == "__main__":
    sys.exit(Server(sys.stdin.buffer, sys.stdout.buffer).serve())
