#!/bin/sh
# Scargox installer -- macOS (Apple Silicon arm64; no Intel host
# build is shipped or claimed).
#
# Installs a macOS compiler-host release tarball (or an already
# extracted one) for the current user only: no sudo, no network,
# nothing downloaded, and the compiler binary is never executed by
# this script.
#
# Installed layout (mirrors the Linux install.sh prefix layout):
#   $PREFIX/bin/scargox -> ../lib/scargox/scargox   (relative symlink)
#   $PREFIX/lib/scargox/scargox                     Mach-O compiler
#   $PREFIX/lib/scargox/libraries/                  standard libraries
#   $PREFIX/lib/scargox/examples/                   if present
#   $PREFIX/lib/scargox/packaging/                  installers/docs
#   $PREFIX/lib/scargox/INSTALL-MANIFEST.txt
# Default PREFIX is ~/.local. The compiler finds libraries/ beside
# its own binary; because bin/scargox is a symlink, the PATH setup
# below also exports SCARGOX_HOME=$PREFIX/lib/scargox so library
# lookup works whether or not the binary resolves its real path.
# Build cache (compiler's business, not created here):
#   ~/Library/Caches/scargox   (SCARGOX_CACHE overrides)
#
# HONEST STATUS: this installer is real, but it can only install a
# macOS host build -- the shipped `scargox` must be a Mach-O binary
# for this Mac's architecture (ad-hoc signed at minimum on arm64,
# or the kernel kills it: "Killed: 9"). If the tree contains the
# Linux ELF instead, this script refuses. Do not call macOS
# "supported" until a clean-Mac install + hello + library-import
# test has been recorded for that arch.
#
# UNSIGNED / UNNOTARIZED WARNING: this build is not signed with an
# Apple Developer ID and not notarized (free route; no paid Apple
# Developer Program membership yet), so Gatekeeper WILL warn on
# first run ("developer cannot be verified" / "Apple cannot check
# it for malicious software"). That is expected. Verify the release
# .sha256 first, then either:
#   1. try to run `scargox` once, then System Settings ->
#      Privacy & Security -> "Open Anyway" for scargox,
#      authenticate, and run it again (the old right-click -> Open
#      bypass was removed in macOS 15), or
#   2. re-run this installer with --remove-quarantine, which
#      removes com.apple.quarantine from the installed Scargox
#      tree only, after checksum verification.
# Never disable Gatekeeper (no `spctl --master-disable`) for this.
# Every downloaded update is quarantined again, so this repeats.
# Ad-hoc signing (needed for arm64 execution) does NOT satisfy
# Gatekeeper and is not a substitute for notarization.
#
# Usage:
#   sh packaging/install-macos.sh --tarball scargox-<ver>-macos-arm64.tar.gz
#                                 [--sha256 HEX] [--prefix DIR]
#                                 [--add-to-path] [--remove-quarantine]
#                                 [--dry-run] [--force]
#   sh packaging/install-macos.sh [--source DIR] [--prefix DIR] ...
#
# Defaults: --prefix "$HOME/.local" (or $SCARGOX_INSTALL_PREFIX);
#           --source parent folder of packaging/ when it looks like
#           a release tree, else a single macos tarball beside this
#           script or in the current folder.

set -eu

prog=install-macos.sh
prefix=${SCARGOX_INSTALL_PREFIX:-"$HOME/.local"}
source=""
tarball=""
sha256_expected=""
dry_run=0
add_to_path=0
remove_quarantine=0
force=0

usage() {
    cat <<'EOF'
Usage: sh packaging/install-macos.sh --tarball FILE.tar.gz [options]
       sh packaging/install-macos.sh [--source DIR] [options]

Install Scargox (macOS arm64/x86_64 compiler host) for the current
user only. No network, no sudo; the compiler is never executed.
The build is unsigned/unnotarized: Gatekeeper will warn on first
run (see the header of this script for the Open Anyway steps).

  --tarball FILE       release .tar.gz (sha256 verified before
                       extraction when --sha256 or a sibling
                       FILE.sha256 is present)
  --source DIR         already-extracted release root
  --sha256 HEX         expected sha256 of --tarball
  --prefix DIR         install prefix (default ~/.local)
  --add-to-path        append a marked PATH + SCARGOX_HOME block to
                       ~/.zprofile (with backup; idempotent).
                       Default: print the lines, change nothing.
  --remove-quarantine  after checksum verification, remove
                       com.apple.quarantine from the installed
                       tree only (never disables Gatekeeper)
  --force              reinstall over an existing Scargox install
                       even if its manifest looks unusual
  --dry-run            validate and print the plan; install nothing
EOF
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --tarball) [ $# -ge 2 ] || die "--tarball needs a file"; tarball=$2; shift 2 ;;
        --source)  [ $# -ge 2 ] || die "--source needs a directory"; source=$2; shift 2 ;;
        --sha256)  [ $# -ge 2 ] || die "--sha256 needs a hex digest"; sha256_expected=$2; shift 2 ;;
        --prefix)  [ $# -ge 2 ] || die "--prefix needs a directory"; prefix=$2; shift 2 ;;
        --add-to-path) add_to_path=1; shift ;;
        --remove-quarantine) remove_quarantine=1; shift ;;
        --force) force=1; shift ;;
        --dry-run) dry_run=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done
