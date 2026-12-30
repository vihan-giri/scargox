#!/usr/bin/env python3
"""Native backend test (NATIVE-BACKEND.md gate), C-oracle-free.

Default build is native now (C is only a fallback for valid
programs outside the native subset, and at N4 that fallback is
deleted), so this gate must not use a C build as its oracle:

- In-subset programs (EXAMPLES + SNIPPETS): build twice with
  --native-only (must not need cc), require byte-identical
  executables and identical stdout/stderr/exit across both
  runs (determinism), and require stdout/stderr/exit to match
  the hardcoded EXPECTED values below. Those values were
  captured 2026-12-21 from the refreshed native-default
  stage3 and verified byte-identical against the Python
  C-backend oracle (scargox.py) for all 45 programs before
  being hardcoded, so they pin C-parity behaviour without
  needing C at gate time. dense_prims output is 9,357 chars
  of HTML, so it is pinned by length + sha256 instead of a
  literal (EXPECTED_SHA256); every byte is still checked.
- Out-of-subset / invalid programs (FALLBACK): --native-only
  must friendly-error (never crash). The --native fallback
  check is conditional so the gate passes both before and
  after C deletion, without silently dropping anything:
  if the fallback build succeeds, the binary must run with
  exactly the expected stdout/stderr/exit; if it
  friendly-errors instead (the post-deletion world), that is
  counted too. The summary prints fallback-success vs
  fallback-friendly-error vs invalid-rejected counts
  explicitly. Invalid programs must never build either way.
- SCARGOX_TEST_PYTHON=1 (optional, clearly labelled): while
  scargox.py still exists, additionally build each in-subset
  program with scargox.py's C backend and require identical
  stdout/stderr/exit to the native run -- parity proof
  before deletion. Without it, those comparisons are counted
  as SKIP with the reason, never silently dropped. The
  hardcoded EXPECTED checks run in both modes.

Usage: python3 tests/native_test.py [stage3-binary]
"""
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE3 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, "selfhost", "scargox-stage3")
PY_PATH = os.path.join(ROOT, "scargox.py")
USE_PY = os.environ.get("SCARGOX_TEST_PYTHON", "").strip().lower() \
    not in ("", "0", "false", "no")
if USE_PY and not os.path.exists(PY_PATH):
    print("FAIL: SCARGOX_TEST_PYTHON=1 needs scargox.py, but "
          f"{PY_PATH} is absent. Unset it to run the default "
          "gate (hardcoded EXPECTED values, no C oracle).")
    sys.exit(2)
# Optional Python C-backend oracle, only under
# SCARGOX_TEST_PYTHON=1. Default mode never builds via C.
PY_ORACLE = [sys.executable, PY_PATH]

# deterministic example programs expected to run natively
EXAMPLES = [
    "examples/hello.scargox",
    "examples/fibonacci.scargox",
    "examples/arrays.scargox",
    "examples/strings_math.scargox",
    "examples/table.scargox",
    "examples/game_score.scargox",
    "examples/easy/01-hello.scargox",
    "examples/easy/02-variables.scargox",
    "examples/easy/03-if.scargox",
    "examples/easy/04-loops.scargox",
    "examples/easy/05-list.scargox",
    "examples/easy/06-function.scargox",
    "examples/easy/10-english.scargox",
]

