#!/usr/bin/env python3
"""OS-equal structure tests: full PE32+ (Windows) + arm64 Mach-O
(macOS) + Linux ELF unchanged.

ROOT is the parent of tests/; $SCARGOX_REPO overrides it.

What this proves, and what it does not
--------------------------------------
This is a *structure* gate that runs on Linux: it cross-builds
general programs (vars, loops, functions, dict, tensors, file IO,
the two-line website, and the compiler itself) with --windows /
--macos and parses the bytes: PE headers/sections/imports/entry,
Mach-O segments/load commands/LC_MAIN/code-signature page hashes,
plus the same programs as Linux ELF built, run, and byte-compared
for determinism. It does NOT prove the EXE runs on Windows or the
Mach-O runs on a Mac -- that is the GitHub Actions os-equal
workflow's job (windows-latest + macos-15 arm64 executing the
cross-built compiler). Structure alone has lied before here: two
Mach-O builds that looked fine were Killed: 9 on a real Mac
(no __PAGEZERO/dyld-info/symtab; 16 KiB signature pages instead
of 4 KiB), which is why the segment/signer checks below are
field-level, not magic-bytes-level.

The general PE/Mach-O writers have landed (2026-12-28): this
gate cross-builds general programs and the compiler itself and
must pass on Linux. Execution on real Windows/Mac is still
pending the os-equal CI workflow going green; do not weaken
checks to make a subset pass.

Usage:
    python3 tests/os_equal_test.py [--compiler PATH]
                                   [--skip-compiler]
                                   [--linux-gates]
Compiler: --compiler, else $SCARGOX_COMPILER, else
selfhost/scargox-stage3. --skip-compiler (or
OS_EQUAL_SKIP_COMPILER=1) drops the two compiler-scale builds
for a fast loop; CI must run without it. --linux-gates (or
OS_EQUAL_LINUX_GATES=1) additionally runs the existing Linux
suites (run_tests, native_test, safety_test, security_test,
arm64_test) as subprocesses and requires each to pass, so a
target-writer change cannot silently break the Linux gates;
without the flag this file still builds+runs ELF hello/feature
with exact stdout, which is the cheap always-on version.
SCARGOX_NO_CACHE=1 is forced for every build so a stale check
cache cannot mask a broken target.
"""
import argparse
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

PASS = 0
FAIL = 0
FAILED = []


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"PASS {name}")
    else:
        FAIL += 1
        FAILED.append(name)
        print(f"FAIL {name} {extra}")


