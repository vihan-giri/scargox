#!/bin/sh
# Build ALL prebuilt Scargox release archives from one source tree.
# Scargox by Vihan Labs.
#
#   scargox-<version>-linux-x86_64.tar.gz    + .sha256
#   scargox-<version>-windows-x86_64.zip     + .sha256
#   scargox-<version>-macos-arm64.tar.gz     + .sha256
#   scargox-<version>-linux-arm64.tar.gz     + .sha256  (Linux + Termux)
#   SHA256SUMS                               (all archives built)
#
# How each compiler binary is made (all from the same self-hosted
# Scargox source, selfhost/compiler.scargox, by the Linux x86_64
# stage3 compiler -- no C compiler, no external linker):
#   linux-x86_64   stage3 build compiler.scargox            (native)
#   windows-x86_64 stage3 build compiler.scargox --windows  (PE32+)
#   macos-arm64    stage3 build compiler.scargox --macos    (Mach-O)
#   linux-arm64    stage3 build compiler.scargox --arm64    (AArch64 ELF)
#
# Archive layout (one top folder, same shape everywhere):
#   scargox-<version>-<platform>/
#     scargox[.exe]     compiler for THIS host (magic+arch verified)
#     libraries/        whole tree (compiler finds it beside itself)
#     examples/         if present in the source tree
#     packaging/        install.sh, install.ps1, uninstall.*, this script
#     README.md  LEARN-IN-1-DAY.md  LICENSE-MIT  LICENSE-APACHE
#     ONE-COMMAND-INSTALL.md
#     RELEASE-MANIFEST.txt   version/platform/status/compiler sha256
#     SHA256SUMS             per-file, relative, sorted
#
# HONEST STATUS baked into every manifest:
#   linux-x86_64   full and proven (native rebuild is checked
#                  against the shipped stage3; byte-identical is
#                  reported when true, never assumed)
#   windows-x86_64 compiler host proven on real Windows
#                  (os-equal run #11, 2026-12-29, commit 1f0782d);
#                  a NEW build from a newer tree is structure-
#                  verified here and still wants a clean-Windows
#                  smoke before announcement
#   macos-arm64    built, real-Mac proof PENDING (no GitHub Mac
#                  runner has gone green); unsigned/unnotarized,
#                  Gatekeeper will warn
#   linux-arm64    built, structure-verified; real Termux/Linux
#                  ARM64 device proof PENDING for the compiler host
# Builds are UNSIGNED on every OS (free route).  SmartScreen and
# Gatekeeper warnings are expected; the .sha256 files are the trust
# anchor and must be published beside the downloads.  Never tell
# users to disable Smart App Control or Gatekeeper.
#
# This script publishes NOTHING.  Uploading a release is a separate,
# explicitly approved step (see README.md / REPORT.md).
#
# Usage:
#   sh make-release-all.sh --source DIR [--version V] [--out DIR]
#                          [--platforms a,b,c] [--dry-run]
#   --source     Scargox tree (default: parent of this script's
#                folder, i.e. packaging/ inside a checkout)
#   --version    default: parsed from `stage3 --version`
#                (e.g. "Scargox v5.0" -> 5.0); an explicit version
#                that disagrees with the binary is refused
#   --out        default: ./dist next to this script
#   --platforms  comma list from linux-x86_64,windows-x86_64,
#                macos-arm64,linux-arm64 (default: all four)
#
# Requirements: Linux x86_64 host, sh, tar, gzip, python3,
# sha256sum or shasum.  No network.  Each cross-build takes
# roughly 15-60 s on a small machine.

set -eu
prog=make-release-all.sh
source=""
version=""
out=""
platforms="linux-x86_64,windows-x86_64,macos-arm64,linux-arm64"
dry_run=0

die() { printf '%s: error: %s\n' "$prog" "$1" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --source)    [ $# -ge 2 ] || die "--source needs a directory"; source=$2; shift 2 ;;
        --version)   [ $# -ge 2 ] || die "--version needs a value"; version=$2; shift 2 ;;
        --out)       [ $# -ge 2 ] || die "--out needs a directory"; out=$2; shift 2 ;;
        --platforms) [ $# -ge 2 ] || die "--platforms needs a list"; platforms=$2; shift 2 ;;
        --dry-run)   dry_run=1; shift ;;
        -h|--help)
            printf 'Usage: sh make-release-all.sh --source DIR [--version V] [--out DIR] [--platforms LIST] [--dry-run]\n'
            exit 0 ;;
        *) die "unknown argument: $1 (try --help)" ;;
    esac
