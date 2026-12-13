#!/usr/bin/env python3
"""md2txt — экспорт Markdown в плоский текст и трекерный формат (JIRA).

Зачем: документы `doc/ai/bugs|audit` часто нужно перенести в трекер
(JIRA/Redmine/YouTrack). Копипаст Markdown ломает таблицы и разметку, а
ручная переделка плодит расхождения. Правило: **экспорт — односторонний
артефакт** (`REGULATION.md` §4.10, `REQ-DOC-008`): источник истины —
`.md` в репозитории, экспорт в трекер не правится и не возвращается
обратно.

Стили вывода:
  rfc     плоский RFC-стиль (нумерованные разделы, перенос 72) — вложения
  plain   текст без разметки, таблицы выровнены пробелами — письма/чат
  jira    JIRA wiki markup: `h2.`, `*b*`, `{{code}}`, `||h||`, `|c|`

Запуск:
  python3 tools/md2txt.py doc/ai/bugs/0001.readme-spec-link.md --style=jira
  python3 tools/md2txt.py --style=rfc --outdir=dist/tracker doc/ai/audit/*.md
  python3 tools/md2txt.py --verify --style=plain FILE.md    # проверка слов

`--verify` сравнивает последовательность слов входа и выхода: экспорт не
должен терять содержание (разметка — теряется, текст — нет).
"""
import argparse
import os
import re
import sys
import textwrap

WIDTH = 72
FENCE = re.compile(r"^\s*```")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
LIST = re.compile(r"^(\s*)([-*+])\s+(.*)$")
CHECK = re.compile(r"^(\s*)[-*+]\s+\[([ xX])\]\s+(.*)$")
QUOTE = re.compile(r"^>\s?(.*)$")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
WORD = re.compile(r"[0-9A-Za-zА-Яа-яЁё]+(?:[-'][0-9A-Za-zА-Яа-яЁё]+)*")


def words(text):
    text = HTML_COMMENT.sub(" ", text)
    text = re.sub(r"^\s*[#|>*\-+]+\s*", " ", text, flags=re.M)
    text = re.sub(r"[`*_]", "", text)
    return WORD.findall(text)


def inline(text, style):
    text = re.sub(r"`([^`]+)`", lambda m: f"{{{{{m.group(1)}}}}}"
                  if style == "jira" else m.group(1), text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                  lambda m: f"[{m.group(1)}|{m.group(2)}]"
                  if style == "jira" else f"{m.group(1)} ({m.group(2)})",
                  text)
    if style == "jira":
        text = re.sub(r"\*\*([^*]+)\*\*", r"*\1*", text)
        text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"_\1_", text)
    else:
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", text)
        text = re.sub(r"__([^_]+)__", r"\1", text)
        text = re.sub(r"(?<![\w_])_([^_\n]+)_(?![\w_])", r"\1", text)
    return text


def pad_table(rows, indent=""):
    cells = [[inline(c.strip(), "plain") for c in r] for r in rows]
    cols = max(len(r) for r in cells)
    width = [0] * cols
    for r in cells:
        for i, c in enumerate(r):
            width[i] = max(width[i], len(c))
    out = []
    for r in cells:
        r = r + [""] * (cols - len(r))
        out.append((indent + "  ".join(c.ljust(width[i])
                                       for i, c in enumerate(r))).rstrip())
    return out


def split_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return [c for c in cells]


def is_sep(line):
    body = line.strip()
    return body.startswith("|") and set(body) <= set("|-: ")


