#!/bin/sh
# Uninstall Scargox installed by install.sh (Linux / Termux / macOS).
# Scargox by Vihan Labs.
#
# Removes ONLY what install.sh created:
#   $PREFIX/bin/scargox        (the wrapper, if it is ours)
#   $PREFIX/lib/scargox/       (only if it has INSTALL-MANIFEST.txt)
#   the marked PATH block in ~/.profile or ~/.zprofile (with backup)
# Your own .scargox programs are never touched.
#
# Usage: sh uninstall.sh [--prefix DIR] [--dry-run]
# Default prefix: $SCARGOX_INSTALL_PREFIX, else $PREFIX on Termux,
# else ~/.local.  When run from inside an install tree
# ($PREFIX/lib/scargox/packaging/uninstall.sh) the prefix is
# inferred from the script location if no flag/env is given.

set -eu
prog=uninstall.sh
prefix=${SCARGOX_INSTALL_PREFIX:-}
dry_run=0

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --prefix) [ $# -ge 2 ] || die "--prefix needs a directory"; prefix=$2; shift 2 ;;
        --dry-run) dry_run=1; shift ;;
        -h|--help) printf 'Usage: sh uninstall.sh [--prefix DIR] [--dry-run]\n'; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

if [ -z "$prefix" ]; then
    # Infer from .../lib/scargox/packaging/uninstall.sh if that fits.
    script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd) || script_dir=""
    case "$script_dir" in
        */lib/scargox/packaging)
            cand=${script_dir%/lib/scargox/packaging}
            if [ -f "$cand/lib/scargox/INSTALL-MANIFEST.txt" ]; then prefix=$cand; fi ;;
    esac
fi
if [ -z "$prefix" ]; then
    case "${PREFIX:-}" in
        *com.termux*) prefix=$PREFIX ;;
        *) [ -n "${HOME:-}" ] || die "HOME is not set; pass --prefix DIR"
           prefix="$HOME/.local" ;;
    esac
fi
case "$prefix" in /*) ;; *) prefix=$(pwd)/$prefix ;; esac
prefix=${prefix%/}
case "$prefix" in
    ""|/|"${HOME:-/nonexistent}")
        die "refusing unsafe --prefix: $prefix" ;;
esac

dest="$prefix/lib/scargox"
wrapper="$prefix/bin/scargox"

if [ ! -f "$dest/INSTALL-MANIFEST.txt" ]; then
    die "no Scargox install manifest at $dest/INSTALL-MANIFEST.txt; refusing to delete a directory this installer did not create"
fi

run() {
    if [ "$dry_run" = 1 ]; then printf 'would run:'; for a in "$@"; do printf ' %s' "$a"; done; printf '\n'
    else "$@"; fi
}

printf 'Uninstall plan\n  prefix : %s\n  remove : %s\n' "$prefix" "$dest"
if [ -f "$wrapper" ] && grep -q 'scargox wrapper (installed by install.sh)' "$wrapper" 2>/dev/null; then
    printf '  remove : %s (our wrapper)\n' "$wrapper"
    run rm -f "$wrapper"
elif [ -e "$wrapper" ]; then
    printf '  keep   : %s (not our wrapper; left untouched)\n' "$wrapper"
fi
run rm -rf "$dest"

# Remove the marked PATH block, keeping a backup.
for profile in "${HOME:-/nonexistent}/.profile" "${HOME:-/nonexistent}/.zprofile"; do
    [ -f "$profile" ] || continue
    grep -qF '# >>> scargox (added by install.sh) >>>' "$profile" || continue
    printf '  edit   : %s (remove scargox PATH block, backup kept)\n' "$profile"
    if [ "$dry_run" != 1 ]; then
        cp "$profile" "$profile.scargox-backup"
        awk '
            /^# >>> scargox \(added by install\.sh\) >>>$/ {skip=1; next}
            /^# <<< scargox <<<$/ {skip=0; next}
            !skip {print}
        ' "$profile.scargox-backup" > "$profile.tmp.$$"
        mv "$profile.tmp.$$" "$profile"
    fi
done

if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing removed.\n'
else
    printf 'Scargox uninstalled from %s. Your own programs were not touched.\n' "$prefix"
fi
