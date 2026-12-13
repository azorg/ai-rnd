#!/usr/bin/env python3
"""journal2md — перевод журнала (ChangeLog / ChangeLog.ai) в Markdown.

Зачем отдельный инструмент: журналы конвертировали ad-hoc скриптами, и в
шапке появлялась ошибка «ранее файл назывался <НОВОЕ имя>». Здесь старое
имя выводится из пути **до** переименования.

Правила:
  * строки-даты (`2026.12.12`, `2026.12.01 (ВТ) 1.5.0`, `2026.12.02-03`),
    начинающиеся с нулевой колонки, → `## <дата>`;
  * пункты `* ...` / `- ...` → `- ...`, продолжения — с отступом 2;
  * выровненные блоки сохраняются как есть (не склеиваются);
  * в шапку пишется **старое** имя файла (аргумент --legacy) и пометка
    о переименовании.

Запуск:
  python3 tools/journal2md.py ChangeLog.ai --legacy=ChangeLog.ai > AGENT-LOG.md
  python3 tools/journal2md.py ChangeLog --legacy=ChangeLog > CHANGELOG.md
  python3 tools/journal2md.py --verify <old> <new>
"""
import argparse
import re
import sys

DATE = re.compile(r"^(\d{4}\.\d{2}(?:\.\d{2})?(?:-\d{2})?\b[^\n]*)$")
BULLET = re.compile(r"^\s*[*+-]\s+(.*)$")


def words(text):
    text = re.sub(r"^\s*[#|>*\-+]+\s*", " ", text, flags=re.M)
    return re.findall(r"[0-9A-Za-zА-Яа-яЁё]+", text)


def convert(text, title, legacy):
    out = [f"# {title}", "",
           f"До переименования файл назывался `{legacy}` "
           f"(ai-rnd D-09/D-16, playbook E); записи и порядок не менялись.",
           ""]
    for ln in text.splitlines():
        s = ln.rstrip()
        if not s.strip():
            if out and out[-1] != "":
                out.append("")
            continue
        if s.startswith("```") or re.search(r"\S\s{2,}\S", s):
            out.append(s)          # код/выровненные блоки — как есть
            continue
        m = DATE.match(s.strip())
        if m and not s.startswith(" "):
            out += ["", f"## {m.group(1).strip()}", ""]
            continue
        m = BULLET.match(s)
        if m:
            out.append("- " + m.group(1).strip())
            continue
        out.append("  " + s.strip() if s.startswith(" ") else s.strip())
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--title", default=None)
    ap.add_argument("--legacy", default=None,
                    help="старое имя журнала (обязательно для шапки)")
    ap.add_argument("--verify", nargs=2, metavar=("OLD", "NEW"))
    a = ap.parse_args()
    if a.verify:
        old, new = a.verify
        lost = [w for w in words(open(old, encoding="utf-8").read())
                if w.lower() not in {x.lower() for x in
                                     words(open(new, encoding="utf-8").read())}]
        print(("OK  " if not lost else "WARN") +
              f" {new}: words_lost={len(lost)}")
        return 0 if not lost else 1
    src = open(a.path, encoding="utf-8").read()
    legacy = a.legacy or a.path
    title = a.title or f"{a.path} — журнал"
    sys.stdout.write(convert(src, title, legacy))
    return 0


if __name__ == "__main__":
    sys.exit(main())
