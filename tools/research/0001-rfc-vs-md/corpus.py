#!/usr/bin/env python3
"""Сборка корпуса: пары «ТХТ-версия / MD-версия» одного содержания.

Каждая реальная пара — один документ в двух стилях; конвертация
выполняется детерминированно, эквивалентность проверяется по словам.
"""
import json
import os
import sys

sys.path.insert(0, "tools/research/0001-rfc-vs-md")
from rfcstyle import md_to_txt, txt_to_md

OUT = "/tmp/corpus-0001"
os.makedirs(OUT, exist_ok=True)

# Реальные документы комплекта и проектов (только чтение, без правок).
SOURCES_MD = [
    ("regulation", "REGULATION.md"),
    ("norms", "NORMS.md"),
    ("comparison", "COMPARISON.md"),
    ("tmpl-agents", "templates/AGENTS.md"),
    ("tmpl-coding", "templates/CODING-STANDARD.md"),
    ("skills-readme", "skills/README.md"),
]
SOURCES_TXT = [
    ("tmpl-spec", "templates/SPEC.txt"),
    ("tmpl-u-refs", "templates/SPEC-U-normative-refs.txt"),
    ("tmpl-r-tools", "templates/SPEC-R-tools.txt"),
    ("tmpl-j-norms", "templates/SPEC-J-external-norms.txt"),
    ("tmpl-n-tree", "templates/SPEC-N-doc-tree.txt"),
    ("tmpl-g-tests", "templates/SPEC-G-test-basis.txt"),
]
PROJECT_TXT = [
    ("пилот A-q", os.path.expanduser("~/work/пилот A-develop/doc/SPEC/Q.external-norms.txt")),
    ("пилот A-u", os.path.expanduser("~/work/пилот A-develop/doc/SPEC/U.normative-refs.txt")),
]
PROJECT_MD = [
    ("пилот B-u", os.path.expanduser("~/work/projB/doc/SPEC/SPEC-U-normative-refs.txt")),
    ("cdialog-j", os.path.expanduser("~/work/cdialog/doc/SPEC/SPEC-J-external-norms.txt")),
]


def write(path, text):
    open(path, "w", encoding="utf-8").write(text)
    return path


def main():
    pairs = []
    for name, src in SOURCES_MD + PROJECT_MD:
        if not os.path.isfile(src):
            print(f"skip (нет файла): {src}", file=sys.stderr)
            continue
        text = open(src, encoding="utf-8").read()
        txt = md_to_txt(text)
        a = write(f"{OUT}/{name}.md", text)
        b = write(f"{OUT}/{name}.txt", txt)
        pairs.append({"name": name, "a": {"label": "md", "file": a, "style": "md"},
                      "b": {"label": "txt", "file": b, "style": "txt"}})
    for name, src in SOURCES_TXT + PROJECT_TXT:
        if not os.path.isfile(src):
            print(f"skip (нет файла): {src}", file=sys.stderr)
            continue
        text = open(src, encoding="utf-8").read()
        md = txt_to_md(text)
        a = write(f"{OUT}/{name}.txt", text)
        b = write(f"{OUT}/{name}.md", md)
        pairs.append({"name": name, "a": {"label": "txt", "file": a, "style": "txt"},
                      "b": {"label": "md", "file": b, "style": "md"}})
    json.dump(pairs, open("/tmp/pairs-0001.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"pairs: {len(pairs)} -> /tmp/pairs-0001.json")
    for p in pairs:
        print(" ", p["name"], p["a"]["label"], "->", p["b"]["label"])


if __name__ == "__main__":
    main()
