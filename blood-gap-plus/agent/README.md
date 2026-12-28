# agent — signature index + verified guide from the real tree

`agent_index.py` scans every `libraries/*.scargox` for fn signatures
with parameter names/types, return type, file, line and doc comment
(currently 903 files / 8,733 functions — counts are generated, not
typed in), extracts builtins from AGENTS.md (178), and stamps the
index with a hash of the library sources so staleness is detectable.

```sh
python3 agent_index.py build          # -> signatures.generated.json
python3 agent_index.py search contrast_ratio
python3 agent_index.py show gcd       # gcd(a, b) -> i64  [math] libraries/math.scargox:7
python3 agent_index.py map            # per-library function counts
python3 agent_index.py guide          # -> GUIDE.generated.md
python3 agent_index.py verify         # index fresh? every guide snippet runs?
python3 test_agent.py                 # proof suite
```

The generated guide's counts and example signatures come from the
index itself, and every code snippet in it is extracted and actually
run/checked with the real compiler by `verify` — a snippet that stops
working (test breaks one on purpose) fails verification.

Honest limits: signatures are parsed from source text, not dumped by
the compiler (no such dump exists yet); the function count is
cross-checked in tests against an independent grep-style count.
Builtins come from AGENTS.md prose — a builtin undocumented there is
missing here. This is packaging/tooling, not a `scargox guide`
compiler verb. `signatures.py`/`GUIDE.md`/`SKILL.md` are the earlier
versions, kept untouched; `signatures.generated.json` and
`GUIDE.generated.md` are the generated artifacts (regenerate after
library changes; `verify` tells you when they're stale).
