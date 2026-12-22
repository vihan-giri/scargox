#!/usr/bin/env python3
"""Compile-time safety + borrow/ownership tests.

Bad programs must be rejected by `check` (compile time, before
anything runs) with the friendly error style: file:line:col
jump, underline carets, and a Solution line. Good programs --
including the 2-line website, 5-line game, LLM and Android
examples -- must still check clean, and defined-safe defaults
(array_get_* outside the array returns 0, pop of an empty big
list returns 0, substr clamps) must NOT be rejected.

Compiler under test: ./scargox launcher by default, or
SCARGOX_COMPILER=X (same convention as security_test.py).
SCARGOX_NO_CACHE=1 is forced: a cached check success from an
older compiler must never mask a new rejection.
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_compiler = os.environ.get("SCARGOX_COMPILER") or os.path.join(ROOT, "scargox")
CMD = [sys.executable, _compiler] if _compiler.endswith(".py") else [_compiler]
ENV = dict(os.environ, SCARGOX_NO_CACHE="1")
print(f"compiler under test: {' '.join(CMD)}")
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {name}")
    else:
        failed += 1
        print(f"FAIL {name} {detail}")


def run_check(path):
    r = subprocess.run([*CMD, "check", path], capture_output=True,
                       text=True, env=ENV, timeout=120)
    return r.returncode, r.stdout + r.stderr


# name -> (source, substring the friendly error must contain)
BAD = {
    "negative index": ("a=[1,2,3]\nprint(a[-1])\n", "outside 'a'"),
    "dyn index past known size": ("w=zeros32(4)\nprint(w[9])\n",
                                  "outside 'w' (size 4"),
    "known-var index": ("a=[1,2,3]\ni=5\nprint(a[i])\n",
                        "index 5 is outside 'a'"),
    "const-expr index": ("a=[1,2,3]\nprint(a[1+2])\n",
                         "index 3 is outside 'a'"),
    "len index": ("a=[1,2,3]\ni=len(a)\nprint(a[i])\n",
                  "index 3 is outside 'a'"),
    "empty text index": ('s=""\nprint(s[0])\n', "empty (size 0)"),
    "empty dyn index": ("w=zeros32(0)\ni=argc()\nprint(w[i])\n",
                        "empty (size 0)"),
    "pop then index": ("w=zeros32(1)\nx=pop(w)\nprint(w[0])\n",
                       "empty (size 0)"),
    "div by known zero": ("x=0\nprint(10/x)\n", "Dividing by zero"),
    "mod by const expr zero": ("print(10%(2-2))\n", "Dividing by zero"),
    "shift by known 64": ("n=64\nprint(1<<n)\n",
                          "Shift by 64 is not allowed"),
    "overflow known var": ("x=9223372036854775807\nprint(x+1)\n",
                           "too big (overflow)"),
    "overflow compound": ("x=9223372036854775807\nx+=1\nprint(x)\n",
                          "too big (overflow)"),
    "negative alloc size": ("n=0-3\nw=zeros32(n)\nprint(len(w))\n",
                            "size -3 is negative"),
    "byte_at past end": ('s="hi"\nprint(byte_at(s,9))\n',
                         "'byte_at' reads position 9"),
    "slice past end": ('s="hi"\nprint(slice(s,1,5))\n',
                       "'slice' reads past the end"),
    "cast huge decimal": ("x=1.0e30\nprint(x as i64)\n",
                          "does not fit in a whole number"),
    "mutate while iterating": (
        "w=zeros32(3)\nfor v in w {\n    push(w,1)\n}\n",
        "while a loop is reading 'w'"),
    "alias mutate while iterating": (
        "w=zeros32(3)\nb=w\nfor v in w {\n    push(b,1)\n}\n",
        "while a loop is reading 'b'"),
    "reassign while iterating": (
        "w=zeros32(3)\nfor v in w {\n    w=zeros32(5)\n}\n",
        "while a loop is reading 'w'"),
    "chr code too big": ("print(chr(256))\n",
                         "outside 0 to 255"),
    "chr code negative": ("print(chr(0-1))\n",
                          "outside 0 to 255"),
    "abs smallest number": (
        "x=0-9223372036854775807-1\nprint(abs(x))\n",
        "too big (overflow)"),
    "parse_int literal overflow": (
        'print(parse_int("99999999999999999999999"))\n',
        "too big for a whole number"),
    "upper index past end": ('s=upper("hi")\nprint(s[5])\n',
                             "outside 's' (size 2"),
    "concat index past end": ('s="ab"+"cd"\nprint(s[9])\n',
                              "outside 's' (size 4"),
    "substr index past end": (
        's=substr("hello",0,2)\nprint(s[5])\n',
        "outside 's' (size 2"),
    "zeros definite out of memory": (
        "w=zeros(2000000000)\nprint(len(w))\n",
        "more memory than a program can hold"),
    "unreachable after return": (
        "fn f() {\n    return 1\n    print(2)\n}\n"
        "print(f())\n",
        "can never run"),
    "unreachable after break": (
        "for i in 0..3 {\n    break\n    print(i)\n}\n",
        "can never run"),
    # Borrow/ownership: alias-group size ownership.
    "index after pop through alias": (
        "w=zeros32(2)\nb=w\nx=pop(b)\nprint(w[1])\n",
        "index 1 is outside 'w' (size 1"),
    "index past push through alias": (
        "w=zeros32(3)\nb=w\npush(b,1.0)\nprint(w[9])\n",
        "index 9 is outside 'w' (size 4"),
    "len after clear through alias div": (
        "a=array_new()\narray_push_int(a,7)\nb=a\n"
        "array_clear(b)\nprint(10/array_len(a))\n",
        "Dividing by zero"),
    "compound alias while iterating": (
        "w=zeros32(3)\nb=w\nfor v in w { b+=1.0 }\n"
        "print(len(w))\n",
        "while a loop is reading 'b'"),
    # Borrow/ownership: same handle changed + read in one call.
    "matmul output is input": (
        "a=fill32(4,1.0)\nb=fill32(4,2.0)\n"
        "matmul(a,a,b,2,2,2)\nprint(a[0])\n",
        "'matmul' changes 'a' while also using it"),
    "matmul output alias of input": (
        "a=fill32(4,1.0)\nb=fill32(4,2.0)\no=a\n"
        "matmul(o,a,b,2,2,2)\nprint(o[0])\n",
        "two names for the same list"),
    "adam weights are gradient": (
        "w=fill32(2,1.0)\nm=zeros32(2)\nv=zeros32(2)\n"
        "adam(w,w,m,v,0.01,1)\nprint(w[0])\n",
        "'adam' changes 'w' while also using it"),
    "attention output is query": (
        "o=zeros32(4)\nq=fill32(4,1.0)\npr=zeros32(4)\n"
        "attention(o,o,q,q,pr,1,2,2,1)\nprint(o[0])\n",
        "'attention' changes 'o' while also using it"),
    "fn changes and reads same dict": (
        "fn f(a: dict, b: dict) { set_key(a,\"x\",1) "
        "print(get_num(b,\"x\")) }\nd=dict()\nf(d,d)\n",
        "'f' changes 'd' and also uses it"),
    "fn changes both aliases": (
        "fn f(a: dict, b: dict) { set_key(a,\"x\",1) "
        "set_key(b,\"y\",2) }\nd=dict()\ne=d\nf(d,e)\n",
        "two names for the same list"),
    # Borrow/ownership: use-after-close / double-close.
    "tcp double close": (
        "s=tcp_listen(0)\ntcp_close(s)\ntcp_close(s)\n",
        "closed again after it was already closed"),
    "tcp write after close": (
        "s=tcp_listen(0)\ntcp_close(s)\n"
        "print(tcp_write(s,\"hi\"))\n",
        "used after it was already closed"),
    "clear while iterating": (
        "a=array_new()\narray_push_int(a,1)\nw=zeros32(2)\n"
        "for v in w {\n    array_clear(a)\n}\nprint(array_len(a))\n",
        None),  # clearing a *different* handle is fine: see GOOD
}
# The last entry is a good program in disguise; move it out.
GOOD_EXTRA = BAD.pop("clear while iterating")[0]

GOOD = {
    "website 2 lines": 'website("Scargox", "Code without limits")\nstart(8080)\n',
    "game 5 lines": 'game("Coin World")\ntrees(24)\ncoins(12)\nhouses(5)\nplay()\n',
    "llm 3 lines": 'text="vihan vihan vihan "\nmodel=llm(text)\ntrain(model,300)\nprint(generate(model,"vihan "))\n',
    "index in range": "a=[1,2,3]\nprint(a[2])\nw=zeros32(4)\npush(w,1.0)\nprint(w[4])\n",
    "loop index proof": "a=[1,2,3]\nfor i in 0..len(a) { print(a[i]) }\n",
    "branch resize then index": (
        "w=zeros32(3)\nif argc()>1 { w=zeros32(9) }\nprint(w[2])\n"),
    "conditional clear then get": (
        "a=array_new()\narray_push_int(a,7)\n"
        "if argc()>1 { array_clear(a) }\nprint(array_get_int(a,0))\n"),
    "defined-safe defaults": (
        "a=array_new()\nprint(array_get_int(a,5))\n"
        "w=zeros32(0)\nprint(pop(w))\n"
        's="hi"\nprint(substr(s,5,2))\nprint(len(s))\n'),
    "alias element write": "a=[1,2,3]\nb=a\nb[0]=99\nprint(a[0])\n",
    "alias push then index alias": (
        "w=zeros32(3)\nb=w\npush(b,1.0)\nprint(b[3])\n"),
    "collect then push after loop": (
        "w=zeros32(3)\nextra=zeros32(0)\nfor v in w { push(extra,v) }\n"
        "for v in extra { push(w,v) }\nprint(len(w))\n"),
    "index assign while iterating": (
        "w=zeros32(3)\nfor v in w { w[0]=9 }\nprint(w[0])\n"),
    "max int value": "x=9223372036854775807\nprint(x)\n",
    "guarded div unknown": "x=argc()\nif x>0 { print(10/x) }\n",
    # Unknown operand must stay unknown (saf_const_ok leak
    # regression): these fail only at runtime, check accepts.
    "runtime-only divzero": "y=argc()-1\nprint(10/y)\n",
    "runtime-only min div": "x=min(argc(),5)\nprint(10/x)\n",
    "clear different handle in loop": GOOD_EXTRA,
    "chr boundaries": "print(chr(65))\nprint(len(chr(255)))\n",
    "parse_int limits": (
        'print(parse_int("9223372036854775807"))\n'
        'print(parse_int("-9223372036854775808"))\n'),
    "derived text index in range": (
        's=upper("hi")\nprint(s[1])\nt="ab"+"cd"\n'
        "print(t[3])\n"),
    "return in branch then more code": (
        "fn f(x) {\n    if x>0 { return 1 }\n"
        "    return 2\n}\nprint(f(0))\n"),
    "exit in branch then more code": (
        "if argc()>99 { exit(0) }\nprint(1)\n"),
    "zeros moderate size": "w=zeros(1000000)\nprint(len(w))\n",
    # Borrow/ownership: defined sharing stays allowed.
    "alias push then index original": (
        "w=zeros32(3)\nb=w\npush(b,1.0)\nprint(w[3])\n"),
    "copy_to/add_to self": (
        "w=fill32(2,1.0)\ncopy_to(w,w)\nadd_to(w,w)\n"
        "print(w[0])\n"),
    "matmul separate output": (
        "a=fill32(4,1.0)\nb=fill32(4,2.0)\no=zeros32(4)\n"
        "matmul(o,a,b,2,2,2)\nprint(o[0])\n"),
    "attention tied q/k/v": (
        "o=zeros32(4)\nq=fill32(4,1.0)\npr=zeros32(4)\n"
        "attention(o,q,q,q,pr,1,2,2,1)\nprint(o[0])\n"),
    "fn reads same dict twice": (
        "fn f(a: dict, b: dict) { print(get_num(a,\"x\")"
        "+get_num(b,\"x\")) }\nd=dict()\nf(d,d)\n"),
    "fn changes one of two dicts": (
        "fn f(a: dict, b: dict) { set_key(a,\"x\",1) "
        "print(get_num(b,\"x\")) }\nd=dict()\ne=dict()\n"
        "f(d,e)\n"),
    "fn same scalar twice": (
        "fn f(a, b) { a=a+1 print(b) }\nx=5\nf(x,x)\n"
        "print(x)\n"),
    "record copy is not alias": (
        "record Point { x, y }\np=Point(3,4)\nq=p\n"
        "q.x=99\nprint(p.x)\n"),
    "alias rebind inside loop": (
        "w=zeros32(3)\nb=w\nfor v in w { b=zeros32(9) }\n"
        "print(len(w),len(b))\n"),
    "branch alias pop then index": (
        "w=zeros32(2)\nb=w\nif argc()>1 { x=pop(b) }\n"
        "print(w[1])\n"),
    "nested push pop same list": (
        "w=zeros32(1)\npush(w,pop(w))\nprint(w[0])\n"),
    "tcp reopen after close": (
        "s=tcp_listen(0)\ntcp_close(s)\ns=tcp_listen(0)\n"
        "tcp_close(s)\nprint(\"ok\")\n"),
    "tcp conditional close then close": (
        "s=tcp_listen(0)\nif argc()>1 { tcp_close(s) }\n"
        "tcp_close(s)\nprint(\"ok\")\n"),
    "plain english unchanged": (
        "set score to 95\nprint \"Score is\" and score\n"),
}

EXAMPLES = [
    "examples/two-line-website.scargox",
    "examples/game/coin-world.scargox",
    "examples/llm/llm-3-lines.scargox",
    "examples/android-app.scargox",
    "examples/hello.scargox",
]

with tempfile.TemporaryDirectory() as tmp:
    for name, (src, want) in BAD.items():
        p = os.path.join(tmp, "bad.scargox")
        open(p, "w").write(src)
        rc, out = run_check(p)
        check(f"reject: {name}",
              rc != 0 and want in out and "-->" in out
              and "^" in out and "Solution:" in out,
              f"rc={rc} out={out[:200]!r}")
    for name, src in GOOD.items():
        p = os.path.join(tmp, "good.scargox")
        open(p, "w").write(src)
        rc, out = run_check(p)
        check(f"accept: {name}", rc == 0, f"rc={rc} out={out[:200]!r}")

for rel in EXAMPLES:
    rc, out = run_check(os.path.join(ROOT, rel))
    check(f"accept example: {rel}", rc == 0,
          f"rc={rc} out={out[:200]!r}")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
