#!/usr/bin/env python3
"""Security tests: attack the Scargox web server + compiler on purpose.
Every attack must get a clean refusal, never a crash/garbage/leak.

Compiler under test: the ./scargox launcher by default (which
defaults to the self-hosted stage3/native path), so this gate
runs with scargox.py absent. Overrides, in order:
  SCARGOX_COMPILER=X    use X (a .py path runs via this Python)
  SCARGOX_TEST_PYTHON=1 old mode: scargox.py builds the site and
                       answers the compiler attacks, for
                       Python-vs-selfhosted parity proof
                       before scargox.py is deleted
"""
import os, socket, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY_PATH = os.path.join(ROOT, "scargox.py")
_use_py = os.environ.get("SCARGOX_TEST_PYTHON", "").strip().lower() \
    not in ("", "0", "false", "no")
if os.environ.get("SCARGOX_COMPILER"):
    _compiler = os.environ["SCARGOX_COMPILER"]
elif _use_py:
    if not os.path.exists(PY_PATH):
        print("FAIL: SCARGOX_TEST_PYTHON=1 needs scargox.py, but "
              f"{PY_PATH} is absent. Unset it to test the "
              "./scargox launcher (the default).")
        sys.exit(2)
    _compiler = PY_PATH
else:
    _compiler = os.path.join(ROOT, "scargox")
CMD = [sys.executable, _compiler] if _compiler.endswith(".py") \
    else [_compiler]
print(f"compiler under test: {' '.join(CMD)}")
passed = failed = 0

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1; print(f"PASS {name}")
    else:
        failed += 1; print(f"FAIL {name} {detail}")

def raw(req, timeout=6):
    s = socket.create_connection(("127.0.0.1", 18099), timeout=timeout)
    s.sendall(req)
    s.settimeout(timeout)
    data = b""
    try:
        while b"\r\n\r\n" not in data or len(data) < 200:
            d = s.recv(65536)
            if not d: break
            data += d
            if len(data) > 200000: break
    except socket.timeout:
        pass
    s.close()
    return data.decode(errors="replace")

