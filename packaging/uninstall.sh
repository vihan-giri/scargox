#!/bin/sh
# Remove a Scargox install made by packaging/install.sh.
# Only removes $PREFIX/lib/scargox (and only if it carries our
# INSTALL-MANIFEST.txt) and the $PREFIX/bin/scargox symlink (only if
# it points at that install). Nothing else is touched.
#
# Usage: sh packaging/uninstall.sh [--prefix DIR] [--dry-run]

set -eu

prog=uninstall.sh
prefix=${SCARGOX_INSTALL_PREFIX:-"$HOME/.local"}
dry_run=0

usage() {
    cat <<'EOF'
Usage: sh packaging/uninstall.sh [--prefix DIR] [--dry-run]

Remove the Scargox install under PREFIX (default ~/.local) that
packaging/install.sh created. Refuses unsafe prefixes and any
lib/scargox directory without our INSTALL-MANIFEST.txt.
EOF
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --prefix)
            [ $# -ge 2 ] || die "--prefix needs a directory"
            prefix=$2; shift 2 ;;
        --dry-run) dry_run=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

[ -n "$prefix" ] || die "empty --prefix"
case "$prefix" in
    /|"$HOME"|"$HOME"/) die "refusing unsafe --prefix: $prefix" ;;
esac
case "$prefix" in
    /*) ;;
    *) prefix=$(pwd)/$prefix ;;
esac
prefix=${prefix%/}
[ -n "$prefix" ] || die "refusing unsafe --prefix: /"

dest="$prefix/lib/scargox"
link="$prefix/bin/scargox"

if [ ! -e "$dest" ] && [ ! -L "$link" ]; then
    printf 'Nothing to uninstall under %s (no lib/scargox, no bin/scargox).\n' "$prefix"
    exit 0
fi
if [ -e "$dest" ] && [ ! -f "$dest/INSTALL-MANIFEST.txt" ]; then
    die "$dest has no INSTALL-MANIFEST.txt; it was not created by packaging/install.sh, refusing to delete it"
fi

if [ -L "$link" ]; then
    target=$(readlink "$link")
    case "$target" in
        ../lib/scargox/scargox|"$dest/scargox") ;;
        *) die "$link points at $target, not at $dest; refusing to remove it" ;;
    esac
elif [ -e "$link" ]; then
    die "$link exists and is not a symlink; refusing to remove it"
fi

if [ "$dry_run" = 1 ]; then
    [ -L "$link" ] && printf 'would remove symlink: %s\n' "$link"
    [ -e "$dest" ] && printf 'would remove directory: %s\n' "$dest"
    printf 'dry-run complete; nothing removed.\n'
    exit 0
fi

[ -L "$link" ] && rm -f "$link"
[ -e "$dest" ] && rm -rf "$dest"
printf 'Uninstalled Scargox from %s\n' "$prefix"
printf 'Your own .scargox programs and ~/.cache/scargox were left untouched.\n'
