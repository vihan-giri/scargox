#!/usr/bin/env python3
"""Real incremental `scargox check` + affected-test selection.

Unlike incremental_check.py (hash demo on invented files), this tool:
  * parses real `import "x"` / `use the x library` lines in Scargox source,
  * resolves them the way the compiler does for the common cases
    (sibling file first, then <repo>/libraries/<name>.scargox),
  * builds the transitive dependency graph (cycle-safe),
  * fingerprints an entry file from the *contents* of every transitive
    dependency plus the compiler launcher/binary identity,
  * runs the real `./scargox check <file> --json` only when that
    fingerprint changed, and reuses the cached verdict otherwise,
  * selects which tests are affected by a set of changed files.

Honest limits: this is external tooling, not a query cache inside the
compiler. It caches whole-entry check verdicts, not per-function queries,
so Blood's sub-second check of a huge codebase is NOT claimed. Imports
built dynamically (none exist in Scargox today) would be invisible.
Unresolved imports are recorded and hashed by name, so creating the
missing file later changes the fingerprint and forces a recheck.

Usage:
  python3 incremental.py deps  <file.scargox>
  python3 incremental.py check [--cache PATH] [--json] <file.scargox>...
  python3 incremental.py affected --changed <file>... -- <test.scargox>...
Exit code: 0 if every checked file is ok, 1 otherwise.
"""
import argparse, hashlib, json, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
IMPORT_RE = re.compile(r'^\s*import\s+"([^"]+)"', re.M)
USE_LIB_RE = re.compile(r'^\s*use\s+the\s+(\w+)\s+library\b', re.M)
CACHE_VERSION = 1


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compiler_fingerprint(root=ROOT) -> str:
    """Identity of the checker itself: launcher contents + stage3 stat.

    Hashing the 7 MB stage3 binary every run would defeat the purpose;
    size+mtime_ns is the standard make-style compromise, stated plainly.
    """
    parts = []
    launcher = root / "scargox"
    if launcher.exists():
        parts.append("launcher:" + _sha(launcher.read_bytes()))
    stage3 = root / "selfhost" / "scargox-stage3"
    if stage3.exists():
        st = stage3.stat()
        parts.append(f"stage3:{st.st_size}:{st.st_mtime_ns}")
    return _sha("\n".join(parts).encode())


def parse_imports(text: str):
    return IMPORT_RE.findall(text) + USE_LIB_RE.findall(text)


def resolve_import(name: str, from_file: pathlib.Path, root=ROOT):
    """Return the Path an import resolves to, or None if unresolved."""
    candidates = []
    for base in (from_file.parent, root, root / "libraries"):
        candidates += [base / name, base / (name + ".scargox")]
    for c in candidates:
        if c.is_file():
            return c.resolve()
    return None


def dependency_graph(entry, root=ROOT):
    """Transitive deps of entry. Returns (files:set[Path], unresolved:list).

    `files` includes the entry itself. Cycles terminate via `seen`.
    """
    entry = pathlib.Path(entry).resolve()
    files, unresolved, stack = set(), [], [entry]
    while stack:
        cur = stack.pop()
        if cur in files:
            continue
        files.add(cur)
        try:
            text = cur.read_text(errors="ignore")
        except OSError:
            unresolved.append(str(cur))
            continue
        for name in parse_imports(text):
            dep = resolve_import(name, cur, root)
            if dep is None:
                unresolved.append(name)
            elif dep not in files:
                stack.append(dep)
    return files, sorted(set(unresolved))


def fingerprint(entry, root=ROOT):
    files, unresolved = dependency_graph(entry, root)
    h = hashlib.sha256()
    h.update(compiler_fingerprint(root).encode())
    for f in sorted(files, key=str):
        h.update(str(f).encode())
        try:
            h.update(_sha(f.read_bytes()).encode())
        except OSError:
            h.update(b"<missing>")
    for name in unresolved:
        h.update(("unresolved:" + name).encode())
    return h.hexdigest(), files, unresolved


