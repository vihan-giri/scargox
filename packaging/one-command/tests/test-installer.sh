#!/bin/sh
# Installer tests for the Scargox one-command installers.
# Scargox by Vihan Labs.
#
# Uses the locally built dist/ archives as a local release base
# (no network), a temp HOME and temp prefixes.  The Linux x86_64
# archive is really installed and smoke-run (this host); other
# platforms are exercised as dry-run detection / refusal paths
# only -- that proves script logic, never that a Mac/Termux binary
# runs.  Windows install.ps1 cannot run here (no PowerShell);
# it is checked for presence and honest-warning text only.
#
# Usage: sh tests/test-installer.sh [DIST_DIR]

set -u
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dist=${1:-"$script_dir/dist"}
[ -d "$dist" ] || { printf 'FAIL: dist dir not found: %s (build it with make-release-all.sh first)\n' "$dist" >&2; exit 1; }
dist=$(CDPATH= cd -- "$dist" && pwd)

pass=0; fail=0
ok()   { pass=$((pass + 1)); printf 'ok   %s\n' "$1"; }
bad()  { fail=$((fail + 1)); printf 'FAIL %s\n' "$1" >&2; }
check() { # $1 name, rest = command
    name=$1; shift
    if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi
}
expect_fail() { # $1 name, rest = command
    name=$1; shift
    if "$@" >/dev/null 2>&1; then bad "$name (unexpectedly succeeded)"; else ok "$name"; fi
}

work=$(mktemp -d "${TMPDIR:-/tmp}/scargox-installer-test.XXXXXX")
trap 'rm -rf "$work"' EXIT INT TERM
export HOME="$work/home"
mkdir -p "$HOME"
prefix="$work/prefix"

# 1. Dry-run detection for every platform (script logic only).
out=$(SCARGOX_INSTALL_OS=Linux SCARGOX_INSTALL_ARCH=x86_64 \
      sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" --dry-run 2>&1)
case "$out" in *linux-x86_64*) ok "dry-run detects linux-x86_64" ;; *) bad "dry-run linux-x86_64: $out" ;; esac

out=$(SCARGOX_INSTALL_OS=Darwin SCARGOX_INSTALL_ARCH=arm64 \
      sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" --dry-run 2>&1)
case "$out" in *macos-arm64*pending*) ok "dry-run detects macos-arm64 + proof pending" ;; *) bad "dry-run macos-arm64: $out" ;; esac

out=$(SCARGOX_INSTALL_OS=Linux SCARGOX_INSTALL_ARCH=aarch64 TERMUX_VERSION=test \
      PREFIX=/data/data/com.termux/files/usr \
      sh "$script_dir/install.sh" --base "$dist" --dry-run 2>&1)
case "$out" in *linux-arm64*Termux*pending*"/data/data/com.termux/files/usr"*)
    ok "dry-run detects Termux ARM64 + \$PREFIX default + proof pending" ;;
    *) bad "dry-run Termux: $out" ;; esac

expect_fail "refuses macOS Intel" \
    env SCARGOX_INSTALL_OS=Darwin SCARGOX_INSTALL_ARCH=x86_64 \
    sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" --dry-run
expect_fail "refuses unknown OS/arch" \
    env SCARGOX_INSTALL_OS=FreeBSD SCARGOX_INSTALL_ARCH=x86_64 \
    sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" --dry-run
expect_fail "refuses unsafe prefix /" \
    sh "$script_dir/install.sh" --base "$dist" --prefix / --dry-run

# 2. Real Linux x86_64 install from the local dist (smoke included).
if sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" >"$work/install.log" 2>&1; then
    ok "linux-x86_64 install + smoke"
else
    bad "linux-x86_64 install + smoke"; sed 's/^/     /' "$work/install.log" >&2
fi
check "wrapper is executable" test -x "$prefix/bin/scargox"
check "install manifest exists" test -f "$prefix/lib/scargox/INSTALL-MANIFEST.txt"
out=$("$prefix/bin/scargox" --version 2>&1)
case "$out" in *"Scargox v"*) ok "installed --version: $out" ;; *) bad "installed --version: $out" ;; esac

