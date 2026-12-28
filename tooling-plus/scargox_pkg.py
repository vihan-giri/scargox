#!/usr/bin/env python3
"""Scargox local package manager (Python stdlib only, fully offline).

Builds a registry index from the project's own libraries/ folder and
installs libraries into a project's scargox_packages/ with a lockfile
(name + sha256), so installs are reproducible and verifiable offline.
This complements the compiler's built-in `./scargox add` / `./scargox
libs`; it adds an index, search, lockfile and hash verification, and
never touches the network.

  scargox_pkg.py index [--libraries DIR] [--out registry.json]
  scargox_pkg.py list [--search TEXT] [--libraries DIR]
  scargox_pkg.py info NAME
  scargox_pkg.py install NAME [NAME...] [--dest DIR]
  scargox_pkg.py installed [--dest DIR]
  scargox_pkg.py verify [--dest DIR]
  scargox_pkg.py remove NAME [--dest DIR]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LIBRARIES = os.path.join(HERE, "..", "libraries")
FN_RE = re.compile(r"^\s*fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", re.M)
NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def build_index(libraries_dir):
    packages = {}
    for fname in sorted(os.listdir(libraries_dir)):
        if not fname.endswith(".scargox"):
            continue
        path = os.path.join(libraries_dir, fname)
        with open(path, "rb") as fh:
            data = fh.read()
        text = data.decode("utf-8", errors="replace")
        first = text.split("\n", 1)[0].strip()
        desc = first[2:].strip() if first.startswith("//") else ""
        functions = FN_RE.findall(text)
        packages[fname[:-8]] = {
            "name": fname[:-8],
            "file": fname,
            "description": desc,
            "functions": functions,
            "function_count": len(functions),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    return {"registry": "scargox-local", "version": 1,
            "package_count": len(packages),
            "function_count": sum(p["function_count"] for p in packages.values()),
            "packages": packages}


def lock_path(dest):
    return os.path.join(dest, "scargox-lock.json")


def load_lock(dest):
    try:
        with open(lock_path(dest), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"packages": {}}


def save_lock(dest, lock):
    os.makedirs(dest, exist_ok=True)
    with open(lock_path(dest), "w", encoding="utf-8") as fh:
        json.dump(lock, fh, indent=2, sort_keys=True)
        fh.write("\n")


def check_name(name):
    if not NAME_RE.match(name):
        raise SystemExit("error: invalid package name %r (letters, digits, _ and - only)" % name)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--libraries", default=DEFAULT_LIBRARIES,
                    help="libraries folder to index (default: ../libraries)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("index"); p.add_argument("--out", default=os.path.join(HERE, "registry.json"))
    p = sub.add_parser("list"); p.add_argument("--search", default="")
    p = sub.add_parser("info"); p.add_argument("name")
    p = sub.add_parser("install"); p.add_argument("names", nargs="+"); p.add_argument("--dest", default=".")
    p = sub.add_parser("installed"); p.add_argument("--dest", default=".")
    p = sub.add_parser("verify"); p.add_argument("--dest", default=".")
    p = sub.add_parser("remove"); p.add_argument("name"); p.add_argument("--dest", default=".")
    args = ap.parse_args(argv)

    if args.cmd in ("installed", "verify", "remove"):
        lock = load_lock(args.dest)
        if args.cmd == "installed":
            if not lock["packages"]:
                print("no packages installed in %s" % os.path.abspath(args.dest))
            for name in sorted(lock["packages"]):
                print("%s  sha256:%s" % (name, lock["packages"][name]["sha256"][:12]))
            return 0
        if args.cmd == "verify":
            bad = 0
            for name, meta in sorted(lock["packages"].items()):
                path = os.path.join(args.dest, "scargox_packages", name + ".scargox")
                try:
                    with open(path, "rb") as fh:
                        digest = hashlib.sha256(fh.read()).hexdigest()
                except OSError:
                    print("MISSING %s (%s)" % (name, path)); bad += 1; continue
                ok = digest == meta["sha256"]
                print("%s %s" % ("OK  " if ok else "BAD ", name))
                bad += 0 if ok else 1
            print("verify: %d package(s), %d problem(s)" % (len(lock["packages"]), bad))
            return 1 if bad else 0
        check_name(args.name)  # remove
        path = os.path.join(args.dest, "scargox_packages", args.name + ".scargox")
        if args.name not in lock["packages"] and not os.path.exists(path):
            print("error: %s is not installed" % args.name); return 1
        if os.path.exists(path):
            os.remove(path)
        lock["packages"].pop(args.name, None)
        save_lock(args.dest, lock)
        print("removed %s" % args.name)
        return 0

    if not os.path.isdir(args.libraries):
        print("error: libraries folder not found: %s" % args.libraries); return 1
    index = build_index(args.libraries)

    if args.cmd == "index":
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(index, fh, indent=2, sort_keys=True)
            fh.write("\n")
        print("indexed %d packages, %d functions -> %s"
              % (index["package_count"], index["function_count"], args.out))
        return 0
    if args.cmd == "list":
        shown = 0
        for name in sorted(index["packages"]):
            pkg = index["packages"][name]
            if args.search and args.search.lower() not in name.lower() \
                    and args.search.lower() not in pkg["description"].lower():
                continue
            print("%-24s %3d functions  %s" % (name, pkg["function_count"], pkg["description"][:60]))
            shown += 1
        print("%d package(s)%s" % (shown, " matching %r" % args.search if args.search else ""))
        return 0
    if args.cmd == "info":
        check_name(args.name)
        pkg = index["packages"].get(args.name)
        if not pkg:
            print("error: unknown package %r (try: list --search %s)" % (args.name, args.name)); return 1
        print(json.dumps(pkg, indent=2))
        return 0
    if args.cmd == "install":
        lock = load_lock(args.dest)
        pkg_dir = os.path.join(args.dest, "scargox_packages")
        os.makedirs(pkg_dir, exist_ok=True)
        for name in args.names:
            check_name(name)
            pkg = index["packages"].get(name)
            if not pkg:
                print("error: unknown package %r — nothing installed for it" % name); return 1
            src = os.path.join(args.libraries, pkg["file"])
            dst = os.path.join(pkg_dir, pkg["file"])
            shutil.copyfile(src, dst)
            with open(dst, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            if digest != pkg["sha256"]:
                print("error: hash mismatch installing %s" % name); return 1
            lock["packages"][name] = {"sha256": digest, "bytes": pkg["bytes"],
                                      "function_count": pkg["function_count"]}
            print("installed %s (%d functions) -> %s" % (name, pkg["function_count"], dst))
        save_lock(args.dest, lock)
        print("lockfile: %s" % lock_path(args.dest))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