[ -z "$tarball" ] || [ -z "$source" ] || die "--tarball and --source are mutually exclusive"

# --- platform gate ---------------------------------------------------
# SCARGOX_PACKAGING_OS / SCARGOX_PACKAGING_ARCH are test-only overrides
# (same convention as install.sh) so script logic can be exercised
# with mock trees on a Linux host. They prove the script, not a Mac.
os=${SCARGOX_PACKAGING_OS:-$(uname -s)}
arch=${SCARGOX_PACKAGING_ARCH:-$(uname -m)}
[ "$arch" = amd64 ] && arch=x86_64
if [ "$os" != Darwin ]; then
    die "this installer is for macOS; this host is $os/$arch (Linux: use packaging/install.sh; Windows: packaging/install-windows.ps1)"
fi
case "$arch" in
    arm64|x86_64) ;;
    *) die "unsupported Mac architecture: $arch (want arm64 or x86_64)" ;;
esac
platform="macos-$arch"

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}'
    else die "neither sha256sum nor shasum found"; fi
}

# Mach-O magic + arch check on the compiler binary (header read only,
# never executed). Refuses ELF/PE and the wrong Mac arch.
check_macho() {
    # $1 = file
    magic=$(od -An -tx1 -N4 "$1" 2>/dev/null | tr -d ' \n')
    case "$magic" in
        cffaedfe) ;;
        7f454c46) die "$1 is a Linux ELF binary, not a macOS compiler; refusing to fake a macOS install" ;;
        4d5a*)    die "$1 is a Windows PE binary, not a macOS compiler; refusing" ;;
        *) die "$1 is not a 64-bit Mach-O binary (magic $magic); refusing" ;;
    esac
    # cputype is the little-endian u32 at offset 4:
    # arm64 = 0x0100000c -> bytes 0c000001; x86_64 = 0x01000007 -> 07000001.
    cpu=$(od -An -tx1 -j4 -N4 "$1" 2>/dev/null | tr -d ' \n')
    case "$arch:$cpu" in
        arm64:0c000001|x86_64:07000001) ;;
        arm64:07000001) die "$1 is an Intel (x86_64) Mach-O but this Mac is arm64; download the macos-arm64 tarball" ;;
        x86_64:0c000001) die "$1 is an Apple Silicon (arm64) Mach-O but this Mac is x86_64; download the macos-x86_64 tarball" ;;
        *) die "$1 has unknown Mach-O cputype bytes $cpu; refusing" ;;
    esac
}

# --- locate the release tree -----------------------------------------
work=""
cleanup() { [ -n "$work" ] && rm -rf "$work"; }
trap cleanup EXIT INT TERM

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -z "$tarball" ] && [ -z "$source" ]; then
    parent=$(dirname -- "$script_dir")
    if [ -f "$parent/scargox" ] && [ -d "$parent/libraries" ]; then
        source=$parent
    else
        found=""
        for cand in "$script_dir"/../scargox-*-"$platform".tar.gz \
                    "$script_dir"/scargox-*-"$platform".tar.gz \
                    ./scargox-*-"$platform".tar.gz; do
            [ -f "$cand" ] && { [ -z "$found" ] || die "multiple $platform tarballs found; pass --tarball explicitly"; found=$cand; }
        done
        [ -n "$found" ] || die "no release tree or $platform tarball found; pass --tarball FILE or --source DIR"
        tarball=$found
    fi
fi