def run_compiler_check(entry, root=ROOT, timeout=120):
    """One real `./scargox check --json` invocation."""
    r = subprocess.run([str(root / "scargox"), "check", str(entry), "--json"],
                       capture_output=True, text=True, timeout=timeout, cwd=root)
    try:
        verdict = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        verdict = {"ok": False, "error": (r.stdout + r.stderr).strip()[:500]}
    verdict["exit_code"] = r.returncode
    return verdict


class IncrementalChecker:
    def __init__(self, cache_path, root=ROOT):
        self.cache_path = pathlib.Path(cache_path)
        self.root = root
        self.invocations = 0          # real compiler runs by this instance
        self.cache = self._load()

    def _load(self):
        try:
            data = json.loads(self.cache_path.read_text())
            if data.get("version") == CACHE_VERSION:
                return data
        except (OSError, ValueError):
            pass
        return {"version": CACHE_VERSION, "entries": {}}

    def _save(self):
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cache, indent=1, sort_keys=True))
        tmp.replace(self.cache_path)  # atomic on same filesystem

    def check(self, entries):
        """Check each entry, reusing cached verdicts when unchanged.

        Returns list of dicts: file, ok, cached, deps, unresolved, verdict.
        """
        results = []
        for entry in entries:
            entry = pathlib.Path(entry).resolve()
            fp, files, unresolved = fingerprint(entry, self.root)
            hit = self.cache["entries"].get(str(entry))
            if hit and hit.get("fingerprint") == fp:
                verdict, cached = hit["verdict"], True
            else:
                verdict = run_compiler_check(entry, self.root)
                self.invocations += 1
                cached = False
                self.cache["entries"][str(entry)] = {
                    "fingerprint": fp, "verdict": verdict,
                    "deps": sorted(str(f) for f in files),
                    "checked_at": time.time()}
            results.append({"file": str(entry), "ok": bool(verdict.get("ok")),
                            "cached": cached, "deps": sorted(str(f) for f in files),
                            "unresolved": unresolved, "verdict": verdict})
        self._save()
        return results

    def affected(self, tests, changed):
        """Which test entries depend (transitively) on any changed file."""
        changed = {pathlib.Path(c).resolve() for c in changed}
        out, skipped = [], []
        for t in tests:
            files, _ = dependency_graph(t, self.root)
            (out if files & changed else skipped).append(str(pathlib.Path(t).resolve()))
        return out, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("deps"); d.add_argument("file")
    c = sub.add_parser("check")
    c.add_argument("--cache", default=str(pathlib.Path.home() / ".cache/scargox-incremental.json"))
    c.add_argument("--json", action="store_true"); c.add_argument("files", nargs="+")
    a = sub.add_parser("affected")
    a.add_argument("--changed", nargs="+", required=True); a.add_argument("tests", nargs="+")
    args = ap.parse_args(argv)

    if args.cmd == "deps":
        files, unresolved = dependency_graph(args.file)
        for f in sorted(files, key=str):
            print(f)
        for u in unresolved:
            print(f"unresolved: {u}")
        return 0
    if args.cmd == "affected":
        run, skip = IncrementalChecker("/dev/null").affected(args.tests, args.changed)
        print(json.dumps({"run": run, "skip": skip}, indent=1))
        return 0
    checker = IncrementalChecker(args.cache)
    results = checker.check(args.files)
    if args.json:
        print(json.dumps({"invocations": checker.invocations, "results": results}, indent=1))
    else:
        for r in results:
            state = "cached" if r["cached"] else "checked"
            print(f"{'ok  ' if r['ok'] else 'FAIL'} [{state}] {r['file']}"
                  + ("" if r["ok"] else f"  {r['verdict'].get('error','')}"))
        print(f"compiler invocations: {checker.invocations} / {len(results)} files")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
