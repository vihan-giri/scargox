#!/bin/sh
# Build a versioned, checksummed Scargox release tarball for the one
# compiler-host platform that exists today: Linux x86_64.
#
#   scargox-<version>-linux-x86_64.tar.gz
#   scargox-<version>-linux-x86_64.tar.gz.sha256
#
# The tarball contains an allowlist only (launcher, prebuilt stage3
# compiler, compiler source, libraries, examples, packaging scripts
# and docs, licences, README). It never contains .git, dist/,
# verification folders, caches or build junk. The compiler binary is
# copied (or decoded from the shipped base64 seed parts); it is NOT
# executed by this script.
#
# There is deliberately no default version: the repo has no version
# file today, and inventing one here would be a false claim. Pass the
# real release version explicitly.
#
# Usage:
#   sh packaging/make-release.sh --version 0.1.0 [--source DIR]
#                                [--out DIR] [--dry-run]
#
# Reproducibility: file order, owner/group and mtime are normalised
# (mtime from SOURCE_DATE_EPOCH, default 0) and gzip -n is used, so
# the same source tree + version should give the same tarball hash
# on the same GNU tar/gzip. That is a goal to verify per release
# (see RELEASE-CHECKLIST.md), not a guarantee across tool versions.

set -eu

prog=make-release.sh
version=""
source=""
out=""
dry_run=0

usage() {
    cat <<'EOF'
Usage: sh packaging/make-release.sh --version VERSION [--source DIR] [--out DIR] [--dry-run]

Build scargox-VERSION-linux-x86_64.tar.gz plus a .sha256 file from a
local checkout. --version is required (no version is invented).
Defaults: --source repo root relative to this script, --out ./dist-release
The compiler binary is copied/decoded, never executed.
EOF
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --version)
            [ $# -ge 2 ] || die "--version needs a value, e.g. --version 0.1.0"
            version=$2; shift 2 ;;
        --source)
            [ $# -ge 2 ] || die "--source needs a directory"
            source=$2; shift 2 ;;
        --out)
            [ $# -ge 2 ] || die "--out needs a directory"
            out=$2; shift 2 ;;
        --dry-run) dry_run=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

[ -n "$version" ] || die "--version is required (the repo has no version file; do not invent one silently)"
case "$version" in
    *[!A-Za-z0-9._-]*|"")
        die "invalid --version '$version' (allowed: letters, digits, dot, underscore, hyphen)" ;;
    .*|-*|*..*)
        die "invalid --version '$version'" ;;
esac

os=$(uname -s); arch=$(uname -m)
[ "$arch" = amd64 ] && arch=x86_64
if [ "$os" != Linux ] || [ "$arch" != x86_64 ]; then
    die "release tarballs are Linux x86_64 only today; this host is $os/$arch (see PLATFORM-MATRIX.md)"
fi

if [ -z "$source" ]; then
    script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
    source=$(dirname -- "$script_dir")
fi
[ -d "$source" ] || die "source directory not found: $source"
source=$(CDPATH= cd -- "$source" && pwd)
[ -f "$source/scargox" ] || die "not a Scargox tree (missing ./scargox): $source"
[ -d "$source/libraries" ] || die "not a Scargox tree (missing libraries/): $source"
[ -d "$source/selfhost" ] || die "not a Scargox tree (missing selfhost/): $source"

have_stage3=0; [ -f "$source/selfhost/scargox-stage3" ] && have_stage3=1
have_b64=0
for part in "$source"/selfhost/scargox-stage3.b64.part*; do
    [ -f "$part" ] && have_b64=1
done
[ "$have_stage3" = 1 ] || [ "$have_b64" = 1 ] \
    || die "no prebuilt compiler: need selfhost/scargox-stage3 or its .b64.part* seed in $source"

command -v tar >/dev/null 2>&1 || die "tar not found"
command -v gzip >/dev/null 2>&1 || die "gzip not found"
command -v sha256sum >/dev/null 2>&1 || die "sha256sum not found"

