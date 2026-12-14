#!/usr/bin/env python3
"""CHANGELOG order gate: newest entry first (reverse chronological).

Accepts headings like `## 2026.12.07 (ЧТ) v0.1.39` and
`## [1.0.2] - 2026-07-02`; ignores Unreleased/develop and vendor copies.
Exit: 0 clean, 1 findings (CL-01), 2 usage.
"""
import argparse
import os
import re
import sys

DATE = re.compile(r"(20\d{2})[.\-](\d{2})[.\-](\d{2})")
SKIP_DIRS = {".git", "vendor", "node_modules", "dist", "build"}


def dates(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            if not line.startswith("## "):
                continue
            m = DATE.search(line)
            if not m:
                continue
            out.append(((int(m.group(1)), int(m.group(2)), int(m.group(3))),
                        n, line.strip()))
    return out


def check(path):
    bad = []
    prev = None
    for d, n, line in dates(path):
        if prev and d > prev[0]:
            bad.append(f"CL-01 {path}:{n}: {line[:60]} after {prev[2][:60]}")
        prev = (d, n, line)
    return bad


def collect(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                if "CHANGELOG.md" in files:
                    out.append(os.path.join(root, "CHANGELOG.md"))
        elif os.path.isfile(p):
            out.append(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    files = collect(args.paths)
    bad = []
    for f in files:
        bad.extend(check(f))
    for b in bad:
        print(b)
    print(f"changelog-check: files={len(files)}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
