#!/usr/bin/env python3
"""Runs the CDP GPU UI driver and verifies the proof artifacts it writes."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    r = subprocess.run(["node", str(HERE / "run_gpu_ui.mjs")],
                       capture_output=True, text=True, timeout=300)
    print(r.stdout)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        sys.exit(1)
    results = json.loads((HERE / "proof/results.json").read_text())
    assert results["failures"] == 0
    assert results["stateAfterInteraction"]["count"] == 2
    assert results["stateAfterInteraction"]["toggle"] is True
    assert abs(results["stateAfterInteraction"]["slider"] - 0.8) < 0.03
    assert results["webgpu"]["status"] == "rendering"
    assert results["webgpu"]["readback"]["centerPixel"][1] > 180
    for shot in ("gpu-ui.png", "webgpu.png"):
        p = HERE / "proof" / shot
        assert p.exists() and p.stat().st_size > 10000, shot
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", shot
    print("ALL GPU UI TESTS PASSED")


if __name__ == "__main__":
    main()
