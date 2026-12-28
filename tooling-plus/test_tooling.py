#!/usr/bin/env python3
"""Real-run tests for tooling-plus: LSP protocol, package manager, debugger.
Run: python3 tooling-plus/test_tooling.py   (exit 0 = all pass)"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
FAILURES = []


def check(label, cond, detail=""):
    print("%s %s%s" % ("PASS" if cond else "FAIL", label, (" — " + detail) if detail else ""))
    if not cond:
        FAILURES.append(label)


def frame(obj):
    body = json.dumps(obj).encode()
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


def read_msgs(data):
    msgs, i = [], 0
    while i < len(data):
        head, _, rest = data[i:].partition(b"\r\n\r\n")
        length = int(head.split(b":")[1])
        msgs.append(json.loads(rest[:length]))
        i += len(head) + 4 + length
    return msgs


def test_lsp():
    uri = "file:///tmp/demo.scargox"
    bad = 'import "nosuchlib"\nfn add(a, b) { return a + b }\nprint(add(1, 2)\n'  # unclosed (
    good = 'fn add(a, b) { return a + b }\nprint(add(1, 2))\npri'
    requests = b"".join(frame(m) for m in [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "initialized", "params": {}},
        {"jsonrpc": "2.0", "method": "textDocument/didOpen",
         "params": {"textDocument": {"uri": uri, "languageId": "scargox", "version": 1, "text": bad}}},
        {"jsonrpc": "2.0", "method": "textDocument/didChange",
         "params": {"textDocument": {"uri": uri, "version": 2},
                    "contentChanges": [{"text": good}]}},
        {"jsonrpc": "2.0", "id": 2, "method": "textDocument/completion",
         "params": {"textDocument": {"uri": uri}, "position": {"line": 2, "character": 3}}},
        {"jsonrpc": "2.0", "id": 3, "method": "textDocument/hover",
         "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 2}}},
        {"jsonrpc": "2.0", "id": 4, "method": "textDocument/definition",
         "params": {"textDocument": {"uri": uri}, "position": {"line": 1, "character": 7}}},
        {"jsonrpc": "2.0", "id": 5, "method": "textDocument/documentSymbol",
         "params": {"textDocument": {"uri": uri}}},
        {"jsonrpc": "2.0", "id": 6, "method": "shutdown", "params": None},
        {"jsonrpc": "2.0", "method": "exit"},
    ])
    proc = subprocess.run([PY, os.path.join(HERE, "scargox_lsp.py")],
                          input=requests, capture_output=True, timeout=60)
    check("lsp exits 0 after shutdown", proc.returncode == 0, "rc=%d" % proc.returncode)
    msgs = read_msgs(proc.stdout)
    by_id = {m["id"]: m for m in msgs if "id" in m}
    caps = by_id[1]["result"]["capabilities"]
    check("lsp initialize capabilities",
          caps["hoverProvider"] and caps["completionProvider"] and caps["textDocumentSync"] == 1)
    diags = [m["params"]["diagnostics"] for m in msgs
             if m.get("method") == "textDocument/publishDiagnostics"]
    check("lsp diagnostics on bad doc (unclosed + unknown import)",
          len(diags) >= 2 and len(diags[0]) >= 2,
          json.dumps([d["message"] for d in diags[0]]) if diags else "none")
    check("lsp diagnostics cleared on good doc", len(diags) >= 2 and diags[1] == [])
    labels = [it["label"] for it in by_id[2]["result"]["items"]]
    check("lsp completion for 'pri' includes print", "print" in labels, str(labels[:8]))
    hover = by_id[3]["result"]["contents"]["value"]
    check("lsp hover on print", "builtin" in hover, hover)
    check("lsp definition of add -> line 0",
          by_id[4]["result"]["range"]["start"]["line"] == 0)
    check("lsp documentSymbol lists add",
          [s["name"] for s in by_id[5]["result"]] == ["add"])


def run_cli(script, *argv):
    return subprocess.run([PY, os.path.join(HERE, script)] + list(argv),
                          capture_output=True, text=True, timeout=120)


def test_pkg():
    with tempfile.TemporaryDirectory() as tmp:
        dest = os.path.join(tmp, "proj")
        r = run_cli("scargox_pkg.py", "index", "--out", os.path.join(tmp, "registry.json"))
        check("pkg index", r.returncode == 0 and "indexed" in r.stdout, r.stdout.strip())
        with open(os.path.join(tmp, "registry.json")) as fh:
            index = json.load(fh)
        check("pkg index counts real libraries",
              index["package_count"] > 100 and "math" in index["packages"],
              "%d packages, %d functions" % (index["package_count"], index["function_count"]))
        r = run_cli("scargox_pkg.py", "list", "--search", "math")
        check("pkg list --search math", r.returncode == 0 and "math" in r.stdout)
        r = run_cli("scargox_pkg.py", "install", "math", "strings", "--dest", dest)
        check("pkg install math strings", r.returncode == 0, r.stdout.strip().split("\n")[0])
        check("pkg installed files + lockfile",
              os.path.isfile(os.path.join(dest, "scargox_packages", "math.scargox"))
              and os.path.isfile(os.path.join(dest, "scargox-lock.json")))
        r = run_cli("scargox_pkg.py", "installed", "--dest", dest)
        check("pkg installed lists math", "math" in r.stdout, r.stdout.strip())
        r = run_cli("scargox_pkg.py", "verify", "--dest", dest)
        check("pkg verify hashes OK", r.returncode == 0 and "0 problem" in r.stdout, r.stdout.strip())
        r = run_cli("scargox_pkg.py", "install", "nosuchpkg", "--dest", dest)
        check("pkg install unknown fails", r.returncode == 1)
        r = run_cli("scargox_pkg.py", "remove", "strings", "--dest", dest)
        check("pkg remove strings", r.returncode == 0 and not os.path.exists(
            os.path.join(dest, "scargox_packages", "strings.scargox")))


def test_debug():
    demo = os.path.join(HERE, "samples", "demo.scargox")
    r = run_cli("scargox_debug.py", "check", demo)
    check("debug check", r.returncode == 0 and "executable lines" in r.stdout, r.stdout.strip())
    r = run_cli("scargox_debug.py", "run", demo, "--break", "5,7", "--watch", "total", "--json")
    result = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    check("debug run breakpoints hit (line 5 x4, line 7 x1)",
          r.returncode == 0 and result.get("hits") == {"5": 4, "7": 1},
          json.dumps(result.get("hits")))
    check("debug watch + program output",
          any("[watch] total = 10" in line for line in result.get("output", []))
          and "total is 10" in result.get("output", []),
          json.dumps(result.get("output")))
    r = run_cli("scargox_debug.py", "trace", demo, "--json")
    result = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
    check("debug trace hits loop lines", r.returncode == 0
          and result.get("hits", {}).get("4") == 4, json.dumps(result.get("hits")))


if __name__ == "__main__":
    test_lsp()
    test_pkg()
    test_debug()
    print("RESULT: %s" % ("ALL PASS" if not FAILURES else "FAILURES: %s" % FAILURES))
    sys.exit(1 if FAILURES else 0)