def guard(name, fn):
    """Run fn(); a parser exception is a FAIL, never a traceback
    that hides every later check."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - report, keep going
        check(name, False, f"{type(exc).__name__}: {exc}")


def find_root():
    env = os.environ.get("SCARGOX_REPO")
    if env:
        return os.path.abspath(env)
    here = os.path.dirname(os.path.abspath(__file__))
    # Installed location: tests/os_equal_test.py.
    return os.path.dirname(here)


ROOT = find_root()
COMPILER = None  # set in main()
BUILD_ENV = dict(os.environ, SCARGOX_NO_CACHE="1")


def build(src, out, *flags, timeout=300):
    return subprocess.run(
        [COMPILER, "build", src, "-o", out, *flags],
        capture_output=True, text=True, timeout=timeout,
        env=BUILD_ENV)


def build_ok(label, src, out, *flags, timeout=300):
    """Build and return the bytes, or None after recording FAIL."""
    if os.path.exists(out):
        os.remove(out)
    r = build(src, out, *flags, timeout=timeout)
    ok = r.returncode == 0 and os.path.exists(out)
    check(f"{label}: build rc", ok,
          f"rc={r.returncode} out={r.stdout!r} err={r.stderr!r}")
    if not ok:
        return None
    return open(out, "rb").read()


# ----------------------------------------------------------------
# Programs under test. hello/feature/website are the same sources
# on all three OSes; the compiler build is the full-closure proof
# (26 imports, multi-MB code, web/game/anime/LLM runtimes).
# ----------------------------------------------------------------

FEATURE_SRC = """\
fn fib(n) { if n < 2 { return n } return fib(n - 2) + fib(n - 1) }
total = 0
for i in 1 to 100 { total += i }
d = dict()
set_key(d, "score", 95)
w = zeros(3)
w[0] = 1.5
w[1] = 2.5
push(w, 4)
print("os-equal-feature", fib(15), total, get_num(d, "score"), sum(w))
print("args", argc(), env("SCARGOX_OS_EQUAL_MARKER"))
p = "os-equal-feature.txt"
print(save(p, "feature-file-marker"), read(p), delete_file(p))
"""
FEATURE_STDOUT = ("os-equal-feature 610 5050 95 8\n"
                  "args 1 marker42\n"
                  "true feature-file-marker true\n")
HELLO_STDOUT = "Hello from Scargox!\nVihan\nx is big\n21\n"

# kernel32 imports every general console program must carry:
# entry (command line / environment / std handles) + write +
# exit. Subset equality is deliberately NOT asserted -- adding
# an import is fine, losing one of these is a broken entry/shim.
PE_CORE_IMPORTS = {"GetStdHandle", "WriteFile", "ExitProcess",
                   "GetCommandLineW", "GetEnvironmentStringsW"}
PE_FEATURE_IMPORTS = PE_CORE_IMPORTS | {
    "VirtualAlloc", "CreateFile2", "ReadFile", "CloseHandle",
    "DeleteFileW"}
PE_WEBSITE_WS2 = {"WSAStartup", "socket", "bind", "listen",
                  "accept", "send", "recv", "closesocket",
                  "setsockopt"}


# ----------------------------------------------------------------
# PE32+ parsing + validation
# ----------------------------------------------------------------

def parse_pe(data):
    if len(data) < 0x200 or data[:2] != b"MZ":
        raise ValueError("no MZ header")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if pe % 4 or pe + 24 > len(data) or data[pe:pe + 4] != b"PE\0\0":
        raise ValueError(f"bad PE signature at {pe:#x}")
    coff = pe + 4
    (machine, nsec, timestamp, symtab, nsyms, opt_size,
     coff_chars) = struct.unpack_from("<HHIIIHH", data, coff)
    opt = coff + 20
    if opt + opt_size > len(data):
        raise ValueError("optional header past EOF")
    u16 = lambda o: struct.unpack_from("<H", data, opt + o)[0]
    u32 = lambda o: struct.unpack_from("<I", data, opt + o)[0]
    u64 = lambda o: struct.unpack_from("<Q", data, opt + o)[0]
    dirs = [struct.unpack_from("<II", data, opt + 112 + i * 8)
            for i in range(16)]
    sections = []
    for i in range(nsec):
        s = opt + opt_size + i * 40
        if s + 40 > len(data):
            raise ValueError("section header past EOF")
        name = data[s:s + 8].split(b"\0")[0].decode("ascii", "replace")
        vsize, vaddr, rawsize, rawptr = struct.unpack_from(
            "<IIII", data, s + 8)
        chars, = struct.unpack_from("<I", data, s + 36)
        sections.append({"name": name, "vsize": vsize, "vaddr": vaddr,
                         "rawsize": rawsize, "rawptr": rawptr,
                         "chars": chars})

    def rva2off(rva):
        for sec in sections:
            span = max(sec["vsize"], sec["rawsize"])
            if sec["vaddr"] <= rva < sec["vaddr"] + span:
                off = sec["rawptr"] + (rva - sec["vaddr"])
                if off >= len(data):
                    raise ValueError(f"RVA {rva:#x} in BSS tail, "
                                     "no file bytes")
                return off
        raise ValueError(f"RVA {rva:#x} in no section")

    def cstr(off):
        end = data.index(b"\0", off)
        return data[off:end].decode("ascii")

    # Import descriptors -> {dll: [names]}, plus IAT slot map.
    imports = {}
    iat_slots = {}          # slot RVA -> (dll, name)
    ilt_mirror_ok = True
    imp_rva, imp_size = dirs[1]
    if imp_rva:
        d = 0
        while True:
            if d > 64:
                raise ValueError("import descriptors not terminated")
            ilt, _ts, _fwd, name_rva, iat = struct.unpack_from(
                "<IIIII", data, rva2off(imp_rva) + d * 20)
            if ilt == 0 and name_rva == 0 and iat == 0:
                break
            if not (ilt and name_rva and iat):
                raise ValueError(f"descriptor {d} has a zero field")
            dll = cstr(rva2off(name_rva))
            if dll in imports:
                raise ValueError(f"duplicate descriptor for {dll}")
            names = []
            k = 0
            while True:
                if k > 4096:
                    raise ValueError(f"{dll} thunks not terminated")
                thunk, = struct.unpack_from(
                    "<Q", data, rva2off(iat) + k * 8)
                ilt_thunk, = struct.unpack_from(
                    "<Q", data, rva2off(ilt) + k * 8)
                if thunk == 0:
                    if ilt_thunk != 0:
                        ilt_mirror_ok = False
                    break
                if thunk >> 63:
                    raise ValueError(f"{dll} ordinal import; "
                                     "named imports only")
                if thunk % 2:
                    raise ValueError(f"{dll} hint/name RVA odd")
                if ilt_thunk != thunk:
                    ilt_mirror_ok = False
                name = cstr(rva2off(thunk) + 2)
                names.append(name)
                iat_slots[iat + k * 8] = (dll, name)
                k += 1
            if len(set(names)) != len(names):
                raise ValueError(f"{dll} imports a name twice")
            imports[dll] = names
            d += 1
    return {
        "machine": machine, "nsec": nsec, "timestamp": timestamp,
        "symtab": symtab, "nsyms": nsyms, "opt_size": opt_size,
        "coff_chars": coff_chars, "magic": u16(0),
        "size_code": u32(4), "entry": u32(16), "base_code": u32(20),
        "image_base": u64(24), "sect_align": u32(32),
        "file_align": u32(36), "os_major": u16(40),
        "subsys_major": u16(48), "size_image": u32(56),
        "size_headers": u32(60), "checksum": u32(64),
        "subsystem": u16(68), "dll_chars": u16(70),
        "stack_reserve": u64(72), "stack_commit": u64(80),
        "heap_reserve": u64(88), "heap_commit": u64(96),
        "num_dirs": u32(108), "dirs": dirs, "sections": sections,
        "imports": imports, "iat_slots": iat_slots,
        "ilt_mirror_ok": ilt_mirror_ok, "rva2off": rva2off,
    }


def pe_rip_refs(data, pe):
    """RVAs referenced RIP-relative from executable sections:
    call/jmp qword [rip+disp32] (FF 15 / FF 25, the pe_call_imp /
    pe_jmp_imp forms) and mov/lea r64,[rip+disp32] (REX.W 8B/8D
    mod=00 rm=101, the pe_mov_rax_imp / pe_lea_rax_imp forms,
    generalised to any destination register). If a wrapper ever
    reaches an import through another encoding, extend this
    scanner -- do not drop the every-import-is-referenced check,
    it is what proves dead-runtime import pruning happened."""
    refs = set()
    for sec in pe["sections"]:
        if not sec["chars"] & 0x20000000:  # MEM_EXECUTE
            continue
        start, end = sec["rawptr"], sec["rawptr"] + sec["rawsize"]
        i = start
        while i < end - 6:
            b0, b1 = data[i], data[i + 1]
            if b0 == 0xFF and b1 in (0x15, 0x25):
                disp, = struct.unpack_from("<i", data, i + 2)
                refs.add(sec["vaddr"] + (i - start) + 6 + disp)
                i += 6
            elif (b0 in (0x48, 0x4C) and b1 in (0x8B, 0x8D)
                    and data[i + 2] & 0xC7 == 0x05):
                disp, = struct.unpack_from("<i", data, i + 3)
                refs.add(sec["vaddr"] + (i - start) + 7 + disp)
                i += 7
            else:
                i += 1
    return refs


def validate_pe(label, data, want_kernel32, markers,
                forbid_dlls=(), want_ws2=()):
    pe = parse_pe(data)
    secs = pe["sections"]
    check(f"{label} PE: PE32+ x86-64, 240B optional header",
          pe["machine"] == 0x8664 and pe["magic"] == 0x20B
          and pe["opt_size"] == 240)
    check(f"{label} PE: deterministic headers "
          "(zero timestamp/checksum/symtab)",
          pe["timestamp"] == 0 and pe["checksum"] == 0
          and pe["symtab"] == 0 and pe["nsyms"] == 0)
    check(f"{label} PE: executable, large-address, relocs kept",
          pe["coff_chars"] & 0x0002 and pe["coff_chars"] & 0x0020
          and not pe["coff_chars"] & 0x0001     # RELOCS_STRIPPED
          and not pe["coff_chars"] & 0x2000)    # DLL
    check(f"{label} PE: image base / alignments / subsystem",
          pe["image_base"] == 0x140000000
          and pe["sect_align"] == 0x1000 and pe["file_align"] == 0x200
          and pe["subsystem"] == 3              # console
          and pe["os_major"] >= 6 and pe["subsys_major"] >= 6)
    # ASLR bits are unconditional. NX is conditional on purpose:
    # the v1 writer uses one RWX .text (mirroring the ELF RWE
    # PT_LOAD) and must not claim NX_COMPAT; once sections split
    # RX/R/RW, NX becomes mandatory. Either posture passes, a
    # lying header does not.
    rwx = any(s["chars"] & 0x20000000 and s["chars"] & 0x80000000
              for s in secs)
    check(f"{label} PE: ASLR (DYNAMIC_BASE|HIGH_ENTROPY_VA), "
          "NX honest for section posture",
          pe["dll_chars"] & 0x0040 and pe["dll_chars"] & 0x0020
          and (rwx or pe["dll_chars"] & 0x0100),
          f"dll_chars={pe['dll_chars']:#x} rwx={rwx}")
    check(f"{label} PE: stack reserve >= 8 MiB (compiler frames), "
          "commit sane",
          pe["stack_reserve"] >= 8 * 1024 * 1024
          and 0x4000 <= pe["stack_commit"] < pe["stack_reserve"]
          and pe["heap_reserve"] >= pe["heap_commit"] > 0)
    check(f"{label} PE: 16 data directories, unsigned "
          "(no certificate table yet)",
          pe["num_dirs"] == 16 and pe["dirs"][4] == (0, 0))

    # Sections: aligned, ordered, non-overlapping, in-file.
    def align(v, a):
        return (v + a - 1) // a * a
    secs_ok = bool(secs) and pe["size_code"] > 0
    prev_end = pe["sect_align"]
    for s in secs:
        secs_ok &= s["name"].isprintable() and bool(s["name"])
        secs_ok &= s["vaddr"] % pe["sect_align"] == 0
        secs_ok &= s["vaddr"] >= prev_end
        secs_ok &= s["rawptr"] % pe["file_align"] == 0
        secs_ok &= s["rawsize"] % pe["file_align"] == 0
        secs_ok &= s["rawptr"] + s["rawsize"] <= len(data)
        secs_ok &= s["vsize"] > 0
        prev_end = s["vaddr"] + align(max(s["vsize"], 1),
                                      pe["sect_align"])
    secs_ok &= pe["size_image"] % pe["sect_align"] == 0
    secs_ok &= pe["size_image"] >= prev_end
    secs_ok &= pe["size_headers"] <= min(s["rawptr"] for s in secs)
    check(f"{label} PE: sections aligned/ordered/in-file, "
          "SizeOfImage covers them", secs_ok,
          str([(s["name"], hex(s["vaddr"]), s["vsize"],
                s["rawsize"]) for s in secs]))
    check(f"{label} PE: an executable and a writable section "
          "(code + BSS globals)",
          any(s["chars"] & 0x20000000 for s in secs)
          and any(s["chars"] & 0x80000000 for s in secs))

    # Entry: inside an executable section, at its start (the
    # entry shim is emitted first; dead-runtime elimination roots
    # at chunk 0), and the shim really calls into kernel32.
    entry_sec = next((s for s in secs
                      if s["vaddr"] <= pe["entry"]
                      < s["vaddr"] + max(s["vsize"], s["rawsize"])),
                     None)
    check(f"{label} PE: entry RVA in executable section, "
          "BaseOfCode matches",
          entry_sec is not None
          and entry_sec["chars"] & 0x20000000
          and pe["base_code"] == entry_sec["vaddr"],
          f"entry={pe['entry']:#x}")
    entry_off = pe["rva2off"](pe["entry"])
    refs = pe_rip_refs(data, pe)
    entry_calls = set()
    for i in range(entry_off, min(entry_off + 8192, len(data) - 6)):
        if data[i] == 0xFF and data[i + 1] == 0x15:
            disp, = struct.unpack_from("<i", data, i + 2)
            rva = pe["entry"] + (i - entry_off) + 6 + disp
            if rva in pe["iat_slots"]:
                entry_calls.add(pe["iat_slots"][rva][1])
    check(f"{label} PE: entry shim calls kernel32 "
          "(std handles / command line / exit)",
          bool(entry_calls & {"GetStdHandle", "GetCommandLineW",
                              "SetConsoleOutputCP", "ExitProcess"}),
          f"entry calls={sorted(entry_calls)}")
    check(f"{label} PE: no Linux syscall opcode in entry shim",
          b"\x0f\x05" not in data[entry_off:entry_off + 512])

    # Imports: expected set present, forbidden DLLs pruned away,
    # ILT mirrors IAT pre-load, every slot referenced by code.
    imports = pe["imports"]
    check(f"{label} PE: kernel32 core imports",
          want_kernel32 <= set(imports.get("kernel32.dll", [])),
          f"missing={sorted(want_kernel32 - set(imports.get('kernel32.dll', [])))} "
          f"all={ {k: len(v) for k, v in imports.items()} }")
    if want_ws2:
        check(f"{label} PE: ws2_32 socket imports",
              set(want_ws2) <= set(imports.get("ws2_32.dll", [])),
              f"ws2={imports.get('ws2_32.dll')}")
    check(f"{label} PE: unused DLLs pruned {sorted(forbid_dlls)}",
          not any(d in imports for d in forbid_dlls),
          f"dlls={sorted(imports)}")
    check(f"{label} PE: ILT mirrors IAT, descriptors terminated",
          pe["ilt_mirror_ok"] and bool(imports))
    unreferenced = [f"{dll}!{name}" for rva, (dll, name)
                    in pe["iat_slots"].items() if rva not in refs]
    check(f"{label} PE: every import slot referenced by code "
          "(pruning is real)", not unreferenced,
          f"unreferenced={unreferenced[:8]}")

    # Directories: import / base-reloc / IAT populated and sane;
    # every other RVA directory must land inside a section.
    imp_rva, imp_size = pe["dirs"][1]
    rel_rva, rel_size = pe["dirs"][5]
    iat_rva, iat_size = pe["dirs"][12]
    dirs_ok = (imp_rva and imp_size >= 40
               and imp_size == (len(imports) + 1) * 20
               and rel_rva and rel_size >= 10
               and iat_rva and iat_size >= 8)
    if pe["iat_slots"]:
        dirs_ok &= iat_rva <= min(pe["iat_slots"])
        dirs_ok &= max(pe["iat_slots"]) + 8 <= iat_rva + iat_size
    for idx, (rva, size) in enumerate(pe["dirs"]):
        if idx == 4 or rva == 0:
            continue
        try:
            pe["rva2off"](rva)
            if size:
                pe["rva2off"](rva + size - 1)
        except ValueError:
            dirs_ok = False
    # Base-reloc blocks parse; entries ABSOLUTE or DIR64 only
    # (dummy block today, real DIR64s if absolute fixups arrive).
    if rel_rva:
        off, end = pe["rva2off"](rel_rva), pe["rva2off"](rel_rva) \
            + rel_size
        while off + 8 <= end:
            _page, block = struct.unpack_from("<II", data, off)
            if block < 8 or block % 2 or off + block > end:
                dirs_ok = False
                break
            for j in range(off + 8, off + block, 2):
                if struct.unpack_from("<H", data, j)[0] >> 12 \
                        not in (0, 10):
                    dirs_ok = False
            off += block
        dirs_ok &= off == end
    check(f"{label} PE: import/reloc/IAT directories populated, "
          "all directories in-section", bool(dirs_ok),
          f"imp={pe['dirs'][1]} reloc={pe['dirs'][5]} "
          f"iat={pe['dirs'][12]}")

    # String constants present at even addresses (rope-tag rule:
    # odd pointer = rope node, so a flat string must be even).
    for marker in markers:
        at = data.find(marker)
        even = False
        if at >= 0:
            for s in secs:
                if s["rawptr"] <= at < s["rawptr"] + s["rawsize"]:
                    even = (s["vaddr"] + at - s["rawptr"]) % 2 == 0
        check(f"{label} PE: string {marker[:32]!r} in image, "
              "even address", at >= 0 and even, f"off={at}")
    return pe


# ----------------------------------------------------------------
# Mach-O parsing + validation
# ----------------------------------------------------------------

LC_SEGMENT_64 = 0x19
LC_SYMTAB = 0x02
LC_DYSYMTAB = 0x0B
LC_LOAD_DYLINKER = 0x0E
LC_UUID = 0x1B
LC_CODE_SIGNATURE = 0x1D
LC_LOAD_DYLIB = 0x0C
LC_FUNCTION_STARTS = 0x26
LC_DATA_IN_CODE = 0x29
LC_DYLD_INFO_ONLY = 0x80000022
LC_MAIN = 0x80000028
LC_BUILD_VERSION = 0x32
LC_UNIXTHREAD = 0x05
PAGE = 16384           # arm64 VM page
SIG_PAGE = 4096        # code-signing hash page (NOT 16 KiB)


def parse_macho(data):
    if len(data) < 32:
        raise ValueError("file too small for mach_header_64")
    (magic, cputype, subtype, filetype, ncmds, sizeofcmds,
     flags, reserved) = struct.unpack_from("<IIIIIIII", data, 0)
    cmds = []
    p = 32
    for _ in range(ncmds):
        if p + 8 > len(data):
            raise ValueError("load command past EOF")
        cmd, cmdsize = struct.unpack_from("<II", data, p)
        if cmdsize < 8 or cmdsize % 8 or p + cmdsize > len(data):
            raise ValueError(f"bad cmdsize {cmdsize} at {p}")
        cmds.append((cmd, p, cmdsize))
        p += cmdsize
    segments = {}
    for cmd, off, _size in cmds:
        if cmd != LC_SEGMENT_64:
            continue
        name = data[off + 8:off + 24].split(b"\0")[0].decode()
        (vmaddr, vmsize, fileoff, filesize, maxprot, initprot,
         nsects, segflags) = struct.unpack_from("<QQQQIIII",
                                                data, off + 24)
        sections = []
        for i in range(nsects):
            s = off + 72 + i * 80
            sname = data[s:s + 16].split(b"\0")[0].decode()
            segname = data[s + 16:s + 32].split(b"\0")[0].decode()
            addr, size = struct.unpack_from("<QQ", data, s + 32)
            offset, align, _reloff, _nrel, sflags = \
                struct.unpack_from("<IIIII", data, s + 48)
            sections.append({"name": sname, "segname": segname,
                             "addr": addr, "size": size,
                             "offset": offset, "align": align,
                             "flags": sflags})
        if name in segments:
            raise ValueError(f"duplicate segment {name}")
        segments[name] = {"vmaddr": vmaddr, "vmsize": vmsize,
                          "fileoff": fileoff, "filesize": filesize,
                          "maxprot": maxprot, "initprot": initprot,
                          "flags": segflags, "sections": sections}
    return {"magic": magic, "cputype": cputype, "subtype": subtype,
            "filetype": filetype, "ncmds": ncmds,
            "sizeofcmds": sizeofcmds, "flags": flags,
            "reserved": reserved, "cmds": cmds,
            "cmds_end": p, "segments": segments}


def macho_cmd(data, macho, want):
    return [(off, size) for cmd, off, size in macho["cmds"]
            if cmd == want]


def validate_macho(label, data, markers):
    m = parse_macho(data)
    segs = m["segments"]
    check(f"{label} Mach-O: 64-bit arm64 executable, PIE",
          m["magic"] == 0xFEEDFACF and m["cputype"] == 0x0100000C
          and m["subtype"] == 0 and m["filetype"] == 2
          and m["flags"] & 0x200000        # MH_PIE
          and m["flags"] & 0x000001        # MH_NOUNDEFS
          and m["flags"] & 0x000004        # MH_DYLDLINK
          and m["flags"] & 0x000080        # MH_TWOLEVEL
          and m["reserved"] == 0,
          f"magic={m['magic']:#x} cpu={m['cputype']:#x} "
          f"flags={m['flags']:#x}")
    check(f"{label} Mach-O: load commands exactly fill "
          "sizeofcmds, 8-aligned sizes",
          m["cmds_end"] == 32 + m["sizeofcmds"])
    required = {LC_SEGMENT_64, LC_DYLD_INFO_ONLY, LC_SYMTAB,
                LC_DYSYMTAB, LC_LOAD_DYLINKER, LC_UUID,
                LC_BUILD_VERSION, LC_MAIN, LC_LOAD_DYLIB,
                LC_FUNCTION_STARTS, LC_DATA_IN_CODE,
                LC_CODE_SIGNATURE}
    present = {cmd for cmd, _o, _s in m["cmds"]}
    check(f"{label} Mach-O: ld64 load-command set present, "
          "no LC_UNIXTHREAD",
          required <= present and LC_UNIXTHREAD not in present,
          f"missing={[hex(c) for c in required - present]}")
    check(f"{label} Mach-O: exactly one LC_MAIN and one "
          "LC_CODE_SIGNATURE",
          len(macho_cmd(data, m, LC_MAIN)) == 1
          and len(macho_cmd(data, m, LC_CODE_SIGNATURE)) == 1)

    # Segments: PAGEZERO / TEXT (R+X) / DATA (R+W, BSS heap) /
    # LINKEDIT (R). W^X is mandatory on Apple Silicon; a missing
    # __PAGEZERO or __DATA is a Killed: 9, not a style issue.
    check(f"{label} Mach-O: PAGEZERO/TEXT/DATA/LINKEDIT segments",
          {"__PAGEZERO", "__TEXT", "__DATA", "__LINKEDIT"}
          <= set(segs), f"segments={sorted(segs)}")
    if not {"__PAGEZERO", "__TEXT", "__DATA", "__LINKEDIT"} \
            <= set(segs):
        # Degrade, don't crash: still verify the signature so a
        # missing-segment build reports every defect at once.
        if "__LINKEDIT" in segs and "__TEXT" in segs:
            validate_signature(label, data, m, segs["__TEXT"])
        return m
    pz, text = segs["__PAGEZERO"], segs["__TEXT"]
    data_seg, link = segs["__DATA"], segs["__LINKEDIT"]
    check(f"{label} Mach-O: __PAGEZERO is 4 GiB unmapped",
          pz["vmaddr"] == 0 and pz["vmsize"] == 0x100000000
          and pz["fileoff"] == 0 and pz["filesize"] == 0
          and pz["maxprot"] == 0 and pz["initprot"] == 0
          and not pz["sections"])
    check(f"{label} Mach-O: __TEXT R+X at 0x100000000, "
          "16 KiB-aligned, vmsize==filesize",
          text["vmaddr"] == 0x100000000 and text["fileoff"] == 0
          and text["vmsize"] == text["filesize"]
          and text["vmsize"] % PAGE == 0
          and text["maxprot"] == 5 and text["initprot"] == 5)
    # __DATA: writable globals+heap as zerofill. filesize 0 is
    # the design; one zero page (16384) is the documented
    # fallback if dyld rejects filesize=0 -- both pass, file
    # bytes for the whole heap never do.
    check(f"{label} Mach-O: __DATA R+W after __TEXT, heap is "
          "virtual-only (filesize 0 or one page)",
          data_seg["vmaddr"] == text["vmaddr"] + text["vmsize"]
          and data_seg["maxprot"] == 3
          and data_seg["initprot"] == 3
          and data_seg["filesize"] in (0, PAGE)
          and data_seg["vmsize"] % PAGE == 0
          and data_seg["vmsize"] >= 512 + 67108864,
          f"data={data_seg}")
    check(f"{label} Mach-O: __LINKEDIT read-only, covers file "
          "tail, after __DATA in VM",
          link["maxprot"] == 1 and link["initprot"] == 1
          and link["fileoff"] == text["filesize"]
          + data_seg["filesize"]
          and link["fileoff"] + link["filesize"] == len(data)
          and link["vmaddr"] == data_seg["vmaddr"]
          + data_seg["vmsize"]
          and link["vmsize"] % PAGE == 0
          and link["vmsize"] >= link["filesize"])
    check(f"{label} Mach-O: no segment is writable+executable",
          all(not (s["initprot"] & 2 and s["initprot"] & 4)
              and not (s["maxprot"] & 2 and s["maxprot"] & 4)
              for s in segs.values()))

    # Sections.
    text_secs = {s["name"]: s for s in text["sections"]}
    data_secs = {s["name"]: s for s in data_seg["sections"]}
    check(f"{label} Mach-O: __text + __cstring sections",
          "__text" in text_secs and "__cstring" in text_secs,
          f"text sections={sorted(text_secs)}")
    tsec, csec = text_secs["__text"], text_secs["__cstring"]
    check(f"{label} Mach-O: __text is code inside __TEXT, "
          "instruction flags set",
          tsec["segname"] == "__TEXT" and tsec["size"] > 0
          and tsec["addr"] == text["vmaddr"] + tsec["offset"]
          and tsec["offset"] + tsec["size"] <= text["filesize"]
          and tsec["flags"] & 0x80000400 == 0x80000400
          and tsec["align"] >= 2)
    check(f"{label} Mach-O: __cstring literals inside __TEXT",
          csec["segname"] == "__TEXT"
          and csec["flags"] & 0xFF == 2     # S_CSTRING_LITERALS
          and csec["offset"] + csec["size"] <= text["filesize"])
    bss = next((s for s in data_seg["sections"]
                if s["flags"] & 0xFF == 1), None)  # S_ZEROFILL
    check(f"{label} Mach-O: __bss zerofill holds globals+heap",
          bss is not None and bss["segname"] == "__DATA"
          and bss["size"] >= 512 + 67108864
          and bss["addr"] == data_seg["vmaddr"]
          + (bss["offset"] - data_seg["fileoff"]
             if data_seg["filesize"] else 0),
          f"data sections={sorted(data_secs)} bss={bss}")
    for marker in markers:
        at = data.find(marker)
        check(f"{label} Mach-O: string {marker[:32]!r} in "
              "__cstring",
              csec["offset"] <= at < csec["offset"] + csec["size"],
              f"off={at} cstring=[{csec['offset']},"
              f"{csec['offset'] + csec['size']})")

    # LC_MAIN entry: inside __text, 4-aligned, shim that calls
    # the program and returns to dyld (BL + RET nearby), and the
    # runtime traps Darwin-style (svc #0x80), never Linux-style
    # (svc #0 with the number in x8 -- that binary dies on its
    # first write no matter how good the container is).
    (main_off, main_size), = macho_cmd(data, m, LC_MAIN)
    entryoff, stacksize = struct.unpack_from("<QQ", data,
                                             main_off + 8)
    check(f"{label} Mach-O: LC_MAIN entryoff inside __text, "
          "default stack",
          main_size == 24 and stacksize == 0
          and entryoff % 4 == 0
          and tsec["offset"] <= entryoff
          < tsec["offset"] + tsec["size"],
          f"entryoff={entryoff} stacksize={stacksize}")
    shim = [struct.unpack_from("<I", data, entryoff + 4 * i)[0]
            for i in range(256)
            if entryoff + 4 * i + 4 <= tsec["offset"] + tsec["size"]]
    check(f"{label} Mach-O: entry shim BLs program and RETs "
          "to dyld",
          any(w & 0xFC000000 == 0x94000000 for w in shim)
          and 0xD65F03C0 in shim)
    insns = struct.unpack_from(
        f"<{tsec['size'] // 4}I", data, tsec["offset"])
    check(f"{label} Mach-O: Darwin svc #0x80 traps present, "
          "zero Linux svc #0 in __text",
          0xD4001001 in insns and 0xD4000001 not in insns,
          f"svc80={insns.count(0xD4001001)} "
          f"svc0={insns.count(0xD4000001)}")

    # Dyld metadata: no binds/rebases (no imported symbols, no
    # absolute pointers), dylinker + libSystem named, build
    # version floored at macOS 11.0 (first arm64 macOS).
    (di_off, _), = macho_cmd(data, m, LC_DYLD_INFO_ONLY)
    check(f"{label} Mach-O: LC_DYLD_INFO_ONLY empty "
          "(no bind/rebase/export opcodes)",
          data[di_off + 8:di_off + 48] == b"\0" * 40)
    (dl_off, _), = macho_cmd(data, m, LC_LOAD_DYLINKER)
    (lib_off, _), = macho_cmd(data, m, LC_LOAD_DYLIB)
    check(f"{label} Mach-O: dyld + libSystem load commands",
          b"/usr/lib/dyld\0" in data[dl_off:dl_off + 64]
          and b"/usr/lib/libSystem.B.dylib\0"
          in data[lib_off:lib_off + 80])
    (bv_off, _), = macho_cmd(data, m, LC_BUILD_VERSION)
    platform, minos, sdk = struct.unpack_from("<III", data,
                                              bv_off + 8)
    check(f"{label} Mach-O: LC_BUILD_VERSION macOS >= 11.0",
          platform == 1 and minos >= 0x000B0000 and sdk >= minos,
          f"platform={platform} minos={minos:#x} sdk={sdk:#x}")
    (uuid_off, _), = macho_cmd(data, m, LC_UUID)
    check(f"{label} Mach-O: LC_UUID nonzero (deterministic)",
          data[uuid_off + 8:uuid_off + 24] != b"\0" * 16)

    # Symtab: _main at the LC_MAIN entry, __mh_execute_header,
    # everything inside __LINKEDIT; dysymtab counts add up.
    (st_off, _), = macho_cmd(data, m, LC_SYMTAB)
    symoff, nsyms, stroff, strsize = struct.unpack_from(
        "<IIII", data, st_off + 8)
    link_lo = link["fileoff"]
    link_hi = link["fileoff"] + link["filesize"]
    check(f"{label} Mach-O: symtab/strtab inside __LINKEDIT",
          nsyms >= 1 and link_lo <= symoff
          and symoff + nsyms * 16 <= link_hi
          and link_lo <= stroff and stroff + strsize <= link_hi)
    strtab = data[stroff:stroff + strsize]
    main_sym_ok = header_sym_ok = False
    for i in range(nsyms):
        n_strx, n_type, n_sect, _desc, n_value = \
            struct.unpack_from("<IBBHQ", data,
                               symoff + i * 16)
        if n_strx >= strsize:
            continue
        name = strtab[n_strx:].split(b"\0")[0]
        if name == b"_main":
            main_sym_ok = (n_value == text["vmaddr"] + entryoff
                           and n_sect == 1 and n_type & 0x0E == 0x0E)
        if name == b"__mh_execute_header":
            header_sym_ok = n_value == text["vmaddr"]
    check(f"{label} Mach-O: _main symbol at entry, "
          "__mh_execute_header at base",
          main_sym_ok and header_sym_ok)
    (ds_off, _), = macho_cmd(data, m, LC_DYSYMTAB)
    ilocal, nlocal, iext, nextdef, iundef, nundef = \
        struct.unpack_from("<IIIIII", data, ds_off + 8)
    check(f"{label} Mach-O: dysymtab local/ext/undef counts "
          "cover symtab",
          ilocal + nlocal <= nsyms and iext + nextdef <= nsyms
          and iundef + nundef <= nsyms and nundef == 0)
    (fs_off, _), = macho_cmd(data, m, LC_FUNCTION_STARTS)
    fs_dataoff, fs_size = struct.unpack_from("<II", data, fs_off + 8)
    first_uleb = None
    if link_lo <= fs_dataoff < link_hi and fs_size:
        val = shift = 0
        for byte in data[fs_dataoff:fs_dataoff + fs_size]:
            val |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                first_uleb = val
                break
    check(f"{label} Mach-O: function-starts in __LINKEDIT, "
          "first entry is the LC_MAIN entry",
          link_lo <= fs_dataoff
          and fs_dataoff + fs_size <= link_hi
          and first_uleb == entryoff,
          f"first={first_uleb} entryoff={entryoff}")
    (dc_off, _), = macho_cmd(data, m, LC_DATA_IN_CODE)
    dc_dataoff, dc_size = struct.unpack_from("<II", data, dc_off + 8)
    check(f"{label} Mach-O: data-in-code range inside "
          "__LINKEDIT (may be empty)",
          dc_size == 0 or (link_lo <= dc_dataoff
                           and dc_dataoff + dc_size <= link_hi))

    validate_signature(label, data, m, text)
    return m


def validate_signature(label, data, m, text):
    """Ad-hoc code signature: SuperBlob + one CodeDirectory,
    every 4 KiB page hash recomputed. This is the check whose
    absence shipped a Killed: 9 binary (16 KiB hash pages)."""
    (cs_off, _), = macho_cmd(data, m, LC_CODE_SIGNATURE)
    sig_off, sig_size = struct.unpack_from("<II", data, cs_off + 8)
    link = m["segments"]["__LINKEDIT"]
    check(f"{label} Mach-O: signature last in file, 16-aligned, "
          "inside __LINKEDIT",
          sig_off % 16 == 0 and sig_off + sig_size == len(data)
          and link["fileoff"] <= sig_off
          and sig_off + sig_size
          <= link["fileoff"] + link["filesize"],
          f"sig=({sig_off},{sig_size}) file={len(data)}")
    if sig_off + sig_size != len(data) or sig_size < 20:
        return
    smagic, slen, count = struct.unpack_from(">III", data, sig_off)
    check(f"{label} Mach-O: SuperBlob header",
          smagic == 0xFADE0CC0 and slen == sig_size and count >= 1,
          f"magic={smagic:#x} len={slen} count={count}")
    cd = None
    for i in range(count):
        itype, ioff = struct.unpack_from(
            ">II", data, sig_off + 12 + i * 8)
        if itype == 0:      # CSSLOT_CODEDIRECTORY
            cd = sig_off + ioff
    check(f"{label} Mach-O: SuperBlob has a CodeDirectory slot",
          cd is not None and sig_off <= cd < sig_off + sig_size)
    if cd is None:
        return
    (cmagic, clen, cver, cflags, hash_off, ident_off, nspecial,
     ncode, code_limit) = struct.unpack_from(">9I", data, cd)
    hash_size, hash_type, _platform, page_exp = data[cd + 36:cd + 40]
    ident = data[cd + ident_off:].split(b"\0")[0] \
        if ident_off < clen else b""
    check(f"{label} Mach-O: CodeDirectory header "
          "(ad-hoc|linker-signed, SHA-256, 4 KiB pages)",
          cmagic == 0xFADE0C02 and cver >= 0x20400
          and cflags & 0x0002               # CS_ADHOC
          and cflags & 0x20000              # CS_LINKER_SIGNED
          and not cflags & 0x10000          # not CS_RUNTIME
          and hash_size == 32 and hash_type == 2
          and page_exp == 12 and bool(ident),
          f"magic={cmagic:#x} ver={cver:#x} flags={cflags:#x} "
          f"hash={hash_size}/{hash_type} page_exp={page_exp} "
          f"ident={ident!r}")
    check(f"{label} Mach-O: codeLimit == signature offset, "
          "slot count == ceil(codeLimit / 4096)",
          code_limit == sig_off
          and ncode == (code_limit + SIG_PAGE - 1) // SIG_PAGE
          and hash_off + ncode * 32 <= clen
          and cd + clen <= sig_off + sig_size,
          f"codeLimit={code_limit} sig_off={sig_off} "
          f"ncode={ncode}")
    if clen >= 88:  # execSeg fields, CD version >= 0x20400
        exec_base, exec_limit, exec_flags = struct.unpack_from(
            ">QQQ", data, cd + 64)
        check(f"{label} Mach-O: execSeg covers __TEXT as main "
              "binary",
              exec_base == 0 and exec_limit == text["filesize"]
              and exec_flags & 1,
              f"base={exec_base} limit={exec_limit} "
              f"flags={exec_flags:#x}")
    bad = []
    for i in range(ncode):
        slot = data[cd + hash_off + i * 32:
                    cd + hash_off + (i + 1) * 32]
        want = hashlib.sha256(
            data[i * SIG_PAGE:min((i + 1) * SIG_PAGE,
                                  code_limit)]).digest()
        if slot != want:
            bad.append(i)
    check(f"{label} Mach-O: all {ncode} signature page hashes "
          "recompute", not bad, f"bad pages={bad[:8]}")
    if nspecial:
        check(f"{label} Mach-O: special slots fit before hash "
              "table", hash_off >= nspecial * 32)


# ----------------------------------------------------------------
# Linux ELF: unchanged behaviour guard
# ----------------------------------------------------------------

def validate_elf(label, data):
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ValueError("no ELF magic")
    check(f"{label} ELF: 64-bit little-endian x86-64",
          data[4] == 2 and data[5] == 1
          and struct.unpack_from("<H", data, 18)[0] == 62)
    e_type, = struct.unpack_from("<H", data, 16)
    e_entry, e_phoff = struct.unpack_from("<QQ", data, 24)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    loads = []
    for i in range(e_phnum):
        p = e_phoff + i * e_phentsize
        p_type, p_flags = struct.unpack_from("<II", data, p)
        p_off, p_vaddr, _paddr, p_filesz, p_memsz = \
            struct.unpack_from("<QQQQQ", data, p + 8)
        if p_type == 1:     # PT_LOAD
            loads.append((p_flags, p_off, p_vaddr, p_filesz,
                          p_memsz))
    check(f"{label} ELF: ET_EXEC with PT_LOAD, entry inside it, "
          "memsz >= filesz (BSS/heap tail)",
          e_type == 2 and bool(loads)
          and any(v <= e_entry < v + f and f <= mem
                  for _fl, _o, v, f, mem in loads)
          and all(o + f <= len(data)
                  for _fl, o, _v, f, _m in loads),
          f"type={e_type} entry={e_entry:#x} loads={loads}")


def run_exact(label, path, want_stdout, cwd):
    env = dict(os.environ, SCARGOX_OS_EQUAL_MARKER="marker42")
    r = subprocess.run([path], capture_output=True, text=True,
                       timeout=60, cwd=cwd, env=env)
    check(f"{label}: runs, exact stdout, rc 0",
          r.returncode == 0 and r.stdout == want_stdout
          and r.stderr == "",
          f"rc={r.returncode} stdout={r.stdout!r} "
          f"stderr={r.stderr!r}")


def linux_gates():
    """Existing Linux suites, unchanged, as subprocesses. Each
    must exit 0; suites that print a pass/fail summary must also
    say ", 0 failed" so a masked exit code cannot go green."""
    suites = ["run_tests.py", "native_test.py", "safety_test.py",
              "security_test.py", "arm64_test.py"]
    for suite in suites:
        path = os.path.join(ROOT, "tests", suite)
        if not os.path.exists(path):
            check(f"linux gate {suite} exists", False, path)
            continue
        env = dict(BUILD_ENV, SCARGOX_COMPILER=COMPILER)
        r = subprocess.run([sys.executable, path],
                           capture_output=True, text=True,
                           timeout=3600, env=env, cwd=ROOT)
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        summary_ok = ", 0 failed" in r.stdout
        check(f"linux gate {suite} unchanged: passes",
              r.returncode == 0 and summary_ok,
              f"rc={r.returncode} tail={tail}")


# ----------------------------------------------------------------

def main():
    global COMPILER
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--compiler", default=None)
    ap.add_argument("--skip-compiler", action="store_true",
                    default=os.environ.get(
                        "OS_EQUAL_SKIP_COMPILER", "") not in
                    ("", "0", "false", "no"))
    ap.add_argument("--linux-gates", action="store_true",
                    default=os.environ.get(
                        "OS_EQUAL_LINUX_GATES", "") not in
                    ("", "0", "false", "no"))
    args = ap.parse_args()
    COMPILER = os.path.abspath(
        args.compiler or os.environ.get("SCARGOX_COMPILER")
        or os.path.join(ROOT, "selfhost", "scargox-stage3"))
    check("compiler under test exists and is executable",
          os.access(COMPILER, os.X_OK), COMPILER)
    if FAIL:
        print(f"\n{PASS} passed, {FAIL} failed")
        return 1
    print(f"compiler: {COMPILER}\nrepo:     {ROOT}")

    tmp = tempfile.mkdtemp(prefix="scargox-os-equal-")
    hello = os.path.join(ROOT, "examples", "hello.scargox")
    website = os.path.join(ROOT, "examples",
                           "two-line-website.scargox")
    feature = os.path.join(tmp, "feature.scargox")
    with open(feature, "w", encoding="utf-8") as f:
        f.write(FEATURE_SRC)
    compiler_src = os.path.join(ROOT, "selfhost", "compiler.scargox")

    # (label, source, kernel32 wants, ws2 wants, forbidden DLLs,
    #  markers, build timeout)
    cases = [
        ("hello", hello, PE_CORE_IMPORTS, (),
         ("user32.dll", "gdi32.dll"),
         [b"Hello from Scargox!", b"Vihan", b"x is big"], 300),
        ("feature", feature, PE_FEATURE_IMPORTS, (),
         ("user32.dll", "gdi32.dll"),
         [b"os-equal-feature", b"feature-file-marker"], 300),
        ("website", website, PE_CORE_IMPORTS, PE_WEBSITE_WS2,
         ("user32.dll", "gdi32.dll"),
         [b"Code without limits"], 600),
    ]
    if not args.skip_compiler:
        cases.append(
            ("compiler", compiler_src,
             PE_FEATURE_IMPORTS,
             (), ("user32.dll", "gdi32.dll"),
             [b"Scargox compiler v5."], 900))

    built = {}
    for label, src, want_k32, want_ws2, forbid, markers, tmo \
            in cases:
        exe = os.path.join(tmp, label + ".exe")
        data = build_ok(f"{label} --windows", src, exe,
                        "--windows", timeout=tmo)
        if data is not None:
            built[(label, "pe")] = data
            guard(f"{label} PE structure",
                  lambda d=data, l=label, k=want_k32, w=want_ws2,
                  fb=forbid, mk=markers:
                  validate_pe(l, d, k, mk, fb, w))
            if label == "compiler":
                check("compiler PE: compiler-scale image (> 1 MiB, "
                      "not a subset stub)", len(data) > 1024 * 1024,
                      str(len(data)))
        mac = os.path.join(tmp, label + "-mac")
        data = build_ok(f"{label} --macos", src, mac,
                        "--macos", timeout=tmo)
        if data is not None:
            built[(label, "macho")] = data
            guard(f"{label} Mach-O structure",
                  lambda d=data, l=label, mk=markers:
                  validate_macho(l, d, mk))
            check(f"{label} Mach-O: executable bit set",
                  os.access(mac, os.X_OK))
            if label == "compiler":
                check("compiler Mach-O: compiler-scale image "
                      "(> 1 MiB, hundreds of hash pages)",
                      len(data) > 1024 * 1024, str(len(data)))

    # Determinism: same source, same bytes, both targets. The
    # bootstrap property (gen1=gen2=gen3) depends on it, and a
    # timestamp/UUID/path leak would show up here first.
    for label, flags, suffix in (("hello", ["--windows"], ".exe"),
                                 ("hello", ["--macos"], "-mac")):
        again = os.path.join(tmp, "again" + suffix)
        data = build_ok(f"{label} rebuild {flags[0]}", hello,
                        again, *flags)
        key = (label, "pe" if suffix == ".exe" else "macho")
        if data is not None and key in built:
            check(f"{label} {flags[0]}: byte-identical rebuild",
                  data == built[key],
                  f"{len(data)} vs {len(built[key])} bytes, "
                  f"sha256 {hashlib.sha256(data).hexdigest()[:16]}"
                  f" vs "
                  f"{hashlib.sha256(built[key]).hexdigest()[:16]}")

    # Routing: .exe suffix alone selects Windows; conflicting
    # target flags and unknown names fail friendly, build nothing.
    auto = os.path.join(tmp, "auto.exe")
    data = build_ok("hello .exe auto-route", hello, auto)
    if data is not None:
        check("hello .exe auto-route: PE image",
              data[:2] == b"MZ")

    def expect_err(name, source, flags, outname):
        src = os.path.join(tmp, name + ".scargox")
        with open(src, "w", encoding="utf-8") as f:
            f.write(source)
        out = os.path.join(tmp, outname)
        if os.path.exists(out):
            os.remove(out)
        r = build(src, out, *flags)
        check(f"routing {name}: rc=1, friendly error, no output",
              r.returncode == 1 and bool(r.stderr.strip())
              and not os.path.exists(out),
              f"rc={r.returncode} err={r.stderr!r}")

    expect_err("win-mac-conflict", 'print("hi")\n',
               ["--windows", "--macos"], "conflict.exe")
    expect_err("win-unknown-name", "print(nope_undefined)\n",
               ["--windows"], "unknown.exe")
    expect_err("mac-unknown-name", "print(nope_undefined)\n",
               ["--macos"], "unknown-mac")

    # Linux unchanged: same general programs, default target,
    # ELF structure + exact run output + determinism. If the
    # target work broke codegen, the runtime, or the ELF writer,
    # it shows here even before the full suites run.
    for label, src, want in (("hello", hello, HELLO_STDOUT),
                             ("feature", feature, FEATURE_STDOUT)):
        out = os.path.join(tmp, label + "-linux")
        data = build_ok(f"{label} linux build", src, out)
        if data is None:
            continue
        guard(f"{label} ELF structure",
              lambda d=data, l=label: validate_elf(l, d))
        check(f"{label} linux: executable bit set",
              os.access(out, os.X_OK))
        run_exact(f"{label} linux", out, want, tmp)
        again = os.path.join(tmp, label + "-linux-again")
        data2 = build_ok(f"{label} linux rebuild", src, again)
        if data2 is not None:
            check(f"{label} linux: byte-identical rebuild",
                  data2 == data)
    r = subprocess.run([COMPILER, "--version"], capture_output=True,
                       text=True, timeout=60, env=BUILD_ENV)
    check("linux: compiler --version still works",
          r.returncode == 0 and "Scargox v" in r.stdout,
          f"rc={r.returncode} out={r.stdout!r}")
    # check must accept the general programs for every target
    # (wording is free to change; the verdict is not).
    for flags in ([], ["--windows"], ["--macos"]):
        r = subprocess.run([COMPILER, "check", hello, *flags],
                           capture_output=True, text=True,
                           timeout=120, env=BUILD_ENV)
        check(f"check hello {' '.join(flags) or '(linux)'}: rc 0",
              r.returncode == 0,
              f"rc={r.returncode} err={r.stderr!r}")

    if args.linux_gates:
        linux_gates()
    else:
        print("SKIP linux full gates (pass --linux-gates or "
              "OS_EQUAL_LINUX_GATES=1; ELF build+run above ran)")

    print(f"\n{PASS} passed, {FAIL} failed "
          "(structure + Linux run only; real Windows/Mac "
          "execution is the os-equal CI workflow's gate)")
    if FAILED:
        print("failed checks:")
        for name in FAILED:
            print(f"  - {name}")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
