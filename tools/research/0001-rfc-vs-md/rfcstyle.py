#!/usr/bin/env python3
"""RFC-стиль <-> Markdown: детерминированные конвертеры для эксперимента.

Аккуратно: цель не идеальный конвертер, а воспроизводимое сравнение
стоимости стилей на одном и том же содержании.
"""
import re
import textwrap

WIDTH = 72

INLINE_MD = [
    (re.compile(r"`([^`]+)`"), r"\1"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"\1"),
    (re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)"), r"\1"),
    (re.compile(r"\[([^\]]+)\]\(([^)]+)\)"), r"\1 (\2)"),
    (re.compile(r"<!--.*?-->", re.S), ""),
]


def strip_inline(s: str) -> str:
    for rx, rep in INLINE_MD:
        s = rx.sub(rep, s)
    return s.replace("\u00a0", " ")


def md_table_to_padded(rows, indent=""):
    cells = [[strip_inline(c).strip() for c in r] for r in rows]
    cols = max(len(r) for r in cells)
    width = [0] * cols
    for r in cells:
        for i, c in enumerate(r):
            width[i] = max(width[i], len(c))
    out = []
    for r in cells:
        line = indent + "  ".join(
            (r[i] if i < len(r) else "").ljust(width[i]) for i in range(cols)
        ).rstrip()
        out.append(line)
    return out


