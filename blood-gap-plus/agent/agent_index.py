#!/usr/bin/env python3
"""Agent packaging from the real tree: signature index + verified guide.

Unlike signatures.py (name+args only, written blind), this:
  * scans every libraries/*.scargox for fn signatures WITH parameter
    names/types, return type, file, line number and doc comment,
  * extracts the builtin list from AGENTS.md's Builtins section,
  * stamps the index with a hash of the library sources so staleness
    is detectable (`verify` fails if the tree changed since build),
  * provides search / show --sig / map over that index,
  * generates a one-screen guide whose counts and example signatures
    come from the index itself, and whose every code snippet is
    extracted and actually run/checked with the real compiler by
    `verify` — a guide snippet that stops working fails verification.

Honest limits: signatures are parsed from source text, not from the
compiler's own symbol table (no such dump exists yet); a fn written in
a shape the regex misses would be absent — the count is cross-checked
in tests against an independent grep-style count. Builtins come from
AGENTS.md prose, so a builtin missing from that section is missing
here. This is packaging/tooling, not a `scargox guide` compiler verb.

Usage:
  python3 agent_index.py build [-o signatures.generated.json]
  python3 agent_index.py search <query> [--index PATH]
  python3 agent_index.py show <fn-name> [--index PATH]
  python3 agent_index.py map [--index PATH]
  python3 agent_index.py guide [-o GUIDE.generated.md]
  python3 agent_index.py verify [--index PATH] [--guide PATH]
"""
import hashlib, json, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).parent
FN_RE = re.compile(r"^fn\s+(\w+)\s*\(([^)]*)\)\s*(?:->\s*(\w+))?", re.M)


def _doc_for(lines, idx):
    """Doc = comment block directly above, else first comment inside body."""
    doc = []
    j = idx - 1
    while j >= 0 and lines[j].strip().startswith("//"):
        doc.append(lines[j].strip()[2:].strip()); j -= 1
    if doc and j >= 0:  # j<0 means block reaches line 1: file header, not fn doc
        return " ".join(reversed(doc))
    for k in range(idx + 1, min(idx + 3, len(lines))):
        s = lines[k].strip()
        if s.startswith("//"):
            return s[2:].strip()
        if s:
            break
    return ""


def scan_libraries(root=ROOT):
    sigs, hasher = [], hashlib.sha256()
    files = sorted((root / "libraries").glob("*.scargox"))
    for p in files:
        data = p.read_bytes()
        hasher.update(p.name.encode()); hasher.update(data)
        text = data.decode(errors="ignore")
        lines = text.splitlines()
        for m in FN_RE.finditer(text):
            line_no = text[:m.start()].count("\n") + 1
            params = []
            for raw in m.group(2).split(","):
                raw = raw.strip()
                if not raw:
                    continue
                if ":" in raw:
                    pname, ptype = [x.strip() for x in raw.split(":", 1)]
                else:
                    pname, ptype = raw, None
                params.append({"name": pname, "type": ptype})
            sigs.append({"lib": p.stem, "fn": m.group(1), "params": params,
                         "returns": m.group(3), "file": f"libraries/{p.name}",
                         "line": line_no, "doc": _doc_for(lines, line_no - 1)})
    return sigs, len(files), hasher.hexdigest()


def scan_builtins(root=ROOT):
    text = (root / "AGENTS.md").read_text(errors="ignore")
    section = text.split("## Builtins", 1)[1].split("\n## ", 1)[0] \
        if "## Builtins" in text else ""
    builtins = {}
    for line in section.splitlines():
        m = re.match(r"-\s+([^:]+):", line)
        category = m.group(1).strip() if m else "builtin"
        for span in re.findall(r"`([^`]+)`", line):
            for token in span.split():
                name = token.split("(")[0].strip(".,;")
                if re.fullmatch(r"[a-z_][a-z0-9_]*", name):
                    builtins.setdefault(name, category)
    # Some builtins (https_get, db_open, json_parse...) are documented
    # in the Libraries + ecosystem section; scan it line by line too
    # (whole-file backtick scanning grabs prose false positives).
    if "## Libraries + ecosystem" in text:
        eco = text.split("## Libraries + ecosystem", 1)[1].split("\n## ", 1)[0]
        for line in eco.splitlines():
            for span in re.findall(r"`([^`]+)`", line):
                for name in re.findall(r"\b([a-z_][a-z0-9_]*)\s*\(", span):
                    builtins.setdefault(name, "documented in AGENTS.md")
    return [{"name": n, "category": c} for n, c in sorted(builtins.items())]


def build_index(root=ROOT):
    sigs, n_files, source_hash = scan_libraries(root)
    builtins = scan_builtins(root)
    return {"generated_from": {"library_files": n_files,
                               "functions": len(sigs),
                               "builtins": len(builtins),
                               "source_hash": source_hash},
            "signatures": sigs, "builtins": builtins}


def format_sig(s):
    params = ", ".join(p["name"] + (f": {p['type']}" if p["type"] else "")
                       for p in s["params"])
    ret = f" -> {s['returns']}" if s["returns"] else ""
    return f"{s['fn']}({params}){ret}"


def search(index, query):
    q = query.lower()
    return [s for s in index["signatures"]
            if q in s["fn"].lower() or q in s["doc"].lower() or q in s["lib"].lower()]


def show(index, name):
    return [s for s in index["signatures"] if s["fn"] == name]


def library_map(index):
    counts = {}
    for s in index["signatures"]:
        counts[s["lib"]] = counts.get(s["lib"], 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))


