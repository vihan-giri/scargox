#!/bin/sh
# Bootstrap proof (native, no C, no Python):
#
#   seed (selfhost/cargox-stage3) builds compiler.cargox -> gen1
#   gen1 builds compiler.cargox                         -> gen2
#   gen2 builds compiler.cargox                         -> gen3
#
# Every build uses --native-only, so each compiler writes x86_64
# machine code directly: no cc, no generated C, no Python stage-0
# (the old --emit-c proof is gone; --emit-c itself was removed).
# The proof passes only if gen1, gen2 and gen3 are byte-identical
# (cmp), i.e. the compiler is a fixed point of itself. Sizes and
# hashes are printed either way; a mismatch fails loudly and keeps
# the temp directory for inspection, success cleans it up.
#
# The seed is the shipped native-built compiler binary
# selfhost/cargox-stage3, committed in git (N4 decision,
# 2026-12-21), so a fresh clone can bootstrap. On a tree
# without it this script stops with an
# explanation instead of pretending to bootstrap from nothing.
# Point CARGOX_BOOTSTRAP_SEED at another seed binary to override
# (absolute path, or relative to the project root).
#
# Usage: sh selfhost/bootstrap.sh   (from anywhere; it cds to the
# project root). Each generation compiles the whole compiler, so
# expect this to take a while on a busy machine.
set -eu
cd "$(dirname "$0")/.."

seed=${CARGOX_BOOTSTRAP_SEED:-selfhost/cargox-stage3}
case $seed in
    /*) ;;
    *) seed=$PWD/$seed ;;
esac
if [ ! -x "$seed" ]; then
    echo "bootstrap: seed compiler not found or not executable:" >&2
    echo "  $seed" >&2
    echo "The native bootstrap needs an existing Cargox compiler" >&2
    echo "binary as seed (default selfhost/cargox-stage3, or set" >&2
    echo "CARGOX_BOOTSTRAP_SEED). Nothing was built." >&2
    exit 1
fi

# No check/build cache may mask a generation, and no C compiler
# may be picked up even if the environment offers one
# (--native-only already forbids the fallback; this is belt and
# braces so the proof means what it says).
export CARGOX_NO_CACHE=1
unset CARGOX_CC || true

tmp=$(mktemp -d "${TMPDIR:-/tmp}/cargox-bootstrap.XXXXXX")
keep_tmp=0
cleanup() {
    if [ "$keep_tmp" -eq 0 ]; then
        rm -rf "$tmp"
    else
        echo "bootstrap: keeping $tmp for inspection" >&2
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Same output basename in every generation, so even a compiler
# that embedded its output name could not fake a mismatch.
mkdir "$tmp/gen1" "$tmp/gen2" "$tmp/gen3"

echo "bootstrap: seed = $seed"
echo "bootstrap: gen1: seed builds selfhost/compiler.cargox"
"$seed" build selfhost/compiler.cargox \
    -o "$tmp/gen1/cargox" --native-only
echo "bootstrap: gen2: gen1 builds selfhost/compiler.cargox"
"$tmp/gen1/cargox" build selfhost/compiler.cargox \
    -o "$tmp/gen2/cargox" --native-only
echo "bootstrap: gen3: gen2 builds selfhost/compiler.cargox"
"$tmp/gen2/cargox" build selfhost/compiler.cargox \
    -o "$tmp/gen3/cargox" --native-only

report() {
    size=$(wc -c < "$2" | tr -d ' ')
    if command -v sha256sum >/dev/null 2>&1; then
        hash=$(sha256sum "$2" | cut -d' ' -f1)
        echo "bootstrap: $1 $size bytes sha256=$hash"
    elif command -v md5sum >/dev/null 2>&1; then
        hash=$(md5sum "$2" | cut -d' ' -f1)
        echo "bootstrap: $1 $size bytes md5=$hash"
    else
        echo "bootstrap: $1 $size bytes (no sha256sum/md5sum found)"
    fi
}
report gen1 "$tmp/gen1/cargox"
report gen2 "$tmp/gen2/cargox"
report gen3 "$tmp/gen3/cargox"

fail=0
if ! cmp -s "$tmp/gen1/cargox" "$tmp/gen2/cargox"; then
    echo "bootstrap: FAIL: gen1 and gen2 differ" >&2
    fail=1
fi
if ! cmp -s "$tmp/gen2/cargox" "$tmp/gen3/cargox"; then
    echo "bootstrap: FAIL: gen2 and gen3 differ" >&2
    fail=1
fi
if [ "$fail" -ne 0 ]; then
    keep_tmp=1
    echo "bootstrap: FAIL: compiler is not a byte-identical" >&2
    echo "fixed point of itself; see sizes/hashes above." >&2
    exit 1
fi

# Smoke: the self-built compiler builds and runs hello natively.
echo "bootstrap: smoke: gen3 builds examples/hello.cargox"
"$tmp/gen3/cargox" build examples/hello.cargox \
    -o "$tmp/hello" --native-only
"$tmp/hello" >/dev/null

echo "BOOTSTRAP OK: gen1, gen2 and gen3 byte-identical"
echo "(native machine code only; no cc, no generated C, no Python)."
echo "Run the gates against a self-built compiler, e.g.:"
echo "  CARGOX_NO_CACHE=1 CARGOX_COMPILER=\$PWD/selfhost/cargox-stage3 python3 tests/run_tests.py"
echo "  python3 tests/arm64_test.py \$PWD/selfhost/cargox-stage3"
