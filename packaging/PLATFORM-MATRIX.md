# Scargox platform matrix (honest)

Last written: 2026-12-26, from `README.md` (Platform proof) and
`AGENTS.md` in this repo. Where those two disagree, this file says so
instead of picking the nicer claim.

The single most important distinction:

- **Compiler host** = where you can *run the Scargox compiler itself*
  (`scargox run/build/...`).
- **Program target** = what kind of program the compiler can
  *generate* for another platform.

Scargox today has **one compiler host** and **several program
targets**. Marketing that mixes the two up ("runs on Windows and
Mac!") would be false today: what runs on Windows/Mac/Android is
generated programs, in subsets — not the compiler.

## Compiler host (running `scargox` itself)

| Host OS / arch | Status | How you get it today |
|---|---|---|
| Linux x86_64 | ✅ Supported | Prebuilt `selfhost/scargox-stage3` (or decode `selfhost/scargox-stage3.b64.part*`), install with `packaging/install.sh`, or a release tarball from `packaging/make-release.sh` |
| Linux ARM64 (aarch64) | ❌ No host build | ARM64 is a program target (qemu-proven, below); no ARM64-hosted compiler binary is shipped |
| Linux ARM32 / x86 (32-bit) | ❌ No host build | — |
| Windows x86_64 | ❌ No host build | `packaging/install-windows.ps1` explains and installs nothing. WSL2 x86_64 Linux is an *untested* workaround, not a support claim |
| Windows ARM64 | ❌ No host build | — |
| macOS Apple Silicon (arm64) | ❌ No host build | `packaging/install.sh` refuses on Darwin instead of half-installing |
| macOS Intel (x86_64) | ❌ No host build | Same refusal |
| Android (as a dev host) | ❌ No host build | Android is a program target (APK), not a compiler host |
| BSD / other Unix | ❌ Not tested, no build | The launcher is POSIX `sh`, but the compiler binary is a Linux x86_64 ELF; do not claim BSD support |

There is **no** `.msi`, `.pkg`, `.deb`, `.rpm`, Homebrew formula,
winget/Scoop manifest, or signed/notarized download today. The only
installer is `packaging/install.sh` (Linux x86_64, no sudo, no
network) and the only prebuilt artifact format is the versioned
`.tar.gz` + `.sha256` from `packaging/make-release.sh`. Nothing is
published by these scripts; publishing is a separate, approved step
(see `RELEASE-CHECKLIST.md`).

## Program targets (generated from a Linux x86_64 host)

| Target | Status | Evidence / limits in repo |
|---|---|---|
| Linux x86_64 ELF | ✅ Full language, native | Self-hosted compiler, bootstrap byte-identical, full test gates (`README.md` Platform proof) |
| Windows PE32+ (`.exe`) | ✅ Subset, real-machine pass | Own PE writer; console print-of-constant-text subset + app-DSL Win32 GUI; ran on real Windows 2026-12-21 (`AGENTS.md`, `README.md`). Not the full language/runtime |
| macOS arm64 Mach-O | ⚠️ Subset, **conflicting evidence — treat as unverified** | `README.md` says a real Mac ran hello (exit 0, 2026-12-21) after a signature fix. `AGENTS.md` (later, more detailed) says unsigned x86_64 and the first arm64+signed rebuild were both `Killed: 9` on macOS 26 arm64, the writer was then changed to mirror ld64 layout, structure/hash tests pass (36/36), but it is **unverified on a real Mac until a retest passes**. Until that retest is recorded, do not claim "runs on Mac" |
| Android APK | ✅ Subset, real-phone pass | Pure Scargox APK v2.0 opened on Redmi 9, tabs working, 2026-12-22 (`README.md`); universal arm64-v8a + armeabi-v7a. App-DSL subset, local data; deep Android APIs are intent/settings-level (see `AGENTS.md`) |
| ARM64 Linux | ✅ Emulated pass | 161/161 under qemu-aarch64 (`README.md`); real ARM64 hardware proof is the Redmi 9 Android test, not a general ARM64 Linux host claim |
| ARM32 | ⚠️ Harness-proven only | ARM32 `.so` is qemu-arm harness-proven, not phone-proven (`AGENTS.md`) |
| WebAssembly | ❌ No target yet | Listed as roadmap in `README.md` |
| iOS | ❌ No target | — |

## What closing the gap actually requires (in order)

1. **Linux x86_64 download that a stranger can use** — versioned
   tarball + checksum + install/uninstall/verify scripts. *This
   packaging/ folder is that step; it still needs a real published
   release (approved upload) to count as "prebuilt binaries
   available".*
2. **A version number that exists** — today the repo has no version
   file and no recorded compiler version string in `README.md`;
   `make-release.sh` therefore requires `--version` explicitly.
   Picking the first version (and where it lives: tag, manifest,
   `--version` output) is a maintainer decision, not a script
   default.
3. **Windows/macOS compiler-host builds** — the compiler itself must
   be built/hosted for those OSes (not just generate programs for
   them), then: MSI/winget/Scoop + code signing on Windows;
   `.pkg`/Homebrew + signing/notarization on macOS; clean-machine
   install tests on real Windows and a real Mac.
4. **Linux ARM64 host build** + `.deb`/`.rpm` or equivalent, if
   demand justifies it.
5. **macOS target retest** on a real Mac to resolve the
   README-vs-AGENTS conflict above, whichever way it comes out.

Until steps 3–4 land, the honest one-liner is:

> Scargox compiler: Linux x86_64. Generated programs: Linux x86_64
> (full), Windows and Android (subsets, real-device proven), macOS
> arm64 (subset, retest pending), ARM64 (emulated).
