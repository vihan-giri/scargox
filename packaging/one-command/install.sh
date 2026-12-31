#!/bin/sh
# Scargox one-command installer -- Linux x86_64, Linux/Termux ARM64,
# macOS Apple Silicon (arm64).  Scargox by Vihan Labs.
#
# DRAFT: this script is not published yet.  The one-command form
# below starts working only after a maintainer publishes the
# release archives + this script (see README.md in this folder):
#
#   curl -fsSL https://raw.githubusercontent.com/vihan-giri/scargox/main/install.sh | sh
#
# Termux (Android ARM64), if curl is missing first:  pkg install curl
#   curl -fsSL https://raw.githubusercontent.com/vihan-giri/scargox/main/install.sh | sh
#
# What it does, and nothing else:
#   1. detects OS/arch (refuses platforms with no host build),
#   2. downloads ONE prebuilt archive + its .sha256 from the
#      release base URL, and FAILS CLOSED if the checksum file is
#      missing or does not match (builds are unsigned; the sha256
#      is the trust anchor),
#   3. checks the archive for unsafe paths, checks the compiler
#      binary format/arch by header bytes, and checks the release
#      manifest agrees with this machine,
#   4. installs per-user (no sudo): compiler + libraries/ together
#      under $PREFIX/lib/scargox/, plus a small wrapper at
#      $PREFIX/bin/scargox.  A wrapper, not a symlink: the compiler
#      finds libraries/ beside its own binary or via SCARGOX_HOME,
#      and a symlink in bin/ breaks that lookup (verified), so the
#      wrapper sets SCARGOX_HOME and execs the real binary.
#   5. adds a marked PATH block to your shell profile (unless
#      --no-path; Termux needs none, $PREFIX/bin is already on PATH),
#   6. smoke-tests the install: `scargox --version` and a hello
#      program that also imports a standard library (unless
#      --no-smoke).  A failed smoke test exits non-zero and says so;
#      it never prints "installed OK" over a broken binary.
#
# Honest platform status (2026-12-31):
#   * Linux x86_64: full and proven.
#   * Windows x86_64: use install.ps1.  Compiler host proven on
#     real Windows (os-equal run #11, 2026-12-29, commit 1f0782d).
#   * macOS arm64: host built, real-Mac proof PENDING (no GitHub
#     Mac runner went green yet).  Unsigned/unnotarized: Gatekeeper
#     will warn.  Verify the sha256, then System Settings ->
#     Privacy & Security -> Open Anyway.  Never disable Gatekeeper.
#     (curl downloads usually carry no quarantine flag, unlike
#     browser downloads; if yours does, --remove-quarantine removes
#     it from the installed Scargox tree only, after checksum
#     verification.)
#   * Linux/Termux ARM64: compiler host cross-built and
#     structure-verified; real Termux device proof PENDING.
#     The binary is a static, syscall-only AArch64 ELF (no dynamic
#     linker), which is the shape Termux can exec from $PREFIX.
#   * macOS Intel, Windows ARM64, 32-bit anything: no host build;
#     this script refuses instead of installing a wrong binary.
#
# Options (with curl:  curl -fsSL URL | sh -s -- --no-path):
#   --version V        release version (default $SCARGOX_VERSION or 5.0)
#   --base URL|DIR     release base: https URL, file:// URL, or a
#                      local directory (default $SCARGOX_RELEASE_BASE
#                      or the GitHub Releases URL for the version)
#   --prefix DIR       install prefix (default $SCARGOX_INSTALL_PREFIX,
#                      else $PREFIX on Termux, else ~/.local)
#   --no-path          do not edit the shell profile; print the line
#   --no-smoke         skip the --version + hello smoke test
#   --remove-quarantine  macOS only: after checksum verification,
#                      remove com.apple.quarantine from the install
#   --dry-run          detect + print the plan; download/install nothing
#   --help             this text
#
# Uninstall: sh uninstall.sh (same folder / inside the archive),
# or remove $PREFIX/bin/scargox and $PREFIX/lib/scargox/ plus the
# marked profile block.

set -eu

prog=install.sh
version=${SCARGOX_VERSION:-5.0}
base=${SCARGOX_RELEASE_BASE:-}
prefix=${SCARGOX_INSTALL_PREFIX:-}
no_path=0
no_smoke=0
remove_quarantine=0
dry_run=0

