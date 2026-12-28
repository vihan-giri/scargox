"""Finite model checking of a state machine written in Scargox.

What this is (additions-only prototype, stdlib only):
  * The model is real Scargox source: `fn step(state, event)`,
    `fn invariant(state)` and optionally `fn trans_ok(state, event, next)`,
    plus annotation comments declaring the finite domain:
        // model: initial=0
        // states: 0=both_closed, 1=inner_open, 2=outer_open, 3=both_open
        // events: 0=open_inner, 1=close_inner, 2=open_outer, 3=close_outer
  * The Scargox functions are compiled (documented subset compiler in
    ../effects/effects_real.py) and BFS explores EVERY reachable state.
    A safe model returns a proof summary (reachable states, transitions
    explored, invariant checked on each). An unsafe model returns the
    SHORTEST counterexample trace, and verify_counterexample() replays
    that trace through a freshly compiled step() to prove it really
    reaches a violating state -- the trace is evidence, not a claim.
  * Reachability queries return a shortest witness path.

Honest limits: explicit-state BFS over a declared finite domain only.
No temporal logic (no liveness/fairness), no symbolic/SMT solving, no
unbounded data (counters must be encoded into the finite state set by
hand). step() must be total and deterministic over the declared domain;
out-of-domain returns are reported as model errors, not ignored. This
checks the model as written; it does not prove the native compiler or
a larger program refines the model.
"""
import argparse
import json
import os
import re
import sys
from collections import deque

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "effects"))
import effects_real as fx  # subset compiler + pure builtins (sibling dir)


class ModelError(Exception):
    pass


def _parse_kv_list(text):
    out = {}
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"(-?\d+)\s*=\s*([A-Za-z0-9_]+)$", part)
        if not m:
            raise ModelError(f"bad annotation entry: {part!r} (want n=name)")
        out[int(m.group(1))] = m.group(2)
    return out


def parse_model(source):
    """Extract domain annotations + compile step/invariant/trans_ok."""
    initial, states, events = None, None, None
    for line in source.splitlines():
        m = re.search(r"//\s*model:\s*initial\s*=\s*(-?\d+)", line)
        if m:
            initial = int(m.group(1))
        m = re.search(r"//\s*states:\s*(.+)$", line)
        if m:
            states = _parse_kv_list(m.group(1))
        m = re.search(r"//\s*events:\s*(.+)$", line)
        if m:
            events = _parse_kv_list(m.group(1))
    if initial is None or not states or not events:
        raise ModelError("missing // model: initial=, // states: or "
                         "// events: annotation")
    if initial not in states:
        raise ModelError(f"initial state {initial} not in declared states")
    ns = fx.compile_subset(source, fx.pure_builtins())
    for required in ("step", "invariant"):
        if required not in ns:
            raise ModelError(f"model must define fn {required}(...)")
    return {"initial": initial, "states": states, "events": events,
            "step": ns["step"], "invariant": ns["invariant"],
            "trans_ok": ns.get("trans_ok"), "namespace": ns}


def _name(table, code):
    return table.get(code, str(code))


def check_model(source, max_states=100000):
    """BFS all reachable states. Returns proof or counterexample dict."""
    model = parse_model(source)
    step, invariant, trans_ok = model["step"], model["invariant"], model["trans_ok"]
    states, events, initial = model["states"], model["events"], model["initial"]

    def trace_to(state, parent):
        steps = []
        while parent[state] is not None:
            prev, event = parent[state]
            steps.append({"from": prev, "from_name": _name(states, prev),
                          "event": event, "event_name": _name(events, event),
                          "to": state, "to_name": _name(states, state)})
            state = prev
        return list(reversed(steps))

    if not invariant(initial):
        return {"ok": False, "reason": "invariant false in initial state",
                "counterexample": [], "bad_state": initial,
                "bad_state_name": _name(states, initial),
                "states_explored": 1, "transitions_explored": 0}
    parent = {initial: None}
    queue = deque([initial])
    transitions = 0
    deadlocks = []
    while queue:
        state = queue.popleft()
        moved = False
        for event in sorted(events):
            nxt = step(state, event)
            transitions += 1
            if nxt not in states:
                raise ModelError(
                    f"step({_name(states, state)}, {_name(events, event)}) "
                    f"returned {nxt!r}, outside declared states")
            if trans_ok is not None and not trans_ok(state, event, nxt):
                trace = trace_to(state, parent) + [{
                    "from": state, "from_name": _name(states, state),
                    "event": event, "event_name": _name(events, event),
                    "to": nxt, "to_name": _name(states, nxt)}]
                return {"ok": False,
                        "reason": "transition rule violated",
                        "counterexample": trace,
                        "bad_state": nxt, "bad_state_name": _name(states, nxt),
                        "states_explored": len(parent),
                        "transitions_explored": transitions}
            if nxt != state:
                moved = True
            if nxt not in parent:
                if not invariant(nxt):
                    parent[nxt] = (state, event)
                    return {"ok": False,
                            "reason": "invariant violated",
                            "counterexample": trace_to(nxt, parent),
                            "bad_state": nxt,
                            "bad_state_name": _name(states, nxt),
                            "states_explored": len(parent),
                            "transitions_explored": transitions}
                parent[nxt] = (state, event)
                queue.append(nxt)
                if len(parent) > max_states:
                    return {"ok": None, "reason": "state bound hit",
                            "states_explored": len(parent),
                            "transitions_explored": transitions}
        if not moved:
            deadlocks.append(state)
    return {"ok": True,
            "proof": f"invariant holds on all {len(parent)} reachable "
                     f"states; {transitions} transitions explored; "
                     f"no reachable state violates it",
            "reachable_states": sorted(parent),
            "reachable_state_names": [_name(states, s) for s in sorted(parent)],
            "unreachable_states": [_name(states, s) for s in sorted(states)
                                   if s not in parent],
            "deadlock_states": [_name(states, s) for s in deadlocks],
            "states_explored": len(parent),
            "transitions_explored": transitions}


