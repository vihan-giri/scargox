#!/bin/sh
# Packaging tests with a MOCK Scargox tree.
#
# The dummy "compiler" below is a tiny shell script written by this
# test. The real selfhost/scargox-stage3 binary is never executed,
# copied from the repo, or needed: these tests prove the packaging
# scripts (install / verify / make-release / uninstall + refusals),
# not the compiler. Compiler gates live in RELEASE-CHECKLIST.md §1.
#
# Usage: sh packaging/tests/test-packaging.sh

set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
packaging=$(dirname -- "$here")

work=$(mktemp -d "${TMPDIR:-/tmp}/scargox-packaging-test.XXXXXX")
cleanup() { rm -rf "$work"; }
trap cleanup EXIT INT TERM

pass=0
fail=0
ok()  { pass=$((pass + 1)); printf 'ok   %s\n' "$1"; }
bad() { fail=$((fail + 1)); printf 'FAIL %s\n' "$1" >&2; }
# expect_ok <label> <command...>
expect_ok() {
    label=$1; shift
    if "$@" >"$work/last.out" 2>&1; then ok "$label"; else
        bad "$label (exit $?)"; sed 's/^/     /' "$work/last.out" >&2
    fi
}
# expect_fail <label> <command...>
expect_fail() {
    label=$1; shift
    if "$@" >"$work/last.out" 2>&1; then
        bad "$label (expected failure, got success)"; sed 's/^/     /' "$work/last.out" >&2
    else
        ok "$label"
    fi
}

