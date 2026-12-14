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
RULE_ROW = re.compile(r"^[\s\-|=+]+$")


def words(text):
    """Последовательность слов (как в стенде 0001) — для проверки эквивалентности."""
    text = re.sub(r"^\s*[#|>*\-]+\s*", "", text, flags=re.M)
    text = text.replace("|", " ").replace("`", "")
    return re.findall(r"[0-9A-Za-zА-Яа-яЁё]+", text)


def split_table(lines, i):
    """Блок с колонками (2+ пробела): таблица или «дерево» с неровными
    колонками. Ширина колонок не фиксируется — решение принимает
    вызывающий (таблица только при одинаковом числе колонок)."""
    rows = []
    while i < len(lines):
        raw = lines[i].rstrip()
        if not raw.strip():
            break
        if RULE_ROW.match(raw):
            # разделитель колонок (----|----) — пропускаем, не разрывая блок
            if rows:
                i += 1
                continue
            break
        if "|" in raw.strip():
            cells = [c for c in re.split(r"\s*\|\s*", raw.strip()) if c]
        else:
            cells = re.split(r"\s{2,}", raw.strip())
        if len(cells) < 2:
            break
        rows.append([c.strip() for c in cells])
        i += 1
    return rows, i



DASH_SEP = re.compile(r"^\s*[-+]{2,}(?:[\s+]+[-+]{2,})+\s*$")


def _spans(sep_line):
    """Колоночные интервалы из строки-разделителя «---- ---- ----»."""
    return [(m.start(), m.end()) for m in re.finditer(r"[-+]{2,}", sep_line)]


def _slice(line, spans):
    if "|" in line:
        return [c.strip() for c in line.split("|")]
    cells = []
    for idx, (a, b) in enumerate(spans):
        end = spans[idx + 1][0] if idx + 1 < len(spans) else None
        cells.append(line[a:end].strip() if a < len(line) else "")
    return cells


def fixed_width_table(lines, i):
    """Таблица с строкой-разделителем («---- ----» / «----+----»).

    Колонки режутся по «|», если он есть в строке, иначе по 2+ пробелам;
    строки-продолжения (пустая первая колонка) клеятся к предыдущей
    записи. Возвращает (rows, next_index) либо (None, i).
    """
    if i + 1 >= len(lines) or not DASH_SEP.match(lines[i + 1]):
        return None, i
    mode = "pipe" if "|" in lines[i] else "spaces"

    def cells(raw):
        if mode == "pipe":
            return [c.strip() for c in raw.split("|")]
        return [c.strip() for c in re.split(r"\s{2,}", raw.strip())]

    rows = [cells(lines[i])]
    j = i + 2
    while j < len(lines):
        raw = lines[j].rstrip()
        if not raw.strip() or DASH_SEP.match(raw):
            j += 1 if DASH_SEP.match(raw) else 0
            break
        cs = cells(raw)
        if not any(cs):
            break
        if mode == "spaces" and not cs[0] and len(rows) > 1:
            for k, c in enumerate(cs):
                if not c:
                    continue
                if k < len(rows[-1]):
                    rows[-1][k] = (rows[-1][k] + " " + c).strip()
                else:
                    rows[-1].append(c)
        elif mode == "pipe" and not cs[0].strip() and len(rows) > 1 \
                and len(cs) <= len(rows[-1]):
            for k, c in enumerate(cs):
                if c:
                    rows[-1][k] = (rows[-1][k] + " " + c).strip()
        else:
            rows.append(cs)
        j += 1

    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    return (rows, j) if len(rows) > 1 else (None, i)