usage() {
    if [ -f "$0" ]; then
        sed -n '2,80p' "$0" | sed 's/^# \{0,1\}//'
    fi
    printf '\nUsage: sh install.sh [--version V] [--base URL|DIR] [--prefix DIR]\n'
    printf '                     [--no-path] [--no-smoke] [--remove-quarantine] [--dry-run]\n'
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --version) [ $# -ge 2 ] || die "--version needs a value"; version=$2; shift 2 ;;
        --base)    [ $# -ge 2 ] || die "--base needs a URL or directory"; base=$2; shift 2 ;;
        --prefix)  [ $# -ge 2 ] || die "--prefix needs a directory"; prefix=$2; shift 2 ;;
        --no-path) no_path=1; shift ;;
        --no-smoke) no_smoke=1; shift ;;
        --remove-quarantine) remove_quarantine=1; shift ;;
        --dry-run) dry_run=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

case "$version" in
    *[!A-Za-z0-9._-]*|"") die "invalid --version '$version'" ;;
    .*|-*|*..*) die "invalid --version '$version'" ;;
esac
# Release tags are v<version>; the archive name carries <version>.
tag_version=${version#v}
version=$tag_version

if [ -z "$base" ]; then
    base="https://github.com/vihan-giri/scargox/releases/download/v$version"
fi
base=${base%/}

# --- platform detection -------------------------------------------------
# SCARGOX_INSTALL_OS / SCARGOX_INSTALL_ARCH are test-only overrides so
# refusal and dry-run paths can be exercised on one machine.  They
# prove the script's logic, never that a binary runs on that OS.
os=${SCARGOX_INSTALL_OS:-$(uname -s)}
arch=${SCARGOX_INSTALL_ARCH:-$(uname -m)}
case "$arch" in amd64) arch=x86_64 ;; arm64) [ "$os" = Linux ] && arch=aarch64 ;; esac

is_termux=0
if [ -n "${TERMUX_VERSION:-}" ]; then is_termux=1; fi
case "${PREFIX:-}" in *com.termux*) is_termux=1 ;; esac

platform=""
status=""
case "$os:$arch" in
    Linux:x86_64)
        platform=linux-x86_64
        status="full and proven" ;;
    Linux:aarch64)
        platform=linux-arm64
        if [ "$is_termux" = 1 ]; then
            status="Termux ARM64: cross-built, structure-verified; real-device proof pending"
        else
            status="Linux ARM64: cross-built, structure-verified; real-device proof pending"
        fi ;;
    Darwin:arm64|Darwin:aarch64)
        platform=macos-arm64
        status="built; real-Mac proof pending (no Mac runner green yet); unsigned, Gatekeeper will warn" ;;
    Darwin:x86_64)
        die "no macOS Intel (x86_64) Scargox host build exists; refusing to install the Apple Silicon binary. Nothing was installed." ;;
    *)
        die "no Scargox compiler-host build for $os/$arch (supported: Linux x86_64, Linux/Termux ARM64, macOS arm64; Windows x86_64 uses install.ps1). Nothing was installed." ;;
esac

archive="scargox-$version-$platform.tar.gz"

# --- prefix ---------------------------------------------------------------
if [ -z "$prefix" ]; then
    if [ "$is_termux" = 1 ] && [ -n "${PREFIX:-}" ]; then
        prefix=$PREFIX
    else
        [ -n "${HOME:-}" ] || die "HOME is not set; pass --prefix DIR"
        prefix="$HOME/.local"
    fi
fi
case "$prefix" in
    /|"${HOME:-/nonexistent}"|"${HOME:-/nonexistent}"/)
        die "refusing unsafe --prefix: $prefix (use e.g. ~/.local; on Termux the default \$PREFIX)" ;;
