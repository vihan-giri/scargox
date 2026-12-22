#!/usr/bin/env python3
"""ARM64 backend test (NATIVE-BACKEND.md stage N5).

Builds core-subset programs with --arm64 (Linux AArch64 ET_EXEC
ELF) and --arm64-so (Android AArch64 ET_DYN .so exporting
ANativeActivity_onCreate + scargox_run) and verifies the ELF
headers / program headers / dynamic symbols by parsing the
bytes directly (readelf cross-check when present). The subset
now covers dict/JSON, records, tensors/LLM, website, game,
run_cmd, fs/archive/misc and http/https/SQLite; programs
outside it (e.g. Android app programs) must fail
with a friendly subset error and write nothing
-- there is no fallback to a wrong-arch binary. Invalid
programs (e.g. decimal bitwise ops, rejected by validate
before the ARM64 backend runs) must keep their real friendly
validate error, also building nothing. The website
and game cases are build + ELF-structure only here: start()
serves forever and play() runs the game loop, so neither is
executed under qemu in this test. Real
program errors (unknown variable) must keep their real
message, unmasked.

If qemu-aarch64 (or qemu-aarch64-static) is available the
--arm64 binaries are also run and their stdout/stderr/exit
checked; without it this is a build/ELF-structure test only
(the backend's instruction encodings were verified separately
against llvm-mc and an AArch64 emulator -- see
NATIVE-BACKEND.md). The .so is never executed here: it needs an
Android NativeActivity host.

Usage: python3 tests/arm64_test.py [stage3-binary]
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE3 = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, "selfhost", "scargox-stage3")
QEMU = shutil.which("qemu-aarch64") or shutil.which(
    "qemu-aarch64-static")
READELF = shutil.which("readelf")

ET_EXEC, ET_DYN = 2, 3
EM_AARCH64 = 183
PT_LOAD, PT_DYNAMIC = 1, 2
DT_NEEDED, DT_HASH, DT_STRTAB, DT_SYMTAB = 1, 4, 5, 6
DT_STRSZ, DT_SYMENT, DT_GNU_HASH = 10, 11, 0x6FFFFEF5

# name -> (source, expected stdout, expected stderr part, exit
#          [, {argv, env, stdin} for the qemu run])
PROGRAMS = {
    "hello": ('print("Hello from ARM64", 6*7)\n',
              "Hello from ARM64 42\n", "", 0),
    "fib": ("fn fib(n) { if n<2 { return n }\n"
            " return fib(n-1)+fib(n-2) }\nprint(fib(20))\n",
            "6765\n", "", 0),
    "english": ("set score to 95\nprint score\n"
                "if score is greater than 90 then\n"
                "    print \"Excellent\"\nend\n",
                "95\nExcellent\n", "", 0),
    "strings_loops": ('s="Scargox"\nt=0\nfor i in 1 to 100 '
                      '{ t+=i }\nprint(s+"!", len(s), t)\n',
                      "Scargox! 6 5050\n", "", 0),
    # argc()-derived: known-constant y=0 / i=9 are now
    # rejected at compile time by the validate safety pass
    # (tests/safety_test.py); these pin the runtime errors.
    "divzero": ("x=10\ny=argc()-1\nprint(x/y)\n",
                "", "Oops! Dividing by zero at line 3", 1),
    "floats": ("print(87.6, 3.14159, 1.0, 1000000.5, "
               "0.00001234)\n"
               "print(7.0/2, 1.5+2.25, sqrt(2.0))\n"
               "print(abs(-2.5), min(3.5,2), max(3,2.5), "
               "floor(2.7), ceil(2.1))\n",
               "87.6 3.14159 1 1000000.5 1.234e-05\n"
               "3.5 3.75 1.4142135623731\n"
               "2.5 2 3 2 3\n", "", 0),
    "float_parse": ('print(parse_int("-42"), '
                    'parse_float("2.5e2"), '
                    'str_of_float(0.1), parse_float("0.1"))\n'
                    'print(5.5 % 2.0, 1.5<2.5, 2.5>=2.5)\n',
                    "-42 250 0.1 0.1\n1.5 true true\n", "", 0),
    "list": ("a=[10,20,30]\na[1]=99\n"
             "print(a[0],a[1],a[2],len(a))\n"
             "for v in a { print(v) }\n"
             's=["x","y"]\nprint(s[1], len(s))\n',
             "10 99 30 3\n10\n99\n30\ny 2\n", "", 0),
    "list_oob": ("a=[1,2,3]\ni=argc()+8\nprint(a[i])\n",
                 "", "Oops! List index 9 is outside the list "
                 "(size 3) at line 3", 1),
    "random": ("seed_random(42)\n"
               "print(random_range(1,100), "
               "random_range(1,100), random_range(1,100))\n",
               "88 43 81\n", "", 0),
    "args_env": ('print(argc(), arg(1), arg(9), '
                 'env("ARM64_TEST_VAR"), env("NOPE_XYZ"))\n',
                 "2 hello  yes42 \n", "", 0,
                 {"argv": ["hello"],
                  "env": {"ARM64_TEST_VAR": "yes42"}}),
    # input_int() takes no prompt in validate (the native
    # build already rejected input_int("Num? "); only the
    # ungated ARM64 path accepted it), so prompt with write()
    "input": ('name=ask("Name? ")\nprint("Hi", name)\n'
              'write("Num? ")\nn=input_int()\nprint(n*2)\n',
              "Name? Hi Vihan\nNum? 42\n", "", 0,
              {"stdin": "Vihan\n21\n"}),
    "files": ('p="arm64-test-file.txt"\n'
              'print(save(p,"hello"), read(p), file_exists(p))\n'
              'print(append_file(p," world"), read_file(p))\n'
              'print(delete_file(p), file_exists(p), read(p))\n',
              "true hello true\ntrue hello world\n"
              "true false \n", "", 0),
    "time_sleep": ("t=time_ms()\nsleep_ms(5)\n"
                   "print(t>0, time_ms()>=t)\n",
                   "true true\n", "", 0),
    "text_math": ('print(upper("aBc"), lower("AbC"), trim(" hi "))\n'
                  'print(replace("aaa","a","b"), count("aaa","a"),'
                  ' count_words("one two  three"))\n'
                  'print(substr("hello",1,3), index_of("hello","ll"),'
                  ' starts_with("hello","he"), ends_with("hello","lo"),'
                  ' str_contains("hello","ell"), chr(65))\n'
                  'print(pow(2.0,10.0), log(1.0), exp(0.0), tanh(0.0))\n',
                  "ABC abc hi\nbbb 3 3\nell 2 true true true A\n"
                  "1024 0 1 0\n", "", 0),
    "dict_json": ('d=dict()\nset_key(d,"score",95)\n'
                  'set_key(d,"name","Vihan")\n'
                  'print(get_num(d,"score"), get_str(d,"name"),'
                  ' has_key(d,"score"), has_key(d,"nope"), len(d))\n'
                  # \\" so the .scargox file itself contains
                  # \" escapes inside its JSON string literals
                  'print(json_num("{\\"user\\":{\\"score\\":42}}",'
                  '"user.score"), json_str("{\\"city\\":\\"Delhi\\"}",'
                  '"city"))\n',
                  "95 Vihan true false 2\n42 Delhi\n", "", 0),
    "record": ("record P { x, y }\np=P(3,4)\np.x=p.x+1\n"
               "print(p.x, p.y)\n", "4 4\n", "", 0),
    "tensors": ("w=zeros(3)\nprint(sum(w))\n"
                "w[1]=2.5\npush(w,4)\n"
                "print(len(w), sum(w), dot(w,w))\n",
                "0\n4 6.5 22.25\n", "", 0),
    # build + ELF only (no_run): start() serves forever, so
    # even with qemu present this is never executed here and
    # the expected stdout/exit below are unused
    "website": ('website("X", "y")\nstart(8080)\n',
                "", "", 0, {"no_run": True}),
    # build + ELF only (no_run): play() runs the game loop,
    # so even with qemu present this is never executed here
    # and the expected stdout/exit below are unused
    "game": ('game("X")\nplay()\n',
             "", "", 0, {"no_run": True}),
    "run_cmd": ('print(run_cmd("true"), run_cmd("false"), '
                'run_cmd("exit 7"))\n', "0 1 7\n", "", 0),
    "fs_misc": ('print(make_dir("arm64-dir"), is_dir("arm64-dir"))\n'
                'print(save("arm64-dir/a.txt","hi"), '
                'copy_file("arm64-dir/a.txt","arm64-dir/b.txt"))\n'
                'print(file_size("arm64-dir/b.txt"), '
                'text_hash("abc") != "")\n',
                "true true\ntrue true\n2 true\n", "", 0),
    # build + ELF only (no_run): network
    "https_get": ('print(https_get("https://example.com"))\n',
                  "", "", 0, {"no_run": True}),
    "sqlite": ('print(db_open("arm64-test.db"))\n'
               'print(db_exec("create table t (x)"))\n'
               'print(db_exec("insert into t values (42)"))\n'
               'print(db_query("select x from t"))\n',
               "true\ntrue\ntrue\n42\n", "", 0),
}

# outside the ARM64 subset: friendly subset error, nothing
# built. (run_cmd, fs/archive/misc and http/https/SQLite
# landed 2026-12-21; Android app programs remain outside.
# Decimal bitwise ops used to be listed here, but
# validate.scargox now rejects them as a program error before
# any backend runs -- see INVALID below, mirroring
# native_test.py's float_bitand becoming "invalid".)
OUT_OF_SUBSET = {
    "android_app": 'app("X", "y")\ntab("Home", "Hi")\n'
                   'make_app()\n',
}

# invalid programs: validate runs first on the ARM64 path
# too, so these keep their real friendly validate error
# (never masked as an ARM64 subset error), nothing built.
# name -> (source, expected stderr part)
INVALID = {
    "float_bitand": ("print(1.5 & 2.5)\n",
                     "'&' works on whole numbers only"),
    "float_bitnot": ("print(~1.5)\n",
                     "'~' works on whole numbers only"),
}

passed = failed = 0
failures = []


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name}: {detail}")


def run(cmd, timeout=20, env=None, cwd=None, stdin=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=env, cwd=cwd,
                           input=stdin)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -99, "", "TIMEOUT"


def parse_elf(path):
    """Minimal ELF64 parser: header, program headers, dynamic
    entries and exported dynamic symbols. Raises ValueError on
    anything malformed."""
    with open(path, "rb") as f:
        d = f.read()
    if len(d) < 64 or d[:4] != b"\x7fELF":
        raise ValueError("bad ELF magic")
    if d[4] != 2 or d[5] != 1:
        raise ValueError(f"not ELF64 little-endian: {d[4]},{d[5]}")
    e_type, e_machine, e_version = struct.unpack_from("<HHI", d, 16)
    e_entry, e_phoff = struct.unpack_from("<QQ", d, 24)
    e_phentsize, e_phnum = struct.unpack_from("<HH", d, 54)
    phdrs = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, p_flags, p_offset, p_vaddr, _p_paddr, p_filesz, \
            p_memsz, p_align = struct.unpack_from("<IIQQQQQQ", d, off)
        phdrs.append(dict(type=p_type, flags=p_flags,
                          offset=p_offset, vaddr=p_vaddr,
                          filesz=p_filesz, memsz=p_memsz,
                          align=p_align))
    dynamic = {}
    for ph in phdrs:
        if ph["type"] != PT_DYNAMIC:
            continue
        for j in range(ph["filesz"] // 16):
            tag, val = struct.unpack_from(
                "<qQ", d, ph["offset"] + j * 16)
            if tag == 0:
                break
            dynamic[tag] = val
    symbols = {}
    if DT_SYMTAB in dynamic and DT_STRTAB in dynamic:
        # vaddr == file offset in these fully-PIC .so files
        symtab, strtab = dynamic[DT_SYMTAB], dynamic[DT_STRTAB]
        strsz = dynamic.get(DT_STRSZ, 0)
        syment = dynamic.get(DT_SYMENT, 24)
        # No DT_SYMTAB count exists; bound the table by the
        # next structure after it (hash table / PT_DYNAMIC).
        limit = len(d)
        for tag in (DT_GNU_HASH, DT_HASH):
            if dynamic.get(tag, 0) > symtab:
                limit = min(limit, dynamic[tag])
        for ph in phdrs:
            if ph["type"] == PT_DYNAMIC and ph["offset"] > symtab:
                limit = min(limit, ph["offset"])
        for i in range((limit - symtab) // syment):
            off = symtab + i * syment
            if off + syment > len(d):
                break
            st_name, st_info, _st_other, st_shndx, st_value, \
                st_size = struct.unpack_from("<IBBHQQ", d, off)
            if i > 0 and (st_name >= strsz or st_name == 0):
                break
            if st_name == 0:
                continue
            end = d.index(b"\x00", strtab + st_name)
            name = d[strtab + st_name:end].decode()
            if not name.isidentifier():
                break
            symbols[name] = dict(info=st_info, shndx=st_shndx,
                                 value=st_value, size=st_size)
    return dict(size=len(d), type=e_type, machine=e_machine,
                version=e_version, entry=e_entry, phdrs=phdrs,
                dynamic=dynamic, symbols=symbols)


def main():
    tmp = tempfile.mkdtemp(prefix="scargox-arm64-test-")
    env = dict(os.environ, SCARGOX_NO_CACHE="1")

    for name, spec in PROGRAMS.items():
        code, want_out, want_err, want_rc = spec[:4]
        kw = spec[4] if len(spec) > 4 else {}
        src = os.path.join(tmp, name + ".scargox")
        with open(src, "w") as f:
            f.write(code)

        # --arm64: Linux ET_EXEC ELF
        exe = os.path.join(tmp, name + "-arm64")
        rc, out, err = run([STAGE3, "build", src, "-o", exe,
                            "--arm64"], env=env)
        check(name + " --arm64 build", rc == 0,
              f"rc={rc} {err[:200]}")
        if rc == 0:
            try:
                elf = parse_elf(exe)
                loads = [p for p in elf["phdrs"]
                         if p["type"] == PT_LOAD]
                ok = (elf["type"] == ET_EXEC
                      and elf["machine"] == EM_AARCH64
                      and elf["version"] == 1
                      and elf["entry"] != 0
                      and any(p["vaddr"] <= elf["entry"] <
                              p["vaddr"] + p["filesz"]
                              for p in loads)
                      and os.access(exe, os.X_OK))
                detail = (f"type={elf['type']} "
                          f"machine={elf['machine']} "
                          f"entry={elf['entry']:#x}")
            except (ValueError, struct.error) as e:
                ok, detail = False, str(e)
            check(name + " --arm64 ELF ET_EXEC AArch64", ok, detail)
            if QEMU and not kw.get("no_run"):
                qenv = dict(env, **kw.get("env", {}))
                qrc, qout, qerr = run(
                    [QEMU, exe] + kw.get("argv", []), env=qenv,
                    cwd=tmp, stdin=kw.get("stdin", ""))
                check(name + " --arm64 qemu run",
                      qrc == want_rc and qout == want_out
                      and want_err in qerr,
                      f"rc={qrc} out={qout!r} err={qerr[:200]!r}")

        # --arm64-so: Android ET_DYN .so with exported symbols
        so = os.path.join(tmp, "lib" + name + ".so")
        rc, out, err = run([STAGE3, "build", src, "-o", so,
                            "--arm64-so"], env=env)
        check(name + " --arm64-so build", rc == 0,
              f"rc={rc} {err[:200]}")
        if rc == 0:
            try:
                elf = parse_elf(so)
                loads = [p for p in elf["phdrs"]
                         if p["type"] == PT_LOAD]
                ok = (elf["type"] == ET_DYN
                      and elf["machine"] == EM_AARCH64
                      and elf["version"] == 1
                      and DT_NEEDED not in elf["dynamic"]
                      and DT_GNU_HASH in elf["dynamic"]
                      and any(p["flags"] == 5 and
                              p["align"] == 16384 for p in loads)
                      and any(p["flags"] == 6 and
                              p["align"] == 16384 for p in loads))
                detail = (f"type={elf['type']} "
                          f"machine={elf['machine']} "
                          f"dynamic={sorted(elf['dynamic'])}")
            except (ValueError, struct.error) as e:
                ok, detail = False, str(e)
            check(name + " --arm64-so ELF ET_DYN AArch64", ok,
                  detail)
            syms = elf["symbols"] if ok else {}
            check(name + " --arm64-so exports",
                  all(s in syms and syms[s]["info"] == 0x12
                      and syms[s]["value"] != 0
                      and syms[s]["size"] > 0
                      for s in ("ANativeActivity_onCreate",
                                "scargox_run")),
                  f"symbols={syms}")

    # determinism: same source, byte-identical ARM64 output
    hello_src = os.path.join(tmp, "hello.scargox")
    again = os.path.join(tmp, "hello-again")
    rc, out, err = run([STAGE3, "build", hello_src, "-o", again,
                        "--arm64"], env=env)
    same = rc == 0 and open(again, "rb").read() == open(
        os.path.join(tmp, "hello-arm64"), "rb").read()
    check("hello --arm64 deterministic", same, f"rc={rc}")

    # cc-absent proof: PATH with no cc/gcc/clang at all
    empty_bin = os.path.join(tmp, "empty-bin")
    os.makedirs(empty_bin, exist_ok=True)
    nocc = os.path.join(tmp, "hello-nocc")
    rc, out, err = run([STAGE3, "build", hello_src, "-o", nocc,
                        "--arm64"],
                       env=dict(env, PATH=empty_bin))
    check("cc-absent --arm64 build", rc == 0,
          f"rc={rc} {err[:200]}")

    # default output names: prog / prog.so in the cwd
    rc, out, err = run([STAGE3, "build", hello_src, "--arm64"],
                       env=env, cwd=tmp)
    check("default --arm64 output name",
          rc == 0 and os.path.exists(os.path.join(tmp, "hello")),
          f"rc={rc} {err[:200]}")
    rc, out, err = run([STAGE3, "build", hello_src, "--arm64-so"],
                       env=env, cwd=tmp)
    check("default --arm64-so output name",
          rc == 0 and os.path.exists(os.path.join(tmp, "hello.so")),
          f"rc={rc} {err[:200]}")

    # readelf cross-check when present
    if READELF:
        rc, out, err = run([READELF, "-h",
                            os.path.join(tmp, "hello-arm64")])
        check("readelf sees AArch64 EXEC",
              rc == 0 and "AArch64" in out and "EXEC" in out,
              out[:200])
        rc, out, err = run([READELF, "-h",
                            os.path.join(tmp, "libhello.so")])
        check("readelf sees AArch64 DYN",
              rc == 0 and "AArch64" in out and "DYN" in out,
              out[:200])

    # outside subset: friendly error, no file, no wrong-arch
    # fallback -- for both flags
    for name, code in OUT_OF_SUBSET.items():
        src = os.path.join(tmp, "oos-" + name + ".scargox")
        with open(src, "w") as f:
            f.write(code)
        for flag in ("--arm64", "--arm64-so"):
            out_path = os.path.join(tmp, f"oos-{name}-{flag}")
            rc, out, err = run([STAGE3, "build", src, "-o",
                                out_path, flag], env=env)
            check(f"{name} {flag} friendly subset error",
                  rc == 1 and "Oops!" in err
                  and "ARM64 native backend does not support" in err
                  and "nothing was built" in err
                  and "Segmentation" not in err
                  and not os.path.exists(out_path),
                  f"rc={rc} err={err[:300]!r} "
                  f"exists={os.path.exists(out_path)}")

    # real program error must not be masked as a subset error
    src = os.path.join(tmp, "unknown.scargox")
    with open(src, "w") as f:
        f.write("print(nope_xyz)\n")
    for flag in ("--arm64", "--arm64-so"):
        out_path = os.path.join(tmp, "unknown-" + flag)
        rc, out, err = run([STAGE3, "build", src, "-o", out_path,
                            flag], env=env)
        check(f"unknown-var {flag} real error unmasked",
              rc == 1
              and "I don't know the variable 'nope_xyz'" in err
              and "does not support" not in err
              and not os.path.exists(out_path),
              f"rc={rc} err={err[:300]!r}")

    # invalid programs: real validate error unmasked, no file
    # -- for both flags (validate gates the ARM64 path)
    for name, (code, want) in INVALID.items():
        src = os.path.join(tmp, "invalid-" + name + ".scargox")
        with open(src, "w") as f:
            f.write(code)
        for flag in ("--arm64", "--arm64-so"):
            out_path = os.path.join(tmp, f"invalid-{name}-{flag}")
            rc, out, err = run([STAGE3, "build", src, "-o",
                                out_path, flag], env=env)
            check(f"{name} {flag} friendly validate error",
                  rc == 1 and "Oops!" in err
                  and want in err
                  and "does not support" not in err
                  and "Segmentation" not in err
                  and not os.path.exists(out_path),
                  f"rc={rc} err={err[:300]!r} "
                  f"exists={os.path.exists(out_path)}")

    # check validates the subset; run refuses politely
    rc, out, err = run([STAGE3, "check", hello_src, "--arm64"],
                       env=env)
    check("check --arm64 ok", rc == 0 and "ok" in out,
          f"rc={rc} out={out!r} err={err[:200]!r}")
    rc, out, err = run([STAGE3, "check",
                        os.path.join(tmp, "website.scargox"),
                        "--arm64"], env=env)
    check("check --arm64 website ok",
          rc == 0 and "ok" in out,
          f"rc={rc} out={out!r} err={err[:200]!r}")
    rc, out, err = run([STAGE3, "check",
                        os.path.join(tmp, "dict_json.scargox"),
                        "--arm64"], env=env)
    check("check --arm64 dict/json ok", rc == 0 and "ok" in out,
          f"rc={rc} out={out!r} err={err[:200]!r}")
    rc, out, err = run([STAGE3, "check",
                        os.path.join(tmp, "floats.scargox"),
                        "--arm64"], env=env)
    check("check --arm64 floats ok", rc == 0 and "ok" in out,
          f"rc={rc} out={out!r} err={err[:200]!r}")
    rc, out, err = run([STAGE3, "run", hello_src, "--arm64"],
                       env=env)
    check("run --arm64 friendly refusal",
          rc == 1 and "qemu-aarch64" in err
          and "Segmentation" not in err,
          f"rc={rc} err={err[:200]!r}")

    # .apk output with an ARM64 flag: friendly error, no file
    apk = os.path.join(tmp, "hello.apk")
    rc, out, err = run([STAGE3, "build", hello_src, "-o", apk,
                        "--arm64-so"], env=env)
    check("--arm64-so to .apk friendly error",
          rc == 1 and ".apk" in err and not os.path.exists(apk),
          f"rc={rc} err={err[:200]!r}")

    print(f"\n{passed} passed, {failed} failed")
    if QEMU:
        print(f"(ARM64 binaries run under {QEMU})")
    else:
        print("(no qemu-aarch64 found: build + ELF structure "
              "only, ARM64 code not executed)")
    for f in failures[:30]:
        print("FAIL", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
