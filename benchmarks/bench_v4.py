#!/usr/bin/env python3
"""V4 stuck-point benchmarks: interleaved medians, same session.
Cold compile (cache-miss edit), runtime, Adam tensor, string, sizes.
Rust from ~/workspace/tools/rust if rustc not on PATH.
Rattle is NOT run (cannot bootstrap on this VM; see RATTLE-COMPARISON.md).
"""
import os, statistics, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUST_BIN = os.path.expanduser("~/workspace/tools/rust/cargo/bin")
env = dict(os.environ)
if os.path.exists(os.path.join(RUST_BIN, "rustc")):
    env["PATH"] = RUST_BIN + ":" + env["PATH"]
    env.setdefault("RUSTUP_HOME", os.path.expanduser("~/workspace/tools/rust/rustup"))
    env.setdefault("CARGO_HOME", os.path.expanduser("~/workspace/tools/rust/cargo"))

def run(cmd, e=None):
    t = time.perf_counter()
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                       env=e or env, cwd=ROOT)
    return (time.perf_counter() - t) * 1000, r

def interleave(jobs, rounds):
    """jobs: name -> callable returning ms. Round-robin, median."""
    samples = {n: [] for n in jobs}
    for _ in range(rounds):
        for n, fn in jobs.items():
            samples[n].append(fn())
    return {n: round(statistics.median(v), 1) for n, v in samples.items()}

# ---- cold compile: every build is a real edit (unique comment) ----
counter = [0]
def cargox_cold():
    counter[0] += 1
    with open("/tmp/v4_hello.cargox", "w") as f:
        f.write(f'// edit {counter[0]} {time.time_ns()}\nprint("hello")\n')
    ms, r = run("./cargox build /tmp/v4_hello.cargox -o /tmp/v4_hello_cgx")
    assert r.returncode == 0, r.stderr
    return ms
def rust_cold(opt):
    def fn():
        counter[0] += 1
        with open("/tmp/v4_hello.rs", "w") as f:
            f.write(f'// edit {counter[0]}\nfn main(){{println!("hello");}}\n')
        ms, r = run(f"rustc {opt} /tmp/v4_hello.rs -o /tmp/v4_hello_rs")
        assert r.returncode == 0, r.stderr
        return ms
    return fn
print("cold compile hello (cache-miss edit, median ms):",
      interleave({"cargox": cargox_cold, "rustc -O": rust_cold("-O"),
                  "rustc debug": rust_cold("")}, 11))

# no-op rebuild (unchanged source, cached)
print("no-op rebuild cargox (median ms):",
      interleave({"cargox": lambda: run(
          "./cargox build /tmp/v4_hello.cargox -o /tmp/v4_hello_cgx")[0]}, 11))

# ---- runtime fib38 + 300M loop ----
run("./cargox build benchmarks/bench.cargox -o /tmp/v4_bench_cgx",
    dict(env, CARGOX_NO_CACHE="1"))
run("rustc -O -C target-cpu=native benchmarks/bench.rs -o /tmp/v4_bench_rs")
outs = {}
def timed_bin(name, path):
    def fn():
        ms, r = run(path); outs[name] = r.stdout; return ms
    return fn
print("runtime fib38+300M (median ms):",
      interleave({"cargox": timed_bin("cargox", "/tmp/v4_bench_cgx"),
                  "rust": timed_bin("rust", "/tmp/v4_bench_rs")}, 5),
      "outputs equal:", outs["cargox"] == outs["rust"])

# ---- Adam tensor 5M f32 x4 arrays, 10 steps (RAM-safe size) ----
with open("/tmp/v4_adam.cargox", "w") as f:
    f.write("""w = fill32(5000000, 0.5)
g = fill32(5000000, 0.01)
m = zeros32(5000000)
v = zeros32(5000000)
for step in 1 to 10 { adam(w, g, m, v, 0.001, step) }
print(w[0])
print(w[4999999])
""")
with open("/tmp/v4_adam.rs", "w") as f:
    f.write("""fn main(){
 let n=5_000_000usize;
 let mut w=vec![0.5f32;n]; let g=vec![0.01f32;n];
 let mut m=vec![0.0f32;n]; let mut v=vec![0.0f32;n];
 for step in 1..=10 {
  let bc1=1.0-0.9f64.powi(step); let bc2=1.0-0.999f64.powi(step);
  for i in 0..n { let gi=g[i] as f64;
   m[i]=(0.9*m[i] as f64+0.1*gi) as f32;
   v[i]=(0.999*v[i] as f64+0.001*gi*gi) as f32;
   let mh=m[i] as f64/bc1; let vh=v[i] as f64/bc2;
   w[i]=(w[i] as f64-0.001*mh/(vh.sqrt()+1e-8)) as f32; } }
 println!("{}",w[0]); println!("{}",w[n-1]); }
""")
run("./cargox build /tmp/v4_adam.cargox -o /tmp/v4_adam_new",
    dict(env, CARGOX_NO_CACHE="1"))
run("python3 /tmp/cargox.py.bak-v3 build /tmp/v4_adam.cargox -o /tmp/v4_adam_old",
    dict(env, CARGOX_NO_CACHE="1"))
run("rustc -O -C target-cpu=native /tmp/v4_adam.rs -o /tmp/v4_adam_rs")
print("adam 5M f32 x4, 10 steps incl. alloc (median ms):",
      interleave({"cargox-new": timed_bin("n", "/tmp/v4_adam_new"),
                  "cargox-old": timed_bin("o", "/tmp/v4_adam_old"),
                  "rust": timed_bin("r", "/tmp/v4_adam_rs")}, 5),
      "outputs:", {k: v.splitlines() for k, v in outs.items() if k in "nor"})

print("binary hello bytes: cargox",
      os.path.getsize("/tmp/v4_hello_cgx"),
      "rust", os.path.getsize("/tmp/v4_hello_rs"))