esac
case "$prefix" in /*) ;; *) prefix=$(pwd)/$prefix ;; esac
prefix=${prefix%/}
[ -n "$prefix" ] || die "refusing unsafe --prefix: /"

dest="$prefix/lib/scargox"
bindir="$prefix/bin"
wrapper="$bindir/scargox"

printf 'Scargox %s installer (by Vihan Labs)\n' "$version"
printf '  platform : %s (%s)\n' "$platform" "$status"
printf '  archive  : %s\n' "$archive"
printf '  from     : %s/%s\n' "$base" "$archive"
printf '  prefix   : %s\n' "$prefix"
printf '  command  : %s (wrapper -> %s/scargox)\n' "$wrapper" "$dest"
printf '  signed   : unsigned; sha256 verification is mandatory\n'
if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing downloaded or installed.\n'
    exit 0
fi

# --- tools ------------------------------------------------------------------
sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}'
    else die "neither sha256sum nor shasum found; cannot verify the unsigned download"; fi
}
command -v tar >/dev/null 2>&1 || die "tar not found (Termux: pkg install tar)"

work=$(mktemp -d "${TMPDIR:-/tmp}/scargox-install.XXXXXX")
cleanup() { rm -rf "$work"; }
trap cleanup EXIT INT TERM

# --- fetch archive + checksum (fail closed) ---------------------------------
fetch() {
    # $1 = file name under $base, $2 = destination path
    case "$base" in
        file://*)
            src=${base#file://}/$1
            [ -f "$src" ] || die "not found: $src"
            cp "$src" "$2" ;;
        http://*|https://*)
            if command -v curl >/dev/null 2>&1; then
                curl -fsSL "$base/$1" -o "$2" || die "download failed: $base/$1 (is the release published yet?)"
            elif command -v wget >/dev/null 2>&1; then
                wget -q -O "$2" "$base/$1" || die "download failed: $base/$1 (is the release published yet?)"
            else
                die "neither curl nor wget found (Termux: pkg install curl)"
            fi ;;
        *)
            # Plain local directory (offline install / tests).
            [ -f "$base/$1" ] || die "not found: $base/$1"
            cp "$base/$1" "$2" ;;
    esac
}

printf 'Downloading %s ...\n' "$archive"
fetch "$archive" "$work/$archive"
fetch "$archive.sha256" "$work/$archive.sha256" \
    || die "checksum file $archive.sha256 missing; refusing an unverifiable unsigned download"
expected=$(awk '{print $1}' "$work/$archive.sha256" | head -n 1 | tr 'A-F' 'a-f')
case "$expected" in
    *[!0-9a-f]*|"") die "checksum file is not a sha256 digest; refusing" ;;
esac
[ "${#expected}" = 64 ] || die "checksum file is not a sha256 digest; refusing"
actual=$(sha256_of "$work/$archive")
[ "$actual" = "$expected" ] \
    || die "sha256 mismatch for $archive: expected $expected, got $actual -- do not install this file"
printf 'sha256 verified: %s\n' "$actual"

# --- archive safety + extraction --------------------------------------------
listing=$(tar -tzf "$work/$archive") || die "cannot list archive: $archive"
printf '%s\n' "$listing" | while IFS= read -r entry; do
    case "$entry" in
        /*|../*|*/../*|*/..)
            printf '%s: error: unsafe archive entry: %s\n' "$prog" "$entry" >&2; exit 1 ;;
    esac
done || die "archive contains unsafe paths; refusing to extract"
if tar -tvzf "$work/$archive" | grep -q '^[lh]'; then
    die "archive contains symlink/hardlink entries; refusing to extract"
fi
mkdir -p "$work/extract"
tar -xzf "$work/$archive" -C "$work/extract" || die "failed to extract $archive"
if [ -f "$work/extract/scargox" ]; then
    src_tree="$work/extract"
else
    tops=$(find "$work/extract" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
    [ "$tops" = 1 ] || die "archive does not contain a single scargox-$version-$platform/ folder"
    src_tree=$(find "$work/extract" -mindepth 1 -maxdepth 1 -type d)
fi

[ -s "$src_tree/scargox" ] || die "not a Scargox release tree (missing ./scargox)"
[ -d "$src_tree/libraries" ] || die "not a Scargox release tree (missing libraries/)"
lib_count=$(find "$src_tree/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
[ "$lib_count" -gt 0 ] || die "libraries/ has no top-level .scargox files"

# Binary header check (read only; the smoke test below is what runs it).
magic=$(od -An -tx1 -N4 "$src_tree/scargox" | tr -d ' \n')
case "$platform:$magic" in
    linux-*:7f454c46) ;;
    macos-arm64:cffaedfe) ;;
    *) die "compiler binary format ($magic) does not match $platform; refusing a wrong-platform install" ;;
esac
if [ "$platform" = linux-x86_64 ] || [ "$platform" = linux-arm64 ]; then
    # ELF e_machine at offset 18, little-endian: 62=x86_64, 183=aarch64.
    machine=$(od -An -tu1 -j18 -N2 "$src_tree/scargox" | awk '{print $1 + $2 * 256}')
    want=62; [ "$platform" = linux-arm64 ] && want=183
    [ "$machine" = "$want" ] || die "ELF machine $machine does not match $platform (want $want); refusing"
