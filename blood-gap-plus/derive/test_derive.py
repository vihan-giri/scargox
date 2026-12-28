#!/usr/bin/env python3
"""Proof: @derive generates Scargox that the real compiler runs —
JSON round-trip with escaping, eq/show, CLI args, real SQLite row,
real HTTP responses from generated routes."""
import json, pathlib, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import scargox_derive as derive

HERE = pathlib.Path(__file__).parent
ROOT = derive.ROOT
fails = []
def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra else ""))
    if not cond: fails.append(name)

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    built = td / "derived.scargox"
    built.write_text(derive.generate((HERE / "example.scargox").read_text()))
    r = subprocess.run([str(ROOT/"scargox"), "run", str(built), "--",
                        "--name", "Ada", "--score", "42",
                        "--ratio", "2.5", "--active", "true"],
                       capture_output=True, text=True, cwd=td, timeout=60)
    lines = r.stdout.splitlines()
    check("example runs", r.returncode == 0, r.stdout + r.stderr)
    if lines:
        obj = json.loads(lines[0])
        check("to_json is valid JSON with escaped name",
              obj == {"name": 'Ada "A" \\ test', "score": 42,
                      "ratio": 1.5, "active": True}, lines[0])
    check("from_json round-trip + eq + show",
          any("roundtrip eq: true" in l for l in lines)
          and any(l.startswith("User(name=Ada") for l in lines), r.stdout)
    check("cli derive parses --field value args",
          any("from cli: User(name=Ada, score=42, ratio=2.5, active=true)" in l
              for l in lines), r.stdout)
    check("sql derive executed against real SQLite",
          any(l.startswith("db row:") and "|42|1.5|1" in l for l in lines)
          and (td / "derive_example.db").exists(), r.stdout)

    # selective derive + a different record shape
    src = ('// @derive(Product, json, show)\n'
           'record Product { title: str, price: f64, stock }\n'
           'p = Product("O\'Neil widget", 9.5, 7)\n'
           'print(product_to_json(p))\nprint(product_show(p))\n')
    built2 = td / "product.scargox"
    gen = derive.generate(src); built2.write_text(gen)
    check("selective derive: only requested kinds generated",
          "product_to_json" in gen and "product_from_args" not in gen
          and "product_insert_sql" not in gen)
    r = subprocess.run([str(ROOT/"scargox"), "run", str(built2)],
                       capture_output=True, text=True, cwd=td, timeout=60)
    check("second record shape compiles+runs",
          r.returncode == 0 and json.loads(r.stdout.splitlines()[0]) ==
          {"title": "O'Neil widget", "price": 9.5, "stock": 7}, r.stdout + r.stderr)

    for name, src in [
            ("unknown field type rejected", "record X { a: widget }\n"),
            ("unknown derive kind rejected", "// @derive(X, magic)\nrecord X { a }\n"),
            ("derive of missing record rejected", "// @derive(Y, json)\nrecord X { a }\n"),
            ("no records rejected", "print(1)\n")]:
        try:
            derive.generate(src); check(name, False)
        except ValueError:
            check(name, True)

    # HTTP: generated routes served by the real Scargox web server
    src = ('record User { name: str, score }\n'
           'user_register_routes(User("Ada", 42))\nstart(18099)\n')
    built3 = td / "web.scargox"; built3.write_text(derive.generate(src))
    proc = subprocess.Popen([str(ROOT/"scargox"), "run", str(built3)],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, cwd=td)
    try:
        body = schema = None
        for _ in range(50):
            try:
                body = urllib.request.urlopen(
                    "http://127.0.0.1:18099/api/users", timeout=2).read().decode()
                schema = urllib.request.urlopen(
                    "http://127.0.0.1:18099/api/users/schema", timeout=2).read().decode()
                break
            except OSError:
                time.sleep(0.2)
        check("http derive: GET /api/users returns sample JSON",
              body is not None and json.loads(body) == {"name": "Ada", "score": 42},
              str(body))
        check("http derive: GET /api/users/schema returns field types",
              schema is not None and json.loads(schema) == {"name": "str", "score": "i64"},
              str(schema))
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()

print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
