#!/bin/sh
# Verify a Scargox dist/ folder built by make-release-all.sh.
# Scargox by Vihan Labs.
#
# Checks, per archive: .sha256 verifies, exactly one top folder,
# RELEASE-MANIFEST.txt platform/version/status lines present,
# compiler binary format+arch matches the platform (header bytes),
# libraries/ non-empty, per-file SHA256SUMS inside verifies, and
# no stray platform claims (Mac/Termux must say proof pending).
# Extracts to a temp dir; executes nothing from the archives.
#
# Usage: sh verify-release.sh [DIST_DIR]   (default: ./dist here)

set -eu
prog=verify-release.sh
dist=${1:-}
script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
[ -n "$dist" ] || dist="$script_dir/dist"
[ -d "$dist" ] || { printf '%s: error: dist dir not found: %s\n' "$prog" "$dist" >&2; exit 1; }
dist=$(CDPATH= cd -- "$dist" && pwd)

fail=0
note() { printf '%s\n' "$*"; }
bad() { printf 'FAIL: %s\n' "$*" >&2; fail=1; }

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}'
    else printf 'neither sha256sum nor shasum found\n' >&2; exit 1; fi
}

work=$(mktemp -d "${TMPDIR:-/tmp}/scargox-verify.XXXXXX")
trap 'rm -rf "$work"' EXIT INT TERM

found=0
for archive in "$dist"/scargox-*.tar.gz "$dist"/scargox-*.zip; do
    [ -f "$archive" ] || continue
    found=$((found + 1))
    base=$(basename "$archive")
    note "== $base ($(wc -c < "$archive" | tr -d ' ') bytes)"

    if [ ! -f "$archive.sha256" ]; then
        bad "$base has no .sha256 beside it"
        continue
    fi
    expected=$(awk '{print $1}' "$archive.sha256" | head -n 1)
    actual=$(sha256_of "$archive")
    if [ "$actual" = "$expected" ]; then note "   sha256 OK $actual"
    else bad "$base sha256 mismatch: file says $expected, actual $actual"; fi

    rm -rf "$work/x"; mkdir -p "$work/x"
    case "$base" in
        *.tar.gz) tar -xzf "$archive" -C "$work/x" || { bad "$base does not extract"; continue; } ;;
        *.zip)    python3 -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$archive" "$work/x" \
                      || { bad "$base does not extract"; continue; } ;;
    esac
    tops=$(find "$work/x" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
    [ "$tops" = 1 ] || { bad "$base does not contain exactly one top folder"; continue; }
    root=$(find "$work/x" -mindepth 1 -maxdepth 1 -type d)
    topname=$(basename "$root")

    manifest="$root/RELEASE-MANIFEST.txt"
    [ -f "$manifest" ] || { bad "$base missing RELEASE-MANIFEST.txt"; continue; }
    platform=$(sed -n 's/^host-platform=//p' "$manifest" | head -n 1)
    version=$(sed -n 's/^version=//p' "$manifest" | head -n 1)
    status=$(sed -n 's/^platform-status=//p' "$manifest" | head -n 1)
    compiler=$(sed -n 's/^compiler=//p' "$manifest" | head -n 1)
    note "   platform=$platform version=$version compiler=$compiler"
    note "   status: $status"
    [ "$topname" = "scargox-$version-$platform" ] \
        || bad "top folder $topname != scargox-$version-$platform"
    grep -q '^signed=unsigned$' "$manifest" || bad "$base manifest does not say signed=unsigned"
    case "$platform" in
        macos-arm64)
            case "$status" in *pending*) ;; *) bad "macos-arm64 status must say proof pending" ;; esac ;;
        linux-arm64)
            case "$status" in *pending*) ;; *) bad "linux-arm64 status must say proof pending" ;; esac ;;
        windows-x86_64)
            case "$status" in *1f0782d*) ;; *) bad "windows status must cite the 1f0782d proof" ;; esac ;;
    esac

    [ -s "$root/$compiler" ] || { bad "$base compiler $compiler missing/empty"; continue; }
    python3 - "$root/$compiler" "$platform" <<'PYEOF' || bad "$base compiler header does not match $platform"
import struct, sys
path, want = sys.argv[1], sys.argv[2]
head = open(path, "rb").read(4096)
ok = False
if want == "windows-x86_64":
    pe = struct.unpack_from("<I", head, 0x3C)[0] if head[:2] == b"MZ" else -1
    data = open(path, "rb").read()
    ok = pe > 0 and data[pe:pe+4] == b"PE\0\0" and struct.unpack_from("<H", data, pe+4)[0] == 0x8664
elif want == "macos-arm64":
    ok = head[:4] == b"\xcf\xfa\xed\xfe" and struct.unpack_from("<I", head, 4)[0] == 0x0100000C
elif want in ("linux-x86_64", "linux-arm64"):
    want_m = 62 if want == "linux-x86_64" else 183
    ok = head[:4] == b"\x7fELF" and struct.unpack_from("<H", head, 18)[0] == want_m
print("   compiler header OK for " + want if ok else "   compiler header MISMATCH for " + want)
sys.exit(0 if ok else 1)
PYEOF

    lib_count=$(find "$root/libraries" -maxdepth 1 -name '*.scargox' 2>/dev/null | wc -l | tr -d ' ')
    note "   libraries (top-level): $lib_count"
    [ "$lib_count" -gt 0 ] || bad "$base libraries/ empty"

    if [ -f "$root/SHA256SUMS" ]; then
        if (cd "$root" && sha256sum -c SHA256SUMS >/dev/null 2>&1) \
           || (cd "$root" && shasum -a 256 -c SHA256SUMS >/dev/null 2>&1); then
            note "   inner SHA256SUMS OK"
        else
            bad "$base inner SHA256SUMS does not verify"
        fi
    else
        bad "$base missing inner SHA256SUMS"
    fi
done

[ "$found" -gt 0 ] || { printf '%s: error: no scargox archives in %s\n' "$prog" "$dist" >&2; exit 1; }

if [ -f "$dist/SHA256SUMS" ]; then
    if (cd "$dist" && sha256sum -c SHA256SUMS >/dev/null 2>&1) \
       || (cd "$dist" && shasum -a 256 -c SHA256SUMS >/dev/null 2>&1); then
        note "== dist/SHA256SUMS OK"
    else
        bad "dist/SHA256SUMS does not verify"
    fi
fi

if [ "$fail" = 1 ]; then
    printf 'verify-release: FAILURES above\n' >&2
    exit 1
fi
note "verify-release: all $found archive(s) OK (structure + checksums; execution proof is per-platform, see manifest status)"
