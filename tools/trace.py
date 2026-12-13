#!/usr/bin/env python3
"""Матрица трассировки ai-rnd: теги `spec:`/`origin:` -> doc/ai/index/TRACE.txt.

Тесты — Python (`test_*.py`) и shell; теги ставятся комментарием перед
тестовой функцией: `# spec: REQ-SELF-008` / `# origin: bugs/0002`.

  python3 tools/trace.py --write    перегенерировать матрицу
  python3 tools/trace.py            проверить (exit 1 при расхождении)
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "doc/ai/index/TRACE.txt")
SKIP = ("doc/history/", "build/", "pilot/", "tools/research/", ".git/")
ID_RE = re.compile(r"^(REQ|INV|AC|FEAT)-[A-Z0-9]+-[0-9]+$")


def collect():
    rows = []
    patterns = ("tools/test_*.py", "tools/*test*.py", "templates/scripts/*.sh")
    seen = set()
    for pat in patterns:
        for path in sorted(glob.glob(os.path.join(ROOT, pat))):
            rel = os.path.relpath(path, ROOT)
            if rel in seen or rel.startswith(SKIP):
                continue
            seen.add(rel)
            spec, origin = [], []
            try:
                lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
            except OSError:
                continue
            for line in lines:
                m = re.match(r"\s*(?:#|//)\s*spec:\s*(.+)$", line)
                if m:
                    spec = [x.strip() for x in m.group(1).split(",") if x.strip()]
                    continue
                m = re.match(r"\s*(?:#|//)\s*origin:\s*(.+)$", line)
                if m:
                    origin = [x.strip() for x in m.group(1).split(",") if x.strip()]
                    continue
                m = re.match(r"\s*def\s+(test_\w+)\s*\(", line)
                if m and spec:
                    for tid in spec:
                        rows.append((tid, f"{rel}:{m.group(1)}", ",".join(origin)))
                    spec, origin = [], []
            spec, origin = [], []
    return sorted(set(rows))


def render(rows):
    out = ["ai-rnd - матрица трассировки (сгенерировано tools/trace.py; DO NOT EDIT)", "",
           "Требование | Тест | Происхождение",
           "-----------|-----|--------------"]
    for tid, test, org in rows:
        out.append(f"{tid} | {test} | {org or '-'}")
    return "\n".join(out) + "\n"


def main():
    write = "--write" in sys.argv[1:]
    text = render(collect())
    if write:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"trace: written {os.path.relpath(OUT, ROOT)}")
        return 0
    if not os.path.isfile(OUT):
        print("trace: missing doc/ai/index/TRACE.txt (run with --write)", file=sys.stderr)
        return 2
    current = open(OUT, encoding="utf-8").read()
    if current != text:
        print("trace: matrix is stale; run python3 tools/trace.py --write", file=sys.stderr)
        return 1
    print("trace-check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
