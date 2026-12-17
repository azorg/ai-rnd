#!/usr/bin/env python3
"""Детектор ABBR-01: сокращение в нормативном документе вне перечня.

Перечень — корневой `ABBREVIATIONS.md` (одна строка — одно сокращение).
Правило `P-18`: новое сокращение добавляется в перечень в том же
изменении.

  python3 tools/check-abbr.py [путь-к-комплекту]

Печатает `файл: токен` для сокращений, которых нет в перечне.
Выход: 0 — чисто, 1 — есть находки, 2 — ошибка.
"""
import glob
import os
import re
import sys

# RFC 2119: ключевые слова, не сокращения
RFC_WORDS = {"MUST", "SHOULD", "MAY", "NOT", "SHALL", "REQUIRED"}
# коды уровней/шагов/этапов и разделов: L0..L6, P0..P2, A1, B10, C3, F2, W3
CODE_RE = re.compile(r"^(?:[LPCABFWEUSG]\d{1,2}|NN|NNNN|N/?A|N/?R)$")
# римские числа — нумерация, не сокращение
ROMAN_RE = re.compile(r"^[IVX]{1,4}$")
# имена файлов и каталогов-артефактов, которые сокращениями не являются
FILE_WORDS = {"SPEC", "README", "TODO", "PLAN", "STATE", "AGENTS", "NORMS",
              "TOOLS", "RISKS", "LESSONS", "METRICS", "CONFIGS", "BASELINE",
              "TRACE", "INDEX", "FEATURES", "CTX", "GLOSSARY", "EXTERNAL",
              "PRODUCT", "DATE", "YEAR", "STATUS", "VERSION", "BUILD",
              "CHANGELOG", "WORK", "NORM", "HIST", "DERIVED", "DOCS",
              "HANDOFF", "WAIVERS", "SUITE", "FILE", "PREV", "FROM", "EDIT",
              "SUB", "GEN", "CHANGE", "ALLOW", "TEMP", "HOME", "HEAD",
              "SECURITY", "PACKAGES", "DO", "EN", "PM", "CONTROL", "APPLIED",
              "DRAFT", "ACTIVE", "OPEN", "PASS", "FAIL", "SKIP", "BLOCKED",
              "DONE", "IDLE", "WAIT", "WORKING", "WIP", "LICENSE", "PIN",
              "PROC", "STAND", "FEAT", "GATE", "NNNN"}
DOCS = ["REGULATION.md", "README.md", "FAQ.md", "AGENTS.md",
        "COMPARISON.md", "CONTRIBUTING.md", "SECURITY.md"]
GLOBS = ["templates/*.md", "checklists/*.md", "patterns/*.md",
         "playbooks/*.md", "skills/*/SKILL.md"]
SKIP = ("/doc/history/", "/tools/research/", "/doc/ai/research/")


def load_known(root):
    p = os.path.join(root, "ABBREVIATIONS.md")
    if not os.path.isfile(p):
        print("check-abbr: нет ABBREVIATIONS.md", file=sys.stderr)
        sys.exit(2)
    text = open(p, encoding="utf-8").read()
    known = set()
    for m in re.finditer(r"^-\s*`([^`]+)`", text, re.M):
        for part in re.split(r"\s*/\s*", m.group(1).strip()):
            part = part.strip()
            if part:
                known.add(part)
    return known


def main(argv):
    root = argv[0] if argv and not argv[0].startswith("-") else "."
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    known = load_known(root)
    files = [os.path.join(root, f) for f in DOCS]
    for pat in GLOBS:
        files.extend(sorted(glob.glob(os.path.join(root, pat))))
    hits = {}
    for p in files:
        if not os.path.isfile(p) or any(s in p.replace(os.sep, "/") for s in SKIP):
            continue
        body = open(p, encoding="utf-8").read()
        body = re.sub(r"```.*?```", "", body, flags=re.S)
        body = re.sub(r"`[^`]*`", "", body)          # инлайн-код: пути, ID
        for m in re.finditer(r"(?<![A-Za-z0-9_/-])([A-Z][A-Z0-9]{1,7})(?![A-Za-z0-9_-])", body):
            tok = m.group(1)
            if tok in known or tok in RFC_WORDS or tok in FILE_WORDS:
                continue
            if CODE_RE.match(tok) or ROMAN_RE.match(tok):
                continue
            if re.fullmatch(r"[A-Z]+-\d+", tok):
                continue
            hits.setdefault(tok, set()).add(os.path.relpath(p, root))
    for tok in sorted(hits):
        print(f"{tok}: {', '.join(sorted(hits[tok])[:3])}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
