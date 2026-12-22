#!/usr/bin/env python3
"""
Honest benchmarks: runtime AND compile time (edit-to-binary).

Runtime workload (identical algorithm + size for native binaries):
  fib(38) recursive + 300M xorshift loop iterations.
Python runs a smaller size (fib(30) + 20M loop) — noted, not hidden.
Rust is benchmarked only if rustc is installed; Rattle is NOT run here.
"""
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "benchmarks")
VIHAN = os.path.join(ROOT, "cargox.py")
RUNS = 5


def timed(cmd, runs=RUNS):
    times, out = [], None
    for _ in range(runs):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True)
        times.append(time.perf_counter() - t0)
        out = r.stdout
        if r.returncode != 0:
            raise RuntimeError(f"{cmd} failed: {r.stderr}")
    return statistics.median(times), min(times), out


def main():
    lines = []
    def say(s=""):
        print(s)
        lines.append(s)

    say("# Cargox benchmark results")
    say()
    say(f"- Machine: {platform.machine()}, {os.cpu_count()} CPUs, "
        f"{platform.system()} {platform.release()}")
    for tool in ("cc", "gcc", "clang", "rustc", "python3"):
        path = shutil.which(tool)
        if path:
            v = subprocess.run([tool, "--version"], capture_output=True,
                               text=True).stdout.splitlines()[0]
            say(f"- {tool}: {v}")
        else:
            say(f"- {tool}: NOT INSTALLED")
    say()
    say("## Runtime — fib(38) + 300M xorshift loop (median of 5 runs)")
    say()
    with tempfile.TemporaryDirectory() as tmp:
        cgx_bin = os.path.join(tmp, "bench_vl")
        subprocess.run([sys.executable, VIHAN, "build",
                        os.path.join(BENCH, "bench.cargox"), "-o", cgx_bin],
                       check=True, capture_output=True)
        c_gcc = os.path.join(tmp, "bench_c_gcc")
        subprocess.run(["gcc", "-O3", "-march=native", "-std=gnu11",
                        os.path.join(BENCH, "bench.c"), "-o", c_gcc, "-lm"],
                       check=True, capture_output=True)
        targets = [("Cargox (via cc -O3 -march=native)", [cgx_bin]),
                   ("C (gcc -O3 -march=native)", [c_gcc])]
        if shutil.which("clang"):
            c_clang = os.path.join(tmp, "bench_c_clang")
            subprocess.run(["clang", "-O3", "-march=native", "-std=gnu11",
                            os.path.join(BENCH, "bench.c"), "-o", c_clang, "-lm"],
                           check=True, capture_output=True)
            targets.append(("C (clang -O3 -march=native)", [c_clang]))
        if shutil.which("rustc"):
            rs_bin = os.path.join(tmp, "bench_rs")
            subprocess.run(["rustc", "-O", "-C", "target-cpu=native",
                            os.path.join(BENCH, "bench.rs"), "-o", rs_bin],
                           check=True, capture_output=True)
            targets.append(("Rust (rustc -O, target-cpu=native)", [rs_bin]))
        else:
            say("- Rust: rustc not installed on this machine, so NO Rust "
                "runtime number is claimed. bench.rs is ready to run "
                "where rustc exists.")
            say()
        # Interleaved runs (round-robin) so machine load/thermal drift
        # does not systematically favour whichever runs first or last.
        samples = {name: [] for name, _ in targets}
        outputs = {}
        for _round in range(RUNS):
            for name, cmd in targets:
                t0 = time.perf_counter()
                r = subprocess.run(cmd, capture_output=True, text=True)
                samples[name].append(time.perf_counter() - t0)
                outputs[name] = r.stdout
                if r.returncode != 0:
                    raise RuntimeError(f"{cmd} failed: {r.stderr}")
        for name, _cmd in targets:
            med = statistics.median(samples[name])
            say(f"- {name}: median {med:.3f}s, best {min(samples[name]):.3f}s")
        uniq = set(outputs.values())
        say(f"- All native outputs identical: {'YES' if len(uniq) == 1 else 'NO'} "
            f"({list(uniq)[0].splitlines()})")
        say()
        say("Python (smaller workload: fib(30) + 20M loop, 1 run):")
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, os.path.join(BENCH, "bench.py")],
                           capture_output=True, text=True)
        say(f"- Python: {time.perf_counter() - t0:.3f}s, output {r.stdout.splitlines()}")

        say()
        say("## Compile time — edit-to-binary (median of 7 builds)")
        say()
        hello = os.path.join(ROOT, "examples", "hello.cargox")
        bench_vl = os.path.join(BENCH, "bench.cargox")
        compile_targets = [
            ("Cargox build hello.cargox (release -O3)",
             [sys.executable, VIHAN, "build", hello, "-o", os.path.join(tmp, "h1")]),
            ("Cargox build hello.cargox (--fast -O1)",
             [sys.executable, VIHAN, "build", hello, "-o", os.path.join(tmp, "h2"),
              "--fast"]),
            ("Cargox build bench.cargox (release -O3)",
             [sys.executable, VIHAN, "build", bench_vl, "-o", os.path.join(tmp, "b1")]),
            ("Cargox build bench.cargox (--fast -O1)",
             [sys.executable, VIHAN, "build", bench_vl, "-o", os.path.join(tmp, "b2"),
              "--fast"]),
            ("gcc alone on bench.c (-O3)",
             ["gcc", "-O3", "-march=native", "-std=gnu11",
              os.path.join(BENCH, "bench.c"), "-o", os.path.join(tmp, "b3"), "-lm"]),
        ]
        if shutil.which("rustc"):
            compile_targets.append(
                ("rustc -O bench.rs",
                 ["rustc", "-O", "-C", "target-cpu=native",
                  os.path.join(BENCH, "bench.rs"), "-o", os.path.join(tmp, "b4")]))
        no_cache = dict(os.environ, CARGOX_NO_CACHE="1")
        for name, cmd in compile_targets:
            # first run = "cold-ish" (OS caches may already be warm), then median.
            # CARGOX_NO_CACHE=1 so every build is a real edit-to-binary build.
            t0 = time.perf_counter()
            subprocess.run(cmd, check=True, capture_output=True, env=no_cache)
            first = time.perf_counter() - t0
            times = []
            for _ in range(7):
                t0 = time.perf_counter()
                subprocess.run(cmd, check=True, capture_output=True,
                               env=no_cache)
                times.append(time.perf_counter() - t0)
            med, best = statistics.median(times), min(times)
            say(f"- {name}: first {first*1000:.0f} ms, "
                f"median {med*1000:.0f} ms, best {best*1000:.0f} ms")
        # Cached repeat build (unchanged source) — labelled as cached.
        cached_cmd = [sys.executable, VIHAN, "build", hello,
                      "-o", os.path.join(tmp, "h_cached")]
        subprocess.run(cached_cmd, check=True, capture_output=True)
        med, best, _ = timed(cached_cmd, runs=7)
        say(f"- Cargox build hello.cargox (CACHED, unchanged source): "
            f"median {med*1000:.0f} ms, best {best*1000:.0f} ms")
    say()
    say("Notes: Rattle (Anthropic) was NOT run for these numbers; no claim "
        "about beating Rattle is made. Cargox v1 has no formal "
        "proof/verification. Runtime parity with C is expected: the "
        "backend IS C compiled -O3 with no bounds checks or runtime.")
    with open(os.path.join(BENCH, "RESULTS.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nWrote {os.path.join(BENCH, 'RESULTS.md')}")


if __name__ == "__main__":
    main()
