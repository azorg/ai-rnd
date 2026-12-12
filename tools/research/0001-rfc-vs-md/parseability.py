#!/usr/bin/env python3
"""Разбираемость формата: однозначность грамматики на реальных файлах.

Не конвертер, а сам стиль: сколько строк однозначно опознаются как
заголовок/пункт/строка таблицы и сколько строк «двухсмысленны»
(подходят под две грамматики сразу) — главный риск плоского текста.
"""
import glob
import json
import re
import sys

TXT_FILES = sorted(glob.glob("templates/SPEC*.txt"))
MD_FILES = ["REGULATION.md", "NORMS.md", "COMPARISON.md",
            "templates/AGENTS.md", "templates/CODING-STANDARD.md",
            "skills/README.md"]

# грамматики плоского текста
TXT_HEAD = re.compile(r"^(\s*)(\d+(?:\.\d+)*)\.\s{1,3}\S")
TXT_OLIST = re.compile(r"^(\s*)(\d+|[a-zа-я])[.)]\s+\S")     # нумерованный пункт
TXT_BULLET = re.compile(r"^(\s*)[*+-]\s+\S")
TXT_INDENT = re.compile(r"^( {4,})\S")                        # код или продолжение
# грамматики Markdown
MD_HEAD = re.compile(r"^#{1,6}\s+\S")
MD_LIST = re.compile(r"^\s*([-*+]|\d+[.)])\s+\S")
MD_TABLE = re.compile(r"^\s*\|.*\|\s*$")
MD_FENCE = re.compile(r"^\s*```")


def cells_padded(line: str):
    s = line.rstrip()
    if not s.strip() or TXT_BULLET.match(s) or TXT_HEAD.match(s):
        return []
    parts = re.split(r"\s{2,}", s.strip())
    return parts if len(parts) >= 2 else []


def analyze_txt(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    head = ol = bullet = ind = tbl = 0
    ambiguous_head_list = ambiguous_table_code = 0
    for l in lines:
        is_head = bool(TXT_HEAD.match(l))
        is_ol = bool(TXT_OLIST.match(l))
        is_bul = bool(TXT_BULLET.match(l))
        is_ind = bool(TXT_INDENT.match(l))
        cells = cells_padded(l)
        head += is_head
        ol += is_ol
        bullet += is_bul
        ind += is_ind
        tbl += bool(cells)
        if is_head and is_ol and len(l.strip()) > 40:
            ambiguous_head_list += 1
        if cells and is_ind:
            ambiguous_table_code += 1
    total = max(len(lines), 1)
    structural = head + bullet + ind + tbl
    return {
        "doc": path, "style": "txt", "lines": len(lines),
        "headings": head, "ordered_items": ol, "bullets": bullet,
        "indented": ind, "table_rows": tbl,
        "ambiguous_head_or_item": ambiguous_head_list,
        "ambiguous_table_or_code": ambiguous_table_code,
        "ambiguous_share_pct": round(100 * (ambiguous_head_list + ambiguous_table_code) / max(structural, 1), 1),
        "heading_marker_chars": 0, "table_marker_chars": 0,
    }


def analyze_md(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    head = lst = tbl = 0
    marker_head = marker_tbl = 0
    in_fence = False
    for l in lines:
        if MD_FENCE.match(l):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if MD_HEAD.match(l):
            head += 1
            marker_head += len(l) - len(l.lstrip("# "))
        if MD_LIST.match(l):
            lst += 1
        if MD_TABLE.match(l):
            tbl += 1
            marker_tbl += l.count("|")
    return {
        "doc": path, "style": "md", "lines": len(lines),
        "headings": head, "ordered_items": 0, "bullets": lst,
        "indented": 0, "table_rows": tbl,
        "ambiguous_head_or_item": 0,
        "ambiguous_table_or_code": 0,
        "ambiguous_share_pct": 0.0,
        "heading_marker_chars": marker_head, "table_marker_chars": marker_tbl,
    }


def main():
    rows = [analyze_txt(p) for p in TXT_FILES] + [analyze_md(p) for p in MD_FILES]
    json.dump(rows, open("/tmp/parseability.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f'{"документ":34s} {"стиль":6s} {"строк":>6s} {"заг":>5s} {"пункты":>7s} '
          f'{"табл":>5s} {"двухсмысл":>10s} {"знаков разметки":>15s}')
    for r in rows:
        print(f'{r["doc"]:34s} {r["style"]:6s} {r["lines"]:6d} {r["headings"]:5d} '
              f'{r["bullets"]:7d} {r["table_rows"]:5d} '
              f'{r["ambiguous_share_pct"]:9.1f}% '
              f'{r["heading_marker_chars"] + r["table_marker_chars"]:15d}')


if __name__ == "__main__":
    main()
