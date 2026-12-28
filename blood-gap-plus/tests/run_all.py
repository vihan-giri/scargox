import subprocess, sys, pathlib
B = pathlib.Path(__file__).resolve().parents[1]
ROOT = B.parents[0]
steps = [
    [sys.executable, str(B/"property/property_test.py")],
    [sys.executable, str(B/"effects/effects_check.py")],
    [sys.executable, str(B/"modelcheck/model_check.py")],
    [sys.executable, str(B/"wasm/wasm_emit.py")],
    ["node", str(B/"wasm/run_demo.mjs")],
    [sys.executable, str(B/"incremental/incremental_check.py")],
    [sys.executable, str(B/"verify/diagnostics.py")],
    [sys.executable, str(B/"verify/refinement.py")],
    [sys.executable, str(B/"concurrency/structured.py")],
    [sys.executable, str(B/"derive/derive.py")],
    [sys.executable, str(B/"agent/signatures.py")],
    [str(ROOT/"scargox"), "run", str(B/"examples/property.scargox")],
]
for s in steps:
    print("==", " ".join(s[-2:]))
    r = subprocess.run(s, capture_output=True, text=True, timeout=120,
                       cwd=str(B/"verify") if "refinement" in s[-1] else None)
    print(r.stdout.strip()[-600:])
    if r.returncode != 0:
        print(r.stderr[-1000:]); sys.exit(1)
print(f"ALL {len(steps)} PROTOTYPE CHECKS PASSED")
