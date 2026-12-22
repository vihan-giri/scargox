# Redmi 9 test — Cargox native APK (N5 gate)

Prepared 2026-12-21. This is the one remaining N5 item that
needs Vihan's phone. Nothing here is device-tested yet; the
default APK build stays Kotlin until this test passes.

## File to install (one tap)

- `dist/cargox-life-native.apk` — 41,450 bytes
  sha256 `eb7fc1b699477e6481e66a28a4fd5a42213420f6c8d5db1463abac04d9c658f7`
- Built from `examples/android-app.cargox` (15 lines) with
  `./cargox build examples/android-app.cargox -o dist/cargox-life-native.apk --apk-native`
- Verified on this computer (not on a phone): apksigner
  v2+v3 signature verifies, aapt2 badging
  `com.cargox.app`, label "Cargox Life", minSdk 26,
  targetSdk 34, `native-code: 'arm64-v8a'`, launchable
  `android.app.NativeActivity`, no dex/Kotlin, `.so` stored
  16KB-aligned. Kotlin default APK is unchanged:
  `dist/cargox-life.apk` 4,669,843 bytes (~113x bigger).

## Vihan, phone pe sirf ye check karo (2 minute)

1. APK file phone pe kholo -> Install dabao. Agar Android
   "unknown app / allow" puche to Allow karke install karo.
   (Ye debug-signed hai, Play Store wala nahi — isiliye
   warning normal hai.)
2. App kholo: "Cargox Life" screen dikhni chahiye —
   Home tab, Focus/Health/Money cards.
3. Neeche ke tabs dabao: Home -> Tasks -> Settings.
   Har tab pe content badalna chahiye, app band/crash
   nahi hona chahiye.
4. Settings tab pe dono toggle (Dark glass, Daily
   reminder) on/off karke dekho.
5. Settings pe "Your name" wale box pe tap karo —
   keyboard khulna chahiye, naam type karo.
6. App band karke dobara kholo: toggle ki state aur
   type kiya naam yaad rehna chahiye (phone pe hi save
   hota hai, koi cloud/internet nahi).
7. Phone ghuma ke (rotate) dekho, app crash nahi hona
   chahiye.

## Result kaise batana hai

- Sab chala: bas bolo "native APK chal gaya" — phir
  Android default Kotlin se native kar diya jayega aur
  N5 ka ye hissa complete mana jayega.
- Kuch atka: kis step pe, screen pe kya dikha (photo ho
  to best) — wahi fix hoga, default tab tak Kotlin hi
  rahega. Galat result ko pass nahi mana jayega.

## Honest limits (abhi)

- Emulator pe draw/tap/toggle/form/persist test pass hai
  (NATIVE-BACKEND.md 2026-12-21 02:33/03:39 IST), lekin
  asli Redmi 9 + Gboard keyboard abhi test nahi hua.
- ARM64 Linux binaries bhi abhi emulator-proven hain;
  qemu/hardware run abhi baki hai (2026-12-21 qemu route
  security check pe ruka, details NATIVE-BACKEND.md).
- Cargox final nahi hai, kuch publish nahi hua.

## Update 2026-12-21 ~15:54 IST — "app not installed" report

Vihan reported the native APK shows "app not installed" on
his Redmi 9. Diagnosis (local evidence):
- Signature is valid (apksigner v2+v3 verify) and the SAME
  debug cert as the Kotlin APK, so it is not a signature
  mismatch. minSdk 26 / targetSdk 34 are fine for Redmi 9
  (Android 10/11). Zip alignment clean, .so 16KB-aligned.
- Most probable root cause: ABI. The native APK contains
  ONLY lib/arm64-v8a. The India Redmi 9 (M2006C3MII
  "cattail", Helio G35) is 32-bit userspace — ABIs
  armeabi/armeabi-v7a only — so Android rejects an
  arm64-only APK with INSTALL_FAILED_NO_MATCHING_ABIS,
  shown by MIUI as "app not installed". (Global Redmi 9
  lancelot/G80 is arm64; India variant is not.) Confirm
  via Settings > About phone > Model number.
- Secondary defect found+fixed: manifest had NO
  versionCode/versionName (badging showed empty).
  Fixed APK: dist/cargox-life-native-fixed.apk, 57,831
  bytes, sha256
  149708ecb7a127efd8f8f91e5392fb6fc3e5f591802216d7f5aee6e56fe50157
  versionCode 2 / versionName 1.1, extractNativeLibs=true,
  apksigner v2+v3 verify, zipalign clean. Source fix in
  selfhost/native_android.cargox + android.cargox (needs
  stage3 bootstrap rebuild to bake into ./cargox builds).
