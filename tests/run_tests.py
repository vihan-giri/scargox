#!/usr/bin/env python3
"""Scargox tests: compile+run every example (v1 + easy), assert exact output."""
import os
import socket
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY_PATH = os.path.join(ROOT, "scargox.py")
STAGE3 = os.path.join(ROOT, "selfhost", "scargox-stage3")
# Compiler under test: the self-hosted stage3 binary by default,
# so the suite runs with scargox.py absent (expected outputs below
# are hardcoded, no Python oracle is needed). Overrides, in order:
#   SCARGOX_COMPILER=X    use X (a .py path runs via this Python)
#   SCARGOX_TEST_PYTHON=1 old mode: scargox.py as the compiler,
#                        for Python-vs-selfhosted parity proof
#                        before scargox.py is deleted
def _truthy(name):
    return os.environ.get(name, "").strip().lower() not in (
        "", "0", "false", "no")

if os.environ.get("SCARGOX_COMPILER"):
    COMPILER = os.environ["SCARGOX_COMPILER"]
elif _truthy("SCARGOX_TEST_PYTHON"):
    if not os.path.exists(PY_PATH):
        print("FAIL: SCARGOX_TEST_PYTHON=1 needs scargox.py, but "
              f"{PY_PATH} is absent. Unset it to test the "
              "self-hosted compiler (the default).")
        sys.exit(2)
    COMPILER = PY_PATH
else:
    COMPILER = STAGE3
CMD = [sys.executable, COMPILER] if COMPILER.endswith(".py") \
    else [COMPILER]

EXPECTED = {
    "hello.scargox": "Hello from Scargox!\nVihan\nx is big\n21\n",
    "fibonacci.scargox": "0\n1\n1\n2\n3\n5\n8\n13\n21\n34\n55\n89\n144\n233\n377\n",
    "table.scargox": (
        "7 x 1 = 7\n7 x 2 = 14\n7 x 3 = 21\n7 x 4 = 28\n7 x 5 = 35\n"
        "7 x 6 = 42\n7 x 7 = 49\n7 x 8 = 56\n7 x 9 = 63\n7 x 10 = 70\n"
        "sum of odd numbers 1..100 =\n2500\n"
    ),
    "arrays.scargox": "count: 5\ntotal: 438\naverage: 87.6\nbest: 95\n3.14159\ntrue\n12\n",
    "strings_math.scargox": (
        "Hello, world!\nlength: 13\ncontains world: true\n"
        "pow(2, 10) = 1024\nmin/max: 3 7\nfloor/ceil: 3 4\n"
        "number to string: score=950\nstring to number: 50\n"
        "random 1..100: 67\nsum: 499999500000\n"
        "took at least 0 ms: true\n"
    ),
    "file_tool.scargox": "written: true\nexists: true\nScargox file test\nline 2\n",
    "game_score.scargox": (
        "round 1 score 15 level 1\nround 2 score 45 level 1\n"
        "round 3 score 90 level 1\nround 4 score 150 level 2\n"
        "round 5 score 225 level 2\nround 6 score 315 level 3\n"
        "round 7 score 420 level 3\nround 8 score 540 level 4\n"
        "round 9 score 675 level 4\nround 10 score 825 level 4\nYou win!\n"
    ),
}

EASY_EXPECTED = {
    "01-hello.scargox": "Hello, world!\nMy name is Vihan\nScargox is easy\n",
    "02-variables.scargox": (
        "Name: Vihan\nAge: 23\nScore: 95\nNew score: 100\nPrice: 99.5\n"
    ),
    "03-if.scargox": "Grade B\nAdult\n",
    "04-loops.scargox": (
        "Table of 7:\n7 x 1 = 7\n7 x 2 = 14\n7 x 3 = 21\n7 x 4 = 28\n"
        "7 x 5 = 35\n7 x 6 = 42\n7 x 7 = 49\n7 x 8 = 56\n7 x 9 = 63\n"
        "7 x 10 = 70\nSum 1 to 100: 5050\n"
        "Practice makes perfect\nPractice makes perfect\n"
        "Practice makes perfect\n"
    ),
    "05-list.scargox": (
        "Total students: 5\nFirst score: 85\nTotal marks: 438\n"
        "Best score: 95\nHello Aman\nHello Riya\nHello Kabir\n"
    ),
    "06-function.scargox": "30\nHello, Vihan!\nSquare of 9: 81\nSquare of 12: 144\n",
    "07-game.scargox": (
        "50 is too small\n75 is too big\n"
        "67 is correct! You win in 3 tries\n"
    ),
    "08-file.scargox": (
        "File written: true\nFile exists: true\n"
        "Meri pehli Scargox file!\nYe line file se aayi hai.\n"
    ),
    "10-english.scargox": (
        "Score is 95\nExcellent Vihan\nScargox is easy\n"
        "Scargox is easy\nScargox is easy\nTotal is 55\nDouble is 42\n"
    ),
}