if [ -z "$out" ]; then out="$(pwd)/dist-release"; fi
case "$out" in
    /*) ;;
    *) out=$(pwd)/$out ;;
esac

name="scargox-$version-linux-x86_64"
tarball="$out/$name.tar.gz"

printf 'Release plan\n'
printf '  version : %s\n' "$version"
printf '  platform: linux-x86_64 (only compiler host today)\n'
printf '  source  : %s\n' "$source"
printf '  tarball : %s\n' "$tarball"
printf '  checksum: %s.sha256\n' "$tarball"
if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing written.\n'
    exit 0
fi

mkdir -p "$out"
stage=$(mktemp -d "${TMPDIR:-/tmp}/scargox-release.XXXXXX")
cleanup() { rm -rf "$stage"; }
trap cleanup EXIT INT TERM
root="$stage/$name"
mkdir -p "$root/selfhost" "$root/packaging"

# Allowlist copy. Anything not named here does not ship.
cp "$source/scargox" "$root/scargox"
chmod +x "$root/scargox"
if [ "$have_stage3" = 1 ]; then
    cp "$source/selfhost/scargox-stage3" "$root/selfhost/scargox-stage3"
else
    # shellcheck disable=SC2086
    cat "$source"/selfhost/scargox-stage3.b64.part* | base64 -d > "$root/selfhost/scargox-stage3" \
        || die "failed to decode selfhost/scargox-stage3.b64.part*"
fi
[ -s "$root/selfhost/scargox-stage3" ] || die "compiler binary is empty after copy/decode"
chmod +x "$root/selfhost/scargox-stage3"

for f in "$source"/selfhost/*.scargox; do
    [ -f "$f" ] && cp "$f" "$root/selfhost/"
done
cp -R "$source/libraries" "$root/libraries"
[ -d "$source/examples" ] && cp -R "$source/examples" "$root/examples"
for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE CONTRIBUTING.md SECURITY.md; do
    [ -f "$source/$f" ] && cp "$source/$f" "$root/$f"
done
if [ -d "$source/packaging" ]; then
    for f in "$source"/packaging/*.md "$source"/packaging/*.sh "$source"/packaging/*.ps1; do
        [ -f "$f" ] && cp "$f" "$root/packaging/"
    done
fi

stage3_sha=$(sha256sum "$root/selfhost/scargox-stage3" | awk '{print $1}')
lib_count=$(find "$root/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
{
    printf 'name=scargox\n'
    printf 'version=%s\n' "$version"
    printf 'host-platform=linux-x86_64\n'
    printf 'compiler=selfhost/scargox-stage3\n'
    printf 'compiler-sha256=%s\n' "$stage3_sha"
    printf 'libraries-top-level=%s\n' "$lib_count"
    printf 'install=sh packaging/install.sh --prefix "$HOME/.local"\n'
} > "$root/RELEASE-MANIFEST.txt"

# Per-file checksums inside the tarball (relative paths, sorted).
(
    cd "$root"
    find . -type f ! -name SHA256SUMS | LC_ALL=C sort | while IFS= read -r f; do
        sha256sum "$f"
    done > SHA256SUMS
)

epoch=${SOURCE_DATE_EPOCH:-0}
case "$epoch" in *[!0-9]*) die "SOURCE_DATE_EPOCH must be a non-negative integer" ;; esac

# Normalise mtimes, then a sorted, owner-normalised tar + gzip -n.
find "$root" -exec touch -d "@$epoch" {} + 2>/dev/null || \
    find "$root" -exec touch -t 197001010000 {} +
(
    cd "$stage"
    tar --sort=name --owner=0 --group=0 --numeric-owner \
        --mtime="@$epoch" -cf - "$name" | gzip -n > "$tarball.tmp"
)
mv "$tarball.tmp" "$tarball"

(
    cd "$out"
    sha256sum "$name.tar.gz" > "$name.tar.gz.sha256"
)

printf '\nBuilt %s\n' "$tarball"
printf 'SHA256: %s\n' "$(awk '{print $1}' "$tarball.sha256")"
printf 'Size: %s bytes\n' "$(wc -c < "$tarball" | tr -d ' ')"
printf 'Libraries (top-level): %s\n' "$lib_count"
printf 'Next: follow packaging/RELEASE-CHECKLIST.md (clean-machine install test, gates, then publish).\n'
printf 'This script did not execute the compiler and did not publish anything.\n'