done

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -z "$source" ]; then source=$script_dir; while [ ! -d "$source/libraries" ] && [ "$source" != "/" ]; do source=$(dirname -- "$source"); done; fi
[ -d "$source" ] || die "source directory not found: $source"
source=$(CDPATH= cd -- "$source" && pwd)
[ -d "$source/libraries" ] || die "not a Scargox tree (missing libraries/): $source"
[ -f "$source/selfhost/compiler.scargox" ] || die "not a Scargox tree (missing selfhost/compiler.scargox): $source"

os=$(uname -s); arch=$(uname -m); [ "$arch" = amd64 ] && arch=x86_64
[ "$os" = Linux ] && [ "$arch" = x86_64 ] \
    || die "release builds run on Linux x86_64 (stage3 host); this host is $os/$arch"

for tool in tar gzip python3; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool not found"
done
sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | awk '{print $1}'
    else die "neither sha256sum nor shasum found"; fi
}

lib_count=$(find "$source/libraries" -maxdepth 1 -name '*.scargox' | wc -l | tr -d ' ')
[ "$lib_count" -gt 0 ] || die "libraries/ has no top-level .scargox files"
stray=$(find "$source/libraries" -type l | head -n 1)
if [ -z "$stray" ] && [ -d "$source/examples" ]; then
    stray=$(find "$source/examples" -type l | head -n 1)
fi
[ -z "$stray" ] || die "symlink inside libraries/examples would ship: $stray"
stray=$(find "$source/libraries" -type f \( -name '*.exe' -o -name '*.apk' -o -name '*.so' -o -name '*.dylib' -o -name '*.dll' \) | head -n 1)
[ -z "$stray" ] || die "foreign binary inside libraries/ would ship: $stray"

# Installer files shipped inside every archive: this script's folder
# wins (so the exact scripts being released are what users get).
for f in install.sh install.ps1 uninstall.sh uninstall.ps1; do
    [ -f "$script_dir/$f" ] || die "missing $script_dir/$f (installer set incomplete)"
done

epoch=${SOURCE_DATE_EPOCH:-0}
case "$epoch" in *[!0-9]*|"") die "SOURCE_DATE_EPOCH must be a non-negative integer" ;; esac

if [ -z "$out" ]; then out="$script_dir/dist"; fi
case "$out" in /*) ;; *) out=$(pwd)/$out ;; esac

# Validate platform list up front.
old_ifs=$IFS; IFS=,
for p in $platforms; do
    case "$p" in
        linux-x86_64|windows-x86_64|macos-arm64|linux-arm64) ;;
        *) IFS=$old_ifs; die "unknown platform '$p' (want linux-x86_64,windows-x86_64,macos-arm64,linux-arm64)" ;;
    esac
done
IFS=$old_ifs

printf 'Release plan (unsigned archives; sha256 is the trust anchor)\n'
printf '  source    : %s (%s top-level libraries)\n' "$source" "$lib_count"
printf '  platforms : %s\n' "$platforms"
printf '  out       : %s\n' "$out"
if [ "$dry_run" = 1 ]; then
    printf 'dry-run complete; nothing built or written.\n'
    exit 0
fi

mkdir -p "$out"
stage=$(mktemp -d "${TMPDIR:-/tmp}/scargox-release-all.XXXXXX")
cleanup() { rm -rf "$stage"; }
trap cleanup EXIT INT TERM

# Stage3 compiler: shipped binary, or decode the base64 seed parts
# into the staging area only (source tree is never modified).
stage3="$stage/scargox-stage3"
if [ -f "$source/selfhost/scargox-stage3" ]; then
    cp "$source/selfhost/scargox-stage3" "$stage3"
else
    # shellcheck disable=SC2086
    cat "$source"/selfhost/scargox-stage3.b64.part* | base64 -d > "$stage3" \
        || die "failed to decode selfhost/scargox-stage3.b64.part*"
fi
[ -s "$stage3" ] || die "stage3 compiler is empty"
chmod +x "$stage3"
stage3_sha=$(sha256_of "$stage3")

version_out=$("$stage3" --version) || die "stage3 --version failed"
bin_version=$(printf '%s' "$version_out" | sed -n 's/.*[vV]\([0-9][0-9A-Za-z._-]*\).*/\1/p' | head -n 1)
[ -n "$bin_version" ] || die "cannot parse version from stage3 --version output: $version_out"
if [ -z "$version" ]; then
    version=$bin_version
