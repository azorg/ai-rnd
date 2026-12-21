#!/usr/bin/env python3
"""Проверка относительных Markdown-ссылок в комплекте ai-rnd."""
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
bad = []
checked = 0

for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {".git", "dist", "bin", "build", ".cache", "testdata"}]
    if os.path.relpath(dirpath, ROOT).replace(os.sep, "/") == "tests/pilot":
        dirnames[:] = []
        continue
    for name in filenames:
        if not name.endswith(".md"):
            continue
        path = os.path.join(dirpath, name)
        text = open(path, encoding="utf-8").read()
        for target in LINK.findall(text):
            target = target.strip().split()[0]
            # CommonMark angle-bracket destination: (<file.go#L1-L2>).
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1].strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0].strip("<>")
            if not target:
                continue
            checked += 1
            resolved = os.path.normpath(os.path.join(dirpath, target))
            if not os.path.exists(resolved):
                bad.append(f"{path}: broken link -> {target}")

for item in bad:
    print(item, file=sys.stderr)
print(f"links: checked={checked}, broken={len(bad)}")
sys.exit(1 if bad else 0)