# Plain-English sentence programs: (source, exact stdout)
ENGLISH_CASES = {
    "set and print and": (
        'set name to "Vihan"\nset score to 95\n'
        'print "Score is" and score\nprint name\n',
        "Score is 95\nVihan\n"),
    "math words": (
        "set score to 80\nadd 15 to score\nsubtract 5 from score\n"
        "multiply score by 2\ndivide score by 3\nprint score\n"
        "set price to 10 plus 5 times 2\nprint price\n"
        "set half to 100 divided by 4\nprint half\n",
        "60\n20\n25\n"),
    "is assignment and comparisons": (
        "score is 60\n"
        "if score is at least 60 then\n    print \"pass\"\n"
        "otherwise\n    print \"fail\"\nend\n"
        "if score is equal to 60 then\n    print \"sixty\"\nend\n"
        "if score is not equal to 50 then\n    print \"not fifty\"\nend\n",
        "pass\nsixty\nnot fifty\n"),
    "repeat and for each": (
        "repeat 2 times\n    print \"again\"\nend\n"
        "set total to 0\nfor each number from 1 to 5\n"
        "    add number to total\nend\nprint total\n",
        "again\nagain\n15\n"),
    "while english": (
        "set lives to 3\nwhile lives is greater than 0\n"
        "    print lives\n    subtract 1 from lives\nend\n",
        "3\n2\n1\n"),
    "list of and length of": (
        "set scores to list of 10 and 20 and 30\n"
        "for each value in scores\n    print value\nend\n"
        "print length of scores\n",
        "10\n20\n30\n3\n"),
    "define and call with": (
        "define add with first and second\n"
        "    give back first plus second\nend\n"
        "set answer to add with 20 and 22\nprint answer\n",
        "42\n"),
    "mixed english and normal": (
        "x = 5\nprint x * 2\nset y to x plus 1\nprint y\n"
        "if y > 5 { print(\"big\") }\n",
        "10\n6\nbig\n"),
    "english zeros and sum of": (
        "set weights to zeros with size 4\nweights[0] = 1.5\n"
        "weights[1] = 2.5\nprint length of weights\n"
        "print sum of weights\nadd 6 to weights\n"
        "print length of weights\nprint sum of weights\n",
        "4\n4\n5\n10\n"),
    "increase decrease say": (
        "set lives to 3\nincrease lives by 2\ndecrease lives by 1\n"
        "say lives\n",
        "4\n"),
}

# Inline easy-mode programs: (source, exact stdout)
EASY_CASES = {
    "script mode no main": ('print("hi")\n', "hi\n"),
    "variable without let, reassign": (
        "x = 10\nx = x + 5\nprint(x)\n", "15\n"),
    "let and let mut still work": (
        "let a = 1\nlet mut b = 2\na = 10\nb = 20\nprint(a + b)\n",
        "30\n"),
    "semicolons optional, old style too": (
        "x = 1;\ny = 2\nprint(x + y);\n", "3\n"),
    "for 1 to 10 inclusive": (
        "for i in 1 to 3 {\n    print(i)\n}\n", "1\n2\n3\n"),
    "for from to": (
        "for i from 2 to 4 { print(i) }\n", "2\n3\n4\n"),
    "repeat": ("repeat 2 times {\n    print(\"again\")\n}\n",
               "again\nagain\n"),
    "foreach list": (
        "scores = [10, 20]\nfor s in scores { print(s) }\n", "10\n20\n"),
    "function no types": (
        "fn add(a, b) {\n    return a + b\n}\nprint(add(2, 3))\n",
        "5\n"),
    "function implicit return": (
        "fn square(n) {\n    n * n\n}\nprint(square(9))\n", "81\n"),
    "function text param guessed": (
        'fn greet(who) {\n    return "Hi " + who\n}\n'
        'name = "Vihan"\nprint(greet(name))\n', "Hi Vihan\n"),
    "string plus number": (
        'score = 95\nprint("Score: " + score)\n', "Score: 95\n"),
    "and or not elif": (
        "x = 7\nif x > 10 { print(\"big\") } "
        "elif x > 5 and not false { print(\"medium\") } "
        "else { print(\"small\") }\n", "medium\n"),
    "hash comment single quotes": (
        "# comment\nprint('hello')\n", "hello\n"),
    "script plus fn main": (
        'print("first")\nfn main() {\n    print("second")\n}\n',
        "first\nsecond\n"),
    "const without type": ("const MAX = 100\nprint(MAX)\n", "100\n"),
}


