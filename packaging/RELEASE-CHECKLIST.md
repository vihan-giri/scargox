# Scargox release checklist — prebuilt binaries / installers

For cutting a Linux x86_64 release tarball with `packaging/`.
Nothing here publishes anything by itself: uploading a release,
pushing, or announcing is a separate step that needs the
maintainer's explicit go-ahead, on the correct account.

## 0. Decide the version first

- [ ] Pick the version explicitly (e.g. `0.1.0`). The repo has no
      version file today; do not let a script invent one.
- [ ] Record where that version will be visible: release tag,
      `RELEASE-MANIFEST.txt` (written by `make-release.sh`), and —
      once it exists — `scargox --version` output. If `--version`
      output disagrees with the tarball name, stop and fix that
      first; a mismatched version is worse than no release.
- [ ] Write release notes that state the honest platform scope
      (copy the one-liner from `PLATFORM-MATRIX.md`): Linux x86_64
      full and proven; Windows x86_64 compiler host proven on real
      Windows (os-equal run #11, 2026-12-29, 1f0782d); macOS arm64
      host built, proof pending (Mac job got no runner, capacity).
      No "runs everywhere" wording.

## 1. Gates on the exact tree being released

Run these on the tree that will be tarballed, and record the
results (pass counts, date, machine) in the release notes. Do not
reuse numbers from an older tree.

- [ ] Full test suite (`tests/run_tests.py` or the current
      equivalent) — record the count.
- [ ] Security tests (`tests/security_test.py`) — record the count.
- [ ] Safety tests (`tests/safety_test.py`) — record the count.
- [ ] Windows/macOS structure tests
      (`tests/windows_macos_test.py`) if target writers changed.
- [ ] Packaging tests: `sh packaging/tests/test-packaging.sh`
      (mock tree; does not execute the real compiler).
- [ ] Bootstrap claim still true for this tree, if it is claimed in
      the notes (gen1 = gen2 = gen3 byte-identical), or drop the
      claim from the notes.

## 2. Build the artifact

- [ ] Clean tree check: no stray files that the allowlist in
      `make-release.sh` would pick up from `libraries/`,
      `examples/`, `selfhost/*.scargox`, `packaging/`. The script
      never ships `.git`, `dist/`, `*-verification/`, caches or
      `*.apk`/`*.exe` — verify with the tar listing anyway:
      `tar -tzf scargox-<version>-linux-x86_64.tar.gz | head -n 100`
- [ ] Build it:
      `sh packaging/make-release.sh --version <version> --out dist-release`
- [ ] Checksum file exists and verifies:
      `cd dist-release && sha256sum -c scargox-<version>-linux-x86_64.tar.gz.sha256`
- [ ] Inside the tarball, `SHA256SUMS` verifies after extracting to
      a scratch dir: `sha256sum -c SHA256SUMS`
- [ ] Rebuild once from the same tree and compare tarball hashes.
      Same hash = reproducible for this toolchain; different hash =
      find out why before claiming reproducibility anywhere.
- [ ] Record: tarball name, size, sha256, compiler
      (`selfhost/scargox-stage3`) sha256 from `RELEASE-MANIFEST.txt`,
      library count.

## 3. Clean-machine install test (the step that makes it real)

On a Linux x86_64 machine/container **without** a Scargox checkout
in the way (fresh user or container; not the dev tree):

- [ ] Download/copy only the tarball + `.sha256`; verify checksum.
- [ ] Extract; `sh packaging/install.sh --prefix "$HOME/.local"`
      (from the extracted tree). No sudo, no network needed.
- [ ] `sh packaging/verify-install.sh --prefix "$HOME/.local"`
- [ ] `export PATH="$HOME/.local/bin:$PATH"`, then
      `scargox --help` and `scargox --version` (version must match
      the tarball).
- [ ] Hello program end to end: write a 2-line `.scargox` file,
      `scargox run hello.scargox`, and
      `scargox build hello.scargox -o hello && ./hello`.
- [ ] One library import program (e.g. `import "math"`) runs, so
      the installed `libraries/` layout is proven, not assumed.
- [ ] Re-run `install.sh` over the same prefix (upgrade path):
      succeeds, still verifies.
- [ ] `sh packaging/uninstall.sh --prefix "$HOME/.local"` removes
      `bin/scargox` + `lib/scargox` and nothing else; a user program
      in `$HOME` is untouched.
- [ ] Note the exact OS/distro + arch tested. "Linux" alone is not
      a test record.

## 4. Publish (only with maintainer go-ahead)

- [ ] Upload tarball + `.sha256` + release notes to the release
      page (correct account — check the account name on screen
      before uploading, every time).
- [ ] Download the published files back and re-verify the checksum
      against what was built in step 2. A corrupted/wrong upload
      caught here is cheap; caught by users it is not.
- [ ] Update the website/README install section to link the real
      download **only after** the download actually works, with the
      platform one-liner next to it. Until then, "build from
      source on Linux" stays the documented path.
- [ ] Announce installers only at their proven level: Windows
      x86_64 host proven on real Windows (os-equal run #11,
      2026-12-29, 1f0782d); macOS arm64 host/installer built,
      proof pending (run #11 Mac job got no runner, capacity) —
      never announce Mac as proven until a Mac runner is green.

## 5. Future platform releases (not yet — do not fake these)

Each of these needs its own host build + signing + clean-machine
test before it may be listed as supported in `PLATFORM-MATRIX.md`:

- [ ] Windows x86_64: host + `install-windows.ps1` exist and the
      host is proven on real Windows (os-equal run #11,
      2026-12-29, 1f0782d). Still future: MSI and/or winget +
      Scoop manifest, Authenticode signing.
- [ ] macOS arm64: host + `install-macos.sh` built, proof
      pending (run #11 Mac job got no runner, capacity). Still
      future: real-Mac green run, `.pkg` and/or Homebrew formula,
      Developer ID signing + notarization. No Intel host build.
- [ ] Linux ARM64 compiler host → tarball first, then `.deb`/`.rpm`
      if demand justifies maintaining them.
- [ ] Package-manager submissions (Homebrew, winget, Scoop, AUR,
      apt/dnf repos) — only after the corresponding artifact above
      exists and is signed/checksummed; a manifest pointing at a
      nonexistent or unsigned binary helps nobody.
- [ ] CI release workflow: `packaging/ci/release.yml.example` is a
      starting point only. Enabling it (moving it to
      `.github/workflows/`) is a maintainer decision; its
      Windows/macOS jobs must stay honest: Windows host claim is
      proven (run #11); Mac stays unclaimed until a Mac runner
      actually goes green (capacity-pending, not a pass).
