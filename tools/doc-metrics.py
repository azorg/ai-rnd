#!/usr/bin/env python3
"""Метрики документа: токены на 100 слов и ширина строк/ячеек таблиц.

Зачем (REGULATION §4.10, REQ-SELF-009, RSCH-0001): формат документа
выбирают не по «экономии 3 % токенов», а по локальности правок и
однозначности разметки. Метрики нужны на обзор документов: они ловят
раздувание текста и нечитаемые таблицы (широкая ячейка = diff по всем
строкам).

Токены: если установлен `tiktoken` — cl100k_base (сопоставимо со
стендом 0001); иначе оценка `len(text)/3` (помечается как est —
для сравнения редакций одного документа оценка годится, для абсолюта
нет).

Запуск:
  python3 tools/doc-metrics.py README.md REGULATION.md templates/*.md
  python3 tools/doc-metrics.py --check-width .        # гейт ширины
  python3 tools/doc-metrics.py --baseline=doc/ai/quality/DOC-WIDTH.tsv .
  python3 tools/doc-metrics.py --write-baseline=doc/ai/quality/DOC-WIDTH.tsv .
  python3 tools/doc-metrics.py --json . > metrics.json

Храповик (§6.4): существующие документы уже имеют широкие ячейки.
`--baseline` сравнивает с зафиксированным счётом по файлу и падает при
росте (новый файл без записи в baseline = допустимо 0 нарушений).
Коды возврата: 0 — ок; 1 — рост нарушений (с `--check-width`/`--baseline`).
"""
import argparse
import json
import math
import os
import re
import sys

try:  # опционально: настоящий токенизатор
    import tiktoken

    ENC = tiktoken.get_encoding("cl100k_base")
    TOKEN_SRC = "tiktoken:cl100k_base"

    def tokens(text):
        return len(ENC.encode(text))
except Exception:  # noqa: BLE001 — tiktoken не обязателен
    TOKEN_SRC = "est:chars/3"

    def tokens(text):
        return math.ceil(len(text) / 3)


