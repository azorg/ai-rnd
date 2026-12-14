#!/usr/bin/env python3
"""QA protocol gate: required fields in doc/ai/qa/*.protocol-*.md (QA-01)."""
import argparse
import glob
import os
import re
import sys

FIELDS = ("Дата", "Время", "Место", "Объект", "Воспроизводимость",
          "Условия", "Средства", "Методика", "Ожидаемый", "Полученный",
          "Недостатки", "Основание", "Выводы", "Рекомендации", "Метрики",
          "Evidence")


def field(text, name):
    m = re.search(r"^\|\s*" + re.escape(name) + r"\s*\|\s*([^|]*?)\s*\|",
                  text, re.M)
    return m.group(1).strip() if m else ""


def heading(text, name):
    return re.search(r"^##\s+\d+\.\s*" + re.escape(name), text, re.M) is not None


def number(path):
    m = re.search(r"/(\d{4})\.protocol-", path.replace(os.sep, "/"))
    return int(m.group(1)) if m else 0


def check(path):
    text = open(path, encoding="utf-8").read()
    bad = []
    synonyms = {"Ожидаемый": "Ожидаемый и полученный",
                "Полученный": "Ожидаемый и полученный",
                "Рекомендации": "Выводы и рекомендации"}
    for f in FIELDS:
        v = field(text, f)
        if not v or v.startswith("<"):
            if heading(text, synonyms.get(f, f)):
                continue
            bad.append(f"QA-01 {path}: empty {f}")
    if not re.search(r"^##\s+\d+\.\s*Evidence", text, re.M):
        bad.append(f"QA-01 {path}: no Evidence section")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    paths = glob.glob(os.path.join(args.root, "doc/ai/qa/*.protocol-*.md"))
    bad = []
    for p in sorted(paths):
        bad.extend(check(p))
    for p in sorted(paths):
        if number(p) >= 2:
            text = open(p, encoding="utf-8").read()
            val = field(text, "Методика")
            if not val or val.startswith("<"):
                bad.append(f"QA-02 {p}: no linked methodology (field Методика)")
    for b in bad:
        print(b)
    print(f"qa-check: protocols={len(paths)}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