SNIPPETS = {
    "arith": "print(1+2*3, (1+2)*3, 10-4-3, 2*3%4, -5, 1<<10)\n",
    "floats": "print(87.6, 3.14159, 1.0, 1000000.5, 0.00001234)\n"
              "print(7.0/2, 1.5+2.25, sqrt(2.0))\n",
    "strings": 's="Scargox"\nprint(upper(s), lower(s), len(s), s[0])\n'
               'print(replace("a-b-c","-","+"), count("banana","an"))\n'
               'print(substr(s,3,3), index_of(s,"go"))\n',
    "loops": "t=0\nfor i in 1 to 100 { t+=i }\nprint(t)\n"
             "i=0\nwhile i<5 { i+=1 }\nprint(i)\n"
             "repeat 3 times { write(\"r\") }\nprint()\n",
    "fn": "fn fib(n) { if n<2 { return n }\n"
          " return fib(n-1)+fib(n-2) }\nprint(fib(20))\n"
          "fn sq(n) { n*n }\nprint(sq(9))\n",
    "arrays": "a=[10,20,30]\na[1]=99\nprint(a[0],a[1],a[2],len(a))\n"
              "for v in a { print(v) }\n",
    "logic": "print(true && false, true || false, !true)\n"
             "print(1<2, 2<=2, 3>4, \"a\"<\"b\")\n",
    # argc() is 1 with no arguments, so these still fail at
    # runtime exactly as EXPECTED pins; the known-constant
    # forms (y=0, x=max, i=9) are now rejected at compile
    # time by the safety pass (tests/safety_test.py).
    "divzero": "x=10\ny=argc()-1\nprint(x/y)\n",
    "overflow": "x=9223372036854775806+argc()\nprint(x+1)\n",
    "index_oob": "a=[1,2,3]\ni=argc()+8\nprint(a[i])\n",
    "growable_array": "a=array_new()\narray_push_int(a,10)\n"
                      "array_push_int(a,32)\narray_set_int(a,5,7)\n"
                      "print(array_len(a), array_get_int(a,0)+"
                      "array_get_int(a,1)+array_get_int(a,5))\n"
                      "b=array_new()\narray_push_str(b,\"hello \")\n"
                      "array_push_str(b,\"world\")\n"
                      "print(array_join(b), byte_at(\"ABC\",1), "
                      "slice(\"hello world\",6,5))\n",
    "random": "seed_random(42)\nprint(random_range(1,100),"
              " random_range(1,100))\n",
    "parse": 'print(parse_int("-42"), parse_float("2.5e2"),'
             ' str_of_int(99), chr(65))\n',
    "english": "set score to 95\nprint score\n"
               "if score is greater than 90 then\n"
               "    print \"Excellent\"\nend\n",
    "dict": 'd=dict()\nset_key(d,"score",95)\n'
            'set_key(d,"name","Vihan")\n'
            'print(get_num(d,"score"), get_str(d,"name"), '
            'has_key(d,"score"), has_key(d,"no"), len(d))\n'
            'print(1, d, 2)\n',
    "record": "record Point { x, y }\np=Point(3,4)\n"
              "q=p\nq.x=99\nprint(p.x, p.y, q.x, len(p))\n"
              "fn move(pt: Point, dx) -> Point { pt.x+=dx\n"
              " return pt }\nr=move(p, 10)\nprint(p.x, r.x)\n",
    "tensor": "w=zeros(3)\nw[0]=1.5\nw[1]=2.5\npush(w, 4)\n"
              "print(len(w), sum(w), pop(w), len(w))\n"
              "for v in w { print(v) }\n"
              "a=fill32(4, 0.5)\nb=ones32(4)\n"
              "print(dot(a,b), sum(a))\n",
    "ml": "a=fill32(6, 0.5)\nb=fill32(6, 2)\no=zeros32(4)\n"
          "matmul(o,a,b,2,3,2)\nprint(o[0], o[3], sum(o))\n"
          "x=zeros32(3)\nx[0]=0-1\nx[1]=2\nrelu(x)\n"
          "print(x[0], x[1])\n"
          "s=fill32(3, 1)\nsoftmax(s,1,3)\n"
          "print((sum(s)*1000) as i64)\n",
    "attention": "q=fill32(8,0.5)\nk=fill32(8,0.25)\n"
                 "v=fill32(8,2)\no=zeros32(8)\np=zeros32(16)\n"
                 "attention(o,q,k,v,p,1,2,4,2)\n"
                 "print((sum(o)*1000) as i64, (sum(p)*1000) as i64)\n",
    "json": 't="{\\"city\\":\\"Delhi\\",\\"n\\":42,'
            '\\"user\\":{\\"score\\":7}}"\n'
            'd=json_parse(t)\n'
            'print(get_str(d,"city"), get_num(d,"n"), '
            'json_num(t,"user.score"), json_str(t,"city"))\n',
    "many_args": "fn add10(a,b,c,d,e,f,g,h,i,j) { "
                 "return a+b+c+d+e+f+g+h+i+j }\n"
                 "print(add10(1,2,3,4,5,6,7,8,9,10))\n",
    "float_mod": "print(5.5 % 2.0, -5.5 % 2.0, 5.5 % 0.0)\n"
                 "x=7.5\nx%=2.0\nprint(x)\n",
    "file_system": 'p="/tmp/scargox-native-test-file.txt"\n'
                   'print(save(p,"hello"), read(p), file_size(p), '
                   'is_dir("/tmp"), count_words("a b  c"))\n'
                   'print(append_file(p," world"), read(p))\n'
                   'print(delete_file(p), file_exists(p))\n'
                   'print(text_hash("abc"))\n',
    # Regression (2026-12-21): rope strings tag nodes with
    # pointer|1 and rt_strlen treats any odd pointer as a
    # node; rt_list_dir passed the getdents64 name pointer
    # (entry+19, odd) to rt_strlen, so list_dir/libs
    # segfaulted or OOMed on any non-empty directory.
    "list_dir": 'd="/tmp/scargox-native-list-dir"\n'
                'make_dir(d)\n'
                'save(d+"/alpha.txt","a")\n'
                'save(d+"/beta.txt","b")\n'
                'names=list_dir(d)\n'
                'print(str_contains(names,"alpha.txt"), '
                'str_contains(names,"beta.txt"), '
                'count(names,".txt"))\n'
                'print(list_dir("/tmp/scargox-no-such-dir-xyz")'
                '=="")\n',
    "pack_zip": 'src="/tmp/scargox-native-pack-src.scargox"\n'
                'packed="/tmp/scargox-native-pack.scargoxz"\n'
                'out="/tmp/scargox-native-pack-out.scargox"\n'
                'save(src,"print(42)\\n")\n'
                'print(pack_file(src,packed), '
                'unpack_file(packed,out), read(out))\n',
    "llm": 'text="vihan scargox banata hai. scargox tez hai. "\n'
           'model=llm(text+text+text+text)\n'
           'print(llm_params(model) > 1000)\n'
           'loss=train(model, 60)\n'
           'print(loss < 1.0, len(generate(model,"vihan ")) > 10)\n',
    # Regressions (2026-12-21, found by ARM64 parity): native
    # arg() had no bounds check (arg(9) read envp, arg(-1)
    # segfaulted; C returns ""), float compares used plain
    # comisd setcc so NaN compared equal/less-than, and
    # nb_imul_ri always emitted imm8 so time_ms multiplied
    # seconds by -24 (1000 truncated) and sleep_ms scaled
    # by 64 (1000000 truncated). See dedicated time check
    # below; these snippets pin the rest in EXPECTED below
    # (captured from, and verified against, the C build).
    "arg_env_oob": 'print("["+arg(9)+"]", "["+arg(0-1)+"]", '
                   '"["+arg(1000000)+"]", argc(), arg(0)!="")\n'
                   'print("["+env("SCARGOX_NO_SUCH_VAR_XYZ")+"]", '
                   '"["+env("")+"]")\n',
    "nan_compare": 'n=parse_float("nan")\n'
                   'print(n, n==n, n!=n, n<1.0, n>1.0, n<=1.0, '
                   'n>=1.0)\n'
                   'print(1.0==n, 1.0!=n, 1.0<n, 1.0>n, 1.0<=n, '
                   '1.0>=n)\n'
                   'if n==n { print("eq") } else { print("ne") }\n'
                   'if n<1.0 { print("lt") } '
                   'else { print("not-lt") }\n'
                   'if n!=n { print("nan") }\n'
                   'z=parse_float("0")\n'
                   'print(z/z, exp(n), tanh(n), log(n), '
                   'pow(n,2.0), pow(2.0,n), pow(n,0.0), '
                   'pow(1.0,n))\n'
                   'print(log(0.0-1.0), log(parse_float("inf")))\n',
    "big_imm_mul": 'x=3\n'
                   'print(x*5000000000, x*1000, x+5000000000)\n'
                   'x*=5000000000\nprint(x)\n',
    # Regression (2026-12-21): the parser wraps top-level
    # code into a synthetic main, and the native fn emitter
    # implicit-returned main's last expression, so a trailing
    # f() became the exit code (rc=7; C appends return 0).
    # Explicit return in main/top-level still sets the code.
    "last_expr_exit": "fn f(){return 7}\nf()\n",
    "main_last_expr_exit": "fn f(){return 7}\nfn main(){f()}\n",
    "main_explicit_return": 'print("hi")\nreturn 7\n',
    # Render/parallel builtins (2026-12-22): shared_zeros +
    # fork/wait_children/cpu_count, copy_range/zero_range,
    # raster_spans (one hand-built triangle record: 13 of 16
    # pixels covered, wide-packed colour 10/20/30),
    # downsample_pack (uniform colour survives the 3x3 kernel)
    # and write_packed_bytes_at at a file offset.
    "render_kernels":
        'fb=shared_zeros(16); zb=shared_zeros(16); rec=zeros(32); par=zeros(5)\n'
        'rec[1]=3; rec[3]=3; rec[4]=16\n'
        'rec[7]=0-4; rec[8]=4; rec[10]=0-4; rec[12]=4\n'
        'rec[13]=1.6; rec[16]=1.6; rec[22]=0.0625\n'
        'rec[23]=10; rec[24]=20; rec[25]=30; rec[30]=2; rec[31]=1\n'
        'par[0]=1; par[1]=4; par[3]=3; par[4]=1\n'
        'print(raster_spans(fb,zb,rec,par), fb[0], fb[15], sum(fb))\n'
        'dst=zeros(6); src=zeros(6)\n'
        'for i in 0..6 { src[i]=i+1 }\n'
        'print(copy_range(dst,src,2,3), dst[2], dst[4], zero_range(dst,3,2), sum(dst))\n'
        'sh=shared_zeros(4); pid=fork_process()\n'
        'if pid==0 { sh[0]=7; sh[1]=8; exit(0) }\n'
        'print(wait_children(), sh[0]+sh[1], cpu_count()>=1)\n'
        'arr=array_new(); array_resize(arr,2)\n'
        'array_set_int(arr,0,6618611909121); array_set_int(arr,1,13241552537607)\n'
        'p="/tmp/scargox-native-packed.bin"\n'
        'print(write_file(p,"xyz"), write_packed_bytes_at(p,arr,12,3), file_size(p), byte_at(read(p),3), byte_at(read(p),14))\n'
        'fb2=zeros(18)\n'
        'for i in 0..18 { fb2[i]=167854110 }\n'
        'packarr=array_new(); array_resize(packarr,4)\n'
        'pard=zeros(5); pard[0]=6; pard[1]=3; pard[2]=4; pard[4]=2\n'
        'print(downsample_pack(fb2,packarr,pard), array_get_int(packarr,0), array_get_int(packarr,3))\n',
    # Dense-custom primitives (2026-12-21 native port): the
    # string-returning ones must produce byte-identical HTML to
    # the C backend (pinned in EXPECTED_SHA256 below), including
    # spec edge cases (empty items and
    # fields collapse strtok-style, fields space-trimmed and
    # capped at 8, pricing highlights tier 2 of 3+, chart bars
    # scale to the max). steps() is excluded here: the C
    # runtime truncates each step at its 128-byte tmp buffer
    # (broken HTML, badge number lost), while native emits the
    # full intended markup -- asserted in the server test below
    # instead. brand() shows up in the hero eyebrow; store()
    # needs a server, also below.
    # Closed-form summation (2026-12-22): one-statement
    # accumulation loops acc += Q*i*i + K*i + C are replaced
    # by the arithmetic-series closed form under a runtime
    # guard proving no partial sum overflows; outside the
    # guard the checked loop runs and errors as before.
    "closed_form": "s=0\nfor i in 0..10000000 { s+=i }\nprint(s)\n"
                   "t=0\nfor i in 0-10 to 10 { t+=i*i }\nprint(t)\n"
                   "u=5\nfor i in 0..100 { u+=3*i+2 }\nprint(u)\n"
                   "v=7\nfor i in 5..5 { v+=i }\n"
                   "w=5\nfor i in 0..w { w+=i }\nprint(v, w)\n",
    "closed_form_overflow":
        "s=9223372036854775800+argc()\n"
        "for i in 0..5 { s+=i }\nprint(s)\n",
    "dense_prims":
        'brand("A & B <Co>")\n'
        'print(hero("T <x>", "S & y", "Go >", "/p?a=1&b=2"))\n'
        'print(cards("A|one|₹5;B|two;C;;D| | "))\n'
        'print(cards(""))\n'
        'print(menu("Soup|Hot|₹99;Salad||₹149;Bread"))\n'
        'print(pricing("Basic|₹0|One, Two ,Three;'
        'Pro|₹9|A,,B;Team|₹19|All"))\n'
        'print(gallery("One;Two;Three"))\n'
        'print(quotes("Great.|Ana;Nice."))\n'
        'print(faq("Q1?|A1.;Q2?"))\n'
        'print(stats("5k+|members;4.9|rating;7"))\n'
        'print(table("A|B|C;1|2|3;4|5"))\n'
        'print(table(""))\n'
        'print(chart("Jan|42;Feb|55.5;Mar|0;Apr|-10"))\n'
        'print(checklist("Fast;Free;Fun"))\n'
        'print(strip("No fee; Free trial ;Cancel anytime"))\n'
        'print(searchbox("Yoga|Mon 7am;Spin|Tue 6pm"))\n'
        'print(tabs("A|First panel;B|Second;C|Third"))\n'
        'print(paginate("I1|a;I2|b;I3|c;I4|d;I5|e", 2))\n'
        'print(paginate("I1;I2", 0))\n'
        'print(form("/thanks", "Name:text, Email:email, '
        'Goal:select:Fitness|Muscle, Message:textarea"))\n'
        'print(form("/x", "Plain, Odd:select, Empty:select:, '
        'Full Name:text"))\n'
        'print(cta("Join <now>", "Free & easy", "Start", '
        '"/join"))\n'
        'print(block("Kick & er", "Title <T>", cards("A|B")))\n',
}

