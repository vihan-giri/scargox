# Model checking — verify a Scargox state machine, prove counterexamples

Additions-only. Existing `model_check.py` prototype is untouched;
`modelcheck_real.py` is the working version.

## What it does

The model is real Scargox source — `fn step(state, event)`,
`fn invariant(state)`, optional `fn trans_ok(state, event, next)` —
with the finite domain declared in annotation comments:

```scargox
// model: initial=0
// states: 0=both_closed, 1=inner_open, 2=outer_open, 3=both_open
// events: 0=open_inner, 1=close_inner, 2=open_outer, 3=close_outer
fn step(state, event) { ... }
fn invariant(state) { return state != 3 }
```

BFS explores every reachable state. Safe model → proof summary
(reachable states, transitions explored, unreachable/deadlock states).
Unsafe model → shortest counterexample trace, and
`verify_counterexample()` replays it through a freshly compiled
`step()` to prove it really reaches a violating state. Tampered
traces fail the proof (tested). `can_reach()` gives shortest witnesses.

Examples: `airlock_safe.scargox`, `airlock_buggy.scargox`,
`order_lifecycle.scargox` (transition rule via `trans_ok`),
`order_buggy.scargox` (cancel after shipping).

## Run

```sh
python3 modelcheck_real.py airlock_safe.scargox airlock_buggy.scargox \
    order_lifecycle.scargox order_buggy.scargox
python3 test_modelcheck_real.py     # 10 tests
```

Verified output (2026-12-26):

```
airlock_safe:    SAFE -- invariant holds on all 3 reachable states;
                 12 transitions explored; both_open unreachable
airlock_buggy:   UNSAFE -- both_closed --open_inner--> inner_open
                 --open_outer--> both_open (2 steps, shortest)
                 counterexample replay proof: verified
order_lifecycle: SAFE -- 5 states, 20 transitions;
                 deadlock/terminal: delivered, cancelled
order_buggy:     UNSAFE -- placed --pay--> paid --ship--> shipped
                 --cancel--> cancelled; replay proof: verified
```

Exit codes: 0 safe, 1 counterexample, 2 model error (missing
annotations, `step()` returning an undeclared state, ...).

## Honest limits

- Explicit-state BFS over a declared finite domain only: no temporal
  logic (liveness/fairness), no symbolic/SMT solving, no unbounded
  data — counters must be encoded into the finite state set by hand
  (a 51-state counter model is covered in tests).
- `step()` is compiled by the documented subset compiler in
  `../effects/effects_real.py`, not the native compiler. This verifies
  the model as written; it does not prove a larger program or the
  native build refines the model. Native build/run was not executed
  in this change.
- Real closure = a `verify` library/runner mode in Scargox itself.