fi
if [ "$platform" = macos-arm64 ]; then
    cpu=$(od -An -tx1 -j4 -N4 "$src_tree/scargox" | tr -d ' \n')
    [ "$cpu" = 0c000001 ] || die "Mach-O cputype bytes $cpu are not arm64; refusing"
fi

# Manifest must agree with this machine.
if [ -f "$src_tree/RELEASE-MANIFEST.txt" ]; then
    rel_platform=$(sed -n 's/^host-platform=//p' "$src_tree/RELEASE-MANIFEST.txt" | head -n 1)
    [ -z "$rel_platform" ] || [ "$rel_platform" = "$platform" ] \
        || die "release is for $rel_platform but this machine is $platform"
    rel_version=$(sed -n 's/^version=//p' "$src_tree/RELEASE-MANIFEST.txt" | head -n 1)
    [ -z "$rel_version" ] || [ "$rel_version" = "$version" ] \
        || die "release version $rel_version does not match requested $version"
fi

# --- staged install, then swap ------------------------------------------------
if [ -e "$dest" ] && [ ! -f "$dest/INSTALL-MANIFEST.txt" ]; then
    die "$dest already exists and has no INSTALL-MANIFEST.txt; refusing to overwrite a directory this installer did not create"
fi
if [ -e "$wrapper" ] && [ ! -f "$dest/INSTALL-MANIFEST.txt" ]; then
    # A pre-existing bin/scargox that is not ours: never clobber it.
    if ! grep -q 'scargox wrapper (installed by install.sh)' "$wrapper" 2>/dev/null; then
        die "$wrapper already exists and was not created by this installer; refusing to overwrite it"
    fi
fi

mkdir -p "$prefix/lib" "$bindir"
tmp_dest="$prefix/lib/scargox.tmp.$$"
old_dest="$prefix/lib/scargox.old.$$"
rm -rf "$tmp_dest" "$old_dest"
mkdir -p "$tmp_dest"
cp "$src_tree/scargox" "$tmp_dest/scargox"
chmod +x "$tmp_dest/scargox"
cp -R "$src_tree/libraries" "$tmp_dest/libraries"
for item in examples packaging; do
    [ -d "$src_tree/$item" ] && cp -R "$src_tree/$item" "$tmp_dest/$item"
done
for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE \
         RELEASE-MANIFEST.txt SHA256SUMS ONE-COMMAND-INSTALL.md; do
    [ -f "$src_tree/$f" ] && cp "$src_tree/$f" "$tmp_dest/$f"
done
{
    printf 'name=scargox\n'
    printf 'version=%s\n' "$version"
    printf 'host-platform=%s\n' "$platform"
    printf 'platform-status=%s\n' "$status"
    printf 'prefix=%s\n' "$prefix"
    printf 'compiler=scargox\n'
    printf 'compiler-sha256=%s\n' "$(sha256_of "$tmp_dest/scargox")"
    printf 'archive=%s\n' "$archive"
    printf 'archive-sha256=%s\n' "$actual"
    printf 'libraries-top-level=%s\n' "$lib_count"
    printf 'signed=unsigned\n'
    printf 'installed-by=install.sh\n'
} > "$tmp_dest/INSTALL-MANIFEST.txt"

if [ -e "$dest" ]; then mv "$dest" "$old_dest"; fi
if ! mv "$tmp_dest" "$dest"; then
    [ -e "$old_dest" ] && mv "$old_dest" "$dest"
    die "install failed while moving files into $dest (previous install restored if there was one)"
fi
rm -rf "$old_dest"

# Wrapper (see header: symlink breaks library lookup).  Absolute
# paths are baked in; reinstall after moving the prefix.  On Termux
# the shebang must point at $PREFIX/bin/sh -- there is no /bin/sh.
if [ "$is_termux" = 1 ] && [ -n "${PREFIX:-}" ]; then
    shebang="#!$PREFIX/bin/sh"
else
    shebang='#!/bin/sh'
fi
sq() { printf '%s' "$1" | sed "s/'/'\\\\''/g"; }
{
    printf '%s\n' "$shebang"
    printf '# scargox wrapper (installed by install.sh) -- Scargox by Vihan Labs\n'
    printf 'SCARGOX_HOME=${SCARGOX_HOME:-%s}\n' "'$(sq "$dest")'"
    printf 'export SCARGOX_HOME\n'
    printf "exec '%s' \"\$@\"\n" "$(sq "$dest/scargox")"
} > "$wrapper.tmp.$$"
chmod +x "$wrapper.tmp.$$"
mv "$wrapper.tmp.$$" "$wrapper"

