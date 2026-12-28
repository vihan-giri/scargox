#!/usr/bin/env python3
"""Proof: incremental check on real Scargox programs (repo example project
copied to a temp dir so edits never touch the repo, plus real repo files)."""
import pathlib, shutil, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from incremental import IncrementalChecker, dependency_graph, ROOT

HERE = pathlib.Path(__file__).parent
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not cond: fails.append(name)

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    proj = td / "proj"; shutil.copytree(HERE / "example", proj)
    main, other, helper = proj/"main.scargox", proj/"other.scargox", proj/"helper.scargox"
    cache = td / "cache.json"

    # dependency graph sees sibling import AND the real libraries/math.scargox
    files, unresolved = dependency_graph(main)
    check("deps include helper + libraries/math.scargox",
          helper.resolve() in files and (ROOT/"libraries/math.scargox").resolve() in files
          and not unresolved, str(sorted(str(f) for f in files)))

    c = IncrementalChecker(cache)
    r = c.check([main, other])
    check("first check: both ok, compiler really ran twice",
          all(x["ok"] for x in r) and c.invocations == 2 and not any(x["cached"] for x in r))

    c = IncrementalChecker(cache)  # fresh instance: cache must come from disk
    r = c.check([main, other])
    check("second check: zero compiler invocations, both cached",
          c.invocations == 0 and all(x["cached"] and x["ok"] for x in r))

    helper.write_text("// edited\nfn double_it(n) { return n * 2 }\n")
    run, skip = c.affected([main, other], [helper])
    check("affected(): helper edit selects main only",
          run == [str(main.resolve())] and skip == [str(other.resolve())])
    r = c.check([main, other])
    check("after helper edit: only main rechecked",
          c.invocations == 1 and not r[0]["cached"] and r[1]["cached"])

    helper.write_text("fn double_it(n) { return nosuchfn(n) }\n")
    r = c.check([main, other])
    check("broken helper: main verdict flips to FAIL with compiler error, other stays cached-ok",
          not r[0]["ok"] and "nosuchfn" in r[0]["verdict"].get("error", "")
          and r[1]["ok"] and r[1]["cached"], str(r[0]["verdict"]))

    helper.write_text("fn double_it(n) { return n * 2 }\n")
    r = c.check([main, other])
    check("fixed helper: main ok again", r[0]["ok"] and c.invocations == 3)

    # the copied project also really runs through the compiler
    out = subprocess.run([str(ROOT/"scargox"), "run", str(main)],
                         capture_output=True, text=True, cwd=ROOT, timeout=60)
    check("example program runs: 42/10/12", out.stdout.split() == ["42", "10", "12"], out.stdout)

    # real repo sources, read-only
    c2 = IncrementalChecker(td / "repo-cache.json")
    entries = [ROOT/"examples/hello.scargox", ROOT/"examples/fibonacci.scargox",
               ROOT/"examples/arrays.scargox"]
    r = c2.check(entries)
    check("repo examples check ok (real compiler)", all(x["ok"] for x in r) and c2.invocations == 3)
    c2 = IncrementalChecker(td / "repo-cache.json")
    r = c2.check(entries)
    check("repo examples second pass fully cached", c2.invocations == 0 and all(x["cached"] for x in r))

    # corrupt cache must not crash or lie: it rechecks
    (td / "repo-cache.json").write_text("{not json")
    c3 = IncrementalChecker(td / "repo-cache.json")
    r = c3.check(entries[:1])
    check("corrupt cache -> real recheck, still ok", c3.invocations == 1 and r[0]["ok"])

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