WORD = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+(?:[-'][0-9A-Za-zА-Яа-яЁё]+)*")
FENCE = re.compile(r"^\s*```")
UNBREAKABLE = re.compile(r"^\S+$")  # ячейка без пробела (URL, путь, ID)


def content_words(text):
    """Слова без markdown-разметки: для нормировки «токены на 100 слов»."""
    lines, out, fence = text.splitlines(), [], False
    for line in lines:
        if FENCE.match(line):
            fence = not fence
            continue
        if fence:
            continue
        line = re.sub(r"^\s*[|>*\-+]+\s*", " ", line)
        line = re.sub(r"`[^`]*`", " ", line)
        line = re.sub(r"\]\([^)]*\)", "]", line)
        out.append(line)
    return WORD.findall("\n".join(out))


def table_stats(text):
    """Максимальная длина ячейки и число «широких» ячеек по таблицам."""
    widest, wide, wide_unbreakable, nrows = 0, 0, 0, 0
    fence = False
    for line in text.splitlines():
        if FENCE.match(line):
            fence = not fence
            continue
        if fence or not line.lstrip().startswith("|"):
            continue
        nrows += 1
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        for cell in cells:
            if not cell or set(cell) <= {"-", ":"}:
                continue
            widest = max(widest, len(cell))
            if len(cell) > 40:
                if UNBREAKABLE.match(cell):
                    wide_unbreakable += 1
                else:
                    wide += 1
    return widest, wide, wide_unbreakable, nrows


def check_file(path, max_line=100, max_cell=40):
    text = open(path, encoding="utf-8").read()
    words = content_words(text)
    tok = tokens(text)
    lines = text.splitlines()
    longest_line = max((len(l.rstrip()) for l in lines), default=0)
    longest_line_no = 0
    fence = False
    for no, line in enumerate(lines, 1):
        if FENCE.match(line):
            fence = not fence
            continue
        if fence:
            continue
        if len(line.rstrip()) > longest_line_no:
            longest_line_no = len(line.rstrip())
    widest_cell, wide_cells, wide_unbreakable, table_rows = table_stats(text)
    return {
        "file": path,
        "bytes": len(text.encode()),
        "lines": len(lines),
        "words": len(words),
        "tokens": tok,
        "tokens_per_100_words": round(100 * tok / max(len(words), 1), 1),
        "max_line": longest_line,
        "max_line_md": longest_line_no,
        "max_cell": widest_cell,
        "foreign_cells": wide_cells,
        "unbreakable_cells": wide_unbreakable,
        "table_rows": table_rows,
        "violations": {
            "long_lines": sum(1 for l in lines if len(l.rstrip()) > max_line),
            "long_cells": wide_cells,
        },
    }


def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs
                           if d not in {".git", "dist", "bin", "build",
                                        ".cache", "__pycache__", "node_modules"}
                           and os.path.relpath(os.path.join(root, d),
                                               ".").replace(os.sep, "/")
                           not in ("tests/pilot", "eval/etalons",
                                     "doc/ai/research/artifacts")
                           and not os.path.relpath(os.path.join(root, d),
                                                   ".").replace(os.sep, "/")
                           .startswith(("tests/pilot/", "eval/etalons/",
                                        "doc/ai/research/artifacts/"))]
                for n in sorted(names):
                    if n.endswith((".md", ".txt")):
                        files.append(os.path.join(root, n))
        elif os.path.isfile(p):
            files.append(p)
        else:
            print(f"skip: {p}", file=sys.stderr)
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--check-width", action="store_true",
                    help="выйти с кодом 1 при широких строках/ячейках")
    ap.add_argument("--max-line", type=int, default=100)
    ap.add_argument("--max-cell", type=int, default=40)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--baseline", help="TSV: файл, широкие ячейки, длинные строки")
    ap.add_argument("--write-baseline", help="записать текущие нарушения в TSV")
    a = ap.parse_args()

    rows = [check_file(f, a.max_line, a.max_cell) for f in collect(a.paths)]

    if a.write_baseline:
        with open(a.write_baseline, "w", encoding="utf-8") as fh:
            fh.write("# file\twide_cells\tlong_lines — храповик ширин (REGULATION §4.10)\n")
            for r in rows:
                fh.write(f'{r["file"]}\t{r["violations"]["long_cells"]}\t'
                         f'{r["violations"]["long_lines"]}\n')
        print(f"baseline: {a.write_baseline} ({len(rows)} файлов)")

    base = {}
    if a.baseline and os.path.isfile(a.baseline):
        for line in open(a.baseline, encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            f, cells, llines = (line.split("\t") + ["0", "0"])[:3]
            base[f] = (int(cells), int(llines))
    if a.json:
        json.dump({"token_source": TOKEN_SRC, "rows": rows}, sys.stdout,
                  ensure_ascii=False, indent=1)
        print()
    else:
        print(f"# tokenizer: {TOKEN_SRC}")
        print(f'{"file":44s} {"words":>6s} {"tok":>7s} {"tok/100w":>9s} '
              f'{"line":>5s} {"cell":>5s} {"wide":>5s}')
        for r in rows:
            print(f'{r["file"][:44]:44s} {r["words"]:6d} {r["tokens"]:7d} '
                  f'{r["tokens_per_100_words"]:9.1f} {r["max_line"]:5d} '
                  f'{r["max_cell"]:5d} {r["violations"]["long_cells"]:5d}')
        tot_w = sum(r["words"] for r in rows) or 1
        tot_t = sum(r["tokens"] for r in rows)
        print(f"# files={len(rows)} words={tot_w} tokens={tot_t} "
              f"tokens/100w={100 * tot_t / tot_w:.1f}")

    bad = [r for r in rows
           if r["violations"]["long_cells"]
           or r["violations"]["long_lines"]]
    if bad:
        for r in bad:
            print(f'width: {r["file"]}: cells>40={r["violations"]["long_cells"]} '
                  f'lines>100={r["violations"]["long_lines"]}', file=sys.stderr)
    if a.check_width and bad:
        return 1
    if a.baseline:
        grew = []
        for r in rows:
            cells, llines = base.get(r["file"], (0, 0))
            if (r["violations"]["long_cells"] > cells
                    or r["violations"]["long_lines"] > llines):
                grew.append(f'{r["file"]}: cells {r["violations"]["long_cells"]}'
                            f'>{cells} или lines '
                            f'{r["violations"]["long_lines"]}>{llines}')
        for g in grew:
            print(f"ratchet: {g}", file=sys.stderr)
        if grew:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