# Hardcoded expected (exit, stdout, stderr) for every
# EXAMPLES/SNIPPETS program. Captured 2026-12-21 from the
# refreshed native-default stage3 (4,057,272B) and verified
# byte-identical against the Python C-backend oracle
# (scargox.py) for all 45 programs before hardcoding; this
# is what replaces the old stage3-default-build C oracle,
# which stopped being a C build when native became the
# default. If behaviour intentionally changes, update the
# value here in the same change and say why -- do not
# regenerate blindly from a possibly-broken compiler.
EXPECTED = {
    'examples/hello.scargox': (0, 'Hello from Scargox!\nVihan\nx is big\n21\n', ''),
    'examples/fibonacci.scargox': (0, '0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n55\n89\n144\n233\n377\n', ''),
    'examples/arrays.scargox': (0, 'count: 5\ntotal: 438\naverage: 87.6\nbest: 95\n3.14159\ntrue\n12\n', ''),
    'examples/strings_math.scargox': (0, 'Hello, world!\nlength: 13\ncontains world: true\npow(2, 10) = 1024\nmin/max: 3 7\nfloor/ceil: 3 4\nnumber to string: score=950\nstring to number: 50\nrandom 1..100: 67\nsum: 499999500000\ntook at least 0 ms: true\n', ''),
    'examples/table.scargox': (0, '7 x 1 = 7\n7 x 2 = 14\n7 x 3 = 21\n7 x 4 = 28\n7 x 5 = 35\n7 x 6 = 42\n7 x 7 = 49\n7 x 8 = 56\n7 x 9 = 63\n7 x 10 = 70\nsum of odd numbers 1..100 =\n2500\n', ''),
    'examples/game_score.scargox': (0, 'round 1 score 15 level 1\nround 2 score 45 level 1\nround 3 score 90 level 1\nround 4 score 150 level 2\nround 5 score 225 level 2\nround 6 score 315 level 3\nround 7 score 420 level 3\nround 8 score 540 level 4\nround 9 score 675 level 4\nround 10 score 825 level 4\nYou win!\n', ''),
    'examples/easy/01-hello.scargox': (0, 'Hello, world!\nMy name is Vihan\nScargox is easy\n', ''),
    'examples/easy/02-variables.scargox': (0, 'Name: Vihan\nAge: 23\nScore: 95\nNew score: 100\nPrice: 99.5\n', ''),
    'examples/easy/03-if.scargox': (0, 'Grade B\nAdult\n', ''),
    'examples/easy/04-loops.scargox': (0, 'Table of 7:\n7 x 1 = 7\n7 x 2 = 14\n7 x 3 = 21\n7 x 4 = 28\n7 x 5 = 35\n7 x 6 = 42\n7 x 7 = 49\n7 x 8 = 56\n7 x 9 = 63\n7 x 10 = 70\nSum 1 to 100: 5050\nPractice makes perfect\nPractice makes perfect\nPractice makes perfect\n', ''),
    'examples/easy/05-list.scargox': (0, 'Total students: 5\nFirst score: 85\nTotal marks: 438\nBest score: 95\nHello Aman\nHello Riya\nHello Kabir\n', ''),
    'examples/easy/06-function.scargox': (0, '30\nHello, Vihan!\nSquare of 9: 81\nSquare of 12: 144\n', ''),
    'examples/easy/10-english.scargox': (0, 'Score is 95\nExcellent Vihan\nScargox is easy\nScargox is easy\nScargox is easy\nTotal is 55\nDouble is 42\n', ''),
    'arith': (0, '7 9 3 2 -5 1024\n', ''),
    'floats': (0, '87.6 3.14159 1 1000000.5 1.234e-05\n3.5 3.75 1.4142135623731\n', ''),
    'strings': (0, 'SCARGOX scargox 6 67\na+b+c 2\ngox 3\n', ''),
    'loops': (0, '5050\n5\nrrr\n', ''),
    'fn': (0, '6765\n81\n', ''),
    'arrays': (0, '10 99 30 3\n10\n99\n30\n', ''),
    'logic': (0, 'false true false\ntrue true false true\n', ''),
    'divzero': (1, '', 'Oops! Dividing by zero at line 3.\n'),
    'overflow': (1, '', 'Oops! Number became too big (overflow) at line 2.\n'),
    'index_oob': (1, '', 'Oops! List index 9 is outside the list (size 3) at line 3.\n'),
    'growable_array': (0, '6 49\nhello world 66 world\n', ''),
    'random': (0, '88 43\n', ''),
    'parse': (0, '-42 250 99 A\n', ''),
    'english': (0, '95\nExcellent\n', ''),
    'dict': (0, '95 Vihan true false 2\n1  2\n', ''),
    'record': (0, '3 4 99 0\n3 13\n', ''),
    'tensor': (0, '4 8 4 3\n1.5\n2.5\n0\n2 2\n', ''),
    'ml': (0, '3 3 12\n0 2\n1000\n', ''),
    'attention': (0, '16000 4000\n', ''),
    'json': (0, 'Delhi 42 7 Delhi\n', ''),
    'many_args': (0, '55\n', ''),
    'float_mod': (0, '1.5 -1.5 -nan\n1.5\n', ''),
    'file_system': (0, 'true hello 5 true 3\ntrue hello world\ntrue false\nba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad\n', ''),
    'list_dir': (0, 'true true 2\ntrue\n', ''),
    'pack_zip': (0, 'true true print(42)\n\n', ''),
    'llm': (0, 'true\ntrue true\n', ''),
    'arg_env_oob': (0, '[] [] [] 1 true\n[] []\n', ''),
    'nan_compare': (0, 'nan false true false false false false\nfalse true false false false false\nne\nnot-lt\nnan\n-nan nan nan nan nan nan 1 1\n-nan inf\n', ''),
    'big_imm_mul': (0, '15000000000 3000 5000000003\n15000000000\n', ''),
    'last_expr_exit': (0, '', ''),
    'main_last_expr_exit': (0, '', ''),
    'main_explicit_return': (7, 'hi\n', ''),
    'closed_form': (0, '49999995000000\n770\n15055\n7 15\n', ''),
    'closed_form_overflow': (1, '', 'Oops! Number became too big (overflow) at line 2.\n'),
    'render_kernels': (0, '13 167854110 0 2182103430\n3 3 5 2 3\n1 15 true\ntrue true 15 1 12\n4 33071417922570 33071417922570\n', ''),
}

