#!/usr/bin/env python3
"""Tests for safety-plus. Run: python3 safety-plus/test_safety_plus.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from safety_plus import Checker  # noqa: E402

passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def codes(src):
    chk = Checker(src, "<test>").run()
    return chk, [(d["code"], d["severity"]) for d in chk.diags]


def expect_error(name, src, code):
    chk, got = codes(src)
    check(name, (code, "error") in got, f"want {code} error, got {got}")


def expect_clean(name, src):
    chk, got = codes(src)
    check(name, got == [], f"want clean, got {got}: {chk.diags}")


# --- ownership / move ---
expect_error("use after move",
             "// safety: own d\nd=zeros32(2)\no=d\nprint(d[0])\n", "SP001")
expect_clean("move then use new owner",
             "// safety: own d\nd=zeros32(2)\no=d\nprint(o[0])\n")
expect_clean("plain alias is not a move (Scargox semantics)",
             "w=zeros32(2)\nb=w\nprint(w[0]+b[1])\n")
expect_error("move while borrowed",
             "// safety: own d\nd=zeros32(2)\n// safety: borrow d as v\no=d\n",
             "SP007")
chk, got = codes("// safety: own d\nd=zeros32(2)\nif argc()>0 {\n o=d\n}\nprint(d[0])\n")
check("conditional move is maybe, not definite",
      ("SP001", "warning") in got and ("SP001", "error") not in got, str(got))
expect_error("send consumes",
             "w=shared_zeros(2)\n// safety: send w\nprint(w[0])\n", "SP001")
expect_error("owned passed to user fn moves",
             "fn eat(x) {\n print(1)\n}\n// safety: own d\nd=zeros32(2)\n"
             "eat(d)\nprint(d[0])\n", "SP001")

# --- borrow conflicts ---
expect_error("mut borrow while shared borrow live",
             "w=[1,2]\n// safety: borrow w as v\n// safety: borrow_mut w as e\n",
             "SP003")
expect_error("shared borrow while mut borrow live",
             "w=[1,2]\n// safety: borrow_mut w as e\n// safety: borrow w as v\n",
             "SP004")
expect_error("second mut borrow",
             "w=[1,2]\n// safety: borrow_mut w as a\n// safety: borrow_mut w as b\n",
             "SP005")
expect_clean("two shared borrows",
             "w=[1,2]\na=w\n// safety: borrow w as a\nb=w\n"
             "// safety: borrow w as b\nprint(a[0]+b[1])\n")
expect_clean("borrow, release, then mutate",
             "w=zeros32(2)\nv=w\n// safety: borrow w as v\nprint(v[0])\n"
             "// safety: release v\npush(w,3)\nprint(w[2])\n")
expect_error("mutate while borrowed",
             "w=[1,2]\n// safety: borrow w as v\npush(w,3)\n", "SP006")
expect_error("mutate through alias while borrowed",
             "w=[1,2]\nb=w\n// safety: borrow w as v\npush(b,3)\n", "SP006")
expect_error("use owner while mut borrowed",
             "w=[1,2]\n// safety: borrow_mut w as e\nprint(w[0])\n", "SP003")
expect_error("use borrow after release",
             "w=[1,2]\n// safety: borrow w as v\n// safety: release v\n"
             "print(v[0])\n", "SP009")
expect_error("return borrow escapes",
             "fn f() {\n w=[1,2]\n // safety: borrow w as v\n return v\n}\n"
             "print(f())\n", "SP008")
expect_error("reassign owner while borrowed",
             "w=[1,2]\n// safety: borrow w as v\nw=[9,9,9]\n", "SP020")
expect_error("mutate while iterating",
             "w=zeros32(3)\nfor v in w {\n push(w,1)\n}\n", "SP006")
expect_clean("element write while iterating is defined-safe",
             "w=zeros32(3)\nfor v in w {\n w[0]=9\n}\n")

# --- thread share ---
expect_error("share non-thread-safe heap",
             "w=zeros32(2)\n// safety: share w\n", "SP010")
expect_clean("share shared_zeros",
             "w=shared_zeros(2)\n// safety: share w\nprint(w[0])\n")
expect_clean("share declared thread_safe",
             "w=zeros32(2)\n// safety: thread_safe w\n// safety: share w\n")
expect_error("send a borrow",
             "w=shared_zeros(2)\n// safety: borrow w as v\n// safety: send v\n",
             "SP012")
expect_error("share while borrowed",
             "w=shared_zeros(2)\n// safety: borrow w as v\n// safety: share w\n",
             "SP012")
expect_error("shared written by parent and child",
             "s=shared_zeros(2)\npid=fork_process()\nif pid==0 {\n s[0]=1\n"
             " exit(0)\n} else {\n s[0]=2\n}\n", "SP011")
expect_clean("shared disjoint writers",
             "s=shared_zeros(4)\n// safety: disjoint s\npid=fork_process()\n"
             "if pid==0 {\n s[0]=1\n exit(0)\n} else {\n s[2]=3\n}\n")
expect_clean("shared locked writers",
             "s=shared_zeros(2)\npid=fork_process()\nif pid==0 {\n"
             " // safety: locked s\n s[0]=1\n // safety: unlocked s\n"
             " exit(0)\n} else {\n // safety: locked s\n s[0]=2\n"
             " // safety: unlocked s\n}\n")

# --- bounds ---
expect_error("constant index out of bounds", "w=zeros32(2)\nprint(w[2])\n",
             "SP013")
expect_error("index after pop through alias",
             "w=zeros32(2)\nb=w\nx=pop(b)\nprint(w[1])\n", "SP013")
expect_error("negative index", "w=[1,2]\nprint(w[-1])\n", "SP013")
expect_clean("loop range proves bounds",
             "w=zeros32(4)\nfor i in 0..len(w) {\n w[i]=i\n}\n")
expect_clean("guard proves bounds",
             "w=zeros32(4)\ni=argc()\nif i>=0 && i<len(w) {\n print(w[i])\n}\n")
expect_clean("early-exit guard proves bounds",
             "w=zeros32(4)\ni=argc()\nif i<0 || i>=len(w) {\n exit(0)\n}\n"
             "print(w[i])\n")
chk, got = codes("w=zeros32(4)\ni=argc()\nprint(w[i])\n")
check("unproven bounds is a hint, not an error",
      got == [("SP014", "hint")] and chk.verdict() == 0
      and chk.verdict(strict_bounds=True) == 1, str(got))
chk, got = codes("w=zeros32(4)\ni=argc()\n// safety: assert i < len(w)\n"
                  "print(w[i])\n")
check("assert annotation discharges but is recorded as assumption",
      got == [] and any("trusted" in a for a in chk.assumptions), str(got))

# --- handles / aliasing calls ---
expect_error("double close", "c=tcp_listen(9000)\ntcp_close(c)\ntcp_close(c)\n",
             "SP016")
expect_error("use after close",
             "c=tcp_listen(9000)\ntcp_close(c)\nprint(tcp_read(c))\n", "SP016")
expect_error("same list changed and read in matmul",
             "a=zeros(4)\nb=zeros(4)\nmatmul(a,a,b,2,2,2)\n", "SP017")
expect_clean("copy_to self is defined-safe", "a=zeros(4)\ncopy_to(a,a)\n")

# --- formal-ish obligations ---
chk, got = codes("w=zeros32(4)\ni=argc()\n// safety: requires i < len(w)\n"
                  "print(w[i])\n")
check("unproven requires is an unknown obligation + warning",
      ("SP018", "warning") in got
      and any(o["status"] == "unknown" for o in chk.obligations), str(got))
chk, got = codes("x=2\n// safety: ensures x < 5\nprint(x)\n")
check("constant ensures discharged",
      got == [] and any(o["status"] == "discharged" for o in chk.obligations),
      str(got))
cert = Checker("w=[1,2]\nprint(w[0])\n", "x.scargox").run().certificate()
check("certificate shape + honest label",
      cert["obligation_counts"]["discharged"] >= 1
      and "not_a_formal_proof" in cert and len(cert["sha256"]) == 64)

# --- plain English must not be rejected ---
expect_clean("plain english program",
             'set name to "Vihan"\nset score to 95\n'
             'print "Score is" and score\n'
             "if score is greater than 90 then\n"
             '    print "Excellent" and name\notherwise\n'
             '    print "Keep trying" and name\nend\n'
             "set total to 0\nfor each number from 1 to 10\n"
             "    add number to total\nend\n"
             'print "Total is" and total\n'
             "define double with number\n"
             "    return number times 2\nend\n"
             "set answer to double with 21\n"
             'print "Double is" and answer\n')
expect_clean("compact beginner program",
             'name="Vihan"\nscore=95\nprint("Score",score)\n'
             "scores=[85,92,78]\nfor s in scores { print(s) }\n")


# --- proof mode: inferred lifetimes, Send/Sync, no trusted claims ---
def proof_codes(src):
    chk = Checker(src, "<test>", proof=True).run()
    return chk, [(d["code"], d["severity"]) for d in chk.diags]

def expect_proof_error(name, src, code):
    chk, got = proof_codes(src)
    check(name, (code, "error") in got, f"want {code} error, got {got}")

def expect_proof_clean(name, src):
    chk, got = proof_codes(src)
    check(name, got == [] and chk.verdict() == 0,
          f"want clean, got {got}: {chk.diags}")

expect_proof_clean("proof: inferred lifetime ends at last use",
                   "w=zeros32(3)\nv=w\nprint(v[0])\npush(w,4)\nprint(w[3])\n")
expect_proof_error("proof: mutate owner during inferred lifetime",
                   "w=zeros32(3)\nv=w\npush(w,4)\nprint(v[0])\n", "SP006")
expect_proof_error("proof: mutate through shared borrow",
                   "w=zeros32(3)\nv=w\nv[0]=9\nprint(v[0])\n", "SP021")
expect_proof_clean("proof: explicit borrow needs no release (NLL)",
                   "w=zeros32(3)\nv=w\n// safety: borrow w as v\n"
                   "print(v[0])\npush(w,4)\n")
expect_proof_error("proof: trusted thread_safe rejected",
                   "w=zeros32(3)\n// safety: thread_safe w\n"
                   "// safety: share w\n", "SP024")
expect_proof_error("proof: heap is not Sync",
                   "w=zeros32(3)\n// safety: share w\n", "SP022")
expect_proof_clean("proof: uniquely-held heap is Send",
                   "w=zeros32(3)\n// safety: send w\nprint(1)\n")
expect_proof_error("proof: heap with live inferred borrow cannot send",
                   "w=zeros32(3)\nb=w\n// safety: send w\nprint(b[0])\n",
                   "SP012")
expect_proof_error("proof: handle is neither Send nor Sync",
                   "h=tcp_listen(9000)\n// safety: send h\n", "SP023")
expect_proof_clean("proof: scalar/text are Sync",
                   'name="Vihan"\n// safety: share name\nprint(name)\n')
expect_proof_error("proof: unproven assert rejected, not trusted",
                   "w=zeros32(3)\ni=argc()\n// safety: assert i < len(w)\n"
                   "print(w[i])\n", "SP024")
expect_proof_clean("proof: interval-proved assert accepted",
                   "x=2\n// safety: assert x < 5\nprint(x)\n")
expect_proof_error("proof: false ensures is SP026",
                   "x=9\n// safety: ensures x < 5\nprint(x)\n", "SP026")
expect_proof_clean("proof: interval bounds in loop",
                   "w=zeros32(10)\nfor i in 0..5 {\n print(w[i+2])\n}\n")
expect_proof_error("proof: requires checked at call site (bad call)",
                   "fn get(w, i) {\n // safety: requires i < len(w)\n"
                   " return w[i]\n}\ndata=zeros32(3)\n"
                   "print(get(data, argc()))\n", "SP025")
expect_proof_clean("proof: requires checked at call site (good call)",
                   "fn get(w, i) {\n // safety: requires i < len(w)\n"
                   " return w[i]\n}\ndata=zeros32(3)\n"
                   "print(get(data, 1))\n")
expect_proof_clean("proof: disjoint constant shared writes proved",
                   "s=shared_zeros(4)\npid=fork_process()\n"
                   "if pid == 0 {\n s[0]=1\n exit(0)\n} else {\n s[2]=3\n}\n"
                   "print(s[2])\n")
expect_proof_error("proof: overlapping shared writes rejected",
                   "s=shared_zeros(4)\npid=fork_process()\n"
                   "if pid == 0 {\n s[0]=1\n exit(0)\n} else {\n s[0]=3\n}\n"
                   "print(s[0])\n", "SP011")
expect_proof_clean("proof: plain English still clean",
                   'set score to 95\nprint "Score is" and score\n')
chk, got = proof_codes("w=zeros32(3)\nv=w\nprint(v[0])\npush(w,4)\n")
cert = chk.certificate()
check("proof certificate: lifetimes + no assumptions",
      cert["proof_mode"] is True and cert["assumptions"] == []
      and len(cert["inferred_lifetimes"]) >= 1, str(cert)[:200])

# --- shipped examples ---
here = os.path.dirname(os.path.abspath(__file__))
examples = os.path.join(here, "examples")
for name in sorted(os.listdir(examples)):
    with open(os.path.join(examples, name), encoding="utf-8") as f:
        chk = Checker(f.read(), name).run()
    if name.startswith("good-"):
        check(f"example {name} clean", chk.diags == [], str(chk.diags))
    elif name == "bad-unproven-bounds.scargox":
        check(f"example {name} hint only, strict fails",
              chk.verdict() == 0 and chk.verdict(strict=True) == 1,
              str(chk.diags))
    else:
        check(f"example {name} rejected",
              any(d["severity"] == "error" for d in chk.diags), str(chk.diags))

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
