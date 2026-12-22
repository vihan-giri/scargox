# Windows EXE under Wine — 2026-12-21

Wine 9.0 (Ubuntu 9.0~repack-4build3), installed free via apt (wine64,
--no-install-recommends) on Muse's Ubuntu 24.04 VM. Wine is a
compatibility layer, NOT real Windows. Real Windows/Mac verification
is still pending; never claim it from this test.

## windows-hello.exe (1,536 B, sha256 d5edfb59…)
Ran, exit 0, exact output:

```
Hello from Cargox on Windows!
This EXE was written by Cargox itself - no C, no MinGW.
Answer: 42
```

First attempt failed only because WINEPREFIX was on /tmp (512 MB
tmpfs, 100% full): "could not load kernel32.dll, status c0000135" +
"could not save registry … No space left on device". Moving the
prefix to ~/.cache fixed it — environment issue, not a PE/codegen bug.
No codegen fix was needed.

## windows-app.exe (5,120 B, sha256 a79505f4…)
Ran under Wine + Xvfb (1280x900 virtual display), stayed alive in its
message loop, no errors in log. Screenshot inspected:
windows-app-wine-screenshot.png — Cargox Life window with all tabs,
cards, items, name field, both toggles (Dark glass checked) and the
"Save on this computer" button rendered. Honest look: plain Win32
controls, light grey, not glassmorphism.

## macos-hello
Not run: Mach-O cannot run on Linux/Wine. Needs a real Mac or a
macOS CI runner (GitHub Actions macos-latest).

## Free real-machine routes (checked 2026-12-21)
- GitHub Actions: standard runners free+unlimited on PUBLIC repos;
  private repos get ~$12/month included compute on Free plan
  (~2,000 Linux min, ~1,200 Windows min, ~193 macOS min). A private
  test repo with only the .exe/.app binaries + workflow would test on
  real Windows/macOS without publishing Cargox source. Needs Vihan's
  GitHub account use; no card if no payment method added (jobs stop
  at allowance).
- Microsoft prebuilt Windows dev VMs: unavailable since 2024-10-23.
  Windows 11 Enterprise eval ISO: free, 90 days, needs a hypervisor
  with enough RAM/disk — this VM is too small/slow for a good test.
- Azure free account: $200/30 days but credit/debit card required —
  avoid per no-card rule.
- MacStadium: no free trial, from ~$109/month — avoid.
- BrowserStack: free trial is browser/mobile testing minutes, not a
  desktop where we can run our EXE — not useful here.

Recommendation: Wine result now (done); next real proof = private
GitHub repo Actions windows-latest + macos-latest running the three
binaries, with Vihan's permission to use his GitHub account. Nothing
published, zero money spent.