GUIDE_SNIPPETS = [
    ("run", 'x = 95\nprint("Score", x)\nif x > 90 { print("A") } else { print("B") }'),
    ("run", 'fn add(a, b) { return a + b }\nprint(add(20, 22))'),
    ("run", 'import "math"\nprint(clamp(15, 0, 10))\nprint(gcd(48, 36))'),
    ("run", 'record User { name: str, score }\nu = User("Ada", 42)\nprint(u.name, u.score)'),
    ("run", 'total = 0\nfor i in 1 to 10 { total += i }\nprint(total)'),
    ("check", 'website("Scargox", "Code without limits")\nstart(8080)'),
]


def generate_guide(index):
    g = index["generated_from"]
    gcd = show(index, "gcd")[0] if show(index, "gcd") else None
    top = ", ".join(f"{lib} ({n})" for lib, n in library_map(index)[:5])
    lines = [
        "# Scargox guide — one screen (generated, verified)",
        "",
        f"Generated from the real tree: {g['library_files']} library files, "
        f"{g['functions']} library functions, {g['builtins']} documented builtins. "
        f"Source hash {g['source_hash'][:12]}… — regenerate with "
        "`python3 blood-gap-plus/agent/agent_index.py guide`.",
        "",
        "Run `./scargox run f.scargox` · Build `./scargox build f.scargox -o f` · "
        "Check `./scargox check f.scargox --json` · Libs `./scargox libs`",
        "",
        "Every snippet below is extracted and run/checked by "
        "`agent_index.py verify` against the real compiler.",
        "",
    ]
    for kind, code in GUIDE_SNIPPETS:
        lines += [f"```scargox-{kind}", code, "```", ""]
    if gcd:
        lines.append(f"Example signature from the index: `{format_sig(gcd)}` "
                     f"({gcd['file']}:{gcd['line']}, import \"{gcd['lib']}\")")
        lines.append("")
    lines += [
        f"Largest libraries: {top}. Search signatures instead of reading "
        "sources: `agent_index.py search <word>`, `agent_index.py show <fn>`.",
        "",
        "Limits (honest): no classes/generics/closures; dynamic lists numeric "
        "only; top-level vars not visible in functions; no wasm target, no "
        "LSP, no GPU UI, server TLS not yet (HTTPS client exists); "
        "Windows/macOS are subsets. Programs run on the user's machine, no cloud.",
        "",
    ]
    return "\n".join(lines)


def verify_guide(guide_text, root=ROOT):
    """Run/check every fenced snippet; return list of result dicts."""
    results = []
    for kind, code in re.findall(r"```scargox-(run|check)\n(.*?)```",
                                 guide_text, re.S):
        with tempfile.TemporaryDirectory() as td:
            f = pathlib.Path(td) / "snippet.scargox"
            f.write_text(code)
            cmd = [str(root / "scargox"), kind, str(f)]
            if kind == "check":
                cmd.append("--json")
            r = subprocess.run(cmd, capture_output=True, text=True,
                               cwd=root, timeout=60)
            results.append({"kind": kind, "code": code.strip().splitlines()[0],
                            "ok": r.returncode == 0,
                            "output": (r.stdout + r.stderr).strip()[:200]})
    return results


def verify_index(index, root=ROOT):
    """True iff the index still matches the current library sources."""
    _, n_files, source_hash = scan_libraries(root)
    g = index["generated_from"]
    return g["source_hash"] == source_hash and g["library_files"] == n_files


def _load_index(path):
    if path and pathlib.Path(path).exists():
        return json.loads(pathlib.Path(path).read_text())
    return build_index()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    def opt(flag, default=None):
        return rest[rest.index(flag) + 1] if flag in rest else default
    if cmd == "build":
        index = build_index()
        out = pathlib.Path(opt("-o", HERE / "signatures.generated.json"))
        out.write_text(json.dumps(index))
        g = index["generated_from"]
        print(f"{g['functions']} signatures, {g['builtins']} builtins from "
              f"{g['library_files']} library files -> {out}")
        return 0
    if cmd in ("search", "show", "map"):
        index = _load_index(opt("--index"))
        if cmd == "map":
            for lib, n in library_map(index):
                print(f"{lib}: {n}")
            return 0
        hits = search(index, rest[0]) if cmd == "search" else show(index, rest[0])
        for s in hits[:50]:
            print(f"{format_sig(s)}  [{s['lib']}] {s['file']}:{s['line']}"
                  + (f"  — {s['doc']}" if s["doc"] else ""))
        print(f"{len(hits)} match(es)")
        return 0 if hits else 1
    if cmd == "guide":
        out = pathlib.Path(opt("-o", HERE / "GUIDE.generated.md"))
        out.write_text(generate_guide(build_index()))
        print(f"guide -> {out}")
        return 0
    if cmd == "verify":
        index = _load_index(opt("--index"))
        fresh = verify_index(index)
        print(f"index fresh: {fresh}")
        guide_path = opt("--guide")
        guide_text = pathlib.Path(guide_path).read_text() if guide_path \
            else generate_guide(index)
        results = verify_guide(guide_text)
        for r in results:
            print(f"{'ok  ' if r['ok'] else 'FAIL'} [{r['kind']}] {r['code']} "
                  f"-> {r['output'].splitlines()[0] if r['output'] else ''}")
        ok = fresh and all(r["ok"] for r in results) and bool(results)
        print("verify:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main())