# Dynamic arrays / tensors / string memory / dev safety
DYN_CASES = {
    "zeros32 index push sum": (
        "weights = zeros32(3)\nweights[0] = 1.5\nweights[1] = 2.5\n"
        "print(len(weights))\nprint(sum(weights))\n"
        "push(weights, 6)\nprint(len(weights))\nprint(sum(weights))\n"
        "print(pop(weights))\nprint(len(weights))\n",
        "3\n4\n4\n10\n6\n3\n"),
    "fill and dot": (
        "a = fill(4, 2)\nb = ones(4)\nprint(dot(a, b))\n"
        "print(sum(a))\n",
        "8\n8\n"),
    "foreach dyn": (
        "scores = zeros(3)\nscores[1] = 7\n"
        "for value in scores { print(value) }\n",
        "0\n7\n0\n"),
    "string doubling freed": (
        'text = "x"\nrepeat 10 times { text = text + text }\n'
        "print(len(text))\n",
        "1024\n"),
    "multi-line string": (
        'page_html = "<section>' + chr(10) + '  <h1>Hello</h1>'
        + chr(10) + '</section>"\n'
        "print(page_html)\n",
        "<section>\n  <h1>Hello</h1>\n</section>\n"),
    "triple-quoted string": (
        'text = """line one' + chr(10) + 'line "two"'
        + chr(10) + 'line three"""\n'
        "print(text)\n",
        'line one\nline "two"\nline three\n'),
    "string param guessing": (
        "fn banner(title, ver) {\n"
        '    return "<div>" + title + " v" + ver + "</div>"\n'
        "}\n"
        'print(banner("Scargox", "5.0"))\n',
        "<div>Scargox v5.0</div>\n"),
    "hero helper": (
        'print(hero("Hi", "Sub", "Go", "/learn"))\n',
        "<section class='hero'><span class='eyebrow'>Scargox</span>"
        "<h1>Hi</h1><p class='lead'>Sub</p>"
        "<div class='hero-actions'><a class='btn' href='/learn'>Go</a>"
        "</div></section>\n"),
    "website generator calls": (
        'website("Scargox", "Code without limits")\n'
        'feature("Fast", "Native speed")\nprint("ok")\n',
        "ok\n"),
    "dict and record": (
        "record Point { x, y }\n"
        "p = Point(3, 4)\np.x = p.x + 1\nprint(p.x, p.y)\n"
        'd = dict()\nset_key(d, "score", 95)\n'
        'print(get_num(d, "score"), has_key(d, "score"), len(d))\n',
        "4 4\n95 true 1\n"),
    "json parse": (
        'j = json_parse("{\\"city\\": \\"Delhi\\", \\"score\\": 42}")\n'
        'print(get_str(j, "city"), get_num(j, "score"))\n'
        'print(json_num("{\\"user\\": {\\"score\\": 7}}", "user.score"))\n',
        "Delhi 42\n7\n"),
    "import libraries": (
        'import "math"\nimport "strings"\n'
        'print(clamp(150, 0, 100), gcd(12, 18), shout("hi"))\n',
        "100 6 HI!\n"),
    "sqlite db": (
        'print(db_open("/tmp/scargox-test-suite.db"))\n'
        'print(db_exec("drop table if exists t"))\n'
        'print(db_exec("create table t (name text, score int)"))\n'
        "print(db_exec(\"insert into t values ('Vihan', 95)\"))\n"
        'print(db_query("select name, score from t"))\n'
        # UPDATE OR REPLACE: conflicting row before the target
        # is deleted, target updated, later rows untouched
        # (regression: stale index overwrote the third row).
        'print(db_exec("drop table if exists u"))\n'
        'print(db_exec("create table u (id integer primary key, '
        'email text unique, v text not null default '"'"'def'"'"')"))\n'
        "print(db_exec(\"insert into u values (1,'a@x','first'),"
        "(2,'b@x','target'),(3,'c@x','third')\"))\n"
        "print(db_exec(\"update or replace u set email='a@x', "
        "v='updated' where id=2\"))\n"
        'print(db_query("select id, email, v from u '
        'order by id"))\n'
        # REPLACE + NOT NULL: column default is substituted.
        "print(db_exec(\"update or replace u set email='c@x', "
        "v=null where id=2\"))\n"
        'print(db_query("select id, email, v from u '
        'order by id"))\n',
        "true\ntrue\ntrue\ntrue\nVihan|95\n"
        "true\ntrue\ntrue\ntrue\n"
        "2|a@x|updated\n3|c@x|third\n"
        "true\n2|c@x|def\n"),
    "llm few lines": (
        'text = "scargox tez hai. scargox asaan hai. vihan scargox banata hai. "\n'
        "model = llm(text + text + text + text)\n"
        "loss = train(model, 60)\n"
        'print(loss < 1.0, llm_params(model) > 1000)\n'
        'print(len(generate(model, "scargox ")) > 10)\n',
        "true true\ntrue\n"),
    "string reassign": (
        'name = "Vihan"\nname = name + " Giri"\nprint(name)\n'
        'name = "Scargox"\nprint(name)\n',
        "Vihan Giri\nScargox\n"),
}

