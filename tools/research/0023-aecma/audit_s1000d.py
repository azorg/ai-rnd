#!/usr/bin/env python3
"""Сверка принципов S1000D с артефактами ai-rnd.

Проверяет не «соответствие S1000D», а наличие/отсутствие аналогов
переносимых принципов в ai-rnd. Выход: s1000d-overlap.tsv.

Запуск:
  python3 tools/research/0023-aecma/audit_s1000d.py --root . \
      --out doc/ai/research/artifacts/0023
"""
import argparse
import os
import re

PRINCIPLES = [
    ("P-01", "Малый самодостаточный модуль контента (data module)",
     "один документ — одна тема", ["doc/ai/research/README.md"], True, "DONE"),
    ("P-02", "Единый контролируемый источник (CSDB)",
     "git-репозиторий с историей и ревью", [".git"], True, "DONE"),
    ("P-03", "Уникальная идентификация и метаданные",
     "ID артефактов (REQ/BUG/D/CR/RSCH/AC)", ["doc/SPEC/SPEC.md"], False, "PARTIAL"),
    ("P-04", "Переиспользование и сборка публикаций из модулей",
     "единый источник + ссылки/трассировка (TRACE)", ["doc/ai/index/TRACE.txt", "tools/trace.py"], False, "PARTIAL"),
    ("P-05", "Машиночитаемые бизнес-правила (BREX)",
     "гейты make check и проверки tools/check-*.py", ["Makefile", "tools/check-links.py"], False, "DONE"),
    ("P-06", "Автоматическая валидация модулей",
     "линтеры, check-*.py, trace-check, doc-metrics", ["tools/check-docs.py", "tools/trace.py"], False, "DONE"),
    ("P-07", "Управление изменениями и выпусками",
     "CR/CCB, change packages, ADR, git-flow", ["doc/ai/changes/README.md", "doc/ai/adr/README.md"], False, "DONE"),
    ("P-08", "XML/CSDB/IETP-формат и схема данных",
     "Markdown + git; XML/CSDB не используются", [], False, "NOT_APPLICABLE"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    rows = []
    for pid, principle, analogue, paths, content_search, status in PRINCIPLES:
        found = False
        evidence = []
        for rel in paths:
            p = os.path.join(root, rel)
            if not os.path.exists(p):
                continue
            if os.path.isdir(p):
                found = True
                evidence.append(rel + "/")
            elif content_search:
                text = open(p, encoding="utf-8", errors="replace").read()
                if analogue in text:
                    found = True
                    evidence.append(rel)
            else:
                found = True
                evidence.append(rel)
        if not paths:
            found = False
        rows.append((pid, principle, analogue, status,
                     "FOUND" if found else "ABSENT", ",".join(evidence)))
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "s1000d-overlap.tsv"), "w", encoding="utf-8") as fh:
        fh.write("id\tprinciple\tai_rnd_analogue\tstatus\tcheck\tevidence\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    stats = {}
    for r in rows:
        stats[r[3]] = stats.get(r[3], 0) + 1
    with open(os.path.join(args.out, "s1000d-summary.tsv"), "w", encoding="utf-8") as fh:
        fh.write("status\tcount\n")
        for k in sorted(stats):
            fh.write(f"{k}\t{stats[k]}\n")
    print("principles:", len(rows), "stats:", stats)


if __name__ == "__main__":
    main()
