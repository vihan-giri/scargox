"""Property-based testing against real Scargox functions.

What this is (additions-only prototype, stdlib only):
  * Loads an actual .scargox file, compiles its functions (documented
    subset compiler in ../effects/effects_real.py) and runs generated
    inputs against the compiled Scargox property function itself --
    e.g. `fn prop_pages_fit(rows) { return page_count(rows) * 25 >= rows }`
    written in Scargox, not a Python re-implementation.
  * Generators: ints, bools, text, lists, multi-arg tuples, one_of.
  * Shrinking: ints toward 0, text/lists by removal + element shrink,
    tuples element-wise; result is locally minimal (no shrink candidate
    still fails) and is re-verified to still fail.
  * Replay token: base64 JSON {name, seed, trial, value, source sha256}.
    replay() re-runs exactly that value and, given the source, refuses
    if the source changed since the failure was found.
  * Executable adapter: check_executable() runs any compiled program
    (argv protocol: generated ints as arguments, result on stdout), so
    a natively built Scargox binary can be property-tested the same way
    once native build/run is approved and executed. In this change the
    adapter is tested with a stand-in executable; no native Scargox
    binary was built or run here, and that is not claimed.

Honest limits: subset compiler, not the native compiler; generators
cover int/bool/text/list/tuple, no records/dicts/floats yet; shrinking
is greedy local-minimum, not a proof of global minimality; a passing
run is evidence over `trials` generated cases, not a proof.
"""
import base64
import hashlib
import json
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "effects"))
import effects_real as fx  # subset compiler + pure builtins (sibling dir)

# ---------------------------------------------------------------- generators
class Gen:
    def __init__(self, fn, describe):
        self._fn, self.describe = fn, describe
    def __call__(self, rng):
        return self._fn(rng)

def ints(lo, hi):
    return Gen(lambda rng: rng.randint(lo, hi), f"ints({lo},{hi})")

def bools():
    return Gen(lambda rng: rng.random() < 0.5, "bools()")

def text(alphabet="abcxyz ", max_len=12):
    return Gen(lambda rng: "".join(rng.choice(alphabet)
                                   for _ in range(rng.randint(0, max_len))),
               f"text(max_len={max_len})")

def lists(elem, max_len=8):
    return Gen(lambda rng: [elem(rng) for _ in range(rng.randint(0, max_len))],
               f"lists({elem.describe},max_len={max_len})")

def tuples(*gens):
    return Gen(lambda rng: tuple(g(rng) for g in gens),
               "tuples(" + ",".join(g.describe for g in gens) + ")")

def one_of(*values):
    return Gen(lambda rng: rng.choice(values), f"one_of{values!r}")

