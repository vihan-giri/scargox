# Scargox packaging — installers & prebuilt binaries

This folder closes the "how does a stranger actually install
Scargox?" gap as far as today's platform reality allows, and is
explicit about the rest.

**Honest status:** Linux x86_64 is full and proven. The Windows
x86_64 compiler host is proven on real Windows (os-equal run #11,
2026-12-29, 1f0782d: windows-latest green end to end) and has a
real per-user installer (`install-windows.ps1`). The macOS arm64
compiler host and installer (`install-macos.sh`) are built, but
Mac proof is still pending: the run #11 Mac job never got a
runner (GitHub macOS arm64 capacity, cancelled queued), so
proven equality on a real Mac is not claimed yet. See
[`PLATFORM-MATRIX.md`](PLATFORM-MATRIX.md) for exactly what is
proven, what is subset-only, and what does not exist yet. Builds
are unsigned (SmartScreen/Gatekeeper warnings; verify the
sha256).

## Install (Linux x86_64)

From a checkout or an extracted release tarball:

```sh
sh packaging/install.sh                 # installs to ~/.local
export PATH="$HOME/.local/bin:$PATH"    # if ~/.local/bin is not on PATH yet
scargox --help
```

Options: `--prefix DIR` (default `~/.local`), `--source DIR`
(default: the tree this script lives in), `--dry-run` (print the
plan, change nothing). No sudo, no network, nothing downloaded.
If `selfhost/scargox-stage3` is missing, the installer decodes the
shipped `selfhost/scargox-stage3.b64.part*` seed into the install
tree only — your checkout is not modified.

Installed layout (the launcher finds `selfhost/` and `libraries/`
relative to its real path, hence the symlink):

```
$PREFIX/bin/scargox -> ../lib/scargox/scargox
$PREFIX/lib/scargox/scargox                  launcher
$PREFIX/lib/scargox/selfhost/scargox-stage3  prebuilt compiler
$PREFIX/lib/scargox/selfhost/*.scargox       compiler source
$PREFIX/lib/scargox/libraries/               standard libraries
$PREFIX/lib/scargox/examples/
$PREFIX/lib/scargox/INSTALL-MANIFEST.txt     platform + compiler sha256
```

Verify / uninstall:

```sh
sh packaging/verify-install.sh --prefix "$HOME/.local"   # layout only, compiler not run
sh packaging/uninstall.sh --prefix "$HOME/.local"        # removes only what install.sh made
```

Both refuse unsafe prefixes and directories they did not create.

## Build a release tarball (maintainers)

```sh
sh packaging/make-release.sh --version 0.1.0 --out dist-release
# -> dist-release/scargox-0.1.0-linux-x86_64.tar.gz
# -> dist-release/scargox-0.1.0-linux-x86_64.tar.gz.sha256
```

`--version` is required: the repo has no version file today and a
script must not invent one. The tarball is allowlist-only
(launcher, prebuilt compiler, compiler source, libraries,
examples, packaging, licences, README) with per-file `SHA256SUMS`
and a `RELEASE-MANIFEST.txt` inside. Building a tarball publishes
nothing — follow [`RELEASE-CHECKLIST.md`](RELEASE-CHECKLIST.md)
(gates → build → clean-machine install test → approved publish).

## Windows / macOS

- Windows x86_64: `install-windows.ps1` installs a Windows host
  release zip per-user (no admin, sha256 verified; unsigned, so a
  SmartScreen warning is expected). The Windows compiler host is
  proven on real Windows (os-equal run #11, 2026-12-29, 1f0782d).
  `uninstall-windows.ps1` removes only what it installed.
- macOS arm64: `install-macos.sh` installs a macOS host release
  tarball per-user (no sudo, sha256 verified; ad-hoc signed, not
  notarized, Gatekeeper warning expected). The host is built but
  its real-Mac proof is pending (run #11 Mac job got no runner,
  GitHub capacity) — do not claim it proven yet.
- Per-OS release archives are built by `make-release-os.sh`.
  Signing and MSI/pkg/Homebrew/winget packaging do not exist yet;
  see `RELEASE-CHECKLIST.md` §5 and `PLATFORM-MATRIX.md`.

## Tests

```sh
sh packaging/tests/test-packaging.sh
```

Self-contained: builds a mock Scargox tree in a temp dir (dummy
compiler script written by the test), then exercises dry-run,
install, verify, release-tarball build + checksum + contents,
reinstall, uninstall, and the refusal paths (unsupported OS,
unsafe prefix, missing `--version`, foreign directory). It does
**not** execute the real `selfhost/scargox-stage3` binary, so a
green run proves the packaging scripts, not the compiler — compiler
gates are step 1 of the release checklist.

## CI

`ci/release.yml.example` is an inactive starting point for building
the Linux tarball in CI on a version tag. It is deliberately not in
`.github/workflows/`; enabling it is a maintainer decision (see
checklist §5).
