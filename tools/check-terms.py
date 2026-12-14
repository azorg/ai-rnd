#!/usr/bin/env python3
"""Детектор синонимов TERM-01 (REGULATION §1 P-18, §13.F.2).

Один смысл — один термин. Список запрещённых синонимов и принятых
терминов берётся из машинного блока §13.F.2:

    <!-- ru:synonyms -->
    тест-кейс | тестовый сценарий
    <!-- /ru:synonyms -->

  python3 tools/check-terms.py <путь-к-проекту>
  python3 tools/check-terms.py --glossary <REGULATION.md> <путь>

Печатает `файл:строка «синоним» -> принятый термин`.
Выход: 0 — чисто, 1 — есть синонимы, 2 — ошибка.
"""
import glob
import os
import re
import sys

BLOCK_RE = re.compile(r"<!-- ru:synonyms -->(.*?)<!-- /ru:synonyms -->", re.S)
NORMATIVE = ("REGULATION.md", "COMPARISON.md", "FAQ.md", "AGENTS.md",
             "NORMS.md", "CONTRIBUTING.md")
GLOBS = ("templates/*.md", "checklists/*.md", "patterns/*.md",
         "skills/*/SKILL.md", "playbooks/*.md")
SKIP = ("/vendor/", "/node_modules/", "/.git/", "doc/history/",
        "doc/ai/research/", "tools/research/")


def load_pairs(glossary):
    try:
        text = open(glossary, encoding="utf-8").read()
    except OSError:
        return []
    m = BLOCK_RE.search(text)
    if not m:
        return []
    pairs = []
    for line in m.group(1).strip().splitlines():
        if "|" not in line:
            continue
        bad, good = (x.strip() for x in line.split("|", 1))
        if bad and good:
            pairs.append((bad.lower(), good))
    return pairs


def targets(root):
    out = []
    for f in NORMATIVE:
        p = os.path.join(root, f)
        if os.path.isfile(p):
            out.append(p)
    for pat in GLOBS:
        out.extend(sorted(glob.glob(os.path.join(root, pat))))
    return [p for p in out if not any(s in p.replace(os.sep, "/") for s in SKIP)]


def main(argv):
    glossary = os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "REGULATION.md")
    root = "."
    args = list(argv)
    if "--glossary" in args:
        i = args.index("--glossary")
        glossary = args[i + 1]
        del args[i:i + 2]
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    if args:
        root = args[0]
    if not os.path.isdir(root):
        print(f"check-terms: нет каталога {root}", file=sys.stderr)
        return 2

    pairs = load_pairs(glossary)
    hits = 0
    for path in targets(root):
        rel = os.path.relpath(path, root)
        try:
            body = open(path, encoding="utf-8").read()
        except OSError:
            continue
        base = os.path.basename(path)
        if base == "REGULATION.md":
            # глоссарий по определению перечисляет синонимы
            cut = body.find("### F. Глоссарий")
            if cut > 0:
                body = body[:cut]
        if base == "FAQ.md":
            # раздел о терминологии объясняет синонимы по назначению
            a = body.find("### 6.4.")
            b = body.find("## 7.")
            if 0 < a < b:
                body = body[:a] + body[b:]
        in_block = False
        for i, line in enumerate(body.splitlines(), 1):
            low = line.lower()
            if "ru:synonyms" in low:
                in_block = not in_block
                continue
            if in_block:
                continue
            # определения и запреты не считаются употреблением
            if any(k in low for k in ("ru:synonyms", "не использовать",
                                      "синоним", "разговорн", "прежние названия")):
                continue
            for bad, good in pairs:
                if bad in low:
                    print(f"{rel}:{i} «{bad}» -> {good}")
                    hits += 1
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