if [ -n "$tarball" ]; then
    [ -f "$tarball" ] || die "tarball not found: $tarball"
    # Checksum BEFORE extraction: explicit --sha256 wins, else a
    # sibling .sha256 file. No checksum available = loud warning,
    # because for an unsigned build it is the only trust anchor.
    expected=$sha256_expected
    if [ -z "$expected" ] && [ -f "$tarball.sha256" ]; then
        expected=$(awk '{print $1}' "$tarball.sha256" | head -n 1)
    fi
    actual=$(sha256_of "$tarball")
    if [ -n "$expected" ]; then
        expected=$(printf '%s' "$expected" | tr 'A-F' 'a-f')
        [ "$actual" = "$expected" ] \
            || die "sha256 mismatch for $tarball: expected $expected, got $actual -- do not install this file"
        printf 'sha256 verified: %s\n' "$actual"
    else
        printf 'WARNING: no --sha256 and no %s.sha256; cannot verify this unsigned download.\n' "$tarball" >&2
        printf '         Its sha256 is %s -- compare it with the release page before continuing.\n' "$actual" >&2
    fi
    # Tar-slip guard: no absolute or .. entries, no symlinks/hardlinks.
    listing=$(tar -tzf "$tarball") || die "cannot list tarball: $tarball"
    printf '%s\n' "$listing" | while IFS= read -r entry; do
        case "$entry" in
            /*|../*|*/../*|*/..) printf '%s: error: unsafe tar entry: %s\n' "$prog" "$entry" >&2; exit 1 ;;
        esac
    done || die "tarball contains unsafe paths; refusing to extract"
    if tar -tvzf "$tarball" | grep -q '^[lh]'; then
        die "tarball contains symlink/hardlink entries; refusing to extract"
    fi
    work=$(mktemp -d "${TMPDIR:-/tmp}/scargox-install.XXXXXX")
    tar -xzf "$tarball" -C "$work" || die "failed to extract $tarball"
    # Accept one top folder (the release shape) or a flat tree.
    if [ -f "$work/scargox" ]; then
        source=$work
    else
        tops=$(find "$work" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
        [ "$tops" = 1 ] || die "tarball does not contain a single scargox-<version>-$platform/ folder"
        source=$(find "$work" -mindepth 1 -maxdepth 1 -type d)
    fi
fi

[ -d "$source" ] || die "source directory not found: $source"
source=$(CDPATH= cd -- "$source" && pwd)
[ -f "$source/scargox" ] || die "not a Scargox release tree (missing ./scargox): $source"
[ -s "$source/scargox" ] || die "compiler binary is empty: $source/scargox"
[ -d "$source/libraries" ] || die "not a Scargox release tree (missing libraries/): $source"
lib_count=$(find "$source/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
[ "$lib_count" -gt 0 ] || die "libraries/ has no top-level .scargox files: $source/libraries"
check_macho "$source/scargox"

# Release manifest, when present, must agree with this machine.
version=unknown
if [ -f "$source/RELEASE-MANIFEST.txt" ]; then
    rel_platform=$(sed -n 's/^host-platform=//p' "$source/RELEASE-MANIFEST.txt" | head -n 1)
    [ -z "$rel_platform" ] || [ "$rel_platform" = "$platform" ] \
        || die "release is for $rel_platform but this Mac is $platform; download the $platform tarball"
    v=$(sed -n 's/^version=//p' "$source/RELEASE-MANIFEST.txt" | head -n 1)
    [ -n "$v" ] && version=$v
fi

# --- validate prefix ---------------------------------------------------
[ -n "$prefix" ] || die "empty --prefix"
case "$prefix" in
    /|"$HOME"|"$HOME"/) die "refusing unsafe --prefix: $prefix (use e.g. \$HOME/.local)" ;;
esac
case "$prefix" in /*) ;; *) prefix=$(pwd)/$prefix ;; esac
prefix=${prefix%/}
[ -n "$prefix" ] || die "refusing unsafe --prefix: /"
dest="$prefix/lib/scargox"
bindir="$prefix/bin"
link="$bindir/scargox"

if [ -e "$dest" ] && [ ! -f "$dest/INSTALL-MANIFEST.txt" ] && [ "$force" != 1 ]; then
    die "$dest already exists and has no INSTALL-MANIFEST.txt; refusing to overwrite a directory this installer did not create (pass --force only if you are sure)"
fi
if [ -e "$link" ] && [ ! -L "$link" ]; then
    die "$link exists and is not a symlink; refusing to replace it"
fi
if [ -L "$link" ]; then
    target=$(readlink "$link")
    case "$target" in
        ../lib/scargox/scargox|"$dest/scargox") ;;
        *) [ "$force" = 1 ] || die "$link points at $target, not at $dest; refusing to replace it (pass --force only if you are sure)" ;;
    esac
fi

printf 'Install plan\n'
printf '  platform : %s\n' "$platform"
printf '  version  : %s\n' "$version"
printf '  source   : %s\n' "$source"
printf '  compiler : %s (Mach-O %s, %s top-level libraries)\n' "$source/scargox" "$arch" "$lib_count"
printf '  install  : %s\n' "$dest"
printf '  command  : %s -> ../lib/scargox/scargox\n' "$link"
printf '  signed   : unsigned/unnotarized -- Gatekeeper will warn on first run\n'
if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing installed, PATH untouched.\n'
    exit 0
fi

# --- staged copy, then swap --------------------------------------------
mkdir -p "$prefix/lib" "$bindir"
tmp_dest="$prefix/lib/scargox.tmp.$$"
rm -rf "$tmp_dest"
mkdir -p "$tmp_dest"
cp "$source/scargox" "$tmp_dest/scargox"
chmod +x "$tmp_dest/scargox"
cp -R "$source/libraries" "$tmp_dest/libraries"
[ -d "$source/examples" ] && cp -R "$source/examples" "$tmp_dest/examples"
[ -d "$source/packaging" ] && cp -R "$source/packaging" "$tmp_dest/packaging"
for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE RELEASE-MANIFEST.txt SHA256SUMS; do
    [ -f "$source/$f" ] && cp "$source/$f" "$tmp_dest/$f"
done
{
    printf 'name=scargox\n'
    printf 'version=%s\n' "$version"
    printf 'host-platform=%s\n' "$platform"
    printf 'prefix=%s\n' "$prefix"
    printf 'compiler=scargox\n'
    printf 'compiler-sha256=%s\n' "$(sha256_of "$tmp_dest/scargox")"
    printf 'libraries-top-level=%s\n' "$lib_count"
    printf 'signed=unsigned\n'
    printf 'installed-by=packaging/install-macos.sh\n'
} > "$tmp_dest/INSTALL-MANIFEST.txt"

old_dest="$prefix/lib/scargox.old.$$"
rm -rf "$old_dest"
[ -e "$dest" ] && mv "$dest" "$old_dest"
mv "$tmp_dest" "$dest"
rm -rf "$old_dest"
ln -sfn ../lib/scargox/scargox "$link"

# Codesign presence: unsigned arm64 binaries are killed by the kernel.
# Report honestly; never fake a signature here.
if command -v codesign >/dev/null 2>&1; then
    if codesign -dv "$dest/scargox" >/dev/null 2>&1; then
        printf 'codesign: signature present (ad-hoc at minimum; not notarization)\n'
    else
        printf 'WARNING: %s has NO code signature.\n' "$dest/scargox" >&2
        if [ "$arch" = arm64 ]; then
            printf '         On Apple Silicon an unsigned binary is killed on launch ("Killed: 9").\n' >&2
            printf '         This build must be ad-hoc signed by its builder before it can run.\n' >&2
        fi
    fi
fi

# Quarantine: detect, and remove only from the install tree and only
# when explicitly asked (checksum was verified above for tarballs).
if command -v xattr >/dev/null 2>&1; then
    if xattr -p com.apple.quarantine "$dest/scargox" >/dev/null 2>&1; then
        if [ "$remove_quarantine" = 1 ]; then
            xattr -dr com.apple.quarantine "$dest" 2>/dev/null || true
            xattr -d com.apple.quarantine "$link" 2>/dev/null || true
            printf 'quarantine: removed from the installed Scargox tree only\n'
        else
            printf 'quarantine: present (downloaded file). Gatekeeper will warn on first run;\n'
            printf '            use System Settings -> Privacy & Security -> Open Anyway,\n'
            printf '            or re-run with --remove-quarantine after verifying the sha256.\n'
        fi
    fi
fi

printf '\nInstalled Scargox %s (%s) to %s\n' "$version" "$platform" "$dest"
printf 'Unsigned/unnotarized build: Gatekeeper warning on first run is expected;\n'
printf 'verify the release sha256, then Open Anyway (never disable Gatekeeper).\n'

# --- PATH ---------------------------------------------------------------
path_line="export PATH=\"$bindir:\$PATH\""
home_line="export SCARGOX_HOME=\"$dest\""
if [ "$add_to_path" = 1 ]; then
    profile="$HOME/.zprofile"
    marker='# >>> scargox (added by install-macos.sh) >>>'
    if [ -f "$profile" ] && grep -qF "$marker" "$profile"; then
        printf '\n%s already has a scargox block; leaving it unchanged.\n' "$profile"
        printf 'If you changed --prefix, update that block to:\n  %s\n  %s\n' "$path_line" "$home_line"
    else
        backup_note=""
        if [ -f "$profile" ]; then
            cp "$profile" "$profile.scargox-backup"
            backup_note=" (backup: $profile.scargox-backup)"
        fi
        {
            printf '\n%s\n' "$marker"
            printf '%s\n' "$path_line"
            printf '%s\n' "$home_line"
            printf '# <<< scargox <<<\n'
        } >> "$profile"
        printf '\nAdded PATH + SCARGOX_HOME block to %s%s.\n' "$profile" "$backup_note"
        printf 'Open a new terminal, then run: scargox --version\n'
    fi
else
    printf '\nTo use it from a new terminal, add these lines to ~/.zprofile\n'
    printf '(or re-run with --add-to-path):\n  %s\n  %s\n' "$path_line" "$home_line"
    printf 'Then: scargox --version\n'
fi
printf 'Uninstall: rm "%s" and rm -rf "%s" (plus the ~/.zprofile block if added).\n' "$link" "$dest"