def convert(text, conservative=True, preserve_lines=False):
    lines = text.splitlines()
    out, i = [], 0

    # --- шапка: строки до первого «N. Заголовок» ---
    head = []
    while i < len(lines) and not HEADING.match(lines[i].strip()):
        if not lines[i].strip() and head:
            i += 1
            break
        if len(head) >= 8:
            break
        head.append(lines[i])
        i += 1
    head = [h for h in head if h.strip()]
    if head:
        # первая строка — заголовок документа: "<проект>   <ТИП ДОКУМЕНТА>"
        first = re.split(r"\s{2,}", head[0].strip())
        title = " — ".join(first) if len(first) > 1 else first[0]
        out += ["# " + title.strip(), ""]
        rows, extra = [], []
        for h in head[1:]:
            cells = re.split(r"\s{2,}", h.strip())
            if len(cells) >= 2:
                for k in range(0, len(cells) - 1, 2):
                    rows.append([cells[k].strip(), cells[k + 1].strip()])
            else:
                extra.append(h.strip())
        if rows:
            out.append("| Поле | Значение |")
            out.append("|---|---|")
            for r in rows:
                out.append("| " + " | ".join(r) + " |")
            out.append("")
        for h in extra:
            out += [h, ""]

    while i < len(lines):
        raw = lines[i].rstrip()
        stripped = raw.strip()
        if not stripped:
            if out and out[-1] != "":
                out.append("")
            i += 1
            continue

        # Setext-заголовки: «Текст» + строка из === или ---
        nxt_line = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        if (len(stripped) <= 72 and re.match(r"^[=-]{3,}$", nxt_line.strip())
                and stripped and not RULE_ROW.match(stripped)):
            out += ["## " + stripped, ""]
            i += 2
            continue

        # декоративная линия (=== / ---) вне заголовка — горизонтальная черта
        if re.match(r"^[=-]{3,}$", stripped):
            if out and out[-1].strip():
                out.append("")
            out.append("---")
            out.append("")
            i += 1
            continue

        if preserve_lines:
            hm = HEADING.match(stripped)
            if hm and not re.match(r"^\d+\.\d", stripped):
                out.append("")
                out.append(f"## {hm.group(1)}. {hm.group(2).strip()}")
                out.append("")
                i += 1
                continue
            rows, j = fixed_width_table(lines, i)
            if rows:
                cols = len(rows[0])
                out.append("")
                out.append("| " + " | ".join(c.replace("|", "\\|") for c in rows[0]) + " |")
                out.append("|" + "|".join(["---"] * cols) + "|")
                for row in rows[1:]:
                    out.append("| " + " | ".join(c.replace("|", "\\|") for c in row) + " |")
                out.append("")
                i = j
                continue
            out.append(stripped)
            i += 1
            continue

        m = HEADING.match(stripped)
        # заголовок: короткая строка, и следующая строка либо пустая, либо
        # с отступом (тело пункта). «1.2. Предложение.» + продолжение с
        # нуля — это нумерованный абзац, а не заголовок.
        nxt = lines[i + 1].rstrip() if i + 1 < len(lines) else ""
        cont_at_zero = bool(nxt.strip()) and not nxt.startswith((" ", "\t"))
        top_level = conservative and m is not None and "." not in m.group(1)
        if ((not conservative or top_level) and m and len(stripped) <= 72
                and not stripped.endswith(".") and not cont_at_zero):
            depth = m.group(1).count(".") + 1
            out.append("")
            out.append("#" * min(depth + 1, 6) + " " + m.group(1) + ". " +
                       m.group(2).strip())
            out.append("")
            i += 1
            continue

        # таблица фиксированной ширины («---- ---- ----»)
        fw_rows, fw_next = fixed_width_table(lines, i)
        if fw_rows and len(fw_rows) >= 2:
            cols = len(fw_rows[0])
            out.append("")
            out.append("| " + " | ".join(c.replace("|", "\\|")
                                         for c in fw_rows[0]) + " |")
            out.append("|" + "|".join(["---"] * cols) + "|")
            for row in fw_rows[1:]:
                out.append("| " + " | ".join(c.replace("|", "\\|")
                                            for c in row) + " |")
            out.append("")
            i = fw_next
            continue

        # пункт-путь («pkg/vt  описание» / «cterm/ описание») -> список
        pm = (None if conservative else re.match(
            r"^([A-Za-z0-9_][A-Za-z0-9_./-]*/|[A-Za-z0-9_][A-Za-z0-9_.-]*\.go)\s+(\S.*)$",
            stripped))
        if pm:
            out.append(f"- `{pm.group(1).rstrip('/')}` — {pm.group(2).strip()}")
            i += 1
            continue

        # список с отступом
        m = re.match(r"^(\s*)([*+-])\s+(.*)$", raw)
        if m:
            out.append(" " * (len(m.group(1)) // 2) + "- " + m.group(3).strip())
            i += 1
            continue

        # строка таблицы или «дерево» (блок с колонками разной ширины)
        if (re.search(r"\s{2,}", stripped) or " | " in stripped) and not \
                stripped.startswith(("*", "- ")):
            rows, j = split_table(lines, i)
            has_rule = any(RULE_ROW.match(lines[k]) for k in range(i, j))
            if len(rows) >= 2 and (has_rule or not conservative):
                widths = {len(r) for r in rows}
                if len(widths) == 1:
                    cols = widths.pop()
                    out.append("")
                    out.append("| " + " | ".join(rows[0]) + " |")
                    out.append("|" + "|".join(["---"] * cols) + "|")
                    for r in rows[1:]:
                        out.append("| " + " | ".join(r) + " |")
                    out.append("")
                else:
                    # «дерево»/реестр с неровными колонками: блок кода,
                    # иначе таблица развалится на куски (см. playbook D).
                    out.append("")
                    out.append("```")
                    for raw_line in lines[i:j]:
                        out.append(raw_line.rstrip())
                    out.append("```")
                    out.append("")
                i = j
                continue

        if conservative and re.search(r"\s{2,}", stripped):
            # выровненный блок (без разделителя) — «дерево»/реестр: блок кода;
            # блок берём до пустой строки, вместе со строками-продолжениями
            block, j = [], i
            while j < len(lines) and lines[j].strip():
                block.append(lines[j].rstrip())
                j += 1
            aligned = sum(1 for b in block if re.search(r"\s{2,}", b.strip()))
            if aligned >= 2:
                out.append("```")
                out.extend(block)
                out.append("```")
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
    clean = []
    for line in out:
        if line == "" and clean and clean[-1] == "":
            continue
        clean.append(line)
    return "\n".join(clean) + "\n"


def layout_sensitive(text):
    """Похоже ли, что смысл документа в точной вёрстке (ASCII-схемы,
    выровненные колонки)? Тогда Markdown-конвертация вредна: абзацы
    схлопывают пробелы и рисунок рассыпается."""
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return False, 0.0
    art = 0
    for l in lines:
        s = l.rstrip()
        if re.search(r"(\S\s{2,}\S)", s) or re.search(r"[|+][-=]{1,}", s) \
                or len(s) - len(l.strip()) >= 8:
            art += 1
    share = art / len(lines)
    return share >= 0.3, round(share, 2)


def verify(src_text, md_text):
    """Конвертация не должна терять слова: норма — missing == 0.
    `extra` — слова, добавленные разметкой (разделители, заголовки
    таблиц), это не потеря, поэтому только информативно."""
    a, b = words(src_text), words(md_text)
    got = set(b)
    missing = [w for w in a if w not in got]
    extra = [w for w in b if w not in set(a)]
    return (not missing), len(missing), len(extra)


# RFC-стиль и внешние нормативные документы не конвертируются: это
# артефакт для реализаторов протокола, вёрстка и нумерация значимы
# (REGULATION §4.10, дефект 0002). Имена/каталоги — по соглашению проектов.
RFC_NOTES_DIR = re.compile(r"(^|/)doc/ai/rfc-notes/")
RFC_FILE = re.compile(r"(^|/)rfc[-_][^/]*$")
# Признаки документа, оформленного как дополнение/заметка к RFC:
# заголовок вида «... RFC 1928 ...», «дополнение к RFC», «НЕ RFC».
RFC_HEAD = re.compile(r"(?im)^.{0,70}\bRFC\s*\d{3,5}\b")
RFC_ADDON = re.compile(r"(?i)дополнени\w*\s+к\s+RFC")
RFC_NOT = re.compile(r"(?i)\bНЕ\s+RFC\b")


def looks_like_rfc(text):
    """Похож ли текст на документ RFC-стиля (дополнение/заметки к RFC)."""
    head = "\n".join(text.splitlines()[:6])
    return bool(RFC_HEAD.search(head) or RFC_ADDON.search(text)
                or RFC_NOT.search(text))


# Машинные реестры не конвертируются: файлы, которые ЧИТАЕТ КОД проекта
# (парсеры, гейты, тесты, CI) — инвентари элементов управления, чеки
# приёмки, храповики/baseline, статусы, машинные индексы (REGULATION
# §4.10, дефект 0007). Признаки содержания (безымянные, общие):
#   - табулированные записи: «ключ<TAB>значение» доминиров над строками;
#   - трубчатые записи с ID и статусным словарём: «C-01 | ... | ok | ...»
#     без markdown-разделителя (|---|), с одинаковым числом полей.
#Markdown-таблица всегда имеет разделительную строку и заголовок —
#она под признаки не подпадает (проверка на ложные срабатывания).
#Строки внутри code-ограждений (```) игнорируются: документ может
#цитировать реестр как пример — это не реестр (проверка на ложные
#срабатывания, дефект 0007).
MR_ID_PIPE = re.compile(r"^\s*[A-Za-z][A-Za-z0-9]*-\d+\s*\|")
MR_SEP = re.compile(r"^\s*\|?\s*:?-{3,}")
# Табуляция = разделитель полей «ключ<TAB>значение» (ключ без пробелов),
# а не отступ списка: табулированный отступ «\t* текст» признаком не
# считается (ложное срабатывание на журналах с табовым отступом).
MR_TAB = re.compile(r"^\s*[^\s\t]+\t\S")
MR_STATUS = {"ok", "drift", "removed", "pending", "open", "closed",
             "active", "idle", "working", "done", "waived"}


def looks_like_machine_registry(text):
    """Похож ли текст на машинный реестр, читаемый кодом.

    Табулированные записи «ключ<TAB>значение» (≥5 строк и ≥50 %
    непустых строк без учёта комментариев/заголовков и code-ограждений;
    табуляция-отступ признаком не считается) ИЛИ трубчатые записи с
    ID, статусным словарём и без markdown-разделителя (≥5 строк,
    одинаковое число полей). Обычные документы и Markdown-таблицы под
    признаки не попадают.
    """
    lines, fence = [], False
    for l in text.splitlines():
        stripped = l.lstrip()
        if stripped.startswith(("```", "~~~")):
            fence = not fence
            continue
        if not fence and l.strip():
            lines.append(l)
    if not lines:
        return False
    body = [l for l in lines
            if not l.lstrip().startswith(("#", "//", "/*", "*"))]
    if not body:
        return False
    # признак 1: табулированные записи «ключ<TAB>значение»
    tabs = sum(1 for l in body if MR_TAB.match(l))
    if tabs >= 5 and tabs * 2 >= len(body):
        return True
    # признак 2: трубчатые записи с ID и статусом
    pipes = [l for l in body if MR_ID_PIPE.match(l)]
    if len(pipes) < 5:
        return False
    counts = {len([f for f in l.split("|")]) for l in pipes}
    if len(counts) != 1:
        return False
    if any(MR_SEP.match(l) for l in body if "|" in l):
        return False  # markdown-разделитель: это таблица документа
    for l in pipes:
        fields = {f.strip().lower() for f in l.split("|")}
        if fields & MR_STATUS:
            return True
    return False


def migration_protected(path, text=None):
    """Причина, по которой файл нельзя конвертировать (или пустая строка).

    RFC-подобные документы (дополнения и заметки к RFC) защищены
    безусловно: это формат для реализаторов протокола, вёрстка и
    нумерация значимы, независимо от роли документа (норматив или
    артефакт). --force их не открывает (REGULATION §4.10, дефект 0002).

    Машинные реестры (файлы, читаемые кодом: парсеры/гейты/тесты/CI)
    защищены безусловно также: конвертация ломает парсеры и гейты
    проекта-потребителя (REGULATION §4.10, дефект 0007). --force не
    действует.
    """
    norm = path.replace(os.sep, "/")
    if RFC_NOTES_DIR.search(norm):
        return "doc/ai/rfc-notes — заметки/дополнения к RFC остаются TXT"
    if RFC_FILE.search(norm):
        return "файл RFC-стиля (rfc-*) остаётся TXT"
    if text is not None and looks_like_rfc(text):
        return "документ оформлен как дополнение/заметка к RFC — TXT"
    if text is not None and looks_like_machine_registry(text):
        return ("машинный реестр (читается кодом: парсеры/гейты/тесты) "
                "остаётся TXT")
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--in-place", action="store_true",
                    help="переименовать .txt → .md и записать (git mv делает playbook D)")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--preserve-lines", action="store_true",
                    help="не склеивать абзацы: каждая строка остаётся строкой "
                         "(документы, где строка = смысловая единица)")
    ap.add_argument("--force", action="store_true",
                    help="разрешить обработку исторических/архивных файлов")
    a = ap.parse_args()
    rc = 0
    for path in a.files:
        if not a.force and re.search(r"\bdoc/(history|legacy)/", path):
            print(f"skip: {path} — исторический документ не конвертируется "
                  f"(REGULATION §4.10; --force для осознанного обхода)",
                  file=sys.stderr)
            rc = 1
            continue
        src_text = open(path, encoding="utf-8", errors="replace").read()
        # RFC-подобные документы и машинные реестры защищены безусловно:
        # --force не действует.
        reason = migration_protected(path, src_text)
        if reason:
            print(f"skip: {path} — {reason} (REGULATION §4.10, "
                  f"безусловно; дефекты 0002/0007)", file=sys.stderr)
            rc = 1
            continue
        src = open(path, encoding="utf-8").read()
        md = convert(src, preserve_lines=a.preserve_lines)
        if a.verify:
            ok, miss, extra = verify(src, md)
            print(f"{'OK  ' if ok else 'WARN'} {path}: words_eq={ok} "
                  f"missing={miss} extra={extra}")
            rc |= 0 if ok else 1
            risky, share = layout_sensitive(src)
            if risky:
                print(f"WARN {path}: вёрстка значима ({share:.0%} строк "
                      f"выровнены) — не конвертировать: документ-схема "
                      f"остаётся TXT (playbook D §3)", file=sys.stderr)
        if a.in_place:
            dst = path[:-4] + ".md" if path.endswith(".txt") else path
            open(dst, "w", encoding="utf-8").write(md)
            print(f"written: {dst}")
        else:
            sys.stdout.write(md)
    return rc


if __name__ == "__main__":
    sys.exit(main())