with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "public"))
    open(os.path.join(tmp, "public", "ok.txt"), "w").write("public-ok")
    open(os.path.join(tmp, "secret.txt"), "w").write("TOP-SECRET")
    src = os.path.join(tmp, "site.scargox")
    open(src, "w").write(
        'website("SecTest", "security")\n'
        'static_files("public")\n'
        'page("/hello", "<h1>Hello {name|friend}</h1>")\n'
        'store("/thanks", "leads.txt", "<h1>Thanks {name}</h1>")\n'
        'start(18099)\n')
    binp = os.path.join(tmp, "site")
    env = dict(os.environ, SCARGOX_NO_CACHE="1")
    r = subprocess.run([*CMD, "build", src,
                        "-o", binp], capture_output=True, text=True,
                       env=env, cwd=tmp)
    assert r.returncode == 0, r.stderr
    srv = subprocess.Popen(
        [binp], cwd=tmp, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=dict(os.environ, SCARGOX_STORE_MAX_BYTES="160"))
    time.sleep(0.8)
    try:
        check("normal page", "200 OK" in raw(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"))
        check("static ok", "public-ok" in raw(
            b"GET /static/ok.txt HTTP/1.1\r\nHost: x\r\n\r\n"))
        for name, path in [
                ("traversal ../", "/static/../secret.txt"),
                ("traversal encoded", "/static/%2e%2e/secret.txt"),
                ("traversal deep", "/static/../../etc/passwd"),
                ("absolute path", "/static//etc/passwd")]:
            resp = raw(f"GET {path} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            check(name, "TOP-SECRET" not in resp and "root:" not in resp,
                  resp[:120])
        resp = raw(b"DELETE / HTTP/1.1\r\nHost: x\r\n\r\n")
        check("bad method 405", "405" in resp, resp[:80])
        resp = raw(b"POST /hello HTTP/1.1\r\nHost: x\r\n"
                   b"Content-Length: 5000000\r\n\r\nname=x")
        check("huge body 413", "413" in resp, resp[:80])
        resp = raw(b"GET /hello?name=<script>alert(1)</script> HTTP/1.1\r\n"
                   b"Host: x\r\n\r\n")
        check("xss escaped", "<script>alert" not in resp
              and "&lt;script&gt;" in resp, resp[:200])
        resp = raw(b"GET /hello?name=x%0d%0aSet-Cookie:%20evil HTTP/1.1\r\n"
                   b"Host: x\r\n\r\n")
        check("header injection blocked",
              "\r\nSet-Cookie: evil" not in resp, resp[:200])
        # slow-loris: trickle one byte, server must time out ~5s and
        # other visitors must still be served meanwhile
        slow = socket.create_connection(("127.0.0.1", 18099), timeout=10)
        slow.sendall(b"G")
        t = time.time()
        resp = raw(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        check("slow client does not block others",
              "200 OK" in resp and time.time() - t < 3)
        slow.settimeout(10)
        try:
            got = slow.recv(1024)
            closed = got == b""
        except (socket.timeout, ConnectionResetError):
            closed = True
        check("slow client timed out by server",
              closed and time.time() - t < 9, f"{time.time()-t:.1f}s")
        slow.close()
        # store(): GET/HEAD must not write (crawler/CSRF img),
        # POST fields are escaped (no forged TSV records), and
        # the file cap stops disk-fill with 507.
        leads = os.path.join(tmp, "leads.txt")
        resp = raw(b"GET /thanks?name=Query HTTP/1.1\r\n"
                   b"Host: x\r\n\r\n")
        check("store GET 405, no write",
              "405" in resp and not os.path.exists(leads),
              resp[:120])
        body = b"name=Eve&message=a%09b%0aforged%3D1"
        resp = raw(b"POST /thanks HTTP/1.1\r\nHost: x\r\n"
                   b"Content-Length: " +
                   str(len(body)).encode() + b"\r\n\r\n" + body)
        stored = open(leads).read() if os.path.exists(leads) else ""
        check("store POST escapes tab/newline injection",
              "200" in resp and
              stored == "name=Eve\tmessage=a\\tb\\nforged=1\t\n",
              f"resp={resp[:80]!r} stored={stored!r}")
        body = b"name=" + b"x" * 200
        resp = raw(b"POST /thanks HTTP/1.1\r\nHost: x\r\n"
                   b"Content-Length: " +
                   str(len(body)).encode() + b"\r\n\r\n" + body)
        check("store disk-fill cap 507, no append",
              "507" in resp and open(leads).read() == stored,
              resp[:120])
        check("server alive after attacks",
              "200 OK" in raw(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"))
    finally:
        srv.terminate()

# store() CSRF + per-IP rate limit: a cross-site browser POST
# must not write, same-origin and header-less (curl/API)
# posts still work, and the (test-lowered) limit answers 429
# without touching normal pages.
with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "site.scargox")
    open(src, "w").write(
        'website("SecTest2", "csrf")\n'
        'store("/thanks", "leads.txt", "<h1>Thanks {name}</h1>")\n'
        'start(18099)\n')
    binp = os.path.join(tmp, "site")
    env = dict(os.environ, SCARGOX_NO_CACHE="1")
    r = subprocess.run([*CMD, "build", src, "-o", binp],
                       capture_output=True, text=True,
                       env=env, cwd=tmp)
    assert r.returncode == 0, r.stderr
    srv = subprocess.Popen(
        [binp], cwd=tmp, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=dict(os.environ, SCARGOX_STORE_RATE_PER_MIN="3"))
    time.sleep(0.8)
    leads = os.path.join(tmp, "leads.txt")
    def post(extra=b"", body=b"name=A"):
        return raw(b"POST /thanks HTTP/1.1\r\n" + extra +
                   b"Content-Length: " +
                   str(len(body)).encode() + b"\r\n\r\n" + body)
    try:
        resp = post(b"Host: victim.example\r\n"
                    b"Origin: https://evil.example\r\n")
        check("store cross-origin POST 403, no write",
              "403" in resp and not os.path.exists(leads),
              resp[:120])
        resp = post(b"Host: 127.0.0.1:18099\r\n"
                    b"Sec-Fetch-Site: cross-site\r\n")
        check("store Sec-Fetch-Site cross-site 403, no write",
              "403" in resp and not os.path.exists(leads),
              resp[:120])
        resp = post(b"Host: 127.0.0.1:18099\r\n"
                    b"Origin: http://127.0.0.1:18099\r\n")
        check("store same-origin POST 200, writes",
              "200" in resp and os.path.exists(leads),
              resp[:120])
        resp = post(b"Host: x\r\n")
        check("store header-less POST still works",
              "200" in resp, resp[:120])
        resp = post(b"Host: 127.0.0.1:18099\r\n"
                    b"Origin: http://127.0.0.1:18099\r\n")
        check("store third POST within limit 200",
              "200" in resp, resp[:120])
        before = open(leads).read()
        resp = post(b"Host: 127.0.0.1:18099\r\n"
                    b"Origin: http://127.0.0.1:18099\r\n")
        check("store rate limit 429 + Retry-After, no write",
              "429" in resp and "Retry-After:" in resp
              and open(leads).read() == before, resp[:160])
        check("pages unaffected by store rate limit",
              "200 OK" in raw(b"GET / HTTP/1.1\r\n"
                              b"Host: x\r\n\r\n"))
    finally:
        srv.terminate()

# https_get/http_get SSRF guard: loopback, localhost, cloud
# metadata, private and integer-form addresses are refused
# by default; the env allowlist opts one host back in.
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
class _Secret(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"LOCAL-SECRET"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args):
        pass
_secret_srv = HTTPServer(("127.0.0.1", 18098), _Secret)
threading.Thread(target=_secret_srv.serve_forever,
                 daemon=True).start()
with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "fetch.scargox")
    open(src, "w").write(
        'print("[" + http_get("http://127.0.0.1:18098/") + "]")\n'
        'print("[" + http_get("http://localhost:18098/") + "]")\n'
        'print("[" + http_get('
        '"http://169.254.169.254/latest/meta-data/") + "]")\n'
        'print("[" + http_get("http://10.0.0.1/") + "]")\n'
        'print("[" + http_get("http://2130706433:18098/") + "]")\n')
    binp = os.path.join(tmp, "fetch")
    env = dict(os.environ, SCARGOX_NO_CACHE="1")
    r = subprocess.run([*CMD, "build", src, "-o", binp],
                       capture_output=True, text=True,
                       env=env, cwd=tmp)
    assert r.returncode == 0, r.stderr
    clean = {k: v for k, v in os.environ.items()
             if "proxy" not in k.lower()
             and not k.startswith("SCARGOX_ALLOW_PRIVATE")}
    t = time.time()
    r = subprocess.run([binp], capture_output=True, text=True,
                       env=clean, timeout=25)
    check("https_get SSRF: private/loopback/metadata blocked",
          "LOCAL-SECRET" not in r.stdout
          and r.stdout.count("[]") == 5
          and time.time() - t < 10,
          f"out={r.stdout!r} {time.time()-t:.1f}s")
    r = subprocess.run(
        [binp], capture_output=True, text=True, timeout=25,
        env=dict(clean, SCARGOX_ALLOW_PRIVATE_HOSTS="127.0.0.1"))
    check("https_get SSRF allowlist opts one host in only",
          r.stdout.count("LOCAL-SECRET") == 1, repr(r.stdout))
    r = subprocess.run(
        [binp], capture_output=True, text=True, timeout=25,
        env=dict(clean, SCARGOX_ALLOW_PRIVATE_URLS="1"))
    check("https_get SSRF blanket opt-in reaches localhost",
          r.stdout.count("LOCAL-SECRET") >= 2, repr(r.stdout))
_secret_srv.shutdown()

# compiler-side attacks
cases = {
    "const div zero": ('print(10 / 0)\n', "Dividing by zero"),
    "const overflow": ('print(9223372036854775807 + 1)\n', "too big"),
    "runtime overflow": ('x = 9223372036854775807\nx = x + 1\nprint(x)\n',
                         "too big (overflow)"),
    "bounds": ('w = zeros(3)\nprint(w[99])\n', "outside"),
    "bad shift": ('x = 1\nn = 99\nprint(x << n)\n', "not allowed"),
    "undefined var": ('print(nope)\n', "don't know"),
    "type error": ('x = 10\nx = "hello"\n', "type mismatch"),
    # pointer-type confusion must be a friendly compile
    # error, never a segfault / pointer-as-number garbage
    "record as dict": ('record Point { x, y }\np = Point(3, 4)\n'
                       'print(get_num(p, "a"))\n',
                       "does not fit here"),
    "dict as float": ('d = dict()\nlet x: f64 = d\nprint(x)\n',
                      "does not fit here"),
    "dyn as dict": ('record Holder { v: dict }\nw = zeros32(4)\n'
                    'h = Holder(w)\nprint(h.v)\n',
                    "type mismatch in field"),
}
# runtime OOB must clamp/return 0, never segfault or leak
ok_cases = {
    "byte_at far oob": ('s = "hi"\ni = parse_int(arg(1))\n'
                        'print(byte_at(s, i))\n', ["100000000"], "0\n"),
    "slice far oob": ('s = "hi"\nn = parse_int(arg(1))\n'
                      'print(len(slice(s, 0, n)))\n',
                      ["100000000"], "2\n"),
}
with tempfile.TemporaryDirectory() as tmp:
    for name, (code, want) in cases.items():
        p = os.path.join(tmp, "a.scargox"); open(p, "w").write(code)
        r = subprocess.run([*CMD, "run", p],
                           capture_output=True, text=True,
                           env=dict(os.environ, SCARGOX_NO_CACHE="1"))
        check(f"compiler: {name}",
              r.returncode != 0 and want in (r.stdout + r.stderr),
              (r.stdout + r.stderr)[:160])

with tempfile.TemporaryDirectory() as tmp:
    for name, (code, args, want) in ok_cases.items():
        p = os.path.join(tmp, "a.scargox"); open(p, "w").write(code)
        r = subprocess.run([*CMD, "run", p, *args],
                           capture_output=True, text=True,
                           env=dict(os.environ, SCARGOX_NO_CACHE="1"))
        check(f"compiler: {name}",
              r.returncode == 0 and r.stdout == want,
              f"rc={r.returncode} out={r.stdout!r} err={r.stderr[:160]!r}")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