- Honest limit: the fixed APK is still arm64-only. If
  Vihan's phone is the India cattail variant it will STILL
  not install; the real fix then is an armeabi-v7a (ARM32)
  native backend/.so, which does not exist yet. Kotlin
  dex APK (no native libs) remains the installable
  default until then. Nothing here is phone-tested.

## Update 2026-12-21 ~16:10 IST — universal APK (ARM32 fix)

The arm64-only APK was replaced by a universal APK with
both lib/arm64-v8a and lib/armeabi-v7a (ARM32 backend in
selfhost/native_android.cargox), so the India Redmi 9
(cattail, 32-bit userspace) can install it:

- `dist/cargox-life-native.apk` — 107,132 bytes
  sha256 `2a7aa35047c1593fcf257d6203facf8f4452daaa74312453dfd74031203f016d`
- versionCode 3 / versionName 1.2, minSdk 26, targetSdk 34,
  aapt2 badging `native-code: 'arm64-v8a' 'armeabi-v7a'`,
  apksigner v2+v3 verify, zipalign clean, both .so stored
  16KB-aligned, same debug signing key as before.
- ARM32 .so executed under qemu-arm with stub
  libandroid/liblog: onCreate, draw, tab touch, form focus
  + keyboard show, typed text persisted. That is emulator
  proof, NOT phone proof.
- Vihan: same 2-minute check as above with this new file.
  Kotlin APK remains the default until the phone test
  passes. Cargox is not final, nothing published.

## Update 2026-12-21 ~16:10 IST — installs, black screen, back home

Vihan: install problem gone; tapping the app shows a
black screen for milliseconds, then returns home.
Hardening fix shipped (details NATIVE-BACKEND.md):
all 16 NativeActivity callbacks filled (6 were NULL),
ARM32 pop no longer clobbers the input callback's
return value, PT_GNU_STACK added to both .so files,
onCreate null-guards, startup log lines added.

- New file: `dist/cargox-life-native.apk` 107,132 bytes
  sha256 `38e28d82ef8353ba2d1fafd495b1aaee7417082c4892b3a23847a7e45adfae17`
  versionCode 4 / versionName 1.3. Identical copy with a
  simple name: `dist/Cargox-Life.apk`.
- Verified locally (not phone proof): qemu-arm harness
  ALL PASS incl. all-callbacks-non-NULL and input
  callback returns 1; apksigner v2+v3; zipalign clean;
  bootstrap byte-identical; suite 107/107, security 20/20.
- Vihan: uninstall the old app first, then install this
  new file and tap it. If it still goes black and back
  home, tell us exactly that — next step is logcat
  evidence, and the new log lines will show how far
  startup reached. Kotlin APK remains the default.

## Update 2026-12-21 ~16:39 IST — v1.3 same crash, try v1.4