# dense_prims stdout is 9,357 chars of HTML: pin every byte
# by (exit, stdout length, sha256(stdout), stderr) instead
# of a 9KB literal. Captured + oracle-verified as above;
# SCARGOX_TEST_PYTHON=1 mode also diffs the literal output.
EXPECTED_SHA256 = {
    'dense_prims': (0, 9357,
                    '72fbb3f89c1bbeb282ed84c717f883bbe75ebfbe9bf8df91852cc6194de072d4', ''),
}

# Programs that must NOT build --native-only.
# name -> (code, kind, expected run if the --native fallback
#          build succeeds: (exit, stdout, stderr) or None)
# kind "invalid": a real program error; --native must keep the
#   friendly error too (fallback must never mask it by
#   building), before and after C deletion.
# kind "out-of-subset": passes validation but is outside the
#   native subset (native nt_err). Before C deletion the
#   --native fallback may build it via C; after deletion it
#   must friendly-error. Either outcome passes, but they are
#   counted separately in the summary (fallback-success vs
#   fallback-friendly-error) so the branch taken is never
#   silent. If it ever builds, it must run exactly as pinned.
# float_bitand: `1.5 & 2.5` -- was the only validate-passing
#   native-subset miss found 2026-12-21 (the native subset now
#   covers every other validated construct probed: dict/JSON/
#   records/tensors/LLM/web/game/https/sqlite/tcp/fork/...),
#   and the C fallback then leaked a raw cc error. Fixed in
#   validate.scargox: bitwise/shift ops (& | ^ << >> ~, &= forms)
#   on a known decimal operand are a friendly program error
#   ('as i64' suggested), so this is now "invalid" like
#   unknown_var -- --native fallback must keep the friendly
#   error and never build it. Expected counts with the two
#   entries below: 2 invalid-rejected, 0 fallback-success,
#   0 fallback-friendly-error (of 2 FALLBACK programs).
FALLBACK = {
    "unknown_var": ("print(nope_xyz)\n", "invalid", None),
    "float_bitand": ("print(1.5 & 2.5)\n", "invalid", None),
}

passed = failed = 0
failures = []
skips = []  # (name, reason); printed aggregated, never silent
fallback_success = 0
fallback_friendly_error = 0
invalid_rejected = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name}: {detail}")


def skip(name, reason):
    skips.append((name, reason))


