# incremental — real incremental check + test selection

`incremental.py` parses real `import "x"` lines, resolves sibling files
and `libraries/<name>.scargox`, builds the transitive dependency graph,
fingerprints each entry from dependency contents + compiler identity,
and runs the real `./scargox check --json` only when something changed.
Unchanged entries reuse the cached verdict with zero compiler runs.

```sh
python3 incremental.py deps example/main.scargox
python3 incremental.py check --cache /tmp/cache.json example/main.scargox example/other.scargox
python3 incremental.py check --cache /tmp/cache.json example/main.scargox example/other.scargox  # cached
python3 incremental.py affected --changed example/helper.scargox -- example/main.scargox example/other.scargox
python3 test_incremental.py   # proof suite
```

Proof (`test_incremental.py`, all passing): deps include the sibling
helper and the real `libraries/math.scargox`; first check runs the
compiler twice, second check zero times; editing the helper rechecks
only `main`, breaking it flips main's verdict to FAIL with the compiler
error while `other` stays cached-ok; real repo examples check and cache;
corrupt cache forces a real recheck instead of lying.

Honest limits: external tooling caching whole-entry verdicts, not a
query cache inside the compiler — no Blood-style 0.2s-in-3.6M-LOC claim.
Compiler identity is launcher hash + stage3 size/mtime (not a full hash
of the 7 MB binary, by design). `incremental_check.py` is the earlier
hash demo, kept untouched.
