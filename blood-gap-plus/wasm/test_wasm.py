#!/usr/bin/env python3
"""Tests for scargox_wasm.py: compile real .scargox source, run in Node,
diff against native Scargox output, and check honest errors for the
unsupported subset boundary."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from scargox_wasm import compile_source, CompileError  # noqa: E402

PROGRAMS = [
    (ROOT / "examples/fibonacci.scargox", "fibonacci"),
    (ROOT / "examples/game_score.scargox", "game_score"),
    (HERE / "programs/collatz.scargox", "collatz"),
]


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def main():
    build = HERE / "build"
    build.mkdir(exist_ok=True)
    for src, name in PROGRAMS:
        wasm = compile_source(src.read_text())
        assert wasm[:4] == b"\x00asm", name
        (build / f"{name}.wasm").write_bytes(wasm)
        print(f"compiled {src.relative_to(ROOT)} -> build/{name}.wasm "
              f"({len(wasm)} bytes)")

    r = run(["node", str(HERE / "check_wasm.mjs")])
    print(r.stdout.strip())
    assert r.returncode == 0, r.stderr

    # Cross-check: wasm output must equal native Scargox output, line for line.
    native = ROOT / "scargox"
    if native.exists():
        for src, name in PROGRAMS:
            rn = run([str(native), "run", str(src)])
            rw = run(["node", str(HERE / "run_wasm.mjs"),
                      str(build / f"{name}.wasm")])
            assert rn.returncode == 0, (name, rn.stderr)
            assert rw.returncode == 0, (name, rw.stderr)
            assert rn.stdout == rw.stdout, (
                f"{name}: native != wasm\nnative:\n{rn.stdout}\n"
                f"wasm:\n{rw.stdout}")
            print(f"native == wasm output: {name} "
                  f"({len(rn.stdout.splitlines())} lines)")
    else:
        print("native ./scargox not found; skipped native cross-check")

    # Top-level compact program (no fn main) also compiles and runs.
    src = "total = 0\nfor i in 1 to 10 { total += i }\nprintln(total)\n"
    (build / "toplevel.wasm").write_bytes(compile_source(src))
    r = run(["node", str(HERE / "run_wasm.mjs"), str(build / "toplevel.wasm")])
    assert r.stdout == "55\n", r.stdout
    print("top-level compact program: sum 1..10 = 55 OK")

    # Unsupported constructs must fail loudly, never silently miscompile.
    bad = {
        "array": "fn main() { let a = [1, 2, 3] }",
        "string value": 'fn main() { let s = "hi" }',
        "float type": "fn f(x: f64) -> f64 { return x }",
        "unknown fn": "fn main() { println(nope(1)) }",
        "unknown var": "fn main() { println(ghost) }",
        "break outside loop": "fn main() { break }",
    }
    for label, code in bad.items():
        try:
            compile_source(code)
        except CompileError as e:
            print(f"rejects {label}: {e}")
        else:
            raise AssertionError(f"should have rejected: {label}")

    print("ALL WASM TESTS PASSED")


if __name__ == "__main__":
    main()