def convert(text, style="plain"):
    text = HTML_COMMENT.sub("", text)
    lines = text.splitlines()
    out, i, level = [], 0, 0
    num = [0] * 7

    while i < len(lines):
        line = lines[i]
        raw = line.rstrip()
        stripped = raw.strip()

        if FENCE.match(raw):
            i += 1
            buf = []
            while i < len(lines) and not FENCE.match(lines[i]):
                buf.append(lines[i])
                i += 1
            i += 1
            if style == "jira":
                out += ["{code}"] + buf + ["{code}", ""]
            else:
                out += ["    " + b.rstrip() for b in buf] + [""]
            continue

        m = HEADING.match(stripped)
        if m:
            lvl = len(m.group(1))
            title = inline(m.group(2).strip(), "plain")
            if style == "jira":
                if lvl == 1:
                    out += [f"h1. {title}", ""]
                else:
                    out += [f"h{lvl}. {title}", ""]
            elif style == "rfc":
                num[lvl] += 1
                for k in range(lvl + 1, 7):
                    num[k] = 0
                label = ".".join(str(num[k]) for k in range(1, lvl + 1))
                indent = " " * ((lvl - 1) * 4)
                out += [f"{indent}{label}.  {title}", ""]
                level = lvl
            else:
                out += [title.upper() if lvl <= 2 else title, ""]
            i += 1
            continue

        m = CHECK.match(raw)
        if m:
            mark = "x" if m.group(2).lower() == "x" else " "
            body = inline(m.group(3).strip(), style)
            item = f"[{mark}] {body}"
            if style == "jira":
                item = f"* {item}"
            out.append((" " * (len(m.group(1)) // 2)) + item)
            i += 1
            continue

        m = LIST.match(raw)
        if m:
            depth = len(m.group(1)) // 2
            body = inline(m.group(3).strip(), style)
            bullet = "*" if style == "jira" else "-"
            prefix = " " * depth
            if style == "rfc":
                out.append(prefix + "    " * depth + "* " + body)
            else:
                out.append(prefix * 2 + bullet + " " + body)
            i += 1
            continue

        if stripped.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not is_sep(lines[i]):
                    rows.append(split_row(lines[i]))
                i += 1
            if not rows:
                continue
            cols = max(len(r) for r in rows)
            rows = [r + [""] * (cols - len(r)) for r in rows]
            if style == "jira":
                out.append("||" + "||".join(rows[0]) + "||")
                for r in rows[1:]:
                    out.append("|" + "|".join(r) + "|")
            else:
                out += pad_table(rows)
            out.append("")
            continue

        m = QUOTE.match(raw)
        if m:
            body = inline(m.group(1).strip(), style)
            out += textwrap.wrap(body, width=WIDTH - 4,
                                 break_long_words=False,
                                 break_on_hyphens=False)
            i += 1
            continue

        if not stripped:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        # абзац: склеить до пустой строки/заголовка/таблицы/списка
        buf = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].rstrip()
            if (not nxt.strip() or HEADING.match(nxt.strip())
                    or LIST.match(nxt) or CHECK.match(nxt)
                    or nxt.strip().startswith("|") or FENCE.match(nxt)):
                break
            buf.append(nxt.strip())
            i += 1
        body = inline(re.sub(r"\s+", " ", " ".join(buf)), style)
        if style == "plain":
            out += textwrap.wrap(body, width=WIDTH, break_long_words=False,
                                 break_on_hyphens=False)
        else:
            out.append(body)
        out.append("")

    while out and out[-1] == "":
        out.pop()
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--style", choices=["rfc", "plain", "jira"], default="plain")
    ap.add_argument("--outdir", help="писать результат в каталог (иначе stdout)")
    ap.add_argument("--verify", action="store_true",
                    help="проверить, что слова входа сохранены")
    a = ap.parse_args()

    rc = 0
    for path in a.files:
        src = open(path, encoding="utf-8").read()
        txt = convert(src, a.style)
        if a.verify:
            got = {w.lower() for w in words(txt)}
            missing = [w for w in words(src) if w.lower() not in got]
            ok = not missing
            print(f'{"OK  " if ok else "WARN"} {path}: words_lost={len(missing)}'
                  + ("" if ok else f" ({missing[:8]})"), file=sys.stderr)
            rc |= 0 if ok else 1
        if a.outdir:
            os.makedirs(a.outdir, exist_ok=True)
            base = os.path.splitext(os.path.basename(path))[0]
            dst = os.path.join(a.outdir, f"{base}.{a.style}.txt")
            open(dst, "w", encoding="utf-8").write(txt)
            print(f"written: {dst}")
        elif not a.verify:
            sys.stdout.write(txt)
    return rc


if __name__ == "__main__":
    sys.exit(main())
