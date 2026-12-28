#!/bin/sh
# Verify a Scargox install layout WITHOUT executing the compiler by
# default. Pass --run-version to also run `scargox --version` from
# the installed tree (that executes the installed binary; only do it
# for an install you trust / built yourself).
#
# Usage: sh packaging/verify-install.sh [--prefix DIR] [--run-version]

set -eu

prog=verify-install.sh
prefix=${SCARGOX_INSTALL_PREFIX:-"$HOME/.local"}
run_version=0
fail=0

usage() {
    cat <<'EOF'
Usage: sh packaging/verify-install.sh [--prefix DIR] [--run-version]

Check that PREFIX/lib/scargox and PREFIX/bin/scargox look like a
complete packaging/install.sh install. The compiler is not executed
unless --run-version is given.
EOF
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }
ok()  { printf 'ok   %s\n' "$1"; }
bad() { printf 'FAIL %s\n' "$1" >&2; fail=1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --prefix)
            [ $# -ge 2 ] || die "--prefix needs a directory"
            prefix=$2; shift 2 ;;
        --run-version) run_version=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

case "$prefix" in
    /*) ;;
    *) prefix=$(pwd)/$prefix ;;
esac
prefix=${prefix%/}
dest="$prefix/lib/scargox"
link="$prefix/bin/scargox"

[ -d "$dest" ] && ok "install dir: $dest" || bad "missing install dir: $dest"
[ -f "$dest/INSTALL-MANIFEST.txt" ] && ok "manifest present" || bad "missing $dest/INSTALL-MANIFEST.txt"
[ -x "$dest/scargox" ] && ok "launcher executable" || bad "launcher missing/not executable: $dest/scargox"
[ -x "$dest/selfhost/scargox-stage3" ] && ok "compiler binary present and executable" \
    || bad "compiler missing/not executable: $dest/selfhost/scargox-stage3"
[ -s "$dest/selfhost/scargox-stage3" ] && ok "compiler binary non-empty" \
    || bad "compiler binary empty: $dest/selfhost/scargox-stage3"
if [ -d "$dest/libraries" ]; then
    count=$(find "$dest/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
    ok "libraries/ present ($count top-level .scargox files)"
    [ "$count" -gt 0 ] || bad "libraries/ has no .scargox files"
else
    bad "missing libraries/: $dest/libraries"
fi

if [ -L "$link" ]; then
    target=$(readlink "$link")
    case "$target" in
        ../lib/scargox/scargox|"$dest/scargox") ok "bin symlink: $link -> $target" ;;
        *) bad "bin symlink points elsewhere: $link -> $target" ;;
    esac
    [ -x "$link" ] && ok "bin/scargox resolves to an executable" \
        || bad "bin/scargox does not resolve to an executable"
else
    bad "missing bin symlink: $link"
fi

# Manifest checksum, if recorded and sha256sum is available.
if [ -f "$dest/INSTALL-MANIFEST.txt" ] && command -v sha256sum >/dev/null 2>&1; then
    recorded=$(sed -n 's/^compiler-sha256=//p' "$dest/INSTALL-MANIFEST.txt" | head -n 1)
    if [ -n "$recorded" ] && [ -f "$dest/selfhost/scargox-stage3" ]; then
        actual=$(sha256sum "$dest/selfhost/scargox-stage3" | awk '{print $1}')
        if [ "$recorded" = "$actual" ]; then
            ok "compiler sha256 matches manifest"
        else
            bad "compiler sha256 mismatch (manifest $recorded, actual $actual)"
        fi
    fi
fi

if [ "$run_version" = 1 ]; then
    if [ "$fail" = 0 ]; then
        printf 'running: %s --version\n' "$link"
        "$link" --version
    else
        bad "not running --version because layout checks failed"
    fi
fi

if [ "$fail" != 0 ]; then
    printf '%s: install verification FAILED for prefix %s\n' "$prog" "$prefix" >&2
    exit 1
fi
printf 'Install verification passed for prefix %s\n' "$prefix"
