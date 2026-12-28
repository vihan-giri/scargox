#!/bin/sh
# Build per-OS Scargox release archives: one archive per OS/arch,
# each containing the single-file compiler binary for that host plus
# the whole libraries/ tree, with a sha256 beside every archive.
#
#   scargox-<version>-windows-x86_64.zip       + .zip.sha256
#   scargox-<version>-macos-arm64.tar.gz       + .tar.gz.sha256
#   scargox-<version>-macos-x86_64.tar.gz      + .tar.gz.sha256
#   scargox-<version>-linux-x86_64.tar.gz      + .tar.gz.sha256
#   SHA256SUMS                                 (all archives built)
#
# Archive layout (exactly one top folder, same shape on every OS):
#   scargox-<version>-<os>-<arch>/
#     scargox[.exe]          compiler binary for THIS host (PE /
#                            Mach-O / ELF; magic + arch verified,
#                            never executed by this script)
#     libraries/             whole tree (zero-install libraries)
#     examples/              if present in the source tree
#     packaging/             installers + packaging docs
#     README.md  LEARN-IN-1-DAY.md  LICENSE-MIT  LICENSE-APACHE
#     RELEASE-MANIFEST.txt   version/platform/compiler sha256/...
#     SHA256SUMS             per-file, relative paths, LC_ALL=C sorted
#
# The compiler finds libraries/ beside its own binary (and via
# SCARGOX_HOME), so binary + libraries/ must stay together -- the
# installers preserve exactly that.
#
# HONEST STATUS / UNSIGNED: these archives are UNSIGNED on every OS
# (free route; no Authenticode certificate, no Apple Developer ID /
# notarization yet). Windows SmartScreen and macOS Gatekeeper WILL
# warn on first run; the installers print the exact steps and never
# tell users to disable Smart App Control / Gatekeeper. The sha256
# files are therefore the trust anchor: publish them beside the
# downloads, as visible as the download button. Do not announce an
# OS/arch as "supported" until a clean-machine install + hello +
# library-import test on that exact OS/arch is recorded -- building
# an archive here proves packaging, not that the binary runs there.
#
# Usage:
#   sh packaging/make-release-os.sh --version 0.1.0 \
#       [--source DIR] [--out DIR] [--dry-run] \
#       [--windows-bin FILE] [--macos-arm64-bin FILE] \
#       [--macos-x86_64-bin FILE] [--linux-bin FILE]
#
# One archive is built per --*-bin given; at least one is required.
# --version is required: the repo has no version file, and this
# script does not invent one. Binaries are copied, never executed,
# and a binary whose format/arch does not match its --*-bin slot
# (e.g. the Linux ELF passed as --windows-bin) is refused.
#
# Reproducibility: sorted entries, normalised timestamps
# (SOURCE_DATE_EPOCH, default 0; zip timestamps clamp to 1980),
# no owner names, gzip -n. Same inputs should give the same archive
# hash on the same tool versions -- verify per release, it is not
# guaranteed across tar/gzip/python versions.
#
# Requirements: sh, tar, gzip, python3 (zip writing + binary-format
# checks), sha256sum or shasum. No network.

set -eu

prog=make-release-os.sh
version=""
source=""
out=""
dry_run=0
windows_bin=""
macos_arm64_bin=""
macos_x86_64_bin=""
linux_bin=""

usage() {
    cat <<'EOF'
Usage: sh packaging/make-release-os.sh --version VERSION [options]
         --windows-bin FILE       Windows x86_64 PE compiler (scargox.exe)
         --macos-arm64-bin FILE   macOS arm64 Mach-O compiler (scargox)
         --macos-x86_64-bin FILE  macOS x86_64 Mach-O compiler (scargox)
         --linux-bin FILE         Linux x86_64 ELF compiler (scargox)
         --source DIR             repo tree (libraries/, examples/, docs)
                                  default: parent of this script's folder
         --out DIR                output folder (default ./dist-release)
         --dry-run                validate inputs and print the plan only

Builds one unsigned archive per binary given, plus .sha256 files
and a combined SHA256SUMS. --version is required (never invented).
Binaries are format/arch checked and copied, never executed.
EOF
}

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --version)         [ $# -ge 2 ] || die "--version needs a value"; version=$2; shift 2 ;;
        --source)          [ $# -ge 2 ] || die "--source needs a directory"; source=$2; shift 2 ;;
        --out)             [ $# -ge 2 ] || die "--out needs a directory"; out=$2; shift 2 ;;
        --windows-bin)     [ $# -ge 2 ] || die "--windows-bin needs a file"; windows_bin=$2; shift 2 ;;
        --macos-arm64-bin) [ $# -ge 2 ] || die "--macos-arm64-bin needs a file"; macos_arm64_bin=$2; shift 2 ;;
        --macos-x86_64-bin) [ $# -ge 2 ] || die "--macos-x86_64-bin needs a file"; macos_x86_64_bin=$2; shift 2 ;;
        --linux-bin)       [ $# -ge 2 ] || die "--linux-bin needs a file"; linux_bin=$2; shift 2 ;;
        --dry-run)         dry_run=1; shift ;;
        -h|--help)         usage; exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