def run(cmd, timeout=20, env=None, stdin="", cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=env, input=stdin,
                           cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"


def main():
    global fallback_success, fallback_friendly_error
    global invalid_rejected
    if USE_PY:
        print("Mode: hardcoded EXPECTED gate + optional Python "
              "C-backend oracle (SCARGOX_TEST_PYTHON=1): "
              + " ".join(PY_ORACLE))
    else:
        print("Mode: hardcoded EXPECTED gate, no C oracle "
              "(set SCARGOX_TEST_PYTHON=1 for the optional "
              "Python C-backend parity comparisons)")
    tmp = tempfile.mkdtemp(prefix="scargox-native-test-")
    env = dict(os.environ, SCARGOX_NO_CACHE="1")
    programs = {}
    for rel in EXAMPLES:
        programs[rel] = os.path.join(ROOT, rel)
    for name, code in SNIPPETS.items():
        path = os.path.join(tmp, name + ".scargox")
        with open(path, "w") as f:
            f.write(code)
        programs[name] = path

    for name, path in programs.items():
        # Build twice --native-only: byte-identical executable
        # and identical stdout/stderr/exit (determinism), with
        # the run pinned to hardcoded EXPECTED -- no C oracle.
        nat = os.path.join(tmp, "nat-bin")
        nat2 = os.path.join(tmp, "nat-bin-2")
        for stale in (nat, nat2):
            if os.path.exists(stale):
                os.remove(stale)
        rc, out, err = run([STAGE3, "build", path, "-o", nat,
                            "--native-only"], env=env)
        check(name + " native-build", rc == 0, f"rc={rc} {err[:200]}")
        if rc != 0:
            skip(name + " determinism+expected+oracle",
                 "native build failed (see FAIL above)")
            continue
        rc2, out2, err2 = run([STAGE3, "build", path, "-o", nat2,
                               "--native-only"], env=env)
        check(name + " native-build-again", rc2 == 0,
              f"rc={rc2} {err2[:200]}")
        nrc, nout, nerr = run([nat], env=env)
        if name in EXPECTED:
            check(name + " output-matches-expected",
                  (nrc, nout, nerr) == EXPECTED[name],
                  f"native=({nrc},{nout!r},{nerr!r}) "
                  f"expected={EXPECTED[name]!r}")
        elif name in EXPECTED_SHA256:
            erc, elen, edigest, eerr = EXPECTED_SHA256[name]
            digest = hashlib.sha256(nout.encode()).hexdigest()
            check(name + " output-matches-expected-sha256",
                  (nrc, len(nout), digest, nerr)
                  == (erc, elen, edigest, eerr),
                  f"native=({nrc},len={len(nout)},sha256={digest},"
                  f"{nerr!r}) expected=({erc},len={elen},"
                  f"sha256={edigest},{eerr!r})")
        else:
            check(name + " expected-known", False,
                  "no hardcoded EXPECTED/EXPECTED_SHA256 entry; "
                  "add one (verified, see table comment) -- "
                  "output was "
                  f"({nrc},{nout!r},{nerr!r})")
        if rc2 == 0:
            with open(nat, "rb") as fh:
                bytes1 = fh.read()
            with open(nat2, "rb") as fh:
                bytes2 = fh.read()
            check(name + " deterministic-executable",
                  bytes1 == bytes2,
                  f"sizes {len(bytes1)} vs {len(bytes2)}")
            nrc2, nout2, nerr2 = run([nat2], env=env)
            check(name + " deterministic-run",
                  (nrc2, nout2, nerr2) == (nrc, nout, nerr),
                  f"run1=({nrc},{nout!r},{nerr!r}) "
                  f"run2=({nrc2},{nout2!r},{nerr2!r})")
        else:
            skip(name + " determinism",
                 "second native build failed (see FAIL above)")
        if USE_PY:
            # Optional, labelled: Python C-backend parity proof
            # while scargox.py exists. Never the default gate.
            cbin = os.path.join(tmp, "c-bin")
            if os.path.exists(cbin):
                os.remove(cbin)
            rc, out, err = run(PY_ORACLE + ["build", path, "-o",
                                            cbin], env=env)
            check(name + " python-oracle-build", rc == 0,
                  f"rc={rc} {err[:200]}")
            if rc == 0:
                crc, cout, cerr = run([cbin], env=env)
                check(name + " python-oracle-identical",
                      (nrc, nout, nerr) == (crc, cout, cerr),
                      f"native=({nrc},{nout!r},{nerr!r}) "
                      f"python-c=({crc},{cout!r},{cerr!r})")
            else:
                skip(name + " python-oracle-identical",
                     "python-oracle build failed (see FAIL above)")
        else:
            skip(name + " python-oracle",
                 "SCARGOX_TEST_PYTHON not set; hardcoded "
                 "EXPECTED is the gate")

    for name, (code, kind, expected_run) in FALLBACK.items():
        path = os.path.join(tmp, "fb-" + name + ".scargox")
        with open(path, "w") as f:
            f.write(code)
        nat = os.path.join(tmp, "fb-bin")
        if os.path.exists(nat):
            os.remove(nat)
        rc, out, err = run([STAGE3, "build", path, "-o", nat,
                            "--native-only"], env=env)
        check(name + " native-only friendly error",
              rc == 1 and "Oops!" in err and "Segmentation" not in err,
              f"rc={rc} err={err[:200]!r}")
        if os.path.exists(nat):
            os.remove(nat)
        rc, out, err = run([STAGE3, "build", path, "-o", nat,
                            "--native"], env=env)
        if kind == "invalid":
            # Real error: fallback must never mask it by
            # building, with or without the C backend.
            ok = (rc == 1 and "Oops!" in err
                  and "Segmentation" not in err)
            check(name + " fallback keeps real error", ok,
                  f"rc={rc} err={err[:200]!r}")
            if ok:
                invalid_rejected += 1
        elif rc == 0:
            # Fallback built it (pre-deletion C route, or the
            # construct entered the native subset): it must
            # run exactly as pinned, not just exit 0.
            fallback_success += 1
            print(f"fallback-success: {name} built via "
                  "--native; checking pinned run output")
            rrc, rout, rerr = run([nat], env=env)
            check(name + " fallback runs as pinned",
                  (rrc, rout, rerr) == expected_run,
                  f"run=({rrc},{rout!r},{rerr!r}) "
                  f"expected={expected_run!r}")
        else:
            # No fallback (post-C-deletion world, or C also
            # rejects it today): must be a friendly error,
            # never a crash or a silent drop. Counted and
            # printed with its first error line so the branch
            # taken is explicit in the gate output.
            ok = (rc == 1 and "Oops!" in err
                  and "Segmentation" not in err)
            check(name + " fallback friendly error", ok,
                  f"rc={rc} err={err[:200]!r}")
            if ok:
                fallback_friendly_error += 1
                first = err.strip().splitlines()[0] \
                    if err.strip() else "(no stderr)"
                print(f"fallback-friendly-error: {name}: {first}")

    # Regression (2026-12-30): a known-value left shift whose
    # result overflows i64 (xorshift with a big seed) was
    # reported as "Shift by 13 is not allowed" even though 13
    # is a legal shift amount. It must say overflow, like the
    # constant-literal form; truly bad amounts (64, negative)
    # keep the shift message.
    for name, code, want, ban in (
            ("known shift overflow message",
             "x = 88172645463325252\nx = x ^ (x << 13)\n"
             "print(x)\n",
             "too big (overflow)", "Shift by 13"),
            ("known shift 64 message unchanged",
             "x = 1\nn = 64\nprint(x << n)\n",
             "Shift by 64 is not allowed", "too big"),
            ("known shift negative message unchanged",
             "x = 1\nn = 0 - 1\nprint(x << n)\n",
             "Shift by -1 is not allowed", "too big")):
        path = os.path.join(tmp, "shiftmsg.scargox")
        with open(path, "w") as f:
            f.write(code)
        rc, out, err = run([STAGE3, "check", path], env=env)
        check(name, rc == 1 and want in err and ban not in err,
              f"rc={rc} err={err[:200]!r}")

    # Regression (2026-12-20 night): the native game segfaulted
    # after writing its PPM when launched via env/subprocess,
    # but exited 0 from bash. Root cause was rt_strlen's
    # 64-byte SSE unroll reading past a page end for env()
    # strings at the top of the stack; a larger environment
    # shifted the string away from the page end and masked it.
    # So launch with a MINIMAL environment (inheriting the
    # test runner's big env can mask it) and sweep env sizes.
    game_src = os.path.join(tmp, "game.scargox")
    with open(game_src, "w") as f:
        f.write('game("Coin World")\ntrees(24)\ncoins(12)\n'
                'houses(5)\nplay()\n')
    game_bin = os.path.join(tmp, "game-nat")
    rc, out, err = run([STAGE3, "build", game_src, "-o", game_bin,
                        "--native-only"], env=env)
    check("game native-build", rc == 0, f"rc={rc} {err[:200]}")
    if rc == 0:
        # Sweep the shot-path length (i.e. the env size) over
        # two full 64-byte periods: with the bug, roughly half
        # of these lengths segfaulted (the env string's NUL
        # landing in the last bytes of the stack page), the
        # rest exited 0 -- which is why a handful of fixed
        # sizes can miss it depending on path lengths. Launch
        # via a SHORT relative path: the exec path string also
        # lives on the stack (AT_EXECFN), and a long one pads
        # the page top enough to mask the bug entirely.
        bad = []
        for n in range(128):
            shot = os.path.join(tmp, "s" * n + ".ppm")
            genv = {"SCARGOX_GAME_FRAMES": "1",
                    "SCARGOX_GAME_W": "320", "SCARGOX_GAME_H": "240",
                    "SCARGOX_GAME_SHOT": shot}
            grc, gout, gerr = run(["./game-nat"], env=genv,
                                  timeout=30, cwd=tmp)
            ppm_ok = False
            if os.path.exists(shot):
                with open(shot, "rb") as fh:
                    ppm_ok = fh.read(15).startswith(b"P6\n320 240\n")
                os.remove(shot)
            if not (grc == 0 and ppm_ok
                    and "Screenshot saved: " in gout
                    and "Game over: score " in gout):
                bad.append(f"shotlen+{n} rc={grc} ppm={ppm_ok} "
                           f"out={gout!r} err={gerr[:100]!r}")
        check("game subprocess minimal-env shot-length sweep",
              not bad, "; ".join(bad[:5]))

    # Same bug class, minimal: len()/concat/compare on an env()
    # value whose size sweeps it across the top-of-stack page.
    env_src = os.path.join(tmp, "envstr.scargox")
    with open(env_src, "w") as f:
        f.write('print(len(env("PAD")), len("saved: " + env("PAD")),'
                ' env("PAD") == "")\n')
    env_bin = os.path.join(tmp, "envstr-nat")
    rc, out, err = run([STAGE3, "build", env_src, "-o", env_bin,
                        "--native-only"], env=env)
    check("env-string native-build", rc == 0, f"rc={rc} {err[:200]}")
    if rc == 0:
        bad = []
        for pad in range(0, 200):
            erc, eout, eerr = run(["./envstr-nat"],
                                  env={"PAD": "x" * pad}, cwd=tmp)
            want = f"{pad} {pad + 7} {str(pad == 0).lower()}\n"
            if erc != 0 or eout != want:
                bad.append(f"pad={pad} rc={erc} out={eout!r}")
        check("env-string len/concat/compare sweep 0..199",
              not bad, "; ".join(bad[:5]))

    # Regression (2026-12-21): time_ms() returned negative
    # and sleep_ms() barely slept, because nb_imul_ri emitted
    # imm8 for the x1000 / x1000000 scales. Exact values
    # cannot be diffed against the C build, so assert the
    # properties instead: positive, monotonic, and a 120ms
    # sleep really advances the clock by about that much.
    time_src = os.path.join(tmp, "time_ms.scargox")
    with open(time_src, "w") as f:
        f.write("t0=time_ms()\nsleep_ms(120)\nt1=time_ms()\n"
                "print(t0>0, t1-t0>=120, t1-t0<5000)\n")
    time_bin = os.path.join(tmp, "time-nat")
    rc, out, err = run([STAGE3, "build", time_src, "-o", time_bin,
                        "--native-only"], env=env)
    check("time_ms native-build", rc == 0, f"rc={rc} {err[:200]}")
    if rc == 0:
        trc, tout, terr = run([time_bin], env=env)
        check("time_ms positive + sleep_ms delta",
              trc == 0 and tout == "true true true\n",
              f"rc={trc} out={tout!r} err={terr[:100]!r}")

    # cc-absent proof: PATH with no cc/gcc/clang at all
    empty_bin = os.path.join(tmp, "empty-bin")
    os.makedirs(empty_bin, exist_ok=True)
    hello = os.path.join(tmp, "hello.scargox")
    with open(hello, "w") as f:
        f.write('print("no cc needed", 6*7)\n')
    nat = os.path.join(tmp, "hello-nat")
    env_nocc = dict(env, PATH=empty_bin)
    rc, out, err = run([STAGE3, "build", hello, "-o", nat,
                        "--native-only"], env=env_nocc)
    check("cc-absent native build", rc == 0, f"rc={rc} {err[:200]}")
    if rc == 0:
        rrc, rout, rerr = run([nat], env=env_nocc)
        check("cc-absent native run",
              rrc == 0 and rout == "no cc needed 42\n",
              f"rc={rrc} out={rout!r}")
        check("cc-absent no .c generated",
              not os.path.exists(nat + ".c"))

    # CLI parity (2026-12-21): voice --run and playground /run
    # compile native-first (C fallback only outside the native
    # subset), check --native-only really validates the native
    # subset, and --emit-c/--small/--timings are not silently
    # ignored under --native.
    rc, out, err = run([STAGE3, "voice",
                        "set score to ninety five print score",
                        "--run"], env=env_nocc)
    check("cc-absent voice --run",
          rc == 0 and "95\n" in out, f"rc={rc} out={out!r} "
          f"err={err[:200]!r}")

    # playground /run shells out to timeout/rm (coreutils), so
    # its cc-absent PATH keeps those but no cc/gcc/clang
    import json as _json
    import shutil
    import socket
    import time
    import urllib.request as _url
    nocc_bin = os.path.join(tmp, "nocc-bin")
    os.makedirs(nocc_bin, exist_ok=True)
    for tool in ("timeout", "rm", "chmod"):
        found = shutil.which(tool)
        if found:
            link = os.path.join(nocc_bin, tool)
            if not os.path.exists(link):
                os.symlink(found, link)
    sock = socket.socket(); sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]; sock.close()
    server = subprocess.Popen(
        [STAGE3, "playground", str(port)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, env=dict(env, PATH=nocc_bin), cwd=ROOT)
    try:
        def post(route, payload):
            req = _url.Request(
                f"http://127.0.0.1:{port}{route}",
                data=_json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"})
            return _json.loads(_url.urlopen(req, timeout=30).read())
        deadline = time.time() + 10
        while True:
            try:
                _url.urlopen(f"http://127.0.0.1:{port}/",
                             timeout=2).read()
                break
            except OSError:
                if time.time() > deadline:
                    raise
                time.sleep(0.1)
        run_d = post("/run", {"code": 'print("hello", 42)'})
        check("cc-absent playground /run",
              run_d.get("ok") is True
              and run_d.get("output") == "hello 42\n",
              f"{run_d}")
        err_d = post("/run", {"code": "score = 95\nprint(scroe)"})
        check("playground /run error keeps Did-you-mean fix",
              err_d.get("line") == 2
              and err_d.get("fix", {}).get("to") == "score",
              f"{err_d}")
    except Exception as exc:
        check("cc-absent playground /run", False, str(exc))
        check("playground /run error keeps Did-you-mean fix",
              False, str(exc))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()

    dense = os.path.join(tmp, "dense.scargox")
    with open(dense, "w") as f:
        f.write('brand("FitTrack Pro")\ntheme("modern dark")\n'
                'page("/", cards("Strength|Barbells."))\n'
                'start(8080)\n')
    rc, out, err = run([STAGE3, "check", hello], env=env)
    check("check hello", rc == 0, f"rc={rc} {err[:200]}")
    rc, out, err = run([STAGE3, "check", hello,
                        "--native-only"], env=env)
    check("check --native-only hello", rc == 0,
          f"rc={rc} {err[:200]}")
    rc, out, err = run([STAGE3, "check", dense], env=env)
    check("check dense (plain keeps today's meaning)",
          rc == 0, f"rc={rc} {err[:200]}")
    rc, out, err = run([STAGE3, "check", dense,
                        "--native-only"], env=env)
    check("check --native-only dense (native port 2026-12-21)",
          rc == 0, f"rc={rc} err={err[:200]!r}")
    unknown = os.path.join(tmp, "unknown.scargox")
    with open(unknown, "w") as f:
        f.write("score = 95\nprint(scroe)\n")
    rc1, out1, err1 = run([STAGE3, "check", unknown, "--json"],
                          env=env)
    rc2, out2, err2 = run([STAGE3, "check", unknown, "--json",
                           "--native-only"], env=env)
    check("check --json unknown var identical plain/native-only",
          rc1 == rc2 == 1 and out1 == out2
          and '"to": "score"' in out1,
          f"plain=({rc1},{out1!r}) native=({rc2},{out2!r})")

    # Dense-custom site end to end on the native backend
    # (2026-12-21 port of all 21 primitives): build
    # --native-only, serve, check every route plus the
    # form -> store() round-trip (tab-separated append to a
    # local file, thanks page with {field} placeholders).
    # Also the 2-line website() still builds and serves
    # native-only.
    def free_port():
        s = socket.socket(); s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]; s.close(); return p

    def serve(bin_path, port, cwd):
        proc = subprocess.Popen(
            [bin_path], stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, env=env,
            cwd=cwd)
        deadline = time.time() + 10
        while True:
            try:
                _url.urlopen(f"http://127.0.0.1:{port}/",
                             timeout=2).read()
                return proc
            except OSError:
                if time.time() > deadline or proc.poll() is not None:
                    proc.kill()
                    raise RuntimeError(f"server on {port} no start")
                time.sleep(0.1)

    def fetch(port, route, data=None):
        req = _url.Request(f"http://127.0.0.1:{port}{route}",
                           data=data)
        try:
            with _url.urlopen(req, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except _url.HTTPError as exc:
            return exc.code, exc.read().decode()

    dense_port = free_port()
    dense_src = os.path.join(tmp, "dense-site.scargox")
    with open(dense_src, "w") as f:
        f.write(
            'brand("FitTrack Pro")\n'
            'theme("modern dark")\n'
            'page("/", hero("Train smarter", "AI coaching.", '
            '"Plans", "/plans") + '
            'strip("No joining fee; Free trial") + '
            'stats("5k+|members;4.9|rating") + '
            'block("Programs", "Pick your path", '
            'cards("Strength|Barbells.|₹1,499/mo;'
            'Yoga|Daily mobility.|₹999/mo")) + '
            'chart("Jan|42;Feb|55;Mar|61") + '
            'quotes("Down 9 kg.|Vikram T.") + '
            'cta("Free trial", "First week free.", "Join", '
            '"/join"))\n'
            'page("/plans", pricing("Starter|₹999/mo|Gym,App;'
            'Pro|₹1,499/mo|All classes,Coach;'
            'Elite|₹2,999/mo|Trainer,Meals") + '
            'table("Feature|Starter|Pro;Classes|1/week|'
            'Unlimited") + faq("Joining fee?|No."))\n'
            'page("/classes", searchbox("Power Yoga|Mon 7am;'
            'Spin|Tue 6pm") + tabs("Beginners|Foundation.;'
            'Advanced|Heavy."))\n'
            'page("/join", form("/thanks", "Name:text, '
            'Email:email, Goal:select:Fitness|Muscle, '
            'Message:textarea"))\n'
            'page("/about", menu("Soup|Hot|₹99") + '
            'gallery("Gym;Pool") + steps("Join|Pick a plan;'
            'Train|Show up") + checklist("Coaches;Steam") + '
            'paginate("A|1;B|2;C|3", 2))\n'
            'store("/thanks", "leads.txt", '
            'hero("Welcome, {name|friend}!", "Booked.", '
            '"Home", "/"))\n'
            'api("/api/plans", "{\\"plans\\": [\\"Starter\\"]}")\n'
            f'start({dense_port})\n')
    dense_bin = os.path.join(tmp, "dense-nat")
    rc, out, err = run([STAGE3, "build", dense_src, "-o",
                        dense_bin, "--native-only"], env=env)
    check("dense site native-only build", rc == 0,
          f"rc={rc} {err[:200]}")
    if rc == 0:
        proc = None
        try:
            proc = serve(dense_bin, dense_port, tmp)
            code, home = fetch(dense_port, "/")
            check("dense / brand+hero+strip+stats+cards+chart"
                  "+quotes+cta",
                  code == 200
                  and "<title>FitTrack Pro</title>" in home
                  and "eyebrow'>FitTrack Pro</span>" in home
                  and "class='strip'" in home
                  and "<b>5k+</b>" in home
                  and "card offer" in home
                  and "width:68%" in home
                  and "&ldquo;Down 9 kg.&rdquo;" in home
                  and "card cta" in home
                  and "Programs" in home,
                  f"code={code} len={len(home)}")
            code, plans = fetch(dense_port, "/plans")
            check("dense /plans pricing+table+faq",
                  code == 200
                  and "border:2px solid var(--accent)" in plans
                  and "<th>Feature</th>" in plans
                  and "<details><summary>Joining fee?</summary>"
                  in plans,
                  f"code={code} len={len(plans)}")
            code, classes = fetch(dense_port, "/classes")
            check("dense /classes searchbox+tabs",
                  code == 200 and "cgx-search-item" in classes
                  and "cgx-tab-panel" in classes
                  and "id='cgx-tab-1'" in classes,
                  f"code={code} len={len(classes)}")
            code, join = fetch(dense_port, "/join")
            check("dense /join form validation+select",
                  code == 200
                  and "<form method='post' action='/thanks'>"
                  in join
                  and "type='email' name='email' required"
                  in join
                  and "<select name='goal'" in join
                  and "<option>Fitness</option>" in join
                  and "<textarea name='message'" in join,
                  f"code={code} len={len(join)}")
            code, about = fetch(dense_port, "/about")
            check("dense /about menu+gallery+steps+checklist"
                  "+paginate",
                  code == 200 and "menu-row" in about
                  and "class='tile'" in about
                  and "font-weight:700'>1</div>" in about
                  and "font-weight:700'>2</div>" in about
                  and "&#10003; Coaches" in about
                  and "data-page='1'" in about,
                  f"code={code} len={len(about)}")
            code, api = fetch(dense_port, "/api/plans")
            check("dense /api/plans json",
                  code == 200 and '"Starter"' in api,
                  f"code={code} api={api[:80]!r}")
            code, thanks = fetch(
                dense_port, "/thanks",
                data=b"name=Vihan&email=v%40x.com"
                     b"&goal=Fitness&message=hi+there")
            leads_path = os.path.join(tmp, "leads.txt")
            leads = ""
            if os.path.exists(leads_path):
                with open(leads_path) as fh:
                    leads = fh.read()
            check("dense store POST thanks + file append",
                  code == 200 and "Welcome, Vihan!" in thanks
                  and leads == "name=Vihan\temail=v@x.com\t"
                               "goal=Fitness\t"
                               "message=hi there\t\n",
                  f"code={code} leads={leads!r}")
            # GET must never write: crawlers/prefetch/cross-site
            # images hitting the store path get 405, no record.
            code, _thanks2 = fetch(dense_port,
                                   "/thanks?name=Query")
            with open(leads_path) as fh:
                leads2 = fh.read()
            check("dense store GET refused, nothing stored",
                  code == 405 and leads2 == leads,
                  f"code={code} leads={leads2!r}")
            # Tab/newline in a value cannot forge fields/records.
            code, _thanks3 = fetch(
                dense_port, "/thanks",
                data=b"name=Eve&message=a%09b%0aforged%3D1")
            with open(leads_path) as fh:
                leads3 = fh.read()
            check("dense store escapes tab/newline injection",
                  code == 200 and leads3 == leads +
                  "name=Eve\tmessage=a\\tb\\nforged=1\t\n",
                  f"code={code} leads={leads3!r}")
            code, _body = fetch(dense_port, "/nope")
            check("dense 404", code == 404, f"code={code}")
        except Exception as exc:
            check("dense site serve", False, str(exc))
        finally:
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

    site_port = free_port()
    site_src = os.path.join(tmp, "two-line.scargox")
    with open(site_src, "w") as f:
        f.write('website("Scargox", "Code without limits")\n'
                f'start({site_port})\n')
    site_bin = os.path.join(tmp, "two-line-nat")
    rc, out, err = run([STAGE3, "build", site_src, "-o",
                        site_bin, "--native-only"], env=env)
    check("2-line website native-only build", rc == 0,
          f"rc={rc} {err[:200]}")
    if rc == 0:
        proc = None
        try:
            proc = serve(site_bin, site_port, tmp)
            code, home = fetch(site_port, "/")
            check("2-line website native serves home",
                  code == 200 and "Scargox" in home
                  and "<nav>" in home,
                  f"code={code} len={len(home)}")
        except Exception as exc:
            check("2-line website native serves home", False,
                  str(exc))
        finally:
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

    emit_bin = os.path.join(tmp, "emit-bin")
    if os.path.exists(emit_bin + ".c"):
        os.remove(emit_bin + ".c")
    rc, out, err = run([STAGE3, "build", hello, "-o", emit_bin,
                        "--native", "--emit-c"], env=env)
    # Wording may change when the C backend is deleted; the
    # gate is: friendly error naming --emit-c, rc=1, no .c.
    check("--native --emit-c friendly error, no .c",
          rc == 1 and "Oops!" in err and "--emit-c" in err
          and not os.path.exists(emit_bin + ".c"),
          f"rc={rc} err={err[:200]!r}")
    rc, out, err = run([STAGE3, "build", hello, "-o", emit_bin,
                        "--native", "--small", "--timings"],
                       env=env)
    check("--native --small --timings prints timings",
          rc == 0 and "timings: native" in err
          and "no cc phase" in err, f"rc={rc} err={err[:200]!r}")
    if rc == 0:
        rrc, rout, rerr = run([emit_bin], env=env)
        check("--native --small binary runs",
              rrc == 0 and rout == "no cc needed 42\n",
              f"rc={rrc} out={rout!r}")

    print(f"\n{passed} passed, {failed} failed, "
          f"{len(skips)} skipped")
    # Skips aggregated by reason so nothing is silently
    # dropped but the output stays readable.
    reasons = {}
    for _name, reason in skips:
        reasons[reason] = reasons.get(reason, 0) + 1
    for reason, count in sorted(reasons.items()):
        print(f"SKIP x{count}: {reason}")
    print(f"fallback: {fallback_success} fallback-success, "
          f"{fallback_friendly_error} fallback-friendly-error, "
          f"{invalid_rejected} invalid-rejected "
          f"(of {len(FALLBACK)} FALLBACK programs)")
    for f in failures[:30]:
        print("FAIL", f)
    if len(failures) > 30:
        print(f"... and {len(failures) - 30} more failures")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
