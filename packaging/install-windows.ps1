# Scargox on Windows — honest status stub.
#
# There is NO Windows build of the Scargox compiler itself yet, so
# this script installs nothing and exits non-zero on purpose. It
# exists so a Windows user who finds packaging/ gets a clear answer
# instead of a broken half-install.
#
# What DOES exist today (see PLATFORM-MATRIX.md):
#   * From a Linux x86_64 host, Scargox can *generate* Windows
#     programs:  scargox build app.scargox -o app.exe
#     (console subset + the app-DSL Win32 GUI subset; real-Windows
#     pass recorded 2026-12-21 for those subsets.)
#   * The compiler host itself runs on Linux x86_64 only.
#
# Untested workaround (labelled as such, not a support claim):
#   WSL2 with an x86_64 Linux distribution should be able to run the
#   Linux x86_64 tarball + packaging/install.sh, because that is a
#   Linux x86_64 environment. This has not been verified by the
#   project; if you try it, please report the result.
#
# What a real Windows release still needs: a Windows-hosted compiler
# build, an installer (MSI or winget/Scoop manifest), code signing,
# and a clean-Windows install test. See RELEASE-CHECKLIST.md.

Write-Host "Scargox: no Windows compiler-host build exists yet. Nothing was installed."
Write-Host "Supported compiler host today: Linux x86_64 (packaging/install.sh)."
Write-Host "Generating .exe programs from Linux is supported for a subset - see packaging/PLATFORM-MATRIX.md."
Write-Host "Untested workaround: WSL2 (x86_64 Linux) + the Linux tarball. Not verified by the project yet."
exit 1
