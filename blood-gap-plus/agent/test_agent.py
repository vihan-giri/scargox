#!/usr/bin/env python3
"""Proof: signature index + guide generated from the real tree,
cross-checked against the filesystem and the real compiler."""
import copy, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import agent_index as ai

ROOT = ai.ROOT
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not cond: fails.append(name)

index = ai.build_index()
g = index["generated_from"]

# independent cross-checks against the filesystem (different method)
lib_files = list((ROOT / "libraries").glob("*.scargox"))
grep_count = sum(len(re.findall(r"^fn \w+\(", p.read_text(errors="ignore"), re.M))
                 for p in lib_files)
check("library file count matches filesystem", g["library_files"] == len(lib_files),
      f"{g['library_files']} vs {len(lib_files)}")
check("function count matches independent grep-style count",
      g["functions"] == grep_count == len(index["signatures"]),
      f"{g['functions']} vs {grep_count}")

gcd = ai.show(index, "gcd")
check("show gcd: exact signature, lib, return type",
      len(gcd) == 1 and ai.format_sig(gcd[0]) == "gcd(a, b) -> i64"
      and gcd[0]["lib"] == "math", str(gcd))
if gcd:
    actual = (ROOT / gcd[0]["file"]).read_text().splitlines()[gcd[0]["line"] - 1]
    check("show gcd: file:line points at the real definition",
          actual.startswith("fn gcd("), actual)
typed = [s for s in index["signatures"]
         if any(p["type"] for p in s["params"]) and s["doc"]]
check("typed params + doc comments captured", len(typed) > 100,
      f"{len(typed)} signatures with both; e.g. {ai.format_sig(typed[0])} — {typed[0]['doc'][:60]}")

builtins = {b["name"] for b in index["builtins"]}
check("builtins extracted from AGENTS.md",
      {"print", "https_get", "db_open", "fork_process", "sleep_ms"} <= builtins,
      f"{len(builtins)} builtins")

hits = ai.search(index, "contrast_ratio")
check("search finds real functions by name/doc",
      any(s["fn"] == "accessibility_contrast_ratio" for s in hits), f"{len(hits)} hits")
check("search with no match returns empty", ai.search(index, "zzqqxxyy") == [])
check("map covers every library, counts sum to total",
      sum(n for _, n in ai.library_map(index)) == g["functions"]
      and len(ai.library_map(index)) == g["library_files"])

check("fresh index verifies against tree", ai.verify_index(index))
stale = copy.deepcopy(index)
stale["generated_from"]["source_hash"] = "0" * 64
check("stale/tampered index detected", not ai.verify_index(stale))

guide = ai.generate_guide(index)
check("guide carries real generated counts",
      f"{g['library_files']} library files" in guide
      and f"{g['functions']} library functions" in guide)
results = ai.verify_guide(guide)
check("every guide snippet runs/checks with real compiler",
      len(results) == 6 and all(r["ok"] for r in results),
      "; ".join(f"{r['kind']}:{r['output'].splitlines()[0] if r['output'] else ''}"
                for r in results))
broken = guide.replace('print(add(20, 22))', 'print(nosuchfn(20, 22))')
check("verify catches a broken guide snippet",
      not all(r["ok"] for r in ai.verify_guide(broken)))

# shipped generated artifacts exist and are fresh
shipped = pathlib.Path(__file__).parent / "signatures.generated.json"
if shipped.exists():
    check("shipped signatures.generated.json is fresh",
          ai.verify_index(json.loads(shipped.read_text())))
else:
    check("shipped signatures.generated.json exists", False,
          "run: python3 agent_index.py build")

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
