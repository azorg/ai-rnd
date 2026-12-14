#!/usr/bin/env python3
"""Markdown preflight for rendered lists (research/PDF pattern).

A list immediately after a paragraph line without a blank line is parsed by
Pandoc as part of the paragraph.  This breaks MD -> ODT/TXT/PDF/HTML.

Usage:
  python3 tools/check-md-lists.py [--check] FILE...
Exit: 0 clean, 1 findings (MD-01), 2 usage.
"""
import argparse
import os
import re
import sys

LIST = re.compile(r"^[*+-]\s+")
NUM = re.compile(r"^\d+[.)]\s+")
FENCE = re.compile(r"^\s*```")
SKIP_PREV = re.compile(r"^\s*(#|\||>|```|[*+-]\s|\d+[.)]\s|$)")


def check(path):
    bad = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError as exc:
        return [f"MD-00 {path}: {exc}"]
    fence = False
    for i, line in enumerate(lines):
        if FENCE.match(line):
            fence = not fence
            continue
        if fence or not (LIST.match(line) or NUM.match(line)) or i == 0:
            continue
        prev = lines[i - 1]
        if prev.strip() and not SKIP_PREV.match(prev) and not re.match(r"^\s{2,}\S", prev):
            bad.append(f"MD-01 {path}:{i}: list after paragraph without blank line")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    bad = []
    for p in args.files:
        if not os.path.isfile(p):
            bad.append(f"MD-00 missing: {p}")
            continue
        bad.extend(check(p))
    for b in bad:
        print(b)
    print(f"md-list-check: files={len(args.files)}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
