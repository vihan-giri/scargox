# concurrency — structured concurrency over real Scargox programs

`structured_runtime.py`: each task is a real `.scargox` program compiled
once to a native binary (cached by source hash) and run as a child
process, with enforced structured guarantees:

- `Scope` — fork children; leaving the scope waits for all; a body
  exception cancels and reaps every child; failures aggregate into
  `ScopeError`. No orphans.
- `all_tasks` — parallel, waits for all, input order preserved.
- `race` / `race_ok` — first finish / first success wins; losers are
  killed (process group, SIGTERM then SIGKILL) and reaped.
- `with_timeout` — overrun task killed and reaped, `TaskTimeout` raised.
- `par_map` — one program per input, bounded parallelism, ordered
  results, failure cancels the rest.

```sh
python3 demo.py               # race/all/par_map over example/ programs
python3 test_concurrency.py   # proof suite
```

Proof highlights: 3×300 ms workers finish in ~0.31 s in parallel;
a race loser and a timed-out task provably never write their completion
marker files (really killed, not just forgotten); scope waits for a
sibling even when another child fails; `example/scoped_fork.scargox`
shows the closest in-language pattern today
(`fork_process`/`shared_zeros`/`wait_children`, sums squares to 30).

Honest limits: tasks are OS processes, not in-language async tasks —
there is no `scope/fork` syntax in Scargox itself yet, and no
deterministic virtual-time scheduler (sleep_ms in a native binary is
wall-clock; timing tests use generous margins). `structured.py` is the
earlier virtual-time demo, kept untouched.
