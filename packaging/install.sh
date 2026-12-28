#!/bin/sh
# Scargox installer — Linux x86_64 only (the only compiler-host
# platform that exists today; see PLATFORM-MATRIX.md).
#
# Installs from a local Scargox checkout or an extracted release
# tarball. No network, no sudo, no package manager, nothing is
# downloaded and the compiler binary is not executed by this script.
#
# Layout installed (the launcher resolves its real path, so the
# bin/ entry is a symlink into lib/):
#   $PREFIX/bin/scargox -> ../lib/scargox/scargox
#   $PREFIX/lib/scargox/scargox                 (launcher)
#   $PREFIX/lib/scargox/selfhost/scargox-stage3 (prebuilt compiler)
#   $PREFIX/lib/scargox/selfhost/*.scargox      (compiler source)
#   $PREFIX/lib/scargox/libraries/              (standard libraries)
#   $PREFIX/lib/scargox/examples/
#   $PREFIX/lib/scargox/INSTALL-MANIFEST.txt
#
# Usage:
#   sh packaging/install.sh [--prefix DIR] [--source DIR] [--dry-run]
#   sh packaging/install.sh --help
#
# Defaults: --prefix "$HOME/.local"
#           --source  the parent directory of this script's directory
#                     (i.e. the checkout / extracted tarball root)

set -eu

prog=install.sh
prefix=${SCARGOX_INSTALL_PREFIX:-"$HOME/.local"}
source=""
dry_run=0
force_platform=0

usage() {
    cat <<'EOF'
Usage: sh packaging/install.sh [--prefix DIR] [--source DIR] [--dry-run]

Install Scargox (Linux x86_64 compiler host only) from a local
checkout or extracted release tarball into PREFIX (default ~/.local).
No network and no sudo are used.

  --prefix DIR   install prefix; bin/scargox and lib/scargox/ go here
  --source DIR   checkout / extracted tarball root (default: repo root
                 relative to this script)
  --dry-run      print what would happen, change nothing
  --help         this text

Windows and macOS have no Scargox compiler-host build yet, so this
script refuses there instead of pretending. Scargox programs can be
*generated* for Windows/macOS/Android from Linux — that is a target,
not a host install. See packaging/PLATFORM-MATRIX.md.
EOF
}

die() {
    printf '%s: error: %s\n' "$prog" "$1" >&2
    exit 1
}

while [ $# -gt 0 ]; do
    case "$1" in
        --prefix)
            [ $# -ge 2 ] || die "--prefix needs a directory"
            prefix=$2; shift 2 ;;
        --source)
            [ $# -ge 2 ] || die "--source needs a directory"
            source=$2; shift 2 ;;
        --dry-run) dry_run=1; shift ;;
        # Test-only escape hatch so the refusal paths can be exercised
        # in packaging/tests/. It does not make another OS supported.
        --force-platform) force_platform=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

# --- platform gate: honest refusal beats a broken install -----------
os=${SCARGOX_PACKAGING_OS:-$(uname -s)}
arch=${SCARGOX_PACKAGING_ARCH:-$(uname -m)}
case "$arch" in
    amd64) arch=x86_64 ;;
esac
if [ "$os" != "Linux" ] || [ "$arch" != "x86_64" ]; then
    if [ "$force_platform" != 1 ]; then
        cat >&2 <<EOF
$prog: error: no Scargox compiler-host build exists for $os/$arch yet.
Supported host today: Linux x86_64 only.
Generating Windows (.exe), macOS, Android (APK) or ARM64 *programs*
from a Linux host is supported for the subsets in
packaging/PLATFORM-MATRIX.md — that is not the same as running the
Scargox compiler itself on $os.
Nothing was installed.
EOF
        exit 1
    fi
    printf '%s: warning: --force-platform used on %s/%s; this is unsupported and for packaging tests only.\n' \
        "$prog" "$os" "$arch" >&2
fi

# --- resolve source ---------------------------------------------------
if [ -z "$source" ]; then
    script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
    source=$(dirname -- "$script_dir")
fi
[ -d "$source" ] || die "source directory not found: $source"
source=$(CDPATH= cd -- "$source" && pwd)

[ -f "$source/scargox" ] || die "not a Scargox tree (missing ./scargox): $source"
[ -d "$source/libraries" ] || die "not a Scargox tree (missing libraries/): $source"
[ -d "$source/selfhost" ] || die "not a Scargox tree (missing selfhost/): $source"

have_stage3=0
[ -f "$source/selfhost/scargox-stage3" ] && have_stage3=1
have_b64=0
for part in "$source"/selfhost/scargox-stage3.b64.part*; do
    [ -f "$part" ] && have_b64=1
done
if [ "$have_stage3" != 1 ] && [ "$have_b64" != 1 ]; then
    die "no prebuilt compiler found: need selfhost/scargox-stage3 or selfhost/scargox-stage3.b64.part* in $source"
fi

# --- validate prefix --------------------------------------------------
[ -n "$prefix" ] || die "empty --prefix"
case "$prefix" in
    /|"$HOME"|"$HOME"/)
        die "refusing unsafe --prefix: $prefix (use e.g. \$HOME/.local or /opt/scargox-prefix)" ;;
