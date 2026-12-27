#!/usr/bin/env python3
"""File: "pin-tools.py"

Pin external ai-rnd tools by SHA-256 (sha256 manifest).

Project manifests list `<sha256>  <tool-basename>` per line. The gate
verifies pinned tools against the manifest; `--update` rewrites the
manifest from the current tool copies. No silent re-pinning: the gate
message tells the operator to run `--update` and review the diff.

Usage:
  scripts/pin-tools.py --check [--root DIR] [--manifest FILE]
  scripts/pin-tools.py --update [--root DIR] [--manifest FILE] [--tools DIR]
  scripts/pin-tools.py --self-test

Exit codes: 0 - ok, 1 - findings, 2 - usage error.
All messages and comments are English.
"""
import argparse
import hashlib
import os
import sys
import tempfile

DEFAULT_MANIFEST = os.path.join("scripts", "ai-rnd-tools.sha256")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest(path):
    entries = {}
    if not os.path.isfile(path):
        return entries
    for line in open(path, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 2:
            entries[parts[1]] = parts[0]
    return entries


def check(root, manifest):
    entries = read_manifest(manifest)
    if not entries:
        print(f"pin-tools: FAIL manifest missing or empty: {manifest}",
              file=sys.stderr)
        return 1
    problems = []
    for name, want in sorted(entries.items()):
        cands = [os.path.join(os.path.dirname(manifest), name),
                 os.path.join(root, "scripts", name),
                 os.path.join(root, "tools", name)]
        path = next((p for p in cands if os.path.isfile(p)), None)
        if path is None:
            problems.append(f"{name}: not found (run --update after install)")
            continue
        got = sha256(path)
        if got != want:
            problems.append(f"{name}: sha256 mismatch: {got[:12]} != "
                            f"{want[:12]} (run --update-pins and review diff)")
    for p in problems:
        print(f"pin-tools: FAIL {p}", file=sys.stderr)
    if problems:
        print("pin-tools: update manifest with `scripts/pin-tools.py --update`",
              file=sys.stderr)
        return 1
    print(f"pin-tools: ok (pinned={len(entries)})")
    return 0


def update(root, manifest, tools_dir):
    entries = read_manifest(manifest)
    names = sorted(entries) or sorted(
        n for n in os.listdir(tools_dir)
        if n.endswith((".py", ".sh")) and os.path.isfile(
            os.path.join(tools_dir, n)))
    lines = []
    for name in names:
        src = next((p for p in (
            os.path.join(tools_dir, name),
            os.path.join(root, "scripts", name),
            os.path.join(root, "tools", name)) if os.path.isfile(p)), None)
        if src is None:
            print(f"pin-tools: cannot find tool {name}", file=sys.stderr)
            return 1
        lines.append(f"{sha256(src)}  {name}\n")
    os.makedirs(os.path.dirname(manifest) or ".", exist_ok=True)
    with open(manifest, "w", encoding="utf-8") as fh:
        fh.writelines(lines)
    print(f"pin-tools: updated {manifest} ({len(lines)} tools)")
    return 0


def self_test():
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        scripts = os.path.join(tmp, "scripts")
        os.makedirs(scripts)
        tool = os.path.join(scripts, "tool.py")
        with open(tool, "w", encoding="utf-8") as fh:
            fh.write("print('a')\n")
        manifest = os.path.join(scripts, "ai-rnd-tools.sha256")
        script = os.path.abspath(__file__)
        import subprocess
        r = subprocess.run([sys.executable, script, "--update", "--root", tmp],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.isfile(manifest):
            print("pin-tools self-test: FAIL update"); ok = False
        r = subprocess.run([sys.executable, script, "--check", "--root", tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("pin-tools self-test: FAIL check after update"); ok = False
        with open(tool, "w", encoding="utf-8") as fh:
            fh.write("print('b')\n")
        r = subprocess.run([sys.executable, script, "--check", "--root", tmp],
                           capture_output=True, text=True)
        if r.returncode != 1 or "sha256 mismatch" not in r.stderr:
            print("pin-tools self-test: FAIL mismatch not detected"); ok = False
        with open(manifest, "w", encoding="utf-8") as fh:
            fh.write("")
        r = subprocess.run([sys.executable, script, "--check", "--root", tmp],
                           capture_output=True, text=True)
        if r.returncode != 1:
            print("pin-tools self-test: FAIL empty manifest"); ok = False
    print("pin-tools self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pin ai-rnd tools by SHA-256")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--root", default=".")
    ap.add_argument("--manifest", default="")
    ap.add_argument("--tools", default="")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    root = os.path.abspath(args.root)
    manifest = args.manifest or os.path.join(root, DEFAULT_MANIFEST)
    if args.update:
        tools_dir = args.tools or os.path.join(root, "scripts")
        if not os.path.isdir(tools_dir):
            print(f"pin-tools: no tools dir: {tools_dir}", file=sys.stderr)
            return 2
        return update(root, manifest, tools_dir)
    return check(root, manifest)


if __name__ == "__main__":
    sys.exit(main())
