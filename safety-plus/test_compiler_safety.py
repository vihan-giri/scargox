#!/usr/bin/env python3
"""Compiler-enforced strict safety tests.

Proves the safety-plus checks live in the compiler binary
(selfhost/validate.scargox sp_strict, wired by
selfhost/compiler.scargox), not only in safety_plus.py:

  * bad-*.scargox examples are rejected by `check` (annotated
    ones even without a flag; unproven-bounds / shared-race
    under --strict-safety), and by `build --strict-safety`
    with nothing built;
  * good-*.scargox and plain-English programs pass default
    and --strict-safety check and run with expected output;
  * inline ownership/borrow/thread/bounds cases reject or
    pass as named, including conservative branch merging
    (maybe-moved is not rejected) and a safety annotation
    inside a string literal not opting a program in.

Compiler under test: argv[1], else $SCARGOX_COMPILER, else
../selfhost/scargox-stage3. Point it at a compiler built
from current source, e.g.:

  ./selfhost/scargox-stage3 build selfhost/compiler.scargox \\
      -o /tmp/scargox-new --native-only
  python3 safety-plus/test_compiler_safety.py /tmp/scargox-new
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPILER = (sys.argv[1] if len(sys.argv) > 1
            else os.environ.get("SCARGOX_COMPILER")
            or os.path.join(ROOT, "selfhost", "scargox-stage3"))
ENV = dict(os.environ, SCARGOX_NO_CACHE="1", SCARGOX_HOME=ROOT)
print(f"compiler under test: {COMPILER}")
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def run(args, timeout=60):
    r = subprocess.run([COMPILER, *args], capture_output=True,
                       text=True, env=ENV, timeout=timeout,
                       cwd=ROOT)
    return r.returncode, r.stdout + r.stderr


EXAMPLES = os.path.join(ROOT, "safety-plus", "examples")
# bad example -> (rejected without flag?, strict error text)
BAD_EXAMPLES = {
    "bad-borrow-conflict.scargox": (True, "SP003"),
    "bad-bounds.scargox": (True, "outside 'w'"),
    "bad-mutate-while-borrowed.scargox": (True, "SP006"),
    "bad-send-borrow.scargox": (True, "SP012"),
    "bad-shared-race.scargox": (False, "SP011"),
    "bad-thread-share.scargox": (True, "SP010"),
    "bad-unproven-bounds.scargox": (False, "SP014"),
    "bad-use-after-move.scargox": (True, "SP001"),
}
GOOD_EXAMPLES = {
    "good-borrow.scargox": "20\n40\n",
    "good-bounds.scargox": "1\n1\n",
    "good-ownership.scargox": "7\n",
    "good-plain-english.scargox":
        "Score is 95\nExcellent Vihan\nTotal is 55\n",
    "good-thread.scargox": "3\n",
}

for name, (default_bad, want) in BAD_EXAMPLES.items():
    path = os.path.join(EXAMPLES, name)
    rc, out = run(["check", path])
    check(f"default check {name}",
          (rc != 0) == default_bad, f"rc={rc} out={out[:160]!r}")
    rc, out = run(["check", path, "--strict-safety"])
    check(f"strict check rejects {name}",
          rc != 0 and want in out and "Solution:" in out,
          f"rc={rc} out={out[:200]!r}")

for name, want_out in GOOD_EXAMPLES.items():
    path = os.path.join(EXAMPLES, name)
    rc, out = run(["check", path])
    check(f"default check accepts {name}", rc == 0,
          f"rc={rc} out={out[:160]!r}")
    rc, out = run(["check", path, "--strict-safety"])
    check(f"strict check accepts {name}",
          rc == 0 and "strict safety" in out,
          f"rc={rc} out={out[:160]!r}")
    rc, out = run(["run", path, "--strict-safety"])
    check(f"strict run {name}", rc == 0 and out == want_out,
          f"rc={rc} out={out[:160]!r}")

# Inline cases: (source, strict rejects?, error text or "")
INLINE = {
    "owner used while exclusively borrowed": (
        "w=zeros32(3)\ned=w\n// safety: borrow_mut w as ed\n"
        "print(w[0])\n", True, "SP003"),
    "exclusive borrower may write": (
        "w=zeros32(3)\ned=w\n// safety: borrow_mut w as ed\n"
        "ed[0]=9\nprint(ed[0])\n", False, ""),
    "second exclusive borrow": (
        "w=zeros32(3)\na=w\n// safety: borrow_mut w as a\n"
        "// safety: borrow_mut w as b\nprint(a[0])\n",
        True, "SP005"),
    "shared borrow while exclusive": (
        "w=zeros32(3)\na=w\n// safety: borrow_mut w as a\n"
        "// safety: borrow w as v\nprint(a[0])\n",
        True, "SP004"),
    "use borrow after release": (
        "w=zeros32(3)\nv=w\n// safety: borrow w as v\n"
        "// safety: release v\nprint(v[0])\n", True, "SP009"),
    "return a borrow": (
        "fn f() -> dict {\n d=dict()\n v=d\n"
        " // safety: borrow d as v\n return v\n}\n"
        "x=f()\nprint(len(x))\n", True, "SP008"),
    "move while borrowed": (
        "// safety: own data\ndata=zeros32(3)\n"
        "// safety: borrow data as view\nowner=data\n"
        "print(owner[0])\n", True, "SP007"),
    "reassign owner while borrowed": (
        "w=zeros32(3)\nv=w\n// safety: borrow w as v\n"
        "w=zeros32(5)\nprint(v[0])\n", True, "SP020"),
    "share while borrowed": (
        "w=shared_zeros(3)\nv=w\n// safety: borrow w as v\n"
        "// safety: share w\nprint(v[0])\n", True, "SP012"),
    "use after send": (
        "w=zeros32(3)\n// safety: send w\nprint(w[0])\n",
        True, "SP001"),
    "owned value moved into function": (
        "fn eat(x: dict) { print(1) }\n// safety: own d\n"
        "d=dict()\neat(d)\nprint(len(d))\n", True, "SP001"),
    "maybe-moved on one branch is not rejected": (
        "// safety: own data\ndata=zeros32(3)\n"
        "if argc()>1 { owner=data }\nprint(data[0])\n",
        False, ""),
    "moved on both branches is rejected": (
        "// safety: own data\ndata=zeros32(3)\n"
        "if argc()>1 { owner=data } else { other=data }\n"
        "print(data[0])\n", True, "SP001"),
    "strict annotation proves bounds": (
        "// safety: strict\nw=zeros32(4)\ni=argc()\n"
        "print(w[i])\n", True, "SP014"),
    "unknown annotation": (
        "// safety: frobnicate w\nw=zeros32(3)\n"
        "print(w[0])\n", True, "SP000"),
    "guarded index": (
        "w=zeros32(4)\ni=argc()\n"
        "if i>=0 && i<len(w) { print(w[i]) }\n", False, ""),
    "assert annotation guards index": (
        "// safety: strict\nw=zeros32(4)\ni=argc()\n"
        "// safety: assert i < len(w)\nprint(w[i])\n",
        False, ""),
    "ensures unproven": (
        "w=zeros32(4)\ni=argc()\n"
        "// safety: ensures i < len(w)\nprint(w[0])\n",
        True, "SP018"),
    "thread_safe share": (
        "w=zeros32(3)\n// safety: thread_safe w\n"
        "// safety: share w\nprint(w[0])\n", False, ""),
    "locked shared writes": (
        "s=shared_zeros(4)\n// safety: locked s\n"
        "pid=fork_process()\n"
        "if pid==0 { s[0]=1 exit(0) } else { s[0]=2 }\n"
        "waited=wait_children()\nprint(s[0])\n", False, ""),
    "trailing borrow annotation": (
        "w=zeros32(3)\nview=w // safety: borrow w as view\n"
        "push(w,4)\nprint(view[0])\n", True, "SP006"),
    "annotation inside function": (
        "fn f() {\n w=zeros32(3)\n v=w\n"
        " // safety: borrow w as v\n push(w,4)\n"
        " return 1\n}\nprint(f())\n", True, "SP006"),
    "script annotation after function": (
        "fn helper() { return 1 }\n// safety: own data\n"
        "data=zeros32(3)\nowner=data\nprint(data[0])\n",
        True, "SP001"),
    "loop range bounds": (
        "w=zeros32(4)\nfor i in 0..len(w) { w[i]=i }\n"
        "print(w[3])\n", False, ""),
    "while guard bounds": (
        "w=zeros32(4)\ni=0\n"
        "while i>=0 && i<len(w) { print(w[i]) i=i+1 }\n",
        False, ""),
    "plain english strict": (
        "set score to 95\nprint \"Score is\" and score\n",
        False, ""),
}

with tempfile.TemporaryDirectory() as tmp:
    for name, (src, rejects, want) in INLINE.items():
        path = os.path.join(tmp, "case.scargox")
        with open(path, "w") as fh:
            fh.write(src)
        rc, out = run(["check", path, "--strict-safety"])
        check(f"inline: {name}",
              (rc != 0) == rejects and want in out,
              f"rc={rc} out={out[:200]!r}")

    # Annotation text inside a string does not opt in:
    # default check passes; strict flag still proves bounds.
    path = os.path.join(tmp, "string.scargox")
    with open(path, "w") as fh:
        fh.write('print("// safety: own x")\nw=zeros32(3)\n'
                 "i=argc()\nprint(w[i])\n")
    rc, out = run(["check", path])
    check("annotation in string does not opt in", rc == 0,
          f"rc={rc} out={out[:160]!r}")
    rc, out = run(["check", path, "--strict-bounds"])
    check("--strict-bounds rejects unproven index",
          rc != 0 and "SP014" in out,
          f"rc={rc} out={out[:160]!r}")

    # Build path enforces it too, and builds nothing on error.
    bad = os.path.join(EXAMPLES, "bad-use-after-move.scargox")
    out_bin = os.path.join(tmp, "bad-bin")
    rc, out = run(["build", bad, "-o", out_bin,
                   "--strict-safety"])
    check("strict build rejects bad example, builds nothing",
          rc != 0 and "SP001" in out
          and not os.path.exists(out_bin),
          f"rc={rc} out={out[:200]!r}")
    good = os.path.join(EXAMPLES, "good-plain-english.scargox")
    out_bin = os.path.join(tmp, "good-bin")
    rc, out = run(["build", good, "-o", out_bin,
                   "--strict-safety"])
    built = rc == 0 and os.path.exists(out_bin)
    check("strict build accepts plain English", built,
          f"rc={rc} out={out[:200]!r}")
    if built:
        r = subprocess.run([out_bin], capture_output=True,
                           text=True, timeout=30)
        check("strict-built plain English runs",
              r.returncode == 0
              and r.stdout == GOOD_EXAMPLES[
                  "good-plain-english.scargox"],
              f"rc={r.returncode} out={r.stdout[:160]!r}")


    # Proof mode in the compiler binary: inferred lifetimes,
    # inferred Send/Sync, trusted annotations rejected.
    PROOF_BAD = {
        "bad-proof-trusted.scargox": "SP024",
        "bad-proof-lifetime.scargox": "SP006",
        "bad-proof-send-handle.scargox": "SP023",
        "bad-proof-assert.scargox": "SP024",
    }
    for name, want in PROOF_BAD.items():
        path = os.path.join(EXAMPLES, name)
        rc, out = run(["check", path, "--strict-proof"])
        check(f"proof check rejects {name}",
              rc != 0 and want in out,
              f"rc={rc} out={out[:200]!r}")
        # the proof annotation in the source also opts in
        rc, out = run(["check", path])
        check(f"proof annotation opts in {name}",
              rc != 0 and want in out,
              f"rc={rc} out={out[:200]!r}")
    for name, want_out in {
            "good-proof-lifetime.scargox": "7\n9\n",
            "good-proof-disjoint.scargox": "3\n"}.items():
        path = os.path.join(EXAMPLES, name)
        rc, out = run(["check", path, "--strict-proof"])
        check(f"proof check accepts {name}",
              rc == 0 and "strict proof" in out,
              f"rc={rc} out={out[:160]!r}")
        rc, out = run(["run", path, "--strict-proof"])
        check(f"proof run {name}", rc == 0 and out == want_out,
              f"rc={rc} out={out[:160]!r}")
    # plain English under proof mode, and default mode untouched
    rc, out = run(["check", good, "--strict-proof"])
    check("proof check accepts plain English", rc == 0,
          f"rc={rc} out={out[:160]!r}")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