# macOS quarantine: only on request, only the install tree.
if [ "$platform" = macos-arm64 ] && command -v xattr >/dev/null 2>&1; then
    if xattr -p com.apple.quarantine "$dest/scargox" >/dev/null 2>&1; then
        if [ "$remove_quarantine" = 1 ]; then
            xattr -dr com.apple.quarantine "$dest" 2>/dev/null || true
            printf 'quarantine: removed from the installed Scargox tree only\n'
        else
            printf 'quarantine: present. Gatekeeper will warn on first run;\n'
            printf '  System Settings -> Privacy & Security -> Open Anyway,\n'
            printf '  or re-run with --remove-quarantine (sha256 already verified).\n'
        fi
    fi
fi

printf '\nInstalled Scargox %s (%s) to %s\n' "$version" "$platform" "$dest"
case "$platform" in
    macos-arm64)
        printf 'Unsigned/unnotarized: a Gatekeeper warning is expected.\n'
        printf 'Never disable Gatekeeper for Scargox.\n' ;;
    linux-arm64)
        printf 'ARM64 host proof on a real device is still pending; please\n'
        printf 'report the smoke result below exactly as it happens.\n' ;;
esac

# --- PATH ---------------------------------------------------------------------
path_line="export PATH=\"$bindir:\$PATH\""
if [ "$is_termux" = 1 ]; then
    printf '%s is already on PATH in Termux.\n' "$bindir"
elif [ "$no_path" = 1 ]; then
    printf 'PATH not touched (--no-path). Add this line to your shell profile:\n  %s\n' "$path_line"
else
    case "$os" in
        Darwin) profile="$HOME/.zprofile" ;;
        *)      profile="$HOME/.profile" ;;
    esac
    marker='# >>> scargox (added by install.sh) >>>'
    if [ -f "$profile" ] && grep -qF "$marker" "$profile"; then
        printf '%s already has a scargox block; leaving it unchanged.\n' "$profile"
        printf 'If you changed --prefix, update that block to:\n  %s\n' "$path_line"
    else
        if [ -f "$profile" ]; then cp "$profile" "$profile.scargox-backup"; fi
        {
            printf '\n%s\n' "$marker"
            printf '%s\n' "$path_line"
            printf '# <<< scargox <<<\n'
        } >> "$profile"
        printf 'Added PATH block to %s (backup: %s.scargox-backup if it existed).\n' "$profile" "$profile"
        printf 'Open a new terminal, or run: %s\n' "$path_line"
    fi
fi

# --- smoke test -----------------------------------------------------------------
if [ "$no_smoke" = 1 ]; then
    printf 'Smoke test skipped (--no-smoke). Verify yourself: scargox --version\n'
    exit 0
fi
printf 'Smoke test: %s --version\n' "$wrapper"
if ! version_out=$("$wrapper" --version 2>&1); then
    printf '%s: error: installed compiler failed --version:\n%s\n' "$prog" "$version_out" >&2
    case "$platform" in
        macos-arm64) printf 'On macOS this is often Gatekeeper: Open Anyway (see above), then re-run scargox --version.\n' >&2 ;;
        linux-arm64) printf 'On Termux/ARM64 this means the pending real-device proof just failed; report this output.\n' >&2 ;;
    esac
    exit 1
fi
printf '  %s\n' "$version_out"
smoke_src="$work/hello.scargox"
{
    printf 'import "math"\n'
    printf 'print("Hello from Scargox!")\n'
    printf 'print(clamp(150, 0, 100))\n'
} > "$smoke_src"
printf 'Smoke test: hello + library import\n'
if ! smoke_out=$(cd "$work" && "$wrapper" run "$smoke_src" 2>&1); then
    printf '%s: error: hello/library smoke test failed:\n%s\n' "$prog" "$smoke_out" >&2
    exit 1
fi
printf '%s\n' "$smoke_out" | sed 's/^/  /'
case "$smoke_out" in
    *"Hello from Scargox!"*100*) ;;
    *) die "smoke test output was unexpected (see above); install is NOT verified" ;;
esac
printf '\nScargox %s is installed and smoke-verified on %s.\n' "$version" "$platform"
printf 'Try:  scargox --help        (new terminal, so PATH is fresh)\n'
printf 'Uninstall: sh %s/packaging/uninstall.sh --prefix %s\n' "$dest" "$prefix"