esac
case "$prefix" in
    /*) ;;
    *) prefix=$(pwd)/$prefix ;;
esac
# Strip a single trailing slash (but keep "/" impossible, handled above).
prefix=${prefix%/}
[ -n "$prefix" ] || die "refusing unsafe --prefix: /"

dest="$prefix/lib/scargox"
bindir="$prefix/bin"
link="$bindir/scargox"

if [ "$source" = "$dest" ]; then
    die "source and install destination are the same directory: $dest"
fi

run() {
    if [ "$dry_run" = 1 ]; then
        printf 'would run:'
        for a in "$@"; do printf ' %s' "$a"; done
        printf '\n'
    else
        "$@"
    fi
}

printf 'Scargox install plan\n'
printf '  host platform : %s/%s (supported)\n' "$os" "$arch"
printf '  source        : %s\n' "$source"
printf '  prefix        : %s\n' "$prefix"
printf '  compiler      : %s\n' "$dest/selfhost/scargox-stage3"
if [ "$have_stage3" = 1 ]; then
    printf '  compiler from : prebuilt selfhost/scargox-stage3 in source\n'
else
    printf '  compiler from : decoding selfhost/scargox-stage3.b64.part* into the install tree (source untouched)\n'
fi
printf '  command       : %s -> ../lib/scargox/scargox\n' "$link"
[ "$dry_run" = 1 ] && printf '  mode          : dry-run, nothing will be changed\n'

if [ "$dry_run" = 1 ]; then
    run mkdir -p "$dest/selfhost" "$bindir"
    run cp "$source/scargox" "$dest/scargox"
    printf 'would copy: libraries/ examples/ (if present) selfhost/*.scargox licences README.md\n'
    run ln -sfn ../lib/scargox/scargox "$link"
    printf 'dry-run complete; nothing installed.\n'
    exit 0
fi

# --- install ----------------------------------------------------------
# Re-installing over an earlier packaging install is allowed: the
# whole lib/scargox tree is replaced, but only if it looks like ours
# (or does not exist yet). A foreign directory is never deleted.
if [ -e "$dest" ] && [ ! -f "$dest/INSTALL-MANIFEST.txt" ]; then
    die "$dest already exists and has no INSTALL-MANIFEST.txt; refusing to overwrite a directory this installer did not create"
fi
if [ -e "$link" ] && [ ! -L "$link" ]; then
    die "$link already exists and is not a symlink; refusing to overwrite it"
fi

mkdir -p "$bindir"
tmp_dest="$dest.tmp.$$"
rm -rf "$tmp_dest"
mkdir -p "$tmp_dest/selfhost"

cleanup_tmp() { rm -rf "$tmp_dest"; }
trap cleanup_tmp EXIT INT TERM

cp "$source/scargox" "$tmp_dest/scargox"
chmod +x "$tmp_dest/scargox"

# Compiler binary: copy the prebuilt one, or decode the shipped
# base64 seed parts (sorted by name) into the install tree only.
if [ "$have_stage3" = 1 ]; then
    cp "$source/selfhost/scargox-stage3" "$tmp_dest/selfhost/scargox-stage3"
else
    # shellcheck disable=SC2086
    cat "$source"/selfhost/scargox-stage3.b64.part* | base64 -d > "$tmp_dest/selfhost/scargox-stage3" \
        || die "failed to decode selfhost/scargox-stage3.b64.part* (needs base64)"
fi
[ -s "$tmp_dest/selfhost/scargox-stage3" ] || die "compiler binary is empty after copy/decode"
chmod +x "$tmp_dest/selfhost/scargox-stage3"

# Compiler source, for transparency / self-host rebuilds.
for f in "$source"/selfhost/*.scargox; do
    [ -f "$f" ] && cp "$f" "$tmp_dest/selfhost/"
done

cp -R "$source/libraries" "$tmp_dest/libraries"
if [ -d "$source/examples" ]; then
    cp -R "$source/examples" "$tmp_dest/examples"
fi
for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE; do
    [ -f "$source/$f" ] && cp "$source/$f" "$tmp_dest/$f"
done
if [ -d "$source/packaging" ]; then
    mkdir -p "$tmp_dest/packaging"
    for f in "$source"/packaging/*.md "$source"/packaging/*.sh "$source"/packaging/*.ps1; do
        [ -f "$f" ] && cp "$f" "$tmp_dest/packaging/"
    done
fi

stage3_sha=""
if command -v sha256sum >/dev/null 2>&1; then
    stage3_sha=$(sha256sum "$tmp_dest/selfhost/scargox-stage3" | awk '{print $1}')
fi

{
    printf 'name=scargox\n'
    printf 'host-platform=%s-%s\n' "$os" "$arch"
    printf 'prefix=%s\n' "$prefix"
    printf 'compiler=selfhost/scargox-stage3\n'
    [ -n "$stage3_sha" ] && printf 'compiler-sha256=%s\n' "$stage3_sha"
    printf 'installed-by=packaging/install.sh\n'
} > "$tmp_dest/INSTALL-MANIFEST.txt"

# Swap into place.
rm -rf "$dest"
mkdir -p "$prefix/lib"
mv "$tmp_dest" "$dest"
trap - EXIT INT TERM

ln -sfn ../lib/scargox/scargox "$link"

printf '\nInstalled Scargox to %s\n' "$dest"
printf 'Command: %s\n' "$link"
case ":$PATH:" in
    *":$bindir:"*)
        printf '%s is already on your PATH. Try: scargox --help\n' "$bindir" ;;
    *)
        printf '%s is not on your PATH yet. Add it, e.g.:\n' "$bindir"
        printf '  export PATH="%s:$PATH"\n' "$bindir"
        printf 'Then try: scargox --help\n' ;;
esac
printf 'Verify the layout (does not run the compiler): sh %s/packaging/verify-install.sh --prefix %s\n' "$dest" "$prefix"
printf 'Uninstall: sh %s/packaging/uninstall.sh --prefix %s\n' "$dest" "$prefix"