Vihan: v1.3 installs, black screen, back home again.
Round-2 fix found a real bug (ARM32 code clobbered the
framework's saved registers r7/r11) and added crash
bisect aids. New file, uninstall old app first:

- `dist/Cargox-Life-v1.4.apk` — 156,284 bytes,
  versionCode 5 / versionName 1.4, sha256
  `e3108f6aec759af9fedfa55767101a873bcb3a2f6dc9609ed6bff256d7aa4a5c`
- Minimal variant if needed: `dist/Cargox-Hello-v1.4.apk`
  123,516 bytes (same package, replaces the app).

Vihan, install karke app kholo aur ye batao:
1. App khula aur screen dikhi? Tabs/toggle/form check
   karo jaise upar wale steps me hai.
2. Agar ab bhi band ho jaye: kya ek pal ke liye HARI
   (green) screen dikhi thi? Haan/naa batao.
3. File manager me Android/data/com.cargox.app/files/
   folder kholo — wahan `cargox-boot.log` file hai?
   Hai to uski aakhri line batao (photo best). File hi
   nahi hai, ye bhi batao — usse pata chalega crash
   app khulne se pehle hai ya baad me.

Emulator test pass hai, lekin asli proof tumhara phone
hi hai. Kotlin APK abhi bhi default hai.

## Update 2026-12-21 ~16:49 IST — v1.4 same crash, try v1.5

Vihan: v1.4 bhi black screen, back home, green nahi
dikha, boot log nahi mila. Round-3 me asli galti mili:
input queue jodne me galat number (0) ja raha tha, jabki
Android ko -2 chahiye hota hai jab callback diya ho —
ye startup me hi app ko band kar sakta hai. Boot log
wali folder bhi app khud nahi banata tha, isiliye log
file banti hi nahi thi; ab app folder khud banayega.

- New file: `dist/Cargox-Life-v1.5.apk` — 156,444 bytes,
  versionCode 6 / versionName 1.5, sha256
  `de2be24147738da7ca675883ebefef8b51c2e9db1693c761f2629a58e220fba2`
- Minimal variant: `dist/Cargox-Hello-v1.5.apk`
  123,676 bytes (same package, replaces the app).

Vihan: purani app uninstall karke v1.5 install karo,
phir app kholo.
1. Screen dikhi to tabs/toggle/form/keyboard check karo
   (upar wale steps).
2. Agar ab bhi band ho: hari (green) screen ek pal ke
   liye dikhi thi? Haan/naa.
3. File manager me Android/data/com.cargox.app/files/
   me `cargox-boot.log` hai? Hai to aakhri line batao
   (photo best). Ab ye file banni chahiye agar app
   khulna start bhi hua ho.

Emulator/qemu test pass hai (suite 107/107, security
20/20), lekin asli proof tumhara phone hi hai. Kotlin
APK abhi bhi default hai.

## Update 2026-12-21 ~18:46 IST — v1.5 same crash, try v1.6

Vihan: resent v1.5 (156,444 bytes) downloaded, installed,
still black screen for a millisecond or two, back home.
v1.3/v1.4/v1.5 all crash identically; no green screen,
no boot log. Previous claimed causes are NOT proven.

Round-4 audit (as Android sees it): manifest, signing
v2+v3, zip alignment (.so at 16384 / 81920, 16KB),
ELF32/ELF64 headers, dynamic section, GNU+SysV hash,
relocations, callbacks, entry prologue and draw at
720x1600/stride 768 under qemu all check out. No root
cause proven yet. Two real-device-only suspects fixed
in v1.6, plus a diagnostic stage pause:

1. Buffer geometry (RGBA_8888) is now set BEFORE the
   first ANativeWindow_lock, and both plain frame and
   full draw refuse u32 pixel writes unless the locked
   buffer format is 1 (RGBA_8888) or 2 (RGBX_8888).
   Before, the first lock could return the device
   default format; u32 writes into a 16-bit buffer
   would overrun it before any frame posted.
2. ALooper_prepare replaced with ALooper_forThread
   (the main thread already has a Java looper; prepare
   is the wrong API there).
3. After the green plain frame posts, the app sleeps
   700ms before the full draw, so the green stage is
   human-visible and bisects the fault by eye.

- `dist/Cargox-Life-v1.6.apk` — 156,444 bytes,
  versionCode 7 / versionName 1.6, sha256
  `ea1ad33751e093809c8980debe26c3f6921996610fa5eed8db336a1610c843dd`
- Minimal variant: `dist/Cargox-Hello-v1.6.apk`
  140,060 bytes, sha256
  `e40b2fb4b3486f1fa217d0ba761ddf66c251cfb30249ffc4602094cb75c8e4fd`
  (same package, replaces the app).
- Verified locally: aapt2 badging (versionCode 7,
  minSdk 26, targetSdk 29, native-code arm64-v8a +
  armeabi-v7a), apksigner v2+v3, zipalign OK, ARM32
  qemu harness ALL PASS (boot log boot1-boot6, touch,
  keys, relaunch). Emulator pass is NOT phone proof.

Vihan: purani app uninstall karke v1.6 install karo,
phir app kholo.
1. Pehle HARI (green) screen ~700ms dikhni chahiye,
   phir asli app screen. Dono dikhe to tabs/toggle/
   form/keyboard check karo.
2. Green dikha lekin phir band ho gaya = fault full
   draw/input me hai. Green bilkul nahi dikha = fault
   app load/onCreate/window-lock me hai. Ye farak batao.
3. File manager me Android/data/com.cargox.app/files/
   me `cargox-boot.log` hai? Hai to aakhri line batao
   (photo best).

Kotlin APK abhi bhi default hai, jab tak native APK
tumhare Redmi 9 par khulna confirm nahi hota.

## Update 2026-12-21 ~19:03 IST — screen recording, v1.6 also crashes, v1.7 diagnostics

Vihan sent a screen recording: tap Cargox Life icon, dark
grey/black window ~2 seconds, back to home. NO green screen
ever. Fault is BEFORE the green diagnostic post: lib load /
ANativeActivity_onCreate / window creation, not full draw.
v1.3-v1.6 all crash identically; no claimed cause is proven.

Deep audit of v1.6 hand-rolled .so (both ABIs): manifest,
lib_name, exported ANativeActivity_onCreate, GNU+SysV hash
(verified by recomputation), DT_NEEDED, REL/RELA GLOB_DAT
only, no text relocations, callbacks struct offsets/order,
ANativeActivity field offsets, ARM32 entry prologue and
syscall-number mapping all check out on paper and under
qemu. Remaining unproven suspects are real-device-only
linker/framework interactions with the hand-rolled ELF
(no section headers, no .note.android.ident, no DT_FLAGS,
symbol st_shndx pointing at nonexistent sections, BIND_NOW
absent) — none proven, so v1.7 bisects instead of guessing:

1. `dist/Cargox-Diag-v1.7.apk` — 25,068 bytes, versionCode 8,
   sha256 1bc7a35818cdf8e7dc2096c87c891ce5a1353531c4b2339674ae580d39689491
   PURE NativeActivity, but .so compiler-built with clang
   (arm64-v8a + armeabi-v7a), minimal C: onCreate fills
   callbacks, window created -> solid green frame + boot
   log. No Cargox codegen, no input attach, no draw code.
2. `dist/Cargox-DiagJava-v1.7.apk` — 29,221 bytes,
   versionCode 9, sha256
   209727ef81afa97c3dfd0e7f6f020185cd71b4f21d7b21498126e8755a3b9f07
   Tiny Java Activity (NOT pure native, bisect only):
   green screen "JAVA OK / ping = 42" if the same .so
   loads via System.loadLibrary + JNI; red screen with
   the error text if load fails. Also writes boot log.

Both: same package com.cargox.app, same debug signing key,
minSdk 26, targetSdk 29, extractNativeLibs=true,
apksigner v2+v3 verify, zipalign -p 16 OK, aapt2 badging OK.
Sources: benchmarks/diag-v17/. NOT phone-tested; no claim
either opens on the Redmi 9.

Vihan, ek-ek karke test karo (purani app uninstall pehle):
1. Pehle Cargox-Diag-v1.7 install karke kholo.
   - Hari green screen rukti hai = NativeActivity +
     compiler .so theek hai; galti Cargox ke hand-rolled
     .so/code me hai, wahi fix hoga.
   - Ye bhi band ho jaye = galti NativeActivity/manifest/
     phone side hai, phir step 2 bataega.
2. Phir Cargox-DiagJava-v1.7 install karke kholo.
   - Green "JAVA OK ping = 42" = .so load hota hai,
     galti NativeActivity path me hai.
   - Red screen = error text ki photo bhejo.
   - Ye bhi band = install/MIUI side ki galti.
3. Dono ke baad Android/data/com.cargox.app/files/ me
   cargox-boot.log ki aakhri lines batao (photo best).

Kotlin APK abhi bhi default hai. Kuch publish nahi hua.

## Update 2026-12-21 ~19:10 IST — DiagJava OK on phone, v1.8 both routes

Vihan sent a photo from his Redmi 9: Cargox-DiagJava-v1.7
green screen "JAVA OK / Native lib loaded / ping = 42".
PROVEN on real phone: compiler-built (clang) .so loads via
System.loadLibrary + JNI, Java Activity runs. NOT proven:
Cargox-Diag-v1.7 pure NativeActivity result (not reported),
and hand-rolled Cargox .so loading (diag .so was clang-built).

v1.8 delivers BOTH routes (sources benchmarks/diag-v18/):
1. `dist/Cargox-Life-v1.8.apk` — 131,564 bytes, versionCode 10,
   sha256 13231a73742b329d6df1926d934bfcc3e449e1038e995ddfe9b51ece2947e82d
   PURE NativeActivity, same hand-rolled Cargox .so as v1.6
   but ELF-patched to compiler-like structure: section header
   table + .shstrtab appended, defined symbols' st_shndx fixed
   to .text. (BIND_NOW/.note not added — no room in dynamic/
   phdr tables without relayout; honest limit.)
2. `dist/Cargox-LifeJava-v1.8.apk` — 135,717 bytes,
   versionCode 11, sha256
   f45a9839dac83d5fec715e0af927e53dd09f3a6aacf4689fa8d82ad735bcbdb3
   HONEST Java shell: LifeActivity (Java UI: Home/Tasks/
   Settings tabs, toggles, name field, SharedPreferences
   persist) loads the SAME hand-rolled Cargox .so via
   System.loadLibrary; green status line if it loads, red
   error text if not. Shell/UI is Java, NOT Cargox codegen;
   pure-native remains the goal.

Both: com.cargox.app, minSdk 26, targetSdk 29, both ABIs,
apksigner verify OK, zipalign -p 16 OK, aapt2 badging OK.
NOT phone-tested; no claim either opens.

Vihan, ek-ek karke (purani app uninstall pehle):
1. Cargox-Life-v1.8 kholo: green phir app screen = pure
   native fix kaam kar gaya. Band ho jaye = ELF patch
   kaafi nahi, step 2 bataega.
2. Cargox-LifeJava-v1.8 kholo: app khule + upar hari line
   "Cargox native lib loaded OK" = hand-rolled .so load
   hota hai, galti sirf NativeActivity path me hai; tabs/
   toggle/name check karo. Laal line aaye to photo bhejo —
   wahi asli load error hoga.
3. Android/data/com.cargox.app/files/cargox-boot.log ki
   aakhri lines batao (photo best).

Kotlin APK abhi bhi default hai. Kuch publish nahi hua.

## Update 2026-12-21 ~19:15 IST — BREAKTHROUGH: LifeJava v1.8 OPENS on Redmi 9

Vihan sent 3 screenshots from his Redmi 9: Cargox-LifeJava-v1.8
OPENS and works. Green line "Cargox native lib loaded OK
(hand-rolled .so)". Home tab with Focus/Health/Money cards,
Tasks tab (Drink water, Exercise, Read 10 pages), Settings
tab (Dark glass toggle on, Daily reminder toggle, Your name
field, SAVE NAME button) all visible/working in screenshots.

PROVEN on real phone:
- Java Activity shell runs; hand-rolled Cargox .so (ELF-patched
  v1.8) loads via System.loadLibrary. So ELF/load is NOT the
  pure-native crash cause.
- NOT proven: pure Cargox NativeActivity path (v1.8 pure
  result unconfirmed; v1.3-v1.6 crashed black->home, no green).
  Fault narrows to NativeActivity entry/callback/window/input
  path or manifest, not .so loading.
- Honest split v1.8 Java route: UI/shell/persistence = Java;
  loaded native lib = Cargox hand-rolled .so (load only, UI
  data was Java-hardcoded). Not pure Cargox app yet.

Next: v1.9 Java-route real app (thin Java shell, native-driven
data via JNI, honest labels) + pure NativeActivity v1.9
candidate only if concrete fix identified. Kotlin APK remains
default until pure native opens on phone / Vihan decides.
Nothing published, no money spent.

## Update 2026-12-21 ~19:50 IST — v1.9 Java-route built; pure v1.9 NOT built (no concrete fix)

Java-route real app: dist/Cargox-LifeJava-v1.9.apk, 152,243
bytes, versionCode 12 / 1.9, sha256
40fd65e84e594d12b0afa5c341b3b4c08ebd093ac7bb980d76d365924f4e6168
apksigner v2+v3 verify, zipalign -p 16 OK, aapt2 badging OK.
Sources benchmarks/diag-v19/. Honest split: Java = thin shell/
generic renderer (no app content); liblife.so = hand-written C
(clang, NOT Cargox codegen) owning UI spec/greeting/progress
via JNI; libcargox.so = hand-rolled Cargox lib unchanged,
loaded+reported, does not drive UI yet. NOT phone-tested yet;
v1.8 shell opening on Redmi 9 is proven, v1.9 is not.

Pure NativeActivity: NO v1.9 APK built — audit found no
concrete fix; guessing would repeat v1.3-v1.6. Manifest,
callbacks, activity offsets, entry trampoline, ELF hash/dlsym
simulation, harness all check out. Ranked suspects: (1)
NativeActivity/manifest/MIUI layer, (2) hand-rolled onCreate
extra work before first frame, (3) input queue attach,
(4) heavy main-thread window work/sleep, (5) ELF diffs (low).
Distinguishing tests already on phone-ready files: Diag v1.7
pure result + pure Life v1.8 result + boot log last line.
Pure APK opening still NOT claimed. Nothing published.
