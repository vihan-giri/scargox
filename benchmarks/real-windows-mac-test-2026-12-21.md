# Real Windows + Mac test — 2026-12-21

Status: BLOCKED before repo creation. No repo was created, nothing was
uploaded, nothing public, zero money spent. Wine proof remains the
only Windows-route proof; real Windows/Mac still UNVERIFIED.

## Vihan's approval

2026-12-21 19:19 IST: create a PRIVATE GitHub repo, test on real
Windows + real Mac via GitHub Actions, delete repo after work done.

## What was prepared

Bundle: `benchmarks/real-os-test-prepared/`
- `.github/workflows/test.yml` — windows-latest job (decode base64,
  run windows-hello.exe capture output/exit code, launch
  windows-app.exe GUI, check process alive after 4s, screenshot,
  commit result back) then macos-13 job (decode, chmod +x, run
  macos-hello, commit result back). Results commit back because the
  connector has no Actions log/artifact read tool.
- `windows-hello.exe.b64`, `windows-app.exe.b64`, `macos-hello.b64`
  (base64 text because connector push_files is UTF-8 only; no
  Cargox source anywhere in bundle).

Binary SHA256:
- windows-hello.exe (1,536 B): d5edfb594cc1fab18ec718e0ed137a76773be67444cc395c90eb79d40eeed72c
- windows-app.exe (5,120 B): a79505f47e219ccf449810cb615dc41457566383c956557610f0fed9fca2cb0d
- macos-hello (4,096 B): 48202b7c89a5fc5d713dfca3a4bce10a268029d644cc0047a0c846337278e6f1

## Blocker (exact)

- `gh` CLI: not logged in.
- GitHub connector: connected, but account is `editsuper77-code`,
  NOT Vihan's `vihan-giri` account. Did not use that account.
- `create_repository` (private, name cargox-real-os-test-20261221)
  failed: `403 Resource not accessible by integration`.
- Connector tool list also has no delete-repository and no Actions
  run/log tool, so even a created repo could not be deleted or
  monitored through the connector alone.

## Next step needed (parent/browser)

Sign in to GitHub as vihan-giri in live browser (saved login may
exist), create PRIVATE repo `cargox-real-os-test-20261221`, upload
the 4 prepared files, wait for Actions, read result-windows.txt /
result-macos.txt (+ screenshot b64), then DELETE repo in Settings
and verify. Or connect vihan-giri account to GitHub connector with
repository creation + admin access. Never ask password in chat.

## Update 2026-12-21 evening: real test + Mac fix

- Real Windows (GitHub Actions): PASSED.
- Real macOS 26.7.3 arm64: old macos-hello
  (sha256 48202b7c..., unsigned x86_64 Mach-O) was
  Killed: 9, no stdout. Root cause: Apple Silicon
  requires native arm64 code with a valid ad-hoc
  signature; unsigned wrong-arch code is killed
  before main.
- Fix in selfhost/macos.cargox (Cargox itself, no
  external tools): native arm64 emitter (write
  syscall x16=4, svc #0x80), 16 KiB pages,
  __TEXT+__LINKEDIT, LC_BUILD_VERSION (macOS 11+),
  LC_CODE_SIGNATURE SuperBlob + CodeDirectory
  (SHA-256 page hashes computed in Cargox,
  CS_ADHOC|CS_LINKER_SIGNED). Bootstrap gen1=gen2
  byte-identical; stage3 refreshed.
- New dist/macos-hello: 16,548 B, arm64,
  sha256 6c54baee84be37bfe509cec6c85c54219c7fc218e9d71207d25b765ec74f06ad.
  Local verification: file = Mach-O 64-bit arm64;
  tests/windows_macos_test.py 36/36 (parses Mach-O,
  recomputes signature page hashes). Real-Mac retest
  still pending -- do not claim it runs there yet.
- Retest bundle updated: benchmarks/real-os-test-prepared/
  (new macos-hello.b64; workflow macos-latest arm64 +
  file/codesign --verify steps). No new repo created;
  repo deletion pending email code, retest needs
  Vihan approval for repo reuse/creation.