elif [ "${version#v}" != "$bin_version" ]; then
    die "--version $version disagrees with the compiler binary ($version_out); fix one of them, do not ship a mismatch"
else
    version=$bin_version
fi
printf '  version   : %s (compiler says: %s)\n' "$version" "$version_out"
printf '  stage3    : sha256 %s\n' "$stage3_sha"

# Binary header gate (read only).  Prints a description or fails.
check_binary() {
    python3 - "$1" "$2" <<'PYEOF'
import struct, sys
path, want = sys.argv[1], sys.argv[2]
head = open(path, "rb").read(4096)
def fail(msg):
    sys.stderr.write("not a %s binary: %s (%s)\n" % (want, path, msg)); sys.exit(1)
if len(head) < 64: fail("file too small")
if want == "windows-x86_64":
    if head[:2] != b"MZ": fail("missing MZ header")
    pe = struct.unpack_from("<I", head, 0x3C)[0]
    sig = head[pe:pe+6] if pe + 6 <= len(head) else open(path,"rb").read()[pe:pe+6]
    if sig[:4] != b"PE\0\0": fail("missing PE signature")
    if struct.unpack_from("<H", sig, 4)[0] != 0x8664: fail("PE machine is not x86_64")
    print("PE32+ x86_64")
elif want == "macos-arm64":
    if head[:4] != b"\xcf\xfa\xed\xfe": fail("missing 64-bit Mach-O magic")
    if struct.unpack_from("<I", head, 4)[0] != 0x0100000C: fail("Mach-O cputype is not arm64")
    print("Mach-O 64-bit arm64")
elif want in ("linux-x86_64", "linux-arm64"):
    if head[:4] != b"\x7fELF" or head[4] != 2 or head[5] != 1:
        fail("not a 64-bit little-endian ELF")
    machine = struct.unpack_from("<H", head, 18)[0]
    want_m = 62 if want == "linux-x86_64" else 183
    if machine != want_m: fail("ELF machine %d, want %d" % (machine, want_m))
    print("ELF 64-bit " + ("x86_64" if want_m == 62 else "aarch64"))
else:
    fail("unknown platform")
PYEOF
}

status_of() {
    case "$1" in
        linux-x86_64)   printf 'full and proven' ;;
        windows-x86_64) printf 'compiler host proven on real Windows (os-equal run #11, 2026-12-29, 1f0782d); this build structure-verified, clean-Windows smoke still required before announcement' ;;
        macos-arm64)    printf 'built; real-Mac proof pending (no Mac runner green yet); unsigned/unnotarized, Gatekeeper will warn' ;;
        linux-arm64)    printf 'built and structure-verified; real Linux/Termux ARM64 device proof pending for the compiler host' ;;
    esac
}