DEV_ERROR_CASES = {
    "release bounds check": (
        "scores = zeros(3)\nprint(scores[9])\n",
        "outside"),
    "release divide by zero": (
        "x = 10\ny = 0\nprint(x / y)\n",
        "Dividing by zero"),
    "constant index outside": (
        "scores = [10, 20, 30]\nprint(scores[5])\n",
        "outside"),
    "dev bounds check": (
        "scores = [10, 20, 30]\nprint(scores[5])\n",
        "outside"),
    "dev dyn bounds check": (
        "weights = zeros(3)\nprint(weights[9])\n",
        "outside"),
    "dev divide by zero": (
        "x = 10 / 0\nprint(x)\n",
        "Dividing by zero"),
    "dev overflow": (
        "x = 9223372036854775807\nx = x + 1\nprint(x)\n",
        "too big (overflow)"),
}

ERROR_CASES = {
    "release bounds check": (
        "scores = zeros(3)\nprint(scores[9])\n",
        "outside"),
    "release divide by zero": (
        "x = 10\ny = 0\nprint(x / y)\n",
        "Dividing by zero"),
    "constant index outside": (
        "scores = [10, 20, 30]\nprint(scores[5])\n",
        "outside"),
    "release overflow": (
        "x = 9223372036854775807\nx = x + 1\nprint(x)\n",
        "too big (overflow)"),
    "release min div -1": (
        "x = 0 - 9223372036854775807 - 1\ny = 0 - 1\nprint(x / y)\n",
        "too big (overflow)"),
    "release bad shift": (
        "x = 1\nn = 64\nprint(x << n)\n",
        "Shift by 64 is not allowed"),
    "constant bad shift": (
        "print(1 << 64)\n",
        "shift by 64 is not allowed"),
    "release float cast overflow": (
        "x = 1.0e30\nprint(x as i64)\n",
        "does not fit in a whole number"),
    "release negative float cast overflow": (
        "x = 0.0 - 1.0e30\nprint(x as i64)\n",
        "does not fit in a whole number"),
    "release nan float cast": (
        "x = 0.0 / 0.0\nprint(x as i64)\n",
        "does not fit in a whole number"),
    "negative list size": (
        "w = zeros(0 - 5)\nprint(len(w))\n",
        "List size cannot be negative"),
    "unknown variable": (
        "fn main() {\n    println(nope);\n}\n",
        "don't know the variable 'nope'",
    ),
    "syntax error": (
        "fn main() {\n    let x = ;\n}\n",
        "expected a value",
    ),
    "type mismatch": (
        "fn main() {\n    let x: i64 = \"hello\";\n    println(x);\n}\n",
        "type mismatch",
    ),
    "const assignment": (
        "const MAX = 100\nMAX = 200\n",
        "const (fixed value)",
    ),
    "missing return": (
        "fn f(x: i64) -> i64 {\n    if x > 0 { return 1; }\n}\n"
        "fn main() { println(f(1)); }\n",
        "return is missing",
    ),
    "missing closing brace": (
        "x = 10\nif x > 5 {\n    print(x)\n",
        "missing }",
    ),
    "unknown function suggestion": (
        "printt(\"hi\")\n",
        "Did you mean print",
    ),
    "change number to text": (
        "x = 10\nx = \"hello\"\n",
        "type mismatch",
    ),
    "english set missing to": (
        "set score 95\n",
        "expected the word 'to'",
    ),
    "english missing end": (
        "set score to 95\nif score is greater than 90 then\n"
        "    print \"x\"\n",
        "the word 'end' is missing",
    ),
    "english page bad part": (
        "make a page at home with banana \"x\"\n",
        "don't understand 'banana' in this page sentence",
    ),
    "missing main": (
        "fn f() -> i64 {\n    return 1;\n}\n",
        "no 'fn main()'",
    ),
}


