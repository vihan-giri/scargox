#!/usr/bin/env python3
"""Runnable proof: race/all/par_map over the example Scargox programs."""
import pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from structured_runtime import TaskSpec, all_tasks, race, par_map

EX = pathlib.Path(__file__).parent / "example"
cache = pathlib.Path(tempfile.mkdtemp())

t = time.monotonic()
winner = race([TaskSpec("slow", EX/"worker.scargox", [800, "slow"]),
               TaskSpec("fast", EX/"worker.scargox", [50, "fast"])], cache)
print(f"race winner: {winner.stdout.strip()} in {time.monotonic()-t:.2f}s "
      f"(loser cancelled, not waited out)")

t = time.monotonic()
results = all_tasks([TaskSpec(f"w{i}", EX/"worker.scargox", [300, f"worker-{i}"])
                     for i in range(3)], cache)
print(f"all: {[r.stdout.strip() for r in results]} in {time.monotonic()-t:.2f}s "
      f"(3x300ms in parallel, not 0.90s sequential)")

results = par_map(EX/"square.scargox", [1, 2, 3, 4, 5, 6], max_parallel=3, cache_dir=cache)
print(f"par_map squares: {[r.stdout.strip() for r in results]}")
