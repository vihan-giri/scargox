# Scargox packaging — installers & prebuilt binaries

This folder closes the "how does a stranger actually install
Scargox?" gap as far as today's platform reality allows, and is
explicit about the rest.

**Honest status:** the Scargox *compiler* runs on **Linux x86_64
only** today. From Linux it can *generate* Windows, Android and
(other subsets) macOS/ARM64 programs — see
[`PLATFORM-MATRIX.md`](PLATFORM-MATRIX.md) for exactly what is
proven, what is subset-only, and what does not exist yet. There is
no Windows/macOS installer because there is no Windows/macOS
compiler-host build to install; the scripts below refuse on those
OSes instead of pretending.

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

- Windows: `install-windows.ps1` explains the status and installs
  nothing (exit 1, on purpose). WSL2 x86_64 Linux + the Linux
  tarball is an *untested* workaround, labelled as such.
- macOS: `install.sh` refuses on Darwin with the same explanation.
- What a real Windows/macOS release needs (host build, signing,
  MSI/pkg/Homebrew/winget, clean-machine tests) is listed in
  `RELEASE-CHECKLIST.md` §5 and `PLATFORM-MATRIX.md`.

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
