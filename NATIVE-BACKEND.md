# Scargox native backend

Scargox compiles straight to machine code. There is no C code
generation, no embedded C runtime and no external C compiler in the
normal path. The compiler is written in Scargox itself, and the
runtime is Scargox/native. Only Scargox underneath.

## How it works

- The compiler reads your `.scargox` file, checks it, and emits
  machine code directly for the target platform.
- Programs are small, start fast and use very little memory.
- Errors are friendly: the exact place is underlined, the problem is
  explained in plain English, and a fix is suggested. A crash or a
  garbage result should never reach the user.
- A borrow/ownership checker catches common data mistakes at compile
  time with the same friendly errors — no lifetimes to write.

## Platforms

- Linux x86_64 and ARM64
- Android (APK)
- Windows (EXE)
- macOS

## What runs natively

Core language, lists, dicts and JSON, records, files, tensors and
the small LLM interface, the website server, the 3D game runtime,
HTTPS, SQLite, and the Android app runtime — all without Python, C
or any external compiler.

## By Vihan Labs

Scargox is made by Vihan Labs. No cloud: your apps and websites run
on your own computer or phone, and your data stays with you.