def main():
    print(f"compiler under test: {' '.join(CMD)}")
    passed = failed = 0
    for name, expected in sorted(EXPECTED.items()):
        path = os.path.join(ROOT, "examples", name)
        r = subprocess.run([*CMD, "run", path],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout == expected:
            print(f"PASS {name}")
            passed += 1
        else:
            print(f"FAIL {name}\n  exit={r.returncode}\n  stdout={r.stdout!r}\n"
                  f"  expected={expected!r}\n  stderr={r.stderr!r}")
            failed += 1
    for name, expected in sorted(EASY_EXPECTED.items()):
        path = os.path.join(ROOT, "examples", "easy", name)
        r = subprocess.run([*CMD, "run", path],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout == expected:
            print(f"PASS easy/{name}")
            passed += 1
        else:
            print(f"FAIL easy/{name}\n  exit={r.returncode}\n"
                  f"  stdout={r.stdout!r}\n  expected={expected!r}\n"
                  f"  stderr={r.stderr!r}")
            failed += 1
    with tempfile.TemporaryDirectory() as tmp:
        for label, (src, expected) in sorted(EASY_CASES.items()):
            path = os.path.join(tmp, "easy.scargox")
            with open(path, "w") as f:
                f.write(src)
            r = subprocess.run([*CMD, "run", path],
                               capture_output=True, text=True)
            ok = r.returncode == 0 and r.stdout == expected
            print(f"{'PASS' if ok else 'FAIL'} easy case: {label}")
            passed += ok
            failed += not ok
            if not ok:
                print(f"  exit={r.returncode} stdout={r.stdout!r} "
                      f"expected={expected!r} stderr={r.stderr!r}")
        for label, (src, expected) in sorted(ENGLISH_CASES.items()):
            path = os.path.join(tmp, "english.scargox")
            with open(path, "w") as f:
                f.write(src)
            r = subprocess.run([*CMD, "run", path],
                               capture_output=True, text=True)
            ok = r.returncode == 0 and r.stdout == expected
            print(f"{'PASS' if ok else 'FAIL'} english case: {label}")
            passed += ok
            failed += not ok
            if not ok:
                print(f"  exit={r.returncode} stdout={r.stdout!r} "
                      f"expected={expected!r} stderr={r.stderr!r}")
        # English ask with stdin
        path = os.path.join(tmp, "ask_english.scargox")
        with open(path, "w") as f:
            f.write('ask name "Your name? "\nprint "Hi" and name\n')
        r = subprocess.run([*CMD, "run", path],
                           input="Vihan\n", capture_output=True, text=True)
        ok = r.returncode == 0 and r.stdout == "Your name? Hi Vihan\n"
        print(f"{'PASS' if ok else 'FAIL'} english case: ask input")
        passed += ok
        failed += not ok
        if not ok:
            print(f"  exit={r.returncode} stdout={r.stdout!r} "
                  f"stderr={r.stderr!r}")
        # ask() with stdin
        path = os.path.join(tmp, "ask.scargox")
        with open(path, "w") as f:
            f.write('name = ask("Your name? ")\nprint("Hi " + name)\n')
        r = subprocess.run([*CMD, "run", path],
                           input="Vihan\n", capture_output=True, text=True)
        ok = r.returncode == 0 and r.stdout == "Your name? Hi Vihan\n"
        print(f"{'PASS' if ok else 'FAIL'} easy case: ask input")
        passed += ok
        failed += not ok
        if not ok:
            print(f"  exit={r.returncode} stdout={r.stdout!r} "
                  f"stderr={r.stderr!r}")

        for label, (src, expected) in sorted(DYN_CASES.items()):
            path = os.path.join(tmp, "dyn.scargox")
            with open(path, "w") as f:
                f.write(src)
            r = subprocess.run([*CMD, "run", path],
                               capture_output=True, text=True)
            ok = r.returncode == 0 and r.stdout == expected
            print(f"{'PASS' if ok else 'FAIL'} dyn case: {label}")
            passed += ok
            failed += not ok
            if not ok:
                print(f"  exit={r.returncode} stdout={r.stdout!r} "
                      f"expected={expected!r} stderr={r.stderr!r}")
        for label, (src, needle) in sorted(DEV_ERROR_CASES.items()):
            path = os.path.join(tmp, "dev.scargox")
            binary = os.path.join(tmp, "devbin")
            with open(path, "w") as f:
                f.write(src)
            build = subprocess.run(
                [*CMD, "build", path, "-o", binary,
                 "--dev"], capture_output=True, text=True)
            if build.returncode != 0:
                # compile-time safety error also counts (even better)
                ok = needle in build.stderr
                detail = build.stderr
            else:
                r = subprocess.run([binary], capture_output=True,
                                   text=True)
                ok = r.returncode != 0 and needle in r.stderr
                detail = r.stderr
            print(f"{'PASS' if ok else 'FAIL'} dev safety: {label}")
            passed += ok
            failed += not ok
            if not ok:
                print(f"  {detail!r}")
        for label, (src, needle) in sorted(ERROR_CASES.items()):
            path = os.path.join(tmp, "bad.scargox")
            with open(path, "w") as f:
                f.write(src)
            r = subprocess.run([*CMD, "run", path],
                               capture_output=True, text=True)
            ok = (r.returncode != 0 and needle in r.stderr
                  and "Traceback" not in r.stderr)
            print(f"{'PASS' if ok else 'FAIL'} error case: {label}")
            passed += ok
            failed += not ok
            if not ok:
                print(f"  exit={r.returncode} stderr={r.stderr!r}")
    # args + stdin example
    path = os.path.join(ROOT, "examples", "args_input.scargox")
    r = subprocess.run([*CMD, "run", path, "--", "Vihan"],
                       input="21\n", capture_output=True, text=True)
    expected = "args count: 2\nhello, Vihan\nenter a number: double = 42\n"
    ok = r.returncode == 0 and r.stdout == expected
    print(f"{'PASS' if ok else 'FAIL'} args_input.scargox (args + stdin)")
    passed += ok
    failed += not ok
    if not ok:
        print(f"  exit={r.returncode} stdout={r.stdout!r} stderr={r.stderr!r}")
    # ---- phases 3-8: compact/ML/voice/errors/playground/game/llm/pack
    def report(label, ok, detail=""):
        nonlocal passed, failed
        print(f"{'PASS' if ok else 'FAIL'} {label}")
        if not ok and detail:
            print(f"  {detail}")
        passed += ok
        failed += not ok

    with tempfile.TemporaryDirectory() as tmp:
        def run_src(src, extra=None, env=None):
            path = os.path.join(tmp, "case.scargox")
            with open(path, "w") as f:
                f.write(src)
            return subprocess.run(
                [*CMD, "run", path] + (extra or []),
                capture_output=True, text=True, env=env, timeout=60)

        r = run_src('print(upper("hi vihan"))\nprint(count_words("ek do teen"))\n'
                    'print(replace("a-b-a", "a", "x"))\nprint(trim("  ok  "))\n'
                    'print(count("banana", "na"))\nprint(chr(65))\n')
        report("compact string builtins",
               r.stdout == "HI VIHAN\n3\nx-b-x\nok\n2\nA\n", r.stderr)
        r = run_src('s = "hello scargox world"\n'
                    'print(substr(s, 6, 7), index_of(s, "scargox"), index_of(s, "rust"))\n'
                    'print(starts_with(s, "hello"), ends_with(s, "world"))\n'
                    'print(run_cmd("true"), run_cmd("false"))\n'
                    'print(len(current_dir()) > 0, is_dir("."), file_size("nope-xyz"))\n')
        report("system/text builtins (self-hosting)",
               r.stdout == "scargox 6 -1\ntrue true\n0 1\ntrue true -1\n",
               r.stdout + r.stderr)
        r = run_src('print(process_id() > 0)\n'
                    'save("/tmp/cgx-zip-src.txt", "zip me")\n'
                    'print(pack_file("/tmp/cgx-zip-src.txt", "/tmp/cgx-zip-src.scargoxz"))\n'
                    'print(unpack_file("/tmp/cgx-zip-src.scargoxz", "/tmp/cgx-zip-out.txt"))\n'
                    'print(read("/tmp/cgx-zip-out.txt"))\n')
        report("pack/unpack/process builtins",
               r.stdout == "true\ntrue\ntrue\nzip me\n",
               r.stdout + r.stderr)
        r = run_src("a = fill32(6, 0)\na[0]=1 a[1]=2 a[2]=3 a[3]=4 a[4]=5 a[5]=6\n"
                    "b = fill32(6, 0)\nb[0]=7 b[1]=8 b[2]=9 b[3]=10 b[4]=11 b[5]=12\n"
                    "o = zeros32(4)\nmatmul(o, a, b, 2, 3, 2)\n"
                    "print(o[0], o[1], o[2], o[3])\n"
                    "s = fill32(3, 0)\ns[0]=1 s[1]=2 s[2]=3\nsoftmax(s, 1, 3)\n"
                    "print(s[0] + s[1] + s[2])\n")
        report("ml matmul+softmax", r.stdout == "58 64 139 154\n1\n", r.stderr)
        # voice dictation: transcript -> exact code -> runs
        r = subprocess.run(
            [*CMD, "voice",
             "set score to ninety five print score is and score "
             "repeat three times print hello scargox end", "--run"],
            capture_output=True, text=True)
        report("voice transcript converts and runs",
               "set score to 95" in r.stdout
               and "score is 95" in r.stdout
               and r.stdout.count("hello scargox") == 4, r.stdout + r.stderr)
        # structured error: underline + solution + JSON fix
        path = os.path.join(tmp, "err.scargox")
        with open(path, "w") as f:
            f.write("score = 95\nprint(scroe)\n")
        r = subprocess.run([*CMD, "run", path],
                           capture_output=True, text=True)
        report("error underline + solution",
               "^^^^^" in r.stderr and "Solution:" in r.stderr
               and "Did you mean 'score'" in r.stderr, r.stderr)
        r = subprocess.run([*CMD, "check", path, "--json"],
                           capture_output=True, text=True)
        import json as _json
        try:
            d = _json.loads(r.stdout)
            ok = (d["line"] == 2 and d["column"] == 7 and d["span"] == 5
                  and d["fix"]["kind"] == "rename"
                  and d["fix"]["to"] == "score")
        except Exception:
            ok = False
        report("error JSON structured", ok, r.stdout)
        # pack roundtrip + --small
        path = os.path.join(tmp, "hello.scargox")
        with open(path, "w") as f:
            f.write('print("packed hello")\n')
        r = subprocess.run([*CMD, "pack", path],
                           capture_output=True, text=True)
        packed = os.path.join(tmp, "hello.scargoxz")
        r2 = subprocess.run([*CMD, "run", packed],
                            capture_output=True, text=True)
        report("pack + run .scargoxz",
               r.returncode == 0 and r2.stdout == "packed hello\n",
               r.stdout + r2.stdout + r2.stderr)
        small_bin = os.path.join(tmp, "smallbin")
        r = subprocess.run([*CMD, "build", path, "-o",
                            small_bin, "--small"],
                           capture_output=True, text=True)
        r2 = subprocess.run([small_bin], capture_output=True, text=True) \
            if r.returncode == 0 else r
        report("--small build runs",
               r.returncode == 0 and r2.stdout == "packed hello\n",
               r.stderr)
        # game headless smoke (skip gracefully without X11 headers/lib)
        game_src = os.path.join(ROOT, "examples", "easy", "13-game.scargox")
        game_bin = os.path.join(tmp, "game")
        build = subprocess.run([*CMD, "build", game_src,
                                "-o", game_bin],
                               capture_output=True, text=True)
        if build.returncode != 0:
            print("SKIP game smoke (no X11 on this machine)")
        else:
            shot = os.path.join(tmp, "shot.ppm")
            env = dict(os.environ, SCARGOX_GAME_FRAMES="120",
                       SCARGOX_GAME_SHOT=shot)
            r = subprocess.run([game_bin], capture_output=True, text=True,
                               env=env, timeout=60)
            report("game headless 120 frames + screenshot",
                   r.returncode == 0 and "score" in r.stdout
                   and os.path.getsize(shot) > 10000,
                   r.stdout + r.stderr)
        # tiny LLM smoke: few steps, loss printed and finite
        llm_src = os.path.join(ROOT, "examples", "llm", "tiny-llm.scargox")
        r = subprocess.run([*CMD, "run", llm_src, "--", "5"],
                           capture_output=True, text=True, timeout=120)
        report("tiny llm smoke (5 steps)",
               r.returncode == 0 and "step 1 loss" in r.stdout
               and "sample AFTER" in r.stdout, r.stdout + r.stderr)
        # playground server smoke: page + run + error + voice endpoints
        sock = socket.socket(); sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]; sock.close()
        server = subprocess.Popen(
            [*CMD, "playground", str(port)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            import urllib.request as _url
            deadline = time.time() + 10
            page = ""
            while time.time() < deadline:
                try:
                    page = _url.urlopen(
                        f"http://127.0.0.1:{port}/", timeout=2).read().decode()
                    break
                except OSError:
                    time.sleep(0.1)
            def post(route, payload):
                req = _url.Request(
                    f"http://127.0.0.1:{port}{route}",
                    data=_json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"})
                return _json.loads(_url.urlopen(req, timeout=30).read())
            run_d = post("/run", {"code": "set score to 95\nprint score"})
            err_d = post("/run", {"code": "score = 95\nprint(scroe)"})
            voice_d = post("/voice", {"text": "set score to ninety five"})
            report("playground page+run+error+voice",
                   "Scargox" in page and "Playground" in page
                   and run_d.get("output") == "95\n"
                   and err_d.get("line") == 2
                   and err_d.get("fix", {}).get("to") == "score"
                   and "set score to 95" in voice_d.get("code", ""),
                   f"{run_d} {err_d} {voice_d}")
        except Exception as exc:
            report("playground page+run+error+voice", False, str(exc))
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()

    # website examples: build, start on a free port, curl every route
    def check_website(src_name, checks):
        with tempfile.TemporaryDirectory() as tmp:
            binary = os.path.join(tmp, "website")
            src = os.path.join(ROOT, "examples", src_name) \
                if "/" in src_name or src_name == "two-line-website.scargox" \
                else os.path.join(ROOT, "examples", "easy", src_name)
            build = subprocess.run(
                [*CMD, "build", src, "-o", binary],
                capture_output=True, text=True)
            if build.returncode != 0:
                return False, f"build failed: {build.stderr!r}"
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            sock.close()
            env = dict(os.environ, SCARGOX_PORT=str(port))
            server = subprocess.Popen([binary], env=env,
                                      stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True)
            try:
                deadline = time.time() + 5
                while True:
                    try:
                        with socket.create_connection(("127.0.0.1", port),
                                                      timeout=0.2):
                            break
                    except OSError:
                        if time.time() > deadline:
                            return False, "server did not start"
                        time.sleep(0.05)

                def curl(path, data=None):
                    cmd = ["curl", "-s", "-i"]
                    if data is not None:
                        cmd += ["-X", "POST", "-d", data]
                    cmd.append(f"http://127.0.0.1:{port}{path}")
                    r = subprocess.run(cmd, capture_output=True, text=True,
                                       timeout=5)
                    return r.stdout

                failures = []
                for path, data, want_status, want_body in checks:
                    out = curl(path, data)
                    if want_status not in out or want_body not in out:
                        failures.append(f"{path}: {out!r}")
                return not failures, "; ".join(failures)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()

    for src_name, checks in [
        ("09-website.scargox", [
            ("/", None, "200 OK", "Hello from Scargox"),
            ("/about", None, "200 OK", "About"),
            ("/hello?name=Vihan", None, "200 OK", "Hello, Vihan!"),
            ("/hello", None, "200 OK", "Hello, friend!"),
            ("/hello", "name=Aman+Riya", "200 OK", "Hello, Aman Riya!"),
            ("/api", None, "application/json",
             '{"ok": true, "language": "Scargox"}'),
            ("/nope", None, "404 Not Found", "404 - Page not found"),
        ]),
        ("12-beautiful-website.scargox", [
            ("/", None, "200 OK", "Hello from Scargox"),
            ("/", None, "200 OK", "radial-gradient"),
            ("/", None, "200 OK", ">Scargox</a>"),
            ("/", None, "200 OK", "<nav>"),
            ("/about", None, "200 OK", "About me"),
            ("/hello?name=Vihan", None, "200 OK", "Hello, Vihan!"),
            ("/status", None, "application/json", '{"message": "ok"}'),
        ]),
        ("11-english-website.scargox", [
            ("/", None, "200 OK", "Hello from Scargox"),
            ("/", None, "200 OK", "Welcome to my website"),
            ("/about", None, "200 OK", "About me"),
            ("/hello?name=Vihan", None, "200 OK", "Hello, Vihan!"),
            ("/hello", None, "200 OK", "Hello, friend!"),
            ("/nope", None, "404 Not Found", "404"),
        ]),
        ("two-line-website.scargox", [
            ("/", None, "200 OK", "Code without limits"),
            ("/", None, "200 OK", "Hello, friend."),
            ("/", None, "200 OK", ">Scargox</a>"),
            ("/?name=Vihan", None, "200 OK", "Hello, Vihan."),
            ("/features", None, "200 OK", "Simple by design"),
            ("/features", None, "200 OK", "two lines"),
            ("/about", None, "200 OK", "About Scargox"),
            ("/contact", None, "200 OK", "Send message"),
            ("/thanks?name=Vihan", None, "200 OK", "Thank you, Vihan."),
            ("/docs", None, "200 OK", "GET /api/info"),
            ("/api-docs", None, "200 OK", "GET /api/info"),
            ("/api", None, "application/json", '"ok": true'),
            ("/api/info", None, "application/json", '"name": "Scargox"'),
            ("/api/features", None, "application/json",
             "Simple by design"),
            ("/api/status", None, "application/json", '"online"'),
            ("/nope", None, "404 Not Found", "wandered off"),
        ]),
        ("14-english-website-generator.scargox", [
            ("/", None, "200 OK", "Fresh bread"),
            ("/", None, "200 OK", "Sourdough"),
            ("/", None, "200 OK", "#fbfbfc"),
            ("/", None, "200 OK", ">Test Bakery</a>"),
            ("/about", None, "200 OK", "Our custom story"),
            ("/special", None, "200 OK", "Today's special"),
            ("/api", None, "application/json", '"Test Bakery"'),
            ("/thanks?name=Vihan", None, "200 OK", "Thank you, Vihan."),
        ]),
    ]:
        try:
            ok, detail = check_website(src_name, checks)
        except Exception as exc:
            ok, detail = False, str(exc)
        print(f"{'PASS' if ok else 'FAIL'} easy/{src_name} (curl routes)")
        if not ok:
            print(f"  {detail}")
        passed += ok
        failed += not ok
    print(f"\n{passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
