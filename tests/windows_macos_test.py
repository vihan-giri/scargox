#!/usr/bin/env python3
"""Windows PE32+ + macOS Mach-O structural tests.

There is no Wine and no Mac on this VM, so these tests verify
structure only: PE/Mach-O headers, sections, import tables,
UTF-16 GUI strings, entry code bytes, friendly subset errors.
They do NOT prove the EXE runs on real Windows or the Mach-O
runs on a real Mac -- that stays explicitly unverified until
real hardware runs them (see RUST-SCOREBOARD.md).

Compiler under test: $SCARGOX_COMPILER or selfhost/scargox-stage3.
"""
import os
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPILER = os.environ.get("SCARGOX_COMPILER") or os.path.join(
    ROOT, "selfhost", "scargox-stage3")
PASS = 0
FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        print(f"FAIL {name} {extra}")


def build(src, out, *flags):
    return subprocess.run([COMPILER, "build", src, "-o", out, *flags],
                          capture_output=True, text=True, timeout=120)


def parse_pe(data):
    assert data[:2] == b"MZ"
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    assert data[pe:pe + 4] == b"PE\0\0"
    machine, nsec = struct.unpack_from("<HH", data, pe + 4)
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    entry, = struct.unpack_from("<I", data, opt + 16)
    subsystem, = struct.unpack_from("<H", data, opt + 68)
    dllchars, = struct.unpack_from("<H", data, opt + 70)
    dirs = [struct.unpack_from("<II", data, opt + 112 + i * 8)
            for i in range(16)]
    sections = []
    for i in range(nsec):
        s = opt + 240 + i * 40
        name = data[s:s + 8].split(b"\0")[0].decode()
        vsize, vaddr, rawsize, rawptr = struct.unpack_from(
            "<IIII", data, s + 8)
        chars, = struct.unpack_from("<I", data, s + 36)
        sections.append((name, vsize, vaddr, rawsize, rawptr, chars))

    def rva2off(rva):
        for _n, _vs, va, rs, rp, _c in sections:
            if va <= rva < va + max(rs, _vs):
                return rp + (rva - va)
        raise AssertionError(f"bad RVA {rva:#x}")

    def cstr(off):
        end = data.index(b"\0", off)
        return data[off:end].decode()

    imports = {}
    imp_rva = dirs[1][0]
    d = 0
    while True:
        ilt, _ts, _fwd, name_rva, iat = struct.unpack_from(
            "<IIIII", data, rva2off(imp_rva) + d * 20)
        if ilt == 0 and name_rva == 0 and iat == 0:
            break
        dll = cstr(rva2off(name_rva))
        names = []
        k = 0
        while True:
            thunk, = struct.unpack_from(
                "<Q", data, rva2off(iat) + k * 8)
            if thunk == 0:
                break
            names.append(cstr(rva2off(thunk) + 2))
            k += 1
        imports[dll] = names
        d += 1
    return {
        "machine": machine, "magic": magic, "entry": entry,
        "subsystem": subsystem, "dllchars": dllchars,
        "sections": sections, "imports": imports,
        "entry_off": rva2off(entry), "rva2off": rva2off,
    }