def md_to_txt(text: str) -> str:
    """Markdown -> RFC-стиль: нумерованные заголовки, отступ 4, перенос 72."""
    lines = text.splitlines()
    out, i = [], 0
    counters = {}
    in_fence = False
    fence_buf = []

    def flush_fence():
        nonlocal fence_buf
        for l in fence_buf:
            out.append(("    " + l).rstrip())
        fence_buf = []
        out.append("")

    while i < len(lines):
        line = lines[i]

        if line.startswith("```"):
            if in_fence:
                flush_fence()
                in_fence = False
            else:
                in_fence = True
            i += 1
            continue
        if in_fence:
            fence_buf.append(line)
            i += 1
            continue

        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            counters = {k: v for k, v in counters.items() if k < lvl}
            counters[lvl] = counters.get(lvl, 0) + 1
            num = ".".join(str(counters[k]) for k in sorted(counters))
            title = strip_inline(m.group(2)).strip()
            title = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title)
            out.append("")
            out.append(" " * ((lvl - 1) * 4) + f"{num}.  {title}")
            out.append("")
            i += 1
            continue

        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m:
            indent = len(m.group(1))
            body = strip_inline(m.group(3)).strip()
            wrapped = textwrap.wrap(
                body, width=WIDTH - indent - 3, break_long_words=False,
                break_on_hyphens=False,
            ) or [""]
            out.append(" " * indent + f"{m.group(2)}. " + wrapped[0])
            for w in wrapped[1:]:
                out.append(" " * (indent + 4) + w)
            i += 1
            continue

        if line.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                raw = lines[i].strip()
                if re.match(r"^\|[\s:|-]+\|$", raw):
                    i += 1
                    continue
                cells = [c for c in raw.strip("|").split("|")]
                rows.append(cells)
                i += 1
            out.append("")
            out.extend(md_table_to_padded(rows))
            out.append("")
            continue

        m = re.match(r"^(\s*)[-*+]\s+(.*)$", line)
        if m:
            indent = len(m.group(1))
            body = strip_inline(m.group(2)).strip()
            wrapped = textwrap.wrap(
                body, width=WIDTH - indent - 2, break_long_words=False,
                break_on_hyphens=False,
            ) or [""]
            out.append(" " * indent + "* " + wrapped[0])
            for w in wrapped[1:]:
                out.append(" " * (indent + 4) + w)
            i += 1
            continue

        if line.startswith(">"):
            body = strip_inline(line.lstrip("> ").strip())
            for w in textwrap.wrap(body, width=WIDTH - 4) or [""]:
                out.append("    " + w)
            i += 1
            continue

        if not line.strip():
            out.append("")
            i += 1
            continue

        para = [strip_inline(line).strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(
            r"^(#{1,6}\s|\s*[-*+]\s|\s*\||```|>)", lines[i]
        ):
            para.append(strip_inline(lines[i]).strip())
            i += 1
        body = re.sub(r"\s+", " ", " ".join(para)).strip()
        out.extend(
            textwrap.wrap(body, width=WIDTH, break_long_words=False,
                          break_on_hyphens=False)
        )
        out.append("")

    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n"


HEAD_RE = re.compile(r"^(\s*)(\d+(?:\.\d+)*)\.\s{1,3}(\S.*)$")


def _heading(raw: str, prev_blank: bool = True, next_blank: bool = True):
    """Заголовок RFC-стиля: отступ 4*(глубина-1) ИЛИ изолированная строка."""
    m = HEAD_RE.match(raw)
    if not m:
        return None
    if len(raw.strip()) > 90:
        return None
    depth = m.group(2).count(".") + 1
    if len(m.group(1)) == 4 * (depth - 1):
        return m
    if prev_blank and next_blank:
        return m
    return None


def _is_table_row(s: str) -> list:
    body = s.rstrip()
    if not body.strip() or body.strip().startswith(("*", "#", "|")):
        return []
    if re.match(r"^\d+(\.\d+)*\.\s", body.strip()):
        return []
    parts = re.split(r"\s{2,}", body.strip())
    if len(parts) < 2:
        return []
    if any(len(p) == 0 for p in parts):
        return []
    return parts


def txt_to_md(text: str) -> str:
    """RFC-стиль -> Markdown: заголовки, таблицы через |, склейка абзацев."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        raw = line.rstrip()
        stripped = raw.strip()

        if not stripped:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        prev_blank = i == 0 or not lines[i - 1].strip()
        next_blank = i + 1 >= len(lines) or not lines[i + 1].strip()
        m = _heading(raw, prev_blank, next_blank)
        if m:
            depth = m.group(2).count(".") + 1
            level = min(depth + 1, 6)
            out.append("")
            out.append("#" * level + " " + m.group(3).strip())
            out.append("")
            i += 1
            continue

        if re.match(r"^\s*\*\s+", raw) or re.match(r"^\s*-\s+", raw):
            indent = len(raw) - len(raw.lstrip())
            body = re.sub(r"^\s*[*-]\s+", "", raw)
            out.append(" " * indent + "- " + body)
            i += 1
            continue

        cols = _is_table_row(raw)
        if cols:
            rows = []
            j = i
            while j < len(lines):
                c = _is_table_row(lines[j])
                if not c or len(c) != len(cols):
                    break
                rows.append(c)
                j += 1
            i = j
            if len(rows) >= 2:
                out.append("")
                header = rows[0]
                out.append("| " + " | ".join(header) + " |")
                out.append("|" + "|".join("---" for _ in header) + "|")
                for r in rows[1:]:
                    out.append("| " + " | ".join(r) + " |")
                out.append("")
                continue
            i -= len(rows)

        if raw.startswith("    ") and not stripped.startswith("*"):
            buf = []
            while i < len(lines) and (lines[i].startswith("    ") or not lines[i].strip()):
                if not lines[i].strip():
                    break
                buf.append(lines[i][4:])
                i += 1
            joined = re.sub(r"\s+", " ", " ".join(buf)).strip()
            out.append(joined)
            out.append("")
            continue

        buf = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i]
            if not nxt.strip():
                break
            if _heading(nxt) or _is_table_row(nxt) or re.match(r"^\s*[*-]\s+", nxt):
                break
            buf.append(nxt.strip())
            i += 1
        out.append(re.sub(r"\s+", " ", " ".join(buf)).strip())
        i += 0

    while out and out[-1] == "":
        out.pop()
    text_out = "\n".join(out) + "\n"
    text_out = re.sub(r"\n{3,}", "\n\n", text_out)
    return text_out


def content_words(text: str) -> list:
    """Слова без чистых чисел (номера разделов) — проверка эквивалентности."""
    return [w.lower() for w in re.findall(r"[A-Za-zА-Яа-яЁё0-9]+", text)
            if not w.isdigit()]
