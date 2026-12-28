"""Property testing prototype: generated input, shrinking, replay token.
Blood equivalent: test (seed, mut random: std.Tape) + shrink + --replay.
Pure stdlib. Property = callable(value)->bool (True=pass)."""
import random

def shrink_int(n, fails):
    """Smallest-ish failing int >=0 by trying 0,1,halves,n-1 repeatedly."""
    if not fails(n): return n
    changed=True
    while changed:
        changed=False
        for cand in [0,1,n//2,n-1]:
            if 0<=cand<n and fails(cand):
                n=cand; changed=True; break
    return n

def check(prop, gen, trials=200, seed=0, name="property"):
    """gen(rng)->value. Returns dict; on failure shrinks ints and emits replay."""
    rng=random.Random(seed)
    for i in range(trials):
        v=gen(rng)
        if not prop(v):
            minimal=shrink_int(v, lambda x: not prop(x)) if isinstance(v,int) and v>=0 else v
            return {"ok":False,"name":name,"seed":seed,"trial":i,"found":v,
                    "shrunk":minimal,"replay":f"--replay seed={seed} value={minimal}"}
    return {"ok":True,"name":name,"seed":seed,"trials":trials}

if __name__=="__main__":
    page_count=lambda rows: rows//25  # Blood README bug: rounds down
    r=check(lambda rows: page_count(rows)*25>=rows, lambda rng: rng.randint(0,1000), seed=0, name="all rows fit")
    print(r); assert not r["ok"] and r["shrunk"]==1
    fixed=lambda rows:(rows+24)//25
    r2=check(lambda rows: fixed(rows)*25>=rows, lambda rng: rng.randint(0,100000), seed=0)
    print(r2); assert r2["ok"]
    print("property OK: bug found, shrunk to 1, fixed version passes")
