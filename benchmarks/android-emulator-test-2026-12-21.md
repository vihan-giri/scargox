# Android emulator test — pure Cargox APK (2026-12-21)

Vihan asked: test the APK on an Android emulator on the Linux VM,
like the Windows/Mac tests.

## Setup (free, official Google downloads, SHA1 verified)

- Emulator: modern 37.4.4 refuses ARM guests on x86_64 host
  ("CPU Architecture 'arm' is not supported by the QEMU2 emulator",
  arm64: "System image must match the host architecture").
- Used older official emulator build 7196367 (30.2.6), which still
  runs 32-bit ARM guests (qemu-system-armel-headless, TCG, no KVM
  on this VM). Its arm64 guest exits silently on this VM.
- System image: google_apis armeabi-v7a API 25 (Android 7.1.1) —
  the newest 32-bit ARM image Google publishes. There is NO
  armeabi-v7a image for Android 10/11.
- AVD "redmi9": armeabi-v7a, 720x1600, density 320, 2 cores,
  1536 MB RAM (VM limit; Redmi 9 India M2006C3MII is Helio G35,
  PowerVR GE8320, Android 10 at launch, 4 GB RAM, Cortex-A53).
  MIUI cannot be emulated. This is NOT a Redmi 9 replica.

## Result: pure APK OPENS in emulator

APK tested: same libcargox.so (armeabi-v7a + arm64-v8a) as
Cargox-Life-v1.8.apk, repackaged only with minSdk 21/target 25
because API 25 cannot install minSdk 26
(dist/Cargox-Life-v1.8-emu.apk, 29,212 B, signature verifies).

Boot took ~6 minutes (TCG). Install succeeded. Launch logcat:

```
I ActivityManager: Start proc 2496:com.cargox.app for activity com.cargox.app/android.app.NativeActivity
I Cargox: native UI onCreate
I Cargox: native UI window created
I Cargox: native UI first frame drawn
I ActivityManager: Displayed com.cargox.app/android.app.NativeActivity: +9s249ms
```

Screenshot: benchmarks/pure-apk-emulator-2026-12-21.png — full
Cargox Life UI drawn (Home/Focus/Health/Money, tabs). A system
"Process system isn't responding" dialog is emulator TCG slowness,
not the app.

## Honest conclusion

- Pure Cargox NativeActivity code + armeabi-v7a .so are basically
  sound: they load, onCreate, window, first frame on real Android
  (7.1.1) ARM32.
- This does NOT prove Redmi 9: phone is Android 10/11 + MIUI +
  PowerVR + 64-bit kernel/32-bit userspace, and there the same
  .so crashes before first frame (black screen, no green frame,
  no boot log). Root cause still NOT found; no fix was made in
  this round, so no new phone APK version is claimed.
- Difference candidates remaining: Android 10/11 NativeActivity/
  linker/SELinux behaviour, targetSdk 29 rules, PowerVR
  ANativeWindow format, MIUI.
- Next routes: x86_64 Android 11 Play image with ARM translation
  (closer Android version, translated .so — imperfect), or a
  phone-side logcat capture. Emulator pass != phone pass until
  Vihan confirms on Redmi 9.
