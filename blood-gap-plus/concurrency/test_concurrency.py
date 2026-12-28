#!/usr/bin/env python3
"""Proof: structured concurrency over compiled Scargox programs —
parallelism measured, cancellation proven by absent marker files,
failures aggregated, no orphans."""
import pathlib, subprocess, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from structured_runtime import (TaskSpec, Scope, ScopeError, TaskTimeout,
                                all_tasks, race, race_ok, with_timeout,
                                par_map, compile_task, ROOT)

EX = pathlib.Path(__file__).parent / "example"
W, F, SQ = EX/"worker.scargox", EX/"failer.scargox", EX/"square.scargox"
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not cond: fails.append(name)

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td); cache = td / "cache"

    b1 = compile_task(W, cache); mtime = b1.stat().st_mtime_ns
    b2 = compile_task(W, cache)
    check("compile cache: same binary, not rebuilt", b1 == b2 and b2.stat().st_mtime_ns == mtime)

    t = time.monotonic()
    results = all_tasks([TaskSpec(f"w{i}", W, [300, f"worker-{i}"]) for i in range(3)], cache)
    elapsed = time.monotonic() - t
    check("all: 3x300ms parallel (<0.7s), order preserved",
          elapsed < 0.7 and [r.stdout.strip() for r in results] ==
          ["worker-0", "worker-1", "worker-2"], f"{elapsed:.2f}s")

    marker = td / "slow-finished.txt"
    t = time.monotonic()
    winner = race([TaskSpec("slow", W, [900, "slow", marker]),
                   TaskSpec("fast", W, [50, "fast"])], cache)
    elapsed = time.monotonic() - t
    check("race: fast wins, returns without waiting for loser",
          winner.stdout.strip() == "fast" and elapsed < 0.6, f"{elapsed:.2f}s")
    time.sleep(1.0)  # past the loser's would-be finish
    check("race: cancelled loser never wrote its marker (really killed)",
          not marker.exists())

    winner = race_ok([TaskSpec("bad", F, [50]),
                      TaskSpec("good", W, [200, "good"])], cache)
    check("race_ok: early failure tolerated, first success wins",
          winner.ok and winner.stdout.strip() == "good")
    try:
        race_ok([TaskSpec("bad1", F, [30]), TaskSpec("bad2", F, [60])], cache)
        check("race_ok: all fail -> ScopeError", False)
    except ScopeError as e:
        check("race_ok: all fail -> ScopeError", len(e.results) == 2)

    marker2 = td / "timeout-finished.txt"
    t = time.monotonic()
    try:
        with_timeout(TaskSpec("slow", W, [2000, "slow", marker2]), 0.2, cache)
        check("with_timeout raises TaskTimeout", False)
    except TaskTimeout as e:
        check("with_timeout raises TaskTimeout, task killed+reaped",
              e.result.timed_out and e.result.cancelled and time.monotonic() - t < 1.0)
    time.sleep(0.3)
    check("with_timeout: killed task wrote no marker", not marker2.exists())

    # scope waits for all even when one fails; failure aggregates
    try:
        with Scope(cache) as scope:
            scope.fork(TaskSpec("bad", F, [50]))
            scope.fork(TaskSpec("slow-ok", W, [300, "slow-ok"]))
        check("scope: child failure raises ScopeError", False)
    except ScopeError as e:
        by_name = {r.name: r for r in e.results}
        check("scope: waited for sibling, aggregated failure",
              by_name["slow-ok"].stdout.strip() == "slow-ok"
              and by_name["bad"].returncode == 3)

    # exception in scope body cancels children
    marker3 = td / "body-exc-finished.txt"
    try:
        with Scope(cache) as scope:
            h = scope.fork(TaskSpec("child", W, [900, "child", marker3]))
            raise RuntimeError("body failed")
    except RuntimeError:
        pass
    check("scope body exception: child cancelled and reaped (no orphan)",
          h.poll() is not None and scope.results[0].cancelled)
    time.sleep(1.0)
    check("scope body exception: cancelled child wrote no marker", not marker3.exists())

    t = time.monotonic()
    results = par_map(SQ, [1, 2, 3, 4, 5, 6], max_parallel=3, cache_dir=cache)
    check("par_map: squares in order, bounded parallel (6x100ms/3 < 0.55s)",
          [r.stdout.strip() for r in results] == ["1", "4", "9", "16", "25", "36"]
          and time.monotonic() - t < 0.55, f"{time.monotonic()-t:.2f}s")

    # in-language pattern, real compiler
    r = subprocess.run([str(ROOT/"scargox"), "run", str(EX/"scoped_fork.scargox")],
                       capture_output=True, text=True, cwd=ROOT, timeout=60)
    check("scoped_fork.scargox: fork+shared+wait_children sums to 30",
          r.returncode == 0 and r.stdout.strip() == "30", r.stdout + r.stderr)

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
