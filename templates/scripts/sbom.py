#!/usr/bin/env python3
"""Generate/check a minimal deterministic SBOM (CycloneDX-like JSON).

Supported inputs: go.mod (require lines), requirements.txt (name==version).
Usage:
  scripts/sbom.py --root . --out dist/sbom.json
  scripts/sbom.py --root . --out dist/sbom.json --check
  scripts/sbom.py --self-test
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile


def read_go(root):
    p = os.path.join(root, "go.mod")
    if not os.path.isfile(p):
        return []
    out, in_block = [], False
    for line in open(p, encoding="utf-8"):
        line = line.split("//", 1)[0].strip()
        if line.startswith("require ("):
            in_block = True
            continue
        if in_block and line == ")":
            in_block = False
            continue
        if line.startswith("require ") and not line.startswith("require ("):
            parts = line.split()[1:]
        elif in_block:
            parts = line.split()
        else:
            continue
        if len(parts) >= 2 and not parts[0].startswith("("):
            out.append((parts[0], parts[1]))
    return out


def read_reqs(root):
    p = os.path.join(root, "requirements.txt")
    if not os.path.isfile(p):
        return []
    out = []
    for line in open(p, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if "==" in line:
            name, ver = line.split("==", 1)
            out.append((name.strip(), ver.strip()))
    return out


def build(root):
    comps = []
    for name, ver in read_go(root) + read_reqs(root):
        comps.append({
            "type": "library",
            "name": name,
            "version": ver,
            "licenses": [{"expression": "NOASSERTION"}],
        })
    comps.sort(key=lambda c: (c["name"], c["version"]))
    # deterministic: no timestamps/serials; content-only document
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {"component": {"type": "application",
                                   "name": "project"}},
        "components": comps,
    }


def render(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")) + "\n"


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "go.mod"), "w").write(
            "module example.com/x\n\ngo 1.22\n\nrequire (\n"
            "\tgithub.com/a/b v1.2.3 // indirect\n)\n")
        open(os.path.join(tmp, "requirements.txt"), "w").write(
            "lib-x==2.0.1\n")
        a = render(build(tmp))
        b = render(build(tmp))
        if a != b:
            print("sbom self-test: FAIL nondeterministic")
            return 1
        if "github.com/a/b" not in a or "lib-x" not in a:
            print("sbom self-test: FAIL missing components")
            return 1
    print("sbom self-test: ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="dist/sbom.json")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    data = render(build(args.root))
    path = args.out if os.path.isabs(args.out) else os.path.join(
        args.root, args.out)
    if args.check:
        if not os.path.isfile(path):
            print(f"sbom-check: FAIL missing {args.out}", file=sys.stderr)
            return 1
        cur = open(path, encoding="utf-8").read()
        if cur != data:
            print(f"sbom-check: FAIL stale {args.out}", file=sys.stderr)
            return 1
        print(f"sbom-check: ok ({args.out})")
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(data)
    print(f"sbom: {args.out} ({hashlib.sha256(data.encode()).hexdigest()[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
