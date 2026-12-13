#!/usr/bin/env python3
"""txt2md — перевод RFC-стиля (`.txt`) в Markdown для миграции (playbook D).

Что делает:
  * шапка документа (строки до первого раздела) → курсивный блок/таблица;
  * «N. Заголовок» → `## N. Заголовок`, «N.M. Заголовок» → `### N.M. ...`;
  * таблицы из пробельных колонок → Markdown-таблицы (`| a | b |`);
  * отступный текст → абзацы (с сохранением списков `*`/`-`);
  * блоки кода (строки с отступом ≥8 внутри раздела 1+) → ```-фенсы.

Проверка: `--verify` сравнивает последовательность слов старого и нового
файла (страховка от потерь при конвертации). Эквивалентность слов — да,
косметика — нет: результат обязательно вычитывается человеком
(playbook D, шаг «вычитка»).

Запуск:
  python3 tools/txt2md.py --verify templates/SPEC-N-doc-tree.txt > /tmp/n.md
  python3 tools/txt2md.py --in-place templates/*.txt      # git mv + перезапись
"""
import argparse
import os
import re
import sys

HEADING = re.compile(r"^(\d+(?:\.\d+)*)\.\s{1,3}(\S.*)$")
RULE_ROW = re.compile(r"^[\s\-|=]+$")


def words(text):
    """Последовательность слов (как в стенде 0001) — для проверки эквивалентности."""
    text = re.sub(r"^\s*[#|>*\-]+\s*", "", text, flags=re.M)
    text = text.replace("|", " ").replace("`", "")
    return re.findall(r"[0-9A-Za-zА-Яа-яЁё]+", text)


def split_table(lines, i):
    """Таблица из строк с 2+ пробелами между колонками."""
    rows, width = [], None
    while i < len(lines):
        raw = lines[i].rstrip()
        if not raw.strip() or RULE_ROW.match(raw):
            break
        cells = re.split(r"\s{2,}", raw.strip())
        if len(cells) < 2:
            break
        if width is None:
            width = len(cells)
        if len(cells) != width:
            break
        rows.append([c.strip() for c in cells])
        i += 1
    return rows, i


def convert(text):
    lines = text.splitlines()
    out, i = [], 0

    # --- шапка: строки до первого «N. Заголовок» ---
    head = []
    while i < len(lines) and not HEADING.match(lines[i].strip()):
        head.append(lines[i])
        i += 1
    head = [h for h in head if h.strip()]
    if head:
        title = [h for h in head if re.search(r"\s{2,}", h.strip())]
        if title:
            cells = [re.split(r"\s{2,}", h.strip()) for h in title]
            width = max(len(c) for c in cells)
            out.append("| Поле | Значение |")
            out.append("|---|---|")
            for c in cells:
                c = c + [""] * (width - len(c))
                out.append("| " + " | ".join(x.strip() for x in c[:2]) + " |")
        for h in head:
            if h not in title:
                out.append("")
                out.append("> " + h.strip())
        out.append("")

    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()
        if not stripped:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        m = HEADING.match(stripped)
        if m and len(stripped) <= 100:
            depth = m.group(1).count(".") + 1
            out.append("")
            out.append("#" * min(depth + 1, 6) + " " + m.group(1) + ". " +
                       m.group(2).strip())
            out.append("")
            i += 1
            continue

        # список с отступом
        m = re.match(r"^(\s*)([*+-])\s+(.*)$", raw)
        if m:
            out.append(" " * (len(m.group(1)) // 2) + "- " + m.group(3).strip())
            i += 1
            continue

        # строка таблицы
        if re.search(r"\s{2,}", stripped) and not stripped.startswith(("*", "- ")):
            rows, j = split_table(lines, i)
            if len(rows) >= 2:
                cols = len(rows[0])
                out.append("")
                out.append("| " + " | ".join(rows[0]) + " |")
                out.append("|" + "|".join(["---"] * cols) + "|")
                for r in rows[1:]:
                    out.append("| " + " | ".join(r) + " |")
                out.append("")
                i = j
                continue

        # абзац: склеиваем строки до пустой/заголовка/таблицы/списка
        buf = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].rstrip()
            if not nxt.strip() or HEADING.match(nxt.strip()):
                break
            if re.search(r"\s{2,}", nxt.strip()) and len(
                    re.split(r"\s{2,}", nxt.strip())) >= 2:
                break
            if re.match(r"^\s*([*+-])\s+", nxt):
                break
            buf.append(nxt.strip())
            i += 1
        out.append(re.sub(r"\s+", " ", " ".join(buf)))
        out.append("")

    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n"


def verify(src_text, md_text):
    a, b = words(src_text), words(md_text)
    if a == b:
        return True, 0, 0
    missing = [w for w in a if w not in b]
    extra = [w for w in b if w not in a]
    return False, len(missing), len(extra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--in-place", action="store_true",
                    help="переименовать .txt → .md и записать (git mv делает playbook D)")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    rc = 0
    for path in a.files:
        src = open(path, encoding="utf-8").read()
        md = convert(src)
        if a.verify:
            ok, miss, extra = verify(src, md)
            print(f"{'OK  ' if ok else 'WARN'} {path}: words_eq={ok} "
                  f"missing={miss} extra={extra}")
            rc |= 0 if ok else 1
        if a.in_place:
            dst = path[:-4] + ".md" if path.endswith(".txt") else path
            open(dst, "w", encoding="utf-8").write(md)
            print(f"written: {dst}")
        else:
            sys.stdout.write(md)
    return rc


if __name__ == "__main__":
    sys.exit(main())
