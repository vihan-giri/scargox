#!/usr/bin/env python3
"""Multi-language benchmark, same machine, interleaved medians.
Languages: Cargox, C, C++, Rust, Go, Zig, Node, Bun, Python(smaller).
Workloads: fib38+300M xorshift, string doubling to 128MB, hello
startup, cold edit compile, no-op rebuild, binary size, peak RAM,
source lines/chars. Rattle/Java/C# NOT run (see MULTILANG.md).
"""
import os, statistics, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ML = os.path.join(ROOT, "benchmarks", "multilang")
BIN = "/tmp/mlbin"; os.makedirs(BIN, exist_ok=True)
env = dict(os.environ)
env["PATH"] = (os.path.expanduser("~/workspace/tools/rust/cargo/bin") + ":"
               + os.path.expanduser("~/workspace/tools/go-zig-dl/go/bin") + ":"
               + os.path.expanduser("~/workspace/tools/go-zig-dl/zig-x86_64-linux-0.15.1")
               + ":" + env["PATH"])
env.setdefault("RUSTUP_HOME", os.path.expanduser("~/workspace/tools/rust/rustup"))
env.setdefault("CARGO_HOME", os.path.expanduser("~/workspace/tools/rust/cargo"))
env["GOCACHE"] = "/tmp/gocache"; env["GOPATH"] = "/tmp/gopath"
env["GOFLAGS"] = "-mod=mod"; env["CGO_ENABLED"] = "0"

def run(cmd, e=None):
    t = time.perf_counter()
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                       env=e or env, cwd=ML)
    return (time.perf_counter() - t) * 1000, r

def interleave(jobs, rounds):
    s = {n: [] for n in jobs}; out = {}
    for _ in range(rounds):
        for n, fn in jobs.items():
            ms, o = fn(); s[n].append(ms); out[n] = o
    return {n: round(statistics.median(v), 1) for n, v in s.items()}, out

def timed(cmd, e=None):
    def fn():
        ms, r = run(cmd, e); assert r.returncode == 0, (cmd, r.stderr[-500:])
        return ms, r.stdout.strip()
    return fn

BUILD = {
    "cargox": ("./../../cargox build {f}.cargox -o " + BIN + "/{f}_cargox",
               dict(env, CARGOX_NO_CACHE="1")),
    "c": ("gcc -O3 -march=native {f}.c -o " + BIN + "/{f}_c", env),
    "cpp": ("g++ -O3 -march=native {f}.cpp -o " + BIN + "/{f}_cpp", env),
    "rust": ("rustc -O -C target-cpu=native {f}.rs -o " + BIN + "/{f}_rust", env),
    "go": ("go build -o " + BIN + "/{f}_go {f}.go", env),
    "zig": ("zig build-exe -O ReleaseFast -femit-bin=" + BIN + "/{f}_zig {f}.zig", env),
}
for prog in ("bench", "string", "hello"):
    for lang, (cmd, e) in BUILD.items():
        ms, r = run(cmd.format(f=prog), e)
        assert r.returncode == 0, (prog, lang, r.stderr[-800:])
print("all built")

native = ["cargox", "c", "cpp", "rust", "go", "zig"]
jobs = {l: timed(f"{BIN}/bench_{l}") for l in native}
jobs["node"] = timed("node bench.js"); jobs["bun"] = timed("bun bench.js")
res, out = interleave(jobs, 5)
print("RUNTIME fib38+300M ms:", res)
print(" outputs native equal:", len({out[l] for l in native}) == 1,
      "| node/bun (32-bit adapted):", out["node"] == out["bun"])
ms, r = run("python3 bench.py")
print(f" python SMALLER fib30+20M: {ms:.0f} ms (not comparable)")

jobs = {l: timed(f"{BIN}/string_{l}") for l in native}
jobs["node"] = timed("node string.js"); jobs["bun"] = timed("bun string.js")
jobs["python"] = timed("python3 string_py.py")
res, out = interleave(jobs, 5)
print("STRING doubling 128MB ms:", res, "| outputs:", set(out.values()))

jobs = {l: timed(f"{BIN}/hello_{l}") for l in native}
jobs["node"] = timed("node hello.js"); jobs["bun"] = timed("bun hello.js")
jobs["python"] = timed("python3 hello.py")
res, _ = interleave(jobs, 15)
print("STARTUP hello ms:", res)

# cold edit compile of hello (unique comment each round, warm tool caches)
counter = [0]
def cold(lang):
    ext = {"cargox": "cargox", "c": "c", "cpp": "cpp", "rust": "rs",
           "go": "go", "zig": "zig"}[lang]
    src = open(os.path.join(ML, f"hello.{ext}")).read()
    def fn():
        counter[0] += 1
        cmt = f"// edit {counter[0]} {time.time_ns()}\n"
        if lang == "go":  # package clause must stay first-ish; comment ok before
            body = cmt + src
        else:
            body = cmt + src
        p = f"/tmp/ml_hello.{ext}"; open(p, "w").write(body)
        cmd, e = BUILD[lang]
        cmd = cmd.format(f="hello").replace(f"hello.{ext}", p)
        if lang == "cargox":
            cmd = f"./../../cargox build {p} -o {BIN}/hello_cargox"
        ms, r = run(cmd, e); assert r.returncode == 0, (lang, r.stderr[-500:])
        return ms, ""
    return fn
res, _ = interleave({l: cold(l) for l in native}, 7)
print("COLD EDIT compile hello ms:", res)

# no-op rebuild (unchanged hello source)
jobs = {}
for l in native:
    cmd, e = BUILD[l]
    jobs[l] = timed(cmd.format(f="hello"),
                    env if l != "cargox" else env)  # cargox cache on
res, _ = interleave(jobs, 7)
print("NO-OP rebuild hello ms (tool caches warm):", res)

print("SIZE hello bytes:", {l: os.path.getsize(f"{BIN}/hello_{l}")
                            for l in native})
for l in native:  # stripped size where strip applies
    subprocess.run(f"cp {BIN}/hello_{l} {BIN}/hello_{l}_s && strip {BIN}/hello_{l}_s",
                   shell=True)
print("SIZE hello stripped bytes:",
      {l: os.path.getsize(f"{BIN}/hello_{l}_s") for l in native})

# peak RAM of runtime bench, one fresh wrapper process per language
wrapper = ("import subprocess,resource,sys;"
           "subprocess.run(sys.argv[1:],stdout=subprocess.DEVNULL);"
           "print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//1024)")
ram = {}
for l in native:
    _, r = run(f"python3 -c '{wrapper}' {BIN}/bench_{l}")
    ram[l] = int(r.stdout.strip())
for name, cmd in [("node", "node bench.js"), ("python-small", "python3 bench.py")]:
    _, r = run(f"python3 -c '{wrapper}' {cmd}")
    ram[name] = int(r.stdout.strip())
print("PEAK RAM runtime bench MB:", ram)

for prog in ("bench", "string", "hello"):
    counts = {}
    for lang, ext in [("cargox", "cargox"), ("c", "c"), ("cpp", "cpp"),
                      ("rust", "rs"), ("go", "go"), ("zig", "zig"),
                      ("js", "js"), ("python", "py")]:
        p = os.path.join(ML, f"{prog}.{ext}")
        if os.path.exists(p):
            txt = open(p).read()
            lines = [x for x in txt.splitlines()
                     if x.strip() and not x.strip().startswith("//")
                     and not x.strip().startswith("#")]
            counts[lang] = (len(lines), len(txt))
    print(f"SOURCE {prog} (code lines, chars):", counts)