def verify_counterexample(source, result):
    """Replay a counterexample through freshly compiled step().

    Proof check: every step matches step(), the trace starts at the
    initial state, and the final state really violates invariant()
    (or the final transition violates trans_ok())."""
    if result.get("ok") is not False:
        return {"verified": False, "reason": "result is not a counterexample"}
    model = parse_model(source)
    state = model["initial"]
    for i, hop in enumerate(result["counterexample"]):
        if hop["from"] != state:
            return {"verified": False,
                    "reason": f"step {i}: trace from {hop['from']} != {state}"}
        actual = model["step"](state, hop["event"])
        if actual != hop["to"]:
            return {"verified": False,
                    "reason": f"step {i}: step() gives {actual}, "
                              f"trace claims {hop['to']}"}
        state = actual
    if state != result["bad_state"]:
        return {"verified": False, "reason": "trace does not end at bad_state"}
    invariant_broken = not model["invariant"](state)
    trans_broken = False
    if model["trans_ok"] is not None and result["counterexample"]:
        last = result["counterexample"][-1]
        trans_broken = not model["trans_ok"](last["from"], last["event"],
                                             last["to"])
    if not (invariant_broken or trans_broken):
        return {"verified": False,
                "reason": "final state violates neither invariant nor trans_ok"}
    return {"verified": True, "steps": len(result["counterexample"]),
            "final_state": state,
            "final_state_name": _name(model["states"], state),
            "invariant_broken": invariant_broken,
            "transition_broken": trans_broken}


def can_reach(source, target):
    """Shortest witness path to target state code, or None fields."""
    model = parse_model(source)
    if target not in model["states"]:
        raise ModelError(f"target {target} not in declared states")
    parent = {model["initial"]: None}
    queue = deque([model["initial"]])
    while queue:
        state = queue.popleft()
        if state == target:
            break
        for event in sorted(model["events"]):
            nxt = model["step"](state, event)
            if nxt not in parent:
                parent[nxt] = (state, event)
                queue.append(nxt)
    if target not in parent:
        return {"reachable": False, "target": target,
                "target_name": _name(model["states"], target), "witness": None}
    steps, state = [], target
    while parent[state] is not None:
        prev, event = parent[state]
        steps.append({"from": prev, "from_name": _name(model["states"], prev),
                      "event": event,
                      "event_name": _name(model["events"], event),
                      "to": state, "to_name": _name(model["states"], state)})
        state = prev
    return {"reachable": True, "target": target,
            "target_name": _name(model["states"], target),
            "witness": list(reversed(steps))}


def check_file(path):
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    result = check_model(source)
    result["file"] = path
    if result.get("ok") is False:
        result["counterexample_proof"] = verify_counterexample(source, result)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    exit_code = 0
    for path in args.files:
        try:
            result = check_file(path)
        except (ModelError, SyntaxError) as e:
            print(f"{path}: MODEL ERROR: {e}")
            exit_code = 2
            continue
        if args.json:
            print(json.dumps(result, indent=2))
        elif result["ok"]:
            print(f"{path}: SAFE -- {result['proof']}")
            print(f"  reachable: {result['reachable_state_names']}")
            if result["unreachable_states"]:
                print(f"  unreachable: {result['unreachable_states']}")
            if result["deadlock_states"]:
                print(f"  deadlock (no event moves): {result['deadlock_states']}")
        else:
            exit_code = 1
            print(f"{path}: UNSAFE -- {result['reason']}, "
                  f"bad state {result['bad_state_name']}")
            for hop in result["counterexample"]:
                print(f"  {hop['from_name']} --{hop['event_name']}--> "
                      f"{hop['to_name']}")
            print(f"  counterexample replay proof: "
                  f"{result['counterexample_proof']}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