# ---------------------------------------------------------------- shrinking
def shrink_candidates(value):
    """Simpler values to try, simplest first."""
    if isinstance(value, bool):
        return [False] if value else []
    if isinstance(value, int):
        if value == 0:
            return []
        sign = 1 if value > 0 else -1
        cands = [0, sign, value // 2, value - sign]
        seen, out = set(), []
        for c in cands:
            if c != value and abs(c) < abs(value) and c not in seen:
                seen.add(c); out.append(c)
        return out
    if isinstance(value, (str, list)):
        out = []
        n = len(value)
        # remove chunks: half, quarter, single elements
        for size in sorted({max(1, n // 2), max(1, n // 4), 1}, reverse=True):
            for start in range(0, n, size):
                out.append(value[:start] + value[start + size:])
        # shrink elements in place (chars simplify toward 'a', no recursion)
        for i, elem in enumerate(value):
            if isinstance(value, str):
                if elem != "a":
                    out.append(value[:i] + "a" + value[i + 1:])
            else:
                for cand in shrink_candidates(elem):
                    out.append(value[:i] + [cand] + value[i + 1:])
        # dedupe, keep order, drop identity
        seen, uniq = set(), []
        for c in out:
            key = json.dumps(c, sort_keys=True)
            if c != value and key not in seen:
                seen.add(key); uniq.append(c)
        return uniq
    if isinstance(value, tuple):
        out = []
        for i, elem in enumerate(value):
            for cand in shrink_candidates(elem):
                out.append(value[:i] + (cand,) + value[i + 1:])
        return out
    return []

def shrink(value, fails, max_evals=10000):
    """Greedy shrink while `fails` holds. Returns (minimal, evals)."""
    if not fails(value):
        return value, 1
    evals = 1
    improved = True
    while improved and evals < max_evals:
        improved = False
        for cand in shrink_candidates(value):
            evals += 1
            if fails(cand):
                value, improved = cand, True
                break
    return value, evals

# ---------------------------------------------------------------- checking
def _call(prop, value):
    if isinstance(value, tuple):
        return prop(*value)
    return prop(value)

def _token(name, seed, trial, value, source):
    payload = {"v": 1, "name": name, "seed": seed, "trial": trial,
               "value": list(value) if isinstance(value, tuple) else value,
               "tuple": isinstance(value, tuple),
               "source_sha256": hashlib.sha256(source.encode()).hexdigest()
               if source is not None else None}
    raw = json.dumps(payload, sort_keys=True).encode()
    return "replay:" + base64.urlsafe_b64encode(raw).decode()

def decode_token(token):
    if token.startswith("replay:"):
        token = token[len("replay:"):]
    return json.loads(base64.urlsafe_b64decode(token.encode()))

def check(prop, gen, trials=200, seed=0, name="property", source=None):
    """Run generated cases against prop. On failure: shrink + token."""
    rng = random.Random(seed)
    for trial in range(trials):
        value = gen(rng)
        try:
            ok = bool(_call(prop, value))
            error = None
        except Exception as e:  # a crash is a failing case, shrink it too
            ok, error = False, f"{type(e).__name__}: {e}"
        if not ok:
            def fails(v):
                try:
                    return not bool(_call(prop, v))
                except Exception:
                    return True
            minimal, evals = shrink(value, fails)
            return {"ok": False, "name": name, "seed": seed, "trial": trial,
                    "found": value, "shrunk": minimal, "shrink_evals": evals,
                    "error": error,
                    "replay": _token(name, seed, trial, minimal, source)}
    return {"ok": True, "name": name, "seed": seed, "trials": trials}

def replay(token, prop, source=None):
    """Re-run the exact shrunk value from a token. Verifies source hash."""
    payload = decode_token(token)
    if source is not None and payload.get("source_sha256") is not None:
        digest = hashlib.sha256(source.encode()).hexdigest()
        if digest != payload["source_sha256"]:
            return {"ok": None, "replayed": False,
                    "reason": "source changed since failure was recorded",
                    "value": payload["value"]}
    value = payload["value"]
    if isinstance(value, list) and payload.get("tuple"):
        value = tuple(value)
    try:
        holds = bool(_call(prop, value))
        error = None
    except Exception as e:
        holds, error = False, f"{type(e).__name__}: {e}"
    return {"ok": holds, "replayed": True, "name": payload["name"],
            "seed": payload["seed"], "trial": payload["trial"],
            "value": value, "error": error,
            "verdict": "property holds" if holds else "failure reproduced"}

def check_executable(argv, prop_on_output, gen, trials=50, seed=0,
                     name="executable property", timeout=10):
    """Property-test a compiled program: generated int(s) as argv,
    stdout (stripped) handed to prop_on_output(value, stdout, rc)."""
    def prop(value):
        args = [str(v) for v in value] if isinstance(value, tuple) else [str(value)]
        r = subprocess.run(list(argv) + args, capture_output=True,
                           text=True, timeout=timeout)
        return prop_on_output(value, r.stdout.strip(), r.returncode)
    return check(prop, gen, trials=trials, seed=seed, name=name)

# ------------------------------------------------------- Scargox entry points
def load_scargox(path):
    """Compile a .scargox file's functions. Returns (namespace, source)."""
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    ns = fx.compile_subset(source, fx.pure_builtins())
    return ns, source

def demo():
    here = os.path.dirname(os.path.abspath(__file__))
    ns, source = load_scargox(os.path.join(here, "property_demo.scargox"))
    results = []
    buggy = check(ns["prop_pages_fit_buggy"], ints(0, 1000), trials=200,
                  seed=0, name="buggy page_count fits all rows", source=source)
    print(json.dumps(buggy, indent=2, default=str))
    print(json.dumps(replay(buggy["replay"], ns["prop_pages_fit_buggy"],
                            source=source), indent=2, default=str))
    results.append(buggy)
    fixed = check(ns["prop_pages_fit"], ints(0, 100000), trials=500,
                  seed=0, name="page_count fits all rows", source=source)
    print(json.dumps(fixed, indent=2, default=str))
    results.append(fixed)
    clamp = check(ns["prop_clamp_in_range"],
                  tuples(ints(-50, 50), ints(-20, 20), ints(-20, 20)),
                  trials=500, seed=1, name="clamp stays in range",
                  source=source)
    print(json.dumps(clamp, indent=2, default=str))
    results.append(clamp)
    rev = check(ns["prop_reverse_twice"], text(max_len=16), trials=300,
                seed=2, name="reverse(reverse(s)) == s", source=source)
    print(json.dumps(rev, indent=2, default=str))
    results.append(rev)
    assert not buggy["ok"] and buggy["shrunk"] == 1
    assert fixed["ok"] and clamp["ok"] and rev["ok"]
    print("property demo OK: Scargox bug found+shrunk to 1, replay "
          "reproduces, fixed/clamp/reverse properties pass")
    return results

if __name__ == "__main__":
    demo()
