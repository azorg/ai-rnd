#!/usr/bin/env python3
"""Стоимость правок: один смысловой дифф в двух стилях, с реальным reflux.

Сценарии: слово в абзаце, дописанное предложение (пере-перенос строк),
новая строка таблицы (пере-выравнивание колонок), новый пункт списка.
Метрики: затронутые строки, токены diff, similarity.
"""
import difflib
import json
import re
import sys
import textwrap

sys.path.insert(0, "tools/research/0001-rfc-vs-md")
import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
W = 72


def diff_cost(a, b):
    al, bl = a.splitlines(), b.splitlines()
    sm = difflib.SequenceMatcher(None, al, bl, autojunk=False)
    chg = rem = add = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        chg += max(i2 - i1, j2 - j1)
        rem += i2 - i1
        add += j2 - j1
    diff = "\n".join(difflib.unified_diff(al, bl, lineterm="", n=0))
    return {"changed": chg, "removed": rem, "added": add,
            "tok": len(ENC.encode(diff)), "sim": round(sm.ratio(), 4)}


# ---------- поиск блоков ----------
def find_para(lines, style):
    if style == "md":
        for i, l in enumerate(lines):
            s = l.strip()
            if not s or s[0] in "#|-`>":
                continue
            if re.match(r"^\d+\.\s", s):
                continue
            end = i
            while (end + 1 < len(lines) and lines[end + 1].strip()
                   and lines[end + 1].strip()[0] not in "#|-`>"
                   and not re.match(r"^\d+\.\s", lines[end + 1].strip())):
                end += 1
            return i, end
        return None
    for i, l in enumerate(lines):
        s = l.strip()
        if not s or s.startswith(("*", "#")) or re.match(r"^\d+(\.\d+)*\.\s", s):
            continue
        if len(re.split(r"\s{2,}", s)) >= 3:
            continue
        end = i
        while end + 1 < len(lines) and lines[end + 1].strip() and not re.match(
                r"^\s*(\d+(\.\d+)*\.\s|\*)", lines[end + 1]):
            end += 1
        return i, end
    return None


def find_table(lines, style):
    """(start, end, rows, indent) — строки, клетки."""
    rows, start, end = [], None, None
    if style == "md":
        for i, l in enumerate(lines):
            if l.lstrip().startswith("|"):
                if start is None:
                    start = i
                elif i != end + 1:
                    break
                end = i
                raw = l.strip()
                if re.match(r"^\|[\s:|-]+\|$", raw):
                    continue
                rows.append([c.strip() for c in raw.strip("|").split("|")])
        return (start, end, rows) if start is not None else None
    i = 0
    while i < len(lines):
        cells = re.split(r"\s{2,}", lines[i].strip()) if lines[i].strip() else []
        if len(cells) >= 3 and not lines[i].strip().startswith("*"):
            start = i
            rows = [cells]
            j = i + 1
            while j < len(lines):
                c2 = re.split(r"\s{2,}", lines[j].strip()) if lines[j].strip() else []
                if len(c2) != len(cells):
                    break
                rows.append(c2)
                j += 1
            if len(rows) >= 2:
                return start, j - 1, rows
            i = j
            continue
        i += 1
    return None


def find_list(lines, style):
    rx = r"^\s*[-*+]\s+" if style == "md" else r"^\s*\*\s+"
    for i, l in enumerate(lines):
        if re.match(rx, l):
            j = i
            while j + 1 < len(lines) and (re.match(rx, lines[j + 1])
                                          or (lines[j + 1].startswith("    ")
                                              and lines[j + 1].strip())):
                j += 1
            return i, j
    return None


def render_table(rows, style):
    if style == "md":
        head, sep = rows[0], "|" + "|".join("---" for _ in rows[0]) + "|"
        return "\n".join(["| " + " | ".join(head) + " |", sep]
                         + ["| " + " | ".join(r) + " |" for r in rows[1:]])
    n = len(rows[0])
    w = [max(len(r[i]) if i < len(r) else 0 for r in rows) for i in range(n)]
    return "\n".join("  ".join((r[i] if i < len(r) else "").ljust(w[i])
                               for i in range(n)).rstrip() for r in rows)