built_list=""
old_ifs=$IFS; IFS=,
for platform in $platforms; do
    IFS=$old_ifs
    case "$platform" in
        linux-x86_64)   binname=scargox;     archive="scargox-$version-linux-x86_64.tar.gz";  flag="" ;;
        windows-x86_64) binname=scargox.exe; archive="scargox-$version-windows-x86_64.zip";    flag="--windows" ;;
        macos-arm64)    binname=scargox;     archive="scargox-$version-macos-arm64.tar.gz";    flag="--macos" ;;
        linux-arm64)    binname=scargox;     archive="scargox-$version-linux-arm64.tar.gz";    flag="--arm64" ;;
    esac
    name="scargox-$version-$platform"
    root="$stage/$name"
    mkdir -p "$root/packaging"

    printf '\n[%s] building compiler from selfhost/compiler.scargox %s ...\n' "$platform" "$flag"
    # shellcheck disable=SC2086
    (cd "$source" && "$stage3" build selfhost/compiler.scargox -o "$root/$binname" $flag) \
        || die "compiler build failed for $platform"
    [ -s "$root/$binname" ] || die "compiler build produced no binary for $platform"
    chmod +x "$root/$binname"
    desc=$(check_binary "$root/$binname" "$platform") \
        || die "refusing to package the $platform binary (header check failed)"
    compiler_sha=$(sha256_of "$root/$binname")
    printf '[%s] %s, %s bytes, sha256 %s\n' "$platform" "$desc" \
        "$(wc -c < "$root/$binname" | tr -d ' ')" "$compiler_sha"
    if [ "$platform" = linux-x86_64 ]; then
        if [ "$compiler_sha" = "$stage3_sha" ]; then
            printf '[%s] native rebuild is byte-identical to the shipped stage3\n' "$platform"
        else
            printf '[%s] WARNING: native rebuild differs from shipped stage3 (bootstrap claim needs re-checking)\n' "$platform" >&2
        fi
    fi

    # Allowlist copy.  Anything not named here does not ship.
    cp -R "$source/libraries" "$root/libraries"
    [ -d "$source/examples" ] && cp -R "$source/examples" "$root/examples"
    for f in README.md LEARN-IN-1-DAY.md LICENSE-MIT LICENSE-APACHE; do
        [ -f "$source/$f" ] && cp "$source/$f" "$root/$f"
    done
    for f in install.sh install.ps1 uninstall.sh uninstall.ps1 make-release-all.sh; do
        [ -f "$script_dir/$f" ] && cp "$script_dir/$f" "$root/packaging/$f"
    done
    if [ -f "$script_dir/README.md" ]; then
        cp "$script_dir/README.md" "$root/ONE-COMMAND-INSTALL.md"
    fi
    # Line endings: .ps1 CRLF, .sh LF.
    for f in "$root"/packaging/*.ps1; do
        [ -f "$f" ] && python3 -c 'import sys; p=sys.argv[1]; d=open(p,"rb").read().replace(b"\r\n",b"\n").replace(b"\n",b"\r\n"); open(p,"wb").write(d)' "$f"
    done
    for f in "$root"/packaging/*.sh; do
        [ -f "$f" ] && python3 -c 'import sys; p=sys.argv[1]; d=open(p,"rb").read().replace(b"\r\n",b"\n"); open(p,"wb").write(d)' "$f"
    done

    {
        printf 'name=scargox\n'
        printf 'version=%s\n' "$version"
        printf 'host-platform=%s\n' "$platform"
        printf 'platform-status=%s\n' "$(status_of "$platform")"
        printf 'compiler=%s\n' "$binname"
        printf 'compiler-format=%s\n' "$desc"
        printf 'compiler-sha256=%s\n' "$compiler_sha"
        printf 'libraries-top-level=%s\n' "$lib_count"
        printf 'signed=unsigned\n'
        printf 'credit=Scargox by Vihan Labs\n'
    } > "$root/RELEASE-MANIFEST.txt"

    (
        cd "$root"
        if command -v sha256sum >/dev/null 2>&1; then hash_cmd="sha256sum"
        else hash_cmd="shasum -a 256"; fi
        find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z \
            | xargs -0 $hash_cmd > SHA256SUMS
    )

    case "$archive" in
        *.zip)
            python3 - "$stage" "$name" "$out/$archive.tmp" "$epoch" <<'PYEOF'
import os, sys, time, zipfile
stage, name, dest, epoch = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
stamp = time.gmtime(max(epoch, 315532800))[:6]
entries = []
for dirpath, dirnames, filenames in os.walk(os.path.join(stage, name)):
    dirnames.sort()
    for fn in filenames:
        entries.append(os.path.relpath(os.path.join(dirpath, fn), stage))
entries.sort()
with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for rel in entries:
        info = zipfile.ZipInfo(rel.replace(os.sep, "/"), stamp)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = (0o755 if rel.endswith((".exe", ".sh")) else 0o644) << 16
        with open(os.path.join(stage, rel), "rb") as f:
            z.writestr(info, f.read())
PYEOF
            ;;
        *.tar.gz)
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
    printf '[%s] built %s (%s bytes, sha256 %s)\n' "$platform" "$archive" \
        "$(wc -c < "$out/$archive" | tr -d ' ')" "$(sha256_of "$out/$archive")"
    built_list="$built_list $archive"
    IFS=,
done
IFS=$old_ifs

(
    cd "$out"
    : > SHA256SUMS.tmp
    for archive in $built_list; do cat "$archive.sha256" >> SHA256SUMS.tmp; done
    mv SHA256SUMS.tmp SHA256SUMS
)

printf '\nDone. Archives are UNSIGNED: SmartScreen/Gatekeeper warnings are\n'
printf 'expected (installers print the steps; never tell users to disable\n'
printf 'Smart App Control or Gatekeeper). Publish each .sha256 beside its\n'
printf 'archive. Mac proof and Termux/ARM64 device proof are still pending;\n'
printf 'do not announce those as proven. Nothing was published by this script.\n'
