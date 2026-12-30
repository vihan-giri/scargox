# Scargox platform matrix (honest)

Scargox programming language by Vihan Labs: **903 libraries /
8733 functions**, zero install, plain English intact. This page
states exactly what is proven, what is built but not yet proven,
and what does not exist yet. Updated 2026-12-29.

## Status today (2026-12-29)

- **Linux x86_64: full and proven.** Self-hosted compiler,
  bootstrap gen1 = gen2 = gen3 byte-identical, full test gates.
- **Windows x86_64 and macOS arm64 compiler hosts: built** from
  the same self-hosted Scargox source
  (`selfhost/native_pe.scargox`, `selfhost/native_win.scargox`,
  `selfhost/native_mac.scargox`), with installers
  (`packaging/install-windows.ps1`, `packaging/install-macos.sh`,
  `packaging/uninstall-windows.ps1`, `packaging/make-release-os.sh`).
- **Windows runner proof is done; Mac proof is pending.**
  os-equal run #11 (2026-12-29, 1f0782d) went green end to end on
  real windows-latest (version, hello, Score is 95, run, website
  serve + curl), so the Windows x86_64 compiler host is proven on
  real Windows. The run #11 Mac job never got a runner (GitHub
  macOS arm64 capacity, cancelled queued), so proven equality on
  a real Mac is **not claimed** yet. Linux structure tests
  (`tests/os_equal_test.py`) cross-build and parse the PE/Mach-O
  bytes; structure alone does not prove execution.
- Earlier subset proof (2026-12-21): Windows hello + GUI app ran
  on real Windows; macOS hello ran on a real Mac. That was the
  old console/app subset, not the new compiler hosts.
- **No Mac GUI yet**, and Mac web serving is **single-threaded**.
- Builds are **unsigned** (macOS arm64 ad-hoc signed, not
  notarized): expect Windows SmartScreen and macOS Gatekeeper
  warnings. Verify the sha256, then allow it. Scargox will never
  tell you to disable Smart App Control or Gatekeeper.

## Compiler host (running `scargox` itself)

| Host OS / arch | Status | How you get it |
|---|---|---|
| Linux x86_64 | Full, proven | Release tarball + `packaging/install.sh` (no sudo, no network), or build from source |
| Windows x86_64 | Proven on real Windows (os-equal run #11, 2026-12-29) | Release zip + `packaging/install-windows.ps1` (per-user, no admin, sha256 verified); unsigned, SmartScreen warning expected |
| macOS Apple Silicon (arm64) | Built, real-runner proof pending (GitHub Mac capacity) | Release tarball + `packaging/install-macos.sh` (no sudo, sha256 verified); ad-hoc signed, not notarized, Gatekeeper warning expected |
| macOS Intel (x86_64) | No host build | Not claimed |
| Windows ARM64 | No host build | x86_64 under emulation is untested, not a support claim |
| Linux ARM64 / ARM32 / x86 (32-bit) | No host build | ARM64/ARM32 are program targets, not compiler hosts |
| Android (as a dev host) | No host build | Android is a program target (APK), not a compiler host |
| BSD / other Unix | Not tested, no build | Do not claim BSD support |

Installers are per-user and need no admin/sudo and no network.
There is no `.msi`, `.pkg`, `.deb`, `.rpm`, Homebrew formula or
winget/Scoop manifest yet — the zip/tarball + install script is
the supported route, with a `.sha256` beside every artifact.

## Program targets (generated from a supported host)

| Target | Status | Evidence / limits |
|---|---|---|
| Linux x86_64 ELF | Full language, native | Self-hosted compiler, bootstrap byte-identical, full test gates |
| Windows PE32+ (`.exe`) | General writer built; compiler host proven on real Windows (os-equal run #11, 2026-12-29, 1f0782d) | Scargox's own PE writer, no C compiler/MinGW/external linker; console and GUI programs |
| macOS arm64 Mach-O | General writer built, real-runner proof pending (Mac job got no runner, capacity) | Scargox's own Mach-O writer + ad-hoc signature, no external linker; no Mac GUI yet |
| Android APK | Subset, real-phone pass | Pure Scargox APK opened on Redmi 9, tabs working, 2026-12-22; deep Android APIs are intent/settings-level |
| ARM64 Linux | Emulated pass | 161/161 under qemu-aarch64; labelled emulated, never a real-device pass |
| ARM32 | Harness-proven only | ARM32 `.so` is qemu-arm harness-proven, not phone-proven |
| WebAssembly | No target yet | Roadmap |
| iOS | No target | — |

## Real differences that remain

- **Paths:** Windows paths use `\` and drive letters; use `/` in
  portable Scargox paths and let Scargox translate.
  Case-insensitive filesystems (default Windows/macOS) can hide
  filename-case bugs that Linux catches.
- **Processes/signals:** Windows has no Unix signals or `fork`;
  process and exit-code behaviour follows the host OS.
- **GUI:** no Mac GUI yet. Each OS uses its own window system
  where a GUI exists.
- **Web:** Mac web serving is single-threaded. HTTPS serving is
  not implemented yet for Scargox-served sites on any OS
  (HTTPS client works).
- **Security prompts:** unsigned-build prompts above; a website
  server may trigger a Windows Firewall prompt on first run.
- **Performance** numbers in the README were measured on Linux
  x86_64 unless a row says otherwise. Equal features do not
  promise identical speed on every OS — measure, then claim.
- **Ecosystem:** 903 libraries / 8733 functions vs Rust's
  ~150,000 crates and Python's ~500,000 packages. Lose by far.
- **Safety:** opt-in `--strict-safety` / `--strict-proof`
  fail-closed contract proof plus runtime checks, but default-on
  safety is behind Blood (and not Rust-equal: no lifetimes,
  moves, thread-safety or formal proof).

## Scargox vs Blood (measured 2026-12-27, same machine)

Ahead: lines, binary size, startup, compile speed, and the
one-line-change check (57 ms vs Blood 89 ms). Behind: loop
runtime (~5%), web throughput (91-95% of Blood in sequential
close-mode, rough parity concurrent), default-on safety, users
(Blood 8,000+ stars vs Scargox ~1), and HTTPS serving (Blood has
TLS, unaudited; Scargox server HTTPS not implemented yet).

Scargox is made by Vihan, under Vihan Labs.