# ---------- правки ----------
def edit_word(text, style):
    lines = text.splitlines()
    blk = find_para(lines, style)
    if not blk:
        return None
    s, e = blk
    para = re.sub(r"\s+", " ", " ".join(x.strip() for x in lines[s:e + 1]))
    words = re.findall(r"[А-Яа-яЁё]{6,}", para)
    if not words:
        return None
    t = words[len(words) // 2]
    i = para.find(t)
    new_para = para[:i] + t[:-1] + "ь" + para[i + len(t):]
    if style == "txt":
        body = "\n".join(textwrap.wrap(new_para, width=W, break_long_words=False,
                                       break_on_hyphens=False))
    else:
        body = new_para
    return "\n".join(lines[:s] + body.splitlines() + lines[e + 1:]) + "\n"


def edit_sentence(text, style):
    lines = text.splitlines()
    blk = find_para(lines, style)
    if not blk:
        return None
    s, e = blk
    para = re.sub(r"\s+", " ", " ".join(x.strip() for x in lines[s:e + 1]))
    para += " Дополнительное предложение для проверки стоимости правки."
    body = para if style == "md" else "\n".join(
        textwrap.wrap(para, width=W, break_long_words=False, break_on_hyphens=False))
    return "\n".join(lines[:s] + body.splitlines() + lines[e + 1:]) + "\n"


def edit_table_row(text, style):
    lines = text.splitlines()
    t = find_table(lines, style)
    if not t:
        return None
    s, e, rows = t
    mid = len(rows) // 2
    new_row = ["тест-" + str(len(rows)), "L0", "проверка добавленной строки в середине таблицы"]
    new_row = (new_row + [""] * len(rows[0]))[:len(rows[0])]
    rows2 = rows[:mid] + [new_row] + rows[mid:]
    rendered = render_table(rows2, style)
    return "\n".join(lines[:s] + rendered.splitlines() + lines[e + 1:]) + "\n"


def edit_list_item(text, style):
    lines = text.splitlines()
    t = find_list(lines, style)
    if not t:
        return None
    s, e = t
    item = "Новый пункт списка для проверки стоимости правки документа."
    if style == "md":
        body = ["- " + item]
    else:
        ind = len(lines[s]) - len(lines[s].lstrip())
        w = textwrap.wrap(item, width=W - ind - 2, break_long_words=False)
        body = [" " * ind + "* " + w[0]] + [" " * (ind + 4) + x for x in w[1:]]
    mid = s + max((e - s) // 2, 0) + 1
    return "\n".join(lines[:mid] + body + lines[mid:]) + "\n"


EDITS = {"word_in_paragraph": edit_word, "append_sentence": edit_sentence,
         "add_table_row": edit_table_row, "add_list_item": edit_list_item}


def main(pairs_path):
    pairs = json.load(open(pairs_path, encoding="utf-8"))
    rows = []
    for p in pairs:
        for name, fn in EDITS.items():
            for side in ("a", "b"):
                src = open(p[side]["file"], encoding="utf-8").read()
                style = p[side]["style"]
                edited = fn(src, style)
                if edited is None:
                    rows.append({"doc": p["name"], "edit": name, "style": style,
                                 "changed": 0, "removed": 0, "added": 0,
                                 "tok": 0, "sim": 1.0, "skipped": True})
                    continue
                rows.append({"doc": p["name"], "edit": name, "style": style,
                             "skipped": False, **diff_cost(src, edited)})
    json.dump(rows, open("/tmp/editcost.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    def agg(style, edit):
        v = [r for r in rows if r["style"] == style and r["edit"] == edit
             and not r["skipped"]]
        if not v:
            return None
        return (len(v), round(sum(r["changed"] for r in v) / len(v), 2),
                round(sum(r["tok"] for r in v) / len(v), 1))
    print(f'{"правка":18s} {"стиль":5s} {"n":>3s} {"строк":>7s} {"ток.diff":>9s}')
    for e in EDITS:
        for st in ("txt", "md"):
            a = agg(st, e)
            if a:
                print(f"{e:18s} {st:5s} {a[0]:3d} {a[1]:7.2f} {a[2]:9.1f}")


if __name__ == "__main__":
    main(sys.argv[1])