def main():
    tmp = tempfile.mkdtemp(prefix="scargox-winmac-")

    # W1 console hello
    out = os.path.join(tmp, "hello.exe")
    r = build(os.path.join(ROOT, "examples/windows-hello.scargox"),
              out, "--windows")
    check("console build rc", r.returncode == 0, r.stderr)
    data = open(out, "rb").read()
    pe = parse_pe(data)
    check("console PE32+ x86-64", pe["machine"] == 0x8664
          and pe["magic"] == 0x20B)
    check("console subsystem CUI", pe["subsystem"] == 3)
    # ASLR (DYNAMIC_BASE) yes; NX_COMPAT deliberately omitted in
    # the general PE writer v1 (RWX section, see native_pe.scargox).
    check("console ASLR", bool(pe["dllchars"] & 0x40))
    check("console kernel32 imports",
          {"SetConsoleOutputCP", "GetStdHandle", "WriteFile",
           "ExitProcess"} <= set(pe["imports"].get("kernel32.dll", [])),
          str(pe["imports"]))
    check("console text in image",
          b"Hello from Scargox on Windows!" in data
          and b"Answer:" in data)
    check("console EXE general-runtime size", len(data) <= 262144,
          str(len(data)))

    # .exe suffix alone selects Windows
    out2 = os.path.join(tmp, "auto.exe")
    r = build(os.path.join(ROOT, "examples/windows-hello.scargox"),
              out2)
    check(".exe auto-route", r.returncode == 0
          and open(out2, "rb").read()[:2] == b"MZ", r.stderr)

    # W2 GUI app (15-line DSL)
    out = os.path.join(tmp, "app.exe")
    r = build(os.path.join(ROOT, "examples/windows-app.scargox"),
              out, "--windows")
    check("gui build rc", r.returncode == 0, r.stderr)
    data = open(out, "rb").read()
    pe = parse_pe(data)
    check("gui subsystem GUI", pe["subsystem"] == 2)
    check("gui user32 imports",
          set(pe["imports"].get("user32.dll", [])) >=
          {"RegisterClassExW", "CreateWindowExW", "GetMessageW",
           "DispatchMessageW", "DefWindowProcW", "MessageBoxW",
           "PostQuitMessage", "ShowWindow"},
          str(pe["imports"]))
    check("gui gdi32 font import",
          pe["imports"].get("gdi32.dll") == ["GetStockObject"])
    # Entry frame: sub rsp, 168 must be imm32 form (48 81 EC A8),
    # not imm8 sign-extended -88 (48 83 EC A8).
    check("gui entry frame imm32",
          data[pe["entry_off"]:pe["entry_off"] + 4] ==
          bytes([0x48, 0x81, 0xEC, 0xA8]),
          data[pe["entry_off"]:pe["entry_off"] + 4].hex())
    check("gui UTF-16 title",
          "Scargox Life".encode("utf-16-le") in data)
    check("gui UTF-16 button text",
          "Save on this computer".encode("utf-16-le") in data)
    check("gui EXE small", len(data) <= 16384, str(len(data)))

    # Hindi GUI text survives as UTF-16
    src = os.path.join(tmp, "hindi.scargox")
    with open(src, "w", encoding="utf-8") as f:
        f.write('app("नमस्ते", "दुनिया")\n'
                'tab("Home", "स्वागत")\n'
                'card("काम", "आज")\nmake_app()\n')
    out = os.path.join(tmp, "hindi.exe")
    r = build(src, out, "--windows")
    check("hindi gui build", r.returncode == 0, r.stderr)
    if r.returncode == 0:
        check("hindi UTF-16 in image",
              "नमस्ते".encode("utf-16-le")
              in open(out, "rb").read())

    # macOS Mach-O console
    out = os.path.join(tmp, "mac-hello")
    r = build(os.path.join(ROOT, "examples/macos-hello.scargox"),
              out, "--macos")
    check("macos build rc", r.returncode == 0, r.stderr)
    data = open(out, "rb").read()
    magic, cputype, _sub, filetype, ncmds, sizeofcmds, flags = \
        struct.unpack_from("<IIIIIII", data, 0)
    check("mach-o 64 arm64 exec", magic == 0xFEEDFACF
          and cputype == 0x0100000C and filetype == 2)
    check("mach-o PIE flags", bool(flags & 0x200000))
    cmds = []
    p = 32
    entryoff = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, p)
        cmds.append(cmd)
        if cmd == 0x80000028:  # LC_MAIN
            entryoff, = struct.unpack_from("<Q", data, p + 8)
        p += cmdsize
    check("mach-o load commands", p == 32 + sizeofcmds
          and 0x19 in cmds and 0x0E in cmds and 0x0C in cmds
          and 0x80000022 in cmds and 0x02 in cmds
          and 0x0B in cmds and 0x26 in cmds
          and b"__PAGEZERO\0" in data,
          str([hex(c) for c in cmds]))
    check("mach-o LC_MAIN entry in file",
          entryoff is not None and entryoff < len(data))
    check("mach-o Darwin svc trap + text, no Linux svc",
          struct.pack("<I", 0xD4001001) in data
          and struct.pack("<I", 0xD4000001) not in data
          and b"Hello from Scargox on macOS!" in data)
    # Ad-hoc code signature: LC_CODE_SIGNATURE SuperBlob with
    # one CodeDirectory; recompute every SHA-256 page hash.
    # (Apple Silicon kills unsigned/wrong-arch code: the old
    # unsigned x86_64 binary was Killed: 9 on real macOS
    # 26.7.3 arm64, 2026-12-21.)
    import hashlib
    sig = None
    p = 32
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, p)
        if cmd == 0x1D:  # LC_CODE_SIGNATURE
            sig = struct.unpack_from("<II", data, p + 8)
        p += cmdsize
    check("mach-o LC_CODE_SIGNATURE present", sig is not None
          and sig[0] + sig[1] == len(data), str(sig))
    if sig:
        off, ln = sig
        smagic, slen, count, itype, ioff = \
            struct.unpack_from(">IIIII", data, off)
        cd = off + ioff
        (cmagic, clen, cver, cflags, hash_off, ident_off,
         nspecial, ncode, code_limit) = \
            struct.unpack_from(">9I", data, cd)
        hash_size, hash_type, _plat, page_exp = data[cd + 36:cd + 40]
        check("codesig superblob+CD header",
              smagic == 0xFADE0CC0 and slen == ln and count == 1
              and cmagic == 0xFADE0C02 and cflags & 0x2
              and hash_size == 32 and hash_type == 2
              and page_exp == 12 and code_limit == off,
              f"{smagic:#x} {cmagic:#x} flags={cflags:#x}")
        page = 1 << page_exp
        hashes_ok = all(
            data[cd + hash_off + i * 32: cd + hash_off + (i + 1) * 32]
            == hashlib.sha256(
                data[i * page:min((i + 1) * page, code_limit)]
            ).digest()
            for i in range(ncode))
        check("codesig page hashes recompute", hashes_ok
              and ncode == (code_limit + page - 1) // page)
    check("mach-o dyld+libSystem names",
          b"/usr/lib/dyld\0" in data
          and b"/usr/lib/libSystem.B.dylib\0" in data)
    check("mach-o executable bit", os.access(out, os.X_OK))

    # Friendly subset / routing errors: rc=1, nothing built.
    def expect_err(name, source, flags, needle, outname="x.exe"):
        src = os.path.join(tmp, name + ".scargox")
        with open(src, "w", encoding="utf-8") as f:
            f.write(source)
        out = os.path.join(tmp, outname)
        if os.path.exists(out):
            os.remove(out)
        r = build(src, out, *flags)
        check(name, r.returncode == 1 and needle in r.stderr
              and not os.path.exists(out),
              f"rc={r.returncode} err={r.stderr!r}")

    # General programs build for Windows now (not only constants).
    src = os.path.join(tmp, "win-print-var.scargox")
    with open(src, "w", encoding="utf-8") as f:
        f.write("x = 5\nprint(x)\n")
    out = os.path.join(tmp, "win-print-var.exe")
    r = build(src, out, "--windows")
    check("win-print-var builds", r.returncode == 0
          and open(out, "rb").read()[:2] == b"MZ", r.stderr)
    expect_err("win-unknown-fn", "print(nope)\n",
               ["--windows"], "nope")
    expect_err("mac-app", 'app("A", "B")\ntab("Home", "Welcome")\nmake_app()\n',
               ["--macos"], "does not support app windows",
               outname="x-mac")
    expect_err("win-not-exe", 'print("hi")\n',
               ["--windows"], "use -o name.exe", outname="x")
    expect_err("win-mac-conflict", 'print("hi")\n',
               ["--windows", "--macos"], "cannot be")

    # check + run routing
    r = subprocess.run(
        [COMPILER, "check",
         os.path.join(ROOT, "examples/windows-app.scargox"),
         "--windows"], capture_output=True, text=True, timeout=60)
    check("check --windows", r.returncode == 0
          and "Windows subset" in r.stdout, r.stdout + r.stderr)
    r = subprocess.run(
        [COMPILER, "run",
         os.path.join(ROOT, "examples/windows-hello.scargox"),
         "--windows"], capture_output=True, text=True, timeout=60)
    check("run --windows friendly", r.returncode == 1
          and "cannot be run directly here" in r.stderr, r.stderr)

    # Serve-crash regressions (os-equal run 10): affinity
    # mask pointer, clone caller frame, Winsock timeout
    # format. Source-level: real proof is the Windows runner.
    win_src = open(os.path.join(
        ROOT, "selfhost/native_win.scargox"),
        encoding="utf-8").read()
    check("affinity writes mask a3 not size a2",
          "__mem_set8(a3, i, 255)" in win_src
          and "__mem_set8(a2, i, 255)" not in win_src)
    check("clone child rbp is caller frame",
          "__mem_set64(param, 16, __mem64(frame, 0))"
          in win_src)
    check("winsock timeout timeval to ms DWORD",
          "* 1000 + __mem64(val, 8) / 1000" in win_src)

    print(f"\n{PASS} passed, {FAIL} failed "
          f"(structure only; real Windows/Mac unverified)")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