# Library import through the wrapper from an unrelated cwd
# (the symlink-breaks-libraries regression this design fixes).
printf 'import "math"\nprint(clamp(150, 0, 100))\n' > "$work/libtest.scargox"
out=$(cd / && env -u SCARGOX_HOME "$prefix/bin/scargox" run "$work/libtest.scargox" 2>&1)
[ "$out" = "100" ] && ok "library import via wrapper from /" || bad "library import via wrapper: $out"

# Plain-English program through the installed compiler.
printf 'set score to 95\nprint "Score is" and score\n' > "$work/score.scargox"
out=$("$prefix/bin/scargox" run "$work/score.scargox" 2>&1)
[ "$out" = "Score is 95" ] && ok "plain-English Score is 95" || bad "plain-English: $out"

# PATH block added once, idempotent on reinstall.
check "PATH block in ~/.profile" grep -qF '# >>> scargox (added by install.sh) >>>' "$HOME/.profile"
if sh "$script_dir/install.sh" --base "$dist" --prefix "$prefix" >"$work/reinstall.log" 2>&1; then
    ok "reinstall over own install"
else
    bad "reinstall over own install"; sed 's/^/     /' "$work/reinstall.log" >&2
fi
blocks=$(grep -cF '# >>> scargox (added by install.sh) >>>' "$HOME/.profile")
[ "$blocks" = 1 ] && ok "PATH block still single after reinstall" || bad "PATH blocks: $blocks"

# 3. Checksum tampering is refused (fail closed).
mkdir -p "$work/tampered"
archive_name=$(basename "$dist"/scargox-*-linux-x86_64.tar.gz)
cp "$dist/$archive_name" "$dist/$archive_name.sha256" "$work/tampered/"
printf 'x' >> "$work/tampered/$archive_name"
expect_fail "tampered archive refused" \
    sh "$script_dir/install.sh" --base "$work/tampered" --prefix "$work/prefix2" --no-path
mkdir -p "$work/nosha"
cp "$dist"/scargox-*-linux-x86_64.tar.gz "$work/nosha/"
expect_fail "missing checksum refused" \
    sh "$script_dir/install.sh" --base "$work/nosha" --prefix "$work/prefix3" --no-path

# 4. Foreign directory is never overwritten.
mkdir -p "$work/foreign/lib/scargox"
printf 'mine\n' > "$work/foreign/lib/scargox/keep.txt"
expect_fail "foreign lib/scargox refused" \
    sh "$script_dir/install.sh" --base "$dist" --prefix "$work/foreign" --no-path
check "foreign file untouched" test -f "$work/foreign/lib/scargox/keep.txt"

# 5. Uninstall removes ours, keeps user programs, removes PATH block.
printf 'print("mine")\n' > "$HOME/my-program.scargox"
if sh "$script_dir/uninstall.sh" --prefix "$prefix" >"$work/uninstall.log" 2>&1; then
    ok "uninstall"
else
    bad "uninstall"; sed 's/^/     /' "$work/uninstall.log" >&2
fi
check "lib/scargox removed" test ! -e "$prefix/lib/scargox"
check "wrapper removed" test ! -e "$prefix/bin/scargox"
check "user program untouched" test -f "$HOME/my-program.scargox"
if grep -qF '# >>> scargox' "$HOME/.profile"; then bad "PATH block removed"; else ok "PATH block removed"; fi
expect_fail "second uninstall refuses (no manifest)" \
    sh "$script_dir/uninstall.sh" --prefix "$prefix"

# 6. Windows script: presence + honest text (cannot execute here).
check "install.ps1 exists" test -f "$script_dir/install.ps1"
check "install.ps1 cites Windows proof 1f0782d" grep -q '1f0782d' "$script_dir/install.ps1"
check "install.ps1 SmartScreen warning" grep -qi 'SmartScreen' "$script_dir/install.ps1"
check "install.ps1 refuses ARM64" grep -q 'ARM64' "$script_dir/install.ps1"
check "uninstall.ps1 exists" test -f "$script_dir/uninstall.ps1"

printf '\ntest-installer: %s passed, %s failed\n' "$pass" "$fail"
[ "$fail" = 0 ]