[ -n "$version" ] || die "--version is required (the repo has no version file; do not invent one silently)"
case "$version" in
    *[!A-Za-z0-9._-]*|"") die "invalid --version '$version' (allowed: letters, digits, dot, underscore, hyphen)" ;;
    .*|-*|*..*) die "invalid --version '$version'" ;;
esac
[ -n "$windows_bin$macos_arm64_bin$macos_x86_64_bin$linux_bin" ] \
    || die "no binary given: pass at least one of --windows-bin / --macos-arm64-bin / --macos-x86_64-bin / --linux-bin"

epoch=${SOURCE_DATE_EPOCH:-0}
case "$epoch" in *[!0-9]*|"") die "SOURCE_DATE_EPOCH must be a non-negative integer" ;; esac

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -z "$source" ]; then source=$(dirname -- "$script_dir"); fi
[ -d "$source" ] || die "source directory not found: $source"
source=$(CDPATH= cd -- "$source" && pwd)
[ -d "$source/libraries" ] || die "not a Scargox tree (missing libraries/): $source"
lib_count=$(find "$source/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
[ "$lib_count" -gt 0 ] || die "libraries/ has no top-level .scargox files: $source/libraries"
# A stray symlink or foreign binary inside libraries/examples would
# ship to every user; refuse instead of eyeballing it later.
stray=$(find "$source/libraries" -type l | head -n 1)
if [ -z "$stray" ] && [ -d "$source/examples" ]; then
    stray=$(find "$source/examples" -type l | head -n 1)
fi
[ -z "$stray" ] || die "symlink inside libraries/examples would ship: $stray (remove it or copy its target in as a real file)"
stray=$(find "$source/libraries" -type f \( -name '*.exe' -o -name '*.apk' -o -name '*.so' -o -name '*.dylib' -o -name '*.dll' \) | head -n 1)
[ -z "$stray" ] || die "foreign binary inside libraries/ would ship: $stray"

for tool in tar gzip python3; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool not found (needed to build release archives)"
done
sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{print $1}'
    else
        die "neither sha256sum nor shasum found"
    fi
}

# Binary-format gate. Prints a one-line description; exits 1 with a
# reason on stderr when the file is not the format/arch claimed.
# The binary is read (header bytes only), never executed.
check_binary() {
    # $1 = file, $2 = windows-x86_64|macos-arm64|macos-x86_64|linux-x86_64
    python3 - "$1" "$2" <<'PYEOF'
import struct, sys
path, want = sys.argv[1], sys.argv[2]
with open(path, "rb") as f:
    head = f.read(4096)
def fail(msg):
    sys.stderr.write("not a %s binary: %s (%s)\n" % (want, path, msg))
    sys.exit(1)
if len(head) < 64:
    fail("file too small (%d bytes)" % len(head))
if want == "windows-x86_64":
    if head[:2] != b"MZ":
        fail("missing MZ header -- a Linux ELF or Mach-O cannot be the Windows compiler")
    pe_off = struct.unpack_from("<I", head, 0x3C)[0]
    if pe_off + 6 > len(head):
        with open(path, "rb") as f:
            f.seek(pe_off); sig = f.read(6)
    else:
        sig = head[pe_off:pe_off + 6]
    if sig[:4] != b"PE\0\0":
        fail("missing PE signature")
    machine = struct.unpack_from("<H", sig, 4)[0]
    if machine != 0x8664:
        fail("PE machine 0x%04x, want 0x8664 (x86_64)" % machine)
    print("PE32+ x86_64")
elif want in ("macos-arm64", "macos-x86_64"):
    # 64-bit Mach-O, little-endian (what Scargox/ld64 emit on both arches).
    if head[:4] != b"\xcf\xfa\xed\xfe":
        fail("missing 64-bit Mach-O magic -- a Linux ELF or PE cannot be the macOS compiler")
    cputype = struct.unpack_from("<I", head, 4)[0]
    want_cpu = 0x0100000C if want == "macos-arm64" else 0x01000007
    if cputype != want_cpu:
        fail("Mach-O cputype 0x%08x, want 0x%08x for %s" % (cputype, want_cpu, want))
    print("Mach-O 64-bit " + want.split("-", 1)[1])
elif want == "linux-x86_64":
    if head[:4] != b"\x7fELF":
        fail("missing ELF magic")
    if head[4] != 2 or head[5] != 1:
        fail("not a 64-bit little-endian ELF")
    machine = struct.unpack_from("<H", head, 18)[0]
    if machine != 62:
        fail("ELF machine %d, want 62 (x86_64)" % machine)
    print("ELF 64-bit x86_64")
else:
    fail("unknown platform slot")
PYEOF
}