# --- mock source tree -------------------------------------------------
src="$work/src"
mkdir -p "$src/selfhost" "$src/libraries" "$src/examples" "$src/packaging"
cat > "$src/scargox" <<'EOF'
#!/bin/sh
# Mock launcher for packaging tests only. Resolves its own symlink
# the way the real launcher does, so bin/scargox -> ../lib/scargox/
# finds selfhost/ relative to the real install tree.
self=$0
while [ -L "$self" ]; do
    link=$(readlink "$self") || break
    case "$link" in
        /*) self=$link ;;
        *) self=$(dirname -- "$self")/$link ;;
    esac
done
exec "$(dirname -- "$self")/selfhost/scargox-stage3" "$@"
EOF
chmod +x "$src/scargox"
cat > "$src/selfhost/scargox-stage3" <<'EOF'
#!/bin/sh
# Mock compiler for packaging tests only. Not Scargox.
echo "mock-scargox $*"
EOF
chmod +x "$src/selfhost/scargox-stage3"
printf 'mock compiler source\n' > "$src/selfhost/compiler.scargox"
printf 'mock library\n' > "$src/libraries/math.scargox"
printf 'print "hello"\n' > "$src/examples/hello.scargox"
printf '# Mock Scargox\n' > "$src/README.md"
printf 'mock mit\n' > "$src/LICENSE-MIT"
# Packaging scripts under test are copied in, as in a real tree.
cp "$packaging"/*.sh "$packaging"/*.md "$src/packaging/" 2>/dev/null || true
cp "$packaging"/install-windows.ps1 "$src/packaging/" 2>/dev/null || true
# Junk that must never ship in a release tarball.
mkdir -p "$src/.git" "$src/dist" "$src/editor-verification"
printf 'junk\n' > "$src/.git/config"
printf 'junk\n' > "$src/dist/junk.apk"
printf 'junk\n' > "$src/editor-verification/junk.txt"

prefix="$work/prefix"

# --- syntax ------------------------------------------------------------
for f in install.sh uninstall.sh verify-install.sh make-release.sh; do
    expect_ok "sh -n packaging/$f" sh -n "$packaging/$f"
done
expect_ok "install.sh --help" sh "$packaging/install.sh" --help
expect_ok "make-release.sh --help" sh "$packaging/make-release.sh" --help

# --- dry-run changes nothing -------------------------------------------
expect_ok "install --dry-run" \
    sh "$packaging/install.sh" --source "$src" --prefix "$prefix" --dry-run
if [ -e "$prefix" ]; then bad "dry-run created $prefix"; else ok "dry-run created nothing"; fi

# --- install / verify / reinstall --------------------------------------
expect_ok "install to temp prefix" \
    sh "$packaging/install.sh" --source "$src" --prefix "$prefix"
[ -L "$prefix/bin/scargox" ] && ok "bin/scargox is a symlink" || bad "bin/scargox symlink missing"
[ -x "$prefix/lib/scargox/selfhost/scargox-stage3" ] \
    && ok "installed compiler executable" || bad "installed compiler missing"
[ -f "$prefix/lib/scargox/libraries/math.scargox" ] \
    && ok "installed libraries present" || bad "installed libraries missing"
[ -f "$prefix/lib/scargox/INSTALL-MANIFEST.txt" ] \
    && ok "install manifest present" || bad "install manifest missing"
expect_ok "verify-install (layout only)" \
    sh "$packaging/verify-install.sh" --prefix "$prefix"
expect_ok "verify-install --run-version (mock compiler)" \
    sh "$packaging/verify-install.sh" --prefix "$prefix" --run-version
expect_ok "reinstall over own install" \
    sh "$packaging/install.sh" --source "$src" --prefix "$prefix"
expect_ok "verify after reinstall" \
    sh "$packaging/verify-install.sh" --prefix "$prefix"

# --- b64 seed decode path ------------------------------------------------
src_b64="$work/src-b64"
cp -R "$src" "$src_b64"
rm -f "$src_b64/selfhost/scargox-stage3"
base64 "$src/selfhost/scargox-stage3" > "$src_b64/selfhost/scargox-stage3.b64.part1"
prefix_b64="$work/prefix-b64"
expect_ok "install decodes b64 seed when stage3 missing" \
    sh "$packaging/install.sh" --source "$src_b64" --prefix "$prefix_b64"
if cmp -s "$src/selfhost/scargox-stage3" "$prefix_b64/lib/scargox/selfhost/scargox-stage3"; then
    ok "decoded compiler matches seed bytes"
else
    bad "decoded compiler differs from seed"
fi
[ ! -e "$src_b64/selfhost/scargox-stage3" ] \
    && ok "source tree untouched by decode" || bad "installer modified source tree"

# --- refusals --------------------------------------------------------------
expect_fail "refuses unsupported OS (Darwin/arm64)" \
    env SCARGOX_PACKAGING_OS=Darwin SCARGOX_PACKAGING_ARCH=arm64 \
    sh "$packaging/install.sh" --source "$src" --prefix "$work/prefix-mac"
[ ! -e "$work/prefix-mac" ] && ok "unsupported-OS refusal installed nothing" \
    || bad "unsupported-OS refusal still created prefix"
expect_fail "refuses unsafe prefix /" \
    sh "$packaging/install.sh" --source "$src" --prefix /
expect_fail "refuses unsafe prefix \$HOME" \
    sh "$packaging/install.sh" --source "$src" --prefix "$HOME"
expect_fail "refuses non-Scargox source" \
    sh "$packaging/install.sh" --source "$work" --prefix "$work/prefix-x"
foreign="$work/prefix-foreign"
mkdir -p "$foreign/lib/scargox"
printf 'not ours\n' > "$foreign/lib/scargox/keep.txt"
expect_fail "refuses to overwrite foreign lib/scargox" \
    sh "$packaging/install.sh" --source "$src" --prefix "$foreign"
[ -f "$foreign/lib/scargox/keep.txt" ] && ok "foreign directory untouched" \
    || bad "foreign directory was modified"

# --- make-release ----------------------------------------------------------
out="$work/dist-release"
expect_fail "make-release requires --version" \
    sh "$packaging/make-release.sh" --source "$src" --out "$out"
expect_fail "make-release rejects bad version" \
    sh "$packaging/make-release.sh" --version "../evil" --source "$src" --out "$out"
expect_ok "make-release --dry-run" \
    sh "$packaging/make-release.sh" --version 0.0.0-test --source "$src" --out "$out" --dry-run
expect_ok "make-release builds tarball" \
    sh "$packaging/make-release.sh" --version 0.0.0-test --source "$src" --out "$out"
tarball="$out/scargox-0.0.0-test-linux-x86_64.tar.gz"
[ -f "$tarball" ] && ok "tarball exists" || bad "tarball missing"
[ -f "$tarball.sha256" ] && ok "tarball checksum exists" || bad "tarball checksum missing"
expect_ok "tarball checksum verifies" \
    sh -c "cd '$out' && sha256sum -c scargox-0.0.0-test-linux-x86_64.tar.gz.sha256"

listing="$work/listing.txt"
tar -tzf "$tarball" > "$listing"
for want in \
    "scargox-0.0.0-test-linux-x86_64/scargox" \
    "scargox-0.0.0-test-linux-x86_64/selfhost/scargox-stage3" \
    "scargox-0.0.0-test-linux-x86_64/libraries/math.scargox" \
    "scargox-0.0.0-test-linux-x86_64/packaging/install.sh" \
    "scargox-0.0.0-test-linux-x86_64/RELEASE-MANIFEST.txt" \
    "scargox-0.0.0-test-linux-x86_64/SHA256SUMS"
do
    if grep -qx "$want" "$listing"; then ok "tarball contains $want"; else bad "tarball missing $want"; fi
done
for unwanted in ".git" "dist/" "editor-verification" "junk.apk"; do
    if grep -q "$unwanted" "$listing"; then bad "tarball must not contain $unwanted"; else ok "tarball excludes $unwanted"; fi
done

# Extracted tarball installs and its internal checksums verify.
extract="$work/extract"
mkdir -p "$extract"
tar -xzf "$tarball" -C "$extract"
root="$extract/scargox-0.0.0-test-linux-x86_64"
expect_ok "internal SHA256SUMS verifies" \
    sh -c "cd '$root' && sha256sum -c SHA256SUMS"
prefix_rel="$work/prefix-release"
expect_ok "install from extracted tarball" \
    sh "$root/packaging/install.sh" --source "$root" --prefix "$prefix_rel"
expect_ok "verify tarball install" \
    sh "$packaging/verify-install.sh" --prefix "$prefix_rel"

# Reproducibility on this toolchain: same tree+version, same hash.
out2="$work/dist-release-2"
expect_ok "make-release second build" \
    sh "$packaging/make-release.sh" --version 0.0.0-test --source "$src" --out "$out2"
h1=$(awk '{print $1}' "$tarball.sha256")
h2=$(awk '{print $1}' "$out2/scargox-0.0.0-test-linux-x86_64.tar.gz.sha256")
if [ "$h1" = "$h2" ]; then ok "release tarball reproducible (same sha256)"; else
    bad "release tarball not reproducible: $h1 vs $h2"
fi

# --- uninstall ---------------------------------------------------------------
printf 'user program, keep me\n' > "$work/my-program.scargox"
expect_ok "uninstall --dry-run" \
    sh "$packaging/uninstall.sh" --prefix "$prefix" --dry-run
[ -e "$prefix/lib/scargox" ] && ok "uninstall dry-run removed nothing" \
    || bad "uninstall dry-run removed the install"
expect_ok "uninstall" sh "$packaging/uninstall.sh" --prefix "$prefix"
[ ! -e "$prefix/lib/scargox" ] && ok "uninstall removed lib/scargox" || bad "lib/scargox still present"
[ ! -L "$prefix/bin/scargox" ] && ok "uninstall removed bin symlink" || bad "bin symlink still present"
[ -f "$work/my-program.scargox" ] && ok "user program untouched" || bad "user program deleted"
expect_ok "uninstall again is a no-op" \
    sh "$packaging/uninstall.sh" --prefix "$prefix"
expect_fail "uninstall refuses foreign lib/scargox" \
    sh "$packaging/uninstall.sh" --prefix "$foreign"
[ -f "$foreign/lib/scargox/keep.txt" ] && ok "foreign directory survives uninstall refusal" \
    || bad "foreign directory deleted by uninstall"

printf '\npackaging tests: %s passed, %s failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
