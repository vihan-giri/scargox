# Install Scargox — one command

**Scargox programming language by Vihan Labs.** Plain English,
very few lines, fast native binaries, no cloud. 903 libraries /
8,733 functions, zero install beyond this.

> **Draft — not published yet.** The commands below start working
> only after a maintainer publishes the release archives and these
> scripts. Nothing in this folder has been pushed or uploaded.

## One command

**Linux (x86_64 or ARM64), macOS (Apple Silicon), Termux (Android ARM64):**

```sh
curl -fsSL https://raw.githubusercontent.com/vihan-giri/scargox/main/install.sh | sh
```

Termux first, if `curl` is missing: `pkg install curl`
(no curl at all? `wget -qO- <same URL> | sh` also works.)

**Windows (x86_64), in PowerShell:**

```powershell
irm https://raw.githubusercontent.com/vihan-giri/scargox/main/install.ps1 | iex
```

Then open a **new terminal** and:

```sh
scargox --version
scargox --help
```

Write `hello.scargox`:

```rust
set name to "Vihan"
print "Hello" and name
```

and run it: `scargox run hello.scargox`

## What the installer does

1. Detects your OS/arch and **refuses** platforms with no host
   build (macOS Intel, Windows ARM64, 32-bit) instead of
   installing a binary that cannot run.
2. Downloads **one** prebuilt archive for your machine plus its
   `.sha256`, and **fails closed** if the checksum is missing or
   does not match. Builds are unsigned (free route), so the
   sha256 is the trust anchor — the installer verifies it before
   extracting anything, and also checks archive paths, the binary
   format/arch, and the release manifest.
3. Installs **per-user, no admin/sudo**:
   - Linux/macOS: `~/.local/lib/scargox/` (compiler + `libraries/`
     together) with a wrapper at `~/.local/bin/scargox`, plus a
     marked PATH block in `~/.profile` / `~/.zprofile`
     (`--no-path` to skip; a backup is kept).
   - Termux: `$PREFIX/lib/scargox/` + `$PREFIX/bin/scargox`
     (already on PATH; wrapper shebang points at `$PREFIX/bin/sh`).
   - Windows: `%LOCALAPPDATA%\Programs\Scargox\` plus a user-PATH
     entry (machine PATH untouched).
4. **Smoke-tests itself**: `scargox --version` and a hello program
   that imports a standard library. If that fails, the installer
   exits non-zero and says so — it never claims success over a
   broken binary.

Options: `curl -fsSL <url> | sh -s -- --no-path` (also
`--version`, `--prefix`, `--no-smoke`, `--dry-run`,
`--remove-quarantine` on macOS). On Windows, options go through
environment variables with `irm | iex`
(`$env:SCARGOX_VERSION='5.0'`), or download `install.ps1` and run
it with parameters (`-DryRun`, `-NoPathUpdate`, `-NoSmoke`).

Uninstall: `sh uninstall.sh` / `uninstall.ps1` (inside the
installed `packaging/` folder). Removes only what the installer
created, including its PATH entry; your own programs are untouched.

## Honest platform status (2026-12-31)

| Machine | Status |
|---|---|
| Linux x86_64 | **Full and proven.** Self-hosted compiler, bootstrap byte-identical. |
| Windows x86_64 | **Compiler host proven on real Windows** (os-equal run #11, 2026-12-29, commit `1f0782d`: version, hello, Score is 95, run, website serve + curl). A new build still wants a clean-Windows smoke before announcement. Unsigned: **SmartScreen will warn** (More info → Run anyway). Smart App Control may block unsigned binaries outright — **do not disable it** for Scargox. |
| macOS Apple Silicon (arm64) | Host **built, real-Mac proof pending** — no GitHub Mac runner has gone green yet, so proven-on-Mac is **not claimed**. Unsigned/unnotarized: **Gatekeeper will warn** (System Settings → Privacy & Security → Open Anyway). Never disable Gatekeeper. No Mac GUI yet; Mac web serving is single-threaded. |
| Linux ARM64 / Termux ARM64 | Compiler host **cross-built and structure-verified** (static syscall-only AArch64 ELF, the shape Termux can exec from `$PREFIX`); **real-device proof pending**. ARM64 *programs* were qemu-proven earlier (161/161) — that is not a Termux compiler-host proof. |
| macOS Intel, Windows ARM64, 32-bit | **No host build.** Installers refuse; emulation is untested and unclaimed. |

Archive names: `scargox-5.0-linux-x86_64.tar.gz`,
`scargox-5.0-windows-x86_64.zip`, `scargox-5.0-macos-arm64.tar.gz`,
`scargox-5.0-linux-arm64.tar.gz`, each with a `.sha256` beside it.
Version 5.0 is what the compiler itself reports
(`scargox --version` → `Scargox v5.0`); the release builder
refuses a version that disagrees with the binary.

## For maintainers

```sh
# Build all four archives from a Scargox tree (Linux x86_64 host):
sh make-release-all.sh --source /path/to/scargox-tree --out dist
# Verify archives, checksums, manifests, binary formats:
sh verify-release.sh dist
# Installer tests (local archives, temp prefix; no network):
sh tests/test-installer.sh
```

Publishing is a separate, explicitly approved step: upload the
archives + `.sha256` files to a GitHub Release tagged `v5.0`,
put `install.sh` / `install.ps1` at the repo root, then download
the published files back and re-verify checksums before
announcing. Announce each platform only at its proven level
(table above). `ci/release.yml.example` is an inactive CI draft
(cross-build on Ubuntu, smoke on Windows/macOS/ARM64) — enabling
it is a maintainer decision.

Scargox is made by Vihan, under Vihan Labs. Dual MIT + Apache-2.0.