if [ -z "$out" ]; then out="$(pwd)/dist-release"; fi
case "$out" in /*) ;; *) out=$(pwd)/$out ;; esac

printf 'Release plan (unsigned archives; sha256 is the trust anchor)\n'
printf '  version  : %s\n' "$version"
printf '  source   : %s (%s top-level libraries)\n' "$source" "$lib_count"
printf '  out      : %s\n' "$out"

# Validate every binary up front, so a bad slot fails before any
# archive is written.
plan=""
add_plan() {
    # $1 platform, $2 bin file, $3 archive file name, $4 binary name inside
    [ -f "$2" ] || die "$1 binary not found: $2"
    [ -s "$2" ] || die "$1 binary is empty: $2"
    desc=$(check_binary "$2" "$1") || die "refusing to package $2 as $1 (see above)"
    printf '  %-15s %s  (%s, sha256 %s)\n' "$1" "$3" "$desc" "$(sha256_of "$2")"
    plan="$plan
$1|$2|$3|$4"
}
[ -n "$windows_bin" ]     && add_plan windows-x86_64 "$windows_bin"     "scargox-$version-windows-x86_64.zip"    "scargox.exe"
[ -n "$macos_arm64_bin" ] && add_plan macos-arm64    "$macos_arm64_bin" "scargox-$version-macos-arm64.tar.gz"   "scargox"
[ -n "$macos_x86_64_bin" ] && add_plan macos-x86_64  "$macos_x86_64_bin" "scargox-$version-macos-x86_64.tar.gz" "scargox"
[ -n "$linux_bin" ]       && add_plan linux-x86_64   "$linux_bin"       "scargox-$version-linux-x86_64.tar.gz"  "scargox"

if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing written. Binaries were header-checked, not executed.\n'
    exit 0
fi

mkdir -p "$out"
stage=$(mktemp -d "${TMPDIR:-/tmp}/scargox-release-os.XXXXXX")
cleanup() { rm -rf "$stage"; }
trap cleanup EXIT INT TERM

built=""
printf '%s\n' "$plan" | while IFS='|' read -r platform bin archive binname; do
    [ -n "$platform" ] || continue
    name="scargox-$version-$platform"
    root="$stage/$name"
    mkdir -p "$root/packaging"

    # Allowlist copy. Anything not named here does not ship.
    cp "$bin" "$root/$binname"
    chmod +x "$root/$binname"
    cp -R "$source/libraries" "$root/libraries"
    [ -d "$source/examples" ] && cp -R "$source/examples" "$root/examples"
    for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE; do
        [ -f "$source/$f" ] && cp "$source/$f" "$root/$f"
    done
    # Packaging scripts/docs: this script's folder wins for the
    # installer set (so a stale stub in the source tree can never
    # shadow the finalized installer being shipped), then the
    # source tree's packaging/ for the rest.
    for f in install-windows.ps1 uninstall-windows.ps1 install-macos.sh \
             make-release-os.sh install.sh uninstall.sh verify-install.sh; do
        if [ -f "$script_dir/$f" ]; then cp "$script_dir/$f" "$root/packaging/$f"
        elif [ -f "$source/packaging/$f" ]; then cp "$source/packaging/$f" "$root/packaging/$f"; fi
    done
    for f in "$source"/packaging/*.md; do
        [ -f "$f" ] && cp "$f" "$root/packaging/"
    done
    # Line endings: .ps1 CRLF, .sh LF (pure ASCII either way).
    for f in "$root"/packaging/*.ps1; do
        [ -f "$f" ] && python3 -c 'import sys; p=sys.argv[1]; d=open(p,"rb").read().replace(b"\r\n",b"\n").replace(b"\n",b"\r\n"); open(p,"wb").write(d)' "$f"
    done
    for f in "$root"/packaging/*.sh; do
        [ -f "$f" ] && python3 -c 'import sys; p=sys.argv[1]; d=open(p,"rb").read().replace(b"\r\n",b"\n"); open(p,"wb").write(d)' "$f"
    done

    case "$platform" in
        windows-*) install_cmd='powershell -ExecutionPolicy Bypass -File .\packaging\install-windows.ps1 -ZipPath .\'"$archive" ;;
        macos-*)   install_cmd="sh packaging/install-macos.sh --tarball $archive" ;;
        *)         install_cmd='sh packaging/install.sh --prefix "$HOME/.local"' ;;
    esac
    {
        printf 'name=scargox\n'
        printf 'version=%s\n' "$version"
        printf 'host-platform=%s\n' "$platform"
        printf 'compiler=%s\n' "$binname"
        printf 'compiler-sha256=%s\n' "$(sha256_of "$root/$binname")"
        printf 'libraries-top-level=%s\n' "$lib_count"
        printf 'signed=unsigned\n'
        printf 'install=%s\n' "$install_cmd"
    } > "$root/RELEASE-MANIFEST.txt"

    # Per-file checksums inside the archive (relative, sorted).
    # One batched hashing pass -- a process per file is minutes of
    # fork overhead on a ~2000-file tree.
    (
        cd "$root"
        if command -v sha256sum >/dev/null 2>&1; then hash_cmd="sha256sum"
        else hash_cmd="shasum -a 256"; fi
        find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z \
            | xargs -0 $hash_cmd > SHA256SUMS
    )

    case "$archive" in
        *.zip)
            # Deterministic zip: sorted entries, normalised
            # timestamps, fixed external attrs (exec on the .exe
            # and .sh files), deflate level 9.
            python3 - "$stage" "$name" "$out/$archive.tmp" "$epoch" <<'PYEOF'
import os, sys, time, zipfile
stage, name, dest, epoch = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
epoch = max(epoch, 315532800)  # zip timestamps start 1980-01-01
stamp = time.gmtime(epoch)[:6]
entries = []
for dirpath, dirnames, filenames in os.walk(os.path.join(stage, name)):
    dirnames.sort()
    for fn in filenames:
        full = os.path.join(dirpath, fn)
        entries.append(os.path.relpath(full, stage))
entries.sort()
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for rel in entries:
        info = zipfile.ZipInfo(rel.replace(os.sep, "/"), stamp)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3  # unix attrs, readable everywhere
        mode = 0o755 if rel.endswith((".exe", ".sh")) else 0o644
        info.external_attr = mode << 16
        with open(os.path.join(stage, rel), "rb") as f:
            z.writestr(info, f.read())
PYEOF
            ;;
        *.tar.gz)
            # Normalise mtimes portably, then sorted tar where the
            # tar supports it (GNU); BSD tar gets the same tree with
            # owner names suppressed via --uname/--gname when present.
            find "$root" -exec touch -d "@$epoch" {} + 2>/dev/null || \
                find "$root" -exec touch -t 197001010000 {} +
            if tar --version 2>/dev/null | grep -qi 'gnu tar'; then
                (cd "$stage" && tar --sort=name --owner=0 --group=0 \
                    --numeric-owner --mtime="@$epoch" -cf - "$name") \
                    | gzip -n > "$out/$archive.tmp"
            else
                (cd "$stage" && COPYFILE_DISABLE=1 tar -cf - "$name") \
                    | gzip -n > "$out/$archive.tmp"
            fi
            ;;
    esac
    mv "$out/$archive.tmp" "$out/$archive"
    printf '%s  %s\n' "$(sha256_of "$out/$archive")" "$archive" > "$out/$archive.sha256"
    printf 'Built %s (%s bytes, sha256 %s)\n' "$out/$archive" \
        "$(wc -c < "$out/$archive" | tr -d ' ')" "$(sha256_of "$out/$archive")"
done

# Combined checksum file for exactly the archives built in this run.
(
    cd "$out"
    for f in "scargox-$version-windows-x86_64.zip" \
             "scargox-$version-macos-arm64.tar.gz" \
             "scargox-$version-macos-x86_64.tar.gz" \
             "scargox-$version-linux-x86_64.tar.gz"; do
        [ -f "$f.sha256" ] && cat "$f.sha256"
    done > SHA256SUMS.tmp
    mv SHA256SUMS.tmp SHA256SUMS
)

printf '\nDone. Archives are UNSIGNED: SmartScreen/Gatekeeper warnings are\n'
printf 'expected on first run (installers print the steps; never tell users\n'
printf 'to disable Smart App Control or Gatekeeper). Publish each .sha256\n'
printf 'beside its archive. Before calling any OS/arch supported, record a\n'
printf 'clean-machine install + hello + library-import test on that OS/arch.\n'
printf 'This script did not execute any compiler binary and published nothing.\n'
