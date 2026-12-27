#!/usr/bin/env python3
"""Гейт управления техническим долгом (REGULATION §5.7).

Записи долга — отдельные файлы `doc/ai/debt/NNNN.<тема>.md` (4 цифры,
сквозная нумерация каталога, как у остальных документов `doc/ai`).
Реестр `doc/ai/debt/TECH-DEBT.md` — индекс и сводка; сводка и таблица
индекса генерируются этим инструментом между маркерами
`<!-- DEBT-SUMMARY:BEGIN -->` / `<!-- DEBT-SUMMARY:END -->` и
`<!-- DEBT-INDEX:BEGIN -->` / `<!-- DEBT-INDEX:END -->` и руками не
правятся; расхождение — находка `DB-03`.

Использование:
  python3 tools/debt_check.py [--check] [--update] [--brief] [--root PATH]
                              [--today YYYY-MM-DD]

  --check   проверить формат файлов, поля, статусы, сводку/индекс и
            красные флаги (default)
  --update  перегенерировать сводку и индекс в реестре
  --brief   одна строка для справки первой реплики (код 0)
  --today   дата для проверки сроков (по умолчанию текущая UTC)

Коды находок:
  DB-01 структура записи (имя файла/заголовок/дубли ID/неизвестный формат,
        в т.ч. legacy-записи `### TD-NNN` в реестре)
  DB-02 поле или статус (нет обязательного поля, недопустимый статус/дата)
  DB-03 сводка или индекс не совпадают с записями
  DB-04 красный флаг долга (блокер, > 3 активных, > 30 дней без движения,
        просрочен пересмотр)
  DB-05 нет реестра/каталога/маркеров сводки или индекса

Выход: 0 — чисто, 1 — находки (включая красный флаг), 2 — ошибка.
"""
import argparse
import datetime as dt
import os
import re
import sys

STATUSES_ACTIVE = ("ОТКРЫТ", "В РАБОТЕ", "ЗАБЛОКИРОВАН")
STATUSES_INACTIVE = ("ПРИНЯТ", "ПЕРЕДАНО", "ЗАКРЫТ", "ОТМЕНЁН")
STATUSES = STATUSES_ACTIVE + STATUSES_INACTIVE
PRIORITIES = ("P1", "P2", "P3", "P4")
MAX_ACTIVE = 3
MAX_IDLE_DAYS = 30

BEGIN = "<!-- DEBT-SUMMARY:BEGIN -->"
END = "<!-- DEBT-SUMMARY:END -->"
INDEX_BEGIN = "<!-- DEBT-INDEX:BEGIN -->"
INDEX_END = "<!-- DEBT-INDEX:END -->"
SKIP_FILES = ("README.md", "TECH-DEBT.md")

REG_REL = os.path.join("doc", "ai", "debt", "TECH-DEBT.md")
DEBT_DIR_REL = os.path.join("doc", "ai", "debt")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"^TD-(\d{3,})$")
RECORD_RE = re.compile(r"^(\d{4})\.([a-z0-9][a-z0-9._-]*)\.md$")
TITLE_RE = re.compile(r"^#\s+ТЕХНИЧЕСКИЙ ДОЛГ\s+(TD-\d{3,})(?:\s*:.*)?$")
STATUS_RE = re.compile(
    r"^(" + "|".join(sorted(STATUSES, key=len, reverse=True)) +
    r")\s+(\d{4}-\d{2}-\d{2})$"
)
FIELD_RE = re.compile(r"^-\s*([^:]+?):\s*(.*)$")

COMMON_FIELDS = ("Приоритет", "Статус", "Тема", "Пакеты", "Источник")
REQUIRED = {
    "ОТКРЫТ": ("Симптом/место", "Риск", "Решение/объём", "Пересмотр", "Обновлено"),
    "В РАБОТЕ": ("План/баг", "Пересмотр", "Обновлено"),
    "ЗАБЛОКИРОВАН": ("Условие/блокер", "Владелец", "Пересмотр", "Обновлено"),
    "ПРИНЯТ": ("Решение", "Пересмотр"),
    "ПЕРЕДАНО": ("Куда", "Подтверждение"),
    "ЗАКРЫТ": ("Доказательство",),
    "ОТМЕНЁН": ("Решение",),
}


def parse_date(value):
    if not DATE_RE.match(value or ""):
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def parse_record_fields(lines):
    fields = {}
    extra = []
    last = None
    for line in lines:
        m = FIELD_RE.match(line.rstrip())
        if m:
            key = m.group(1).strip()
            val = m.group(2).strip()
            if key in fields:
                extra.append(f"duplicate field {key}")
            fields[key] = val
            last = key
        elif line.strip() and line[:1] in (" ", "\t") and last:
            # Продолжение значения поля (перенос длинной строки).
            fields[last] = (fields[last] + " " + line.strip()).strip()
        elif line.strip() and not line.lstrip().startswith((" ", "\t")):
            extra.append(f"unstructured line: {line.strip()[:60]}")
    return fields, extra


def read_registry(root):
    path = os.path.join(root, REG_REL)
    if not os.path.isfile(path):
        return None, None
    text = open(path, encoding="utf-8").read()
    return path, text


def scan_records(root):
    """Читает отдельные файлы записей doc/ai/debt/NNNN.<тема>.md."""
    findings = []
    entries = []
    debt_dir = os.path.join(root, DEBT_DIR_REL)
    if not os.path.isdir(debt_dir):
        return entries, [("DB-05", f"no debt directory {DEBT_DIR_REL}")]
    seen = set()
    for name in sorted(os.listdir(debt_dir)):
        path = os.path.join(debt_dir, name)
        if not os.path.isfile(path) or not name.endswith(".md"):
            continue
        if name in SKIP_FILES:
            continue
        m = RECORD_RE.match(name)
        if not m:
            findings.append(
                ("DB-01", f"{name}: file name must be NNNN.<slug>.md"))
            continue
        num, _slug = m.groups()
        text = open(path, encoding="utf-8").read()
        if num == "0000" and "<!-- debt:template -->" in text:
            # Явно помеченная заготовка шаблона — не запись долга.
            continue
        lines = text.splitlines()
        first = next((i for i, line in enumerate(lines) if line.strip()), None)
        title = lines[first] if first is not None else ""
        tm = TITLE_RE.match(title)
        if not tm:
            findings.append((
                "DB-01",
                f"{name}: missing heading '# ТЕХНИЧЕСКИЙ ДОЛГ TD-NNN'"))
            continue
        tid = tm.group(1)
        n = ID_RE.match(tid).group(1)
        expected = f"{int(n):04d}"
        if num != expected:
            findings.append((
                "DB-01",
                f"{name}: file prefix {num} != {tid} (expect {expected})"))
        if tid in seen:
            findings.append(("DB-01", f"{tid}: duplicate id"))
        seen.add(tid)
        fields, extra = parse_record_fields(lines[first + 1:])
        for err in extra:
            findings.append(("DB-01", f"{tid} ({name}): {err}"))
        entries.append({"id": tid, "file": name, "fields": fields})
    return entries, findings


def parse_legacy_entries(text):
    """Разбирает монолитный реестр (legacy `### TD-NNN`) для brief."""
    entries = []
    current = None
    for line in text.splitlines():
        m = re.match(r"^###\s+(TD-\d{3,})\s*$", line)
        if m:
            current = {"id": m.group(1), "file": "TECH-DEBT.md", "lines": []}
            entries.append(current)
            continue
        if line.startswith("## "):
            current = None
            continue
        if current is not None:
            current["lines"].append(line)
    out = []
    for entry in entries:
        fields, _extra = parse_record_fields(entry["lines"])
        out.append({"id": entry["id"], "file": entry["file"], "fields": fields})
    return out


def validate_entry(entry, today):
    tid, fields = entry["id"], entry["fields"]
    bad = []
    if fields.get("Приоритет") not in PRIORITIES:
        bad.append((tid, "Приоритет", fields.get("Приоритет", "")))
    status_val = fields.get("Статус", "")
    m = STATUS_RE.match(status_val)
    status = m.group(1) if m else ""
    status_date = parse_date(m.group(2)) if m else None
    if not m or status_date is None:
        bad.append((tid, "Статус", status_val or "empty"))
    for name in COMMON_FIELDS + REQUIRED.get(status, ()):
        val = fields.get(name, "").strip()
        if not val or val.startswith("<") or val in ("—", "-"):
            bad.append((tid, name, "empty" if not val else val))
    for name in ("Пересмотр", "Обновлено"):
        if name in REQUIRED.get(status, ()) and fields.get(name):
            if parse_date(fields[name]) is None:
                bad.append((tid, name, f"not a date: {fields[name]}"))
    if status == "ПЕРЕДАНО":
        ack = fields.get("Подтверждение", "")
        if not re.search(r"@\d{4}-\d{2}-\d{2}\b", ack):
            bad.append((tid, "Подтверждение", "must contain @YYYY-MM-DD"))
    entry["status"] = status
    entry["status_date"] = status_date
    return bad


def compute_summary(entries, today):
    counts = {s: 0 for s in STATUSES}
    active = []
    red = []
    for entry in entries:
        status = entry.get("status", "")
        if status in counts:
            counts[status] += 1
        if status not in STATUSES_ACTIVE:
            continue
        active.append(entry)
        f = entry["fields"]
        if status == "ЗАБЛОКИРОВАН":
            red.append(f"{entry['id']} заблокирован")
        upd = parse_date(f.get("Обновлено", ""))
        if upd and (today - upd).days > MAX_IDLE_DAYS:
            red.append(
                f"{entry['id']} без движения {(today - upd).days} дней")
        rev = parse_date(f.get("Пересмотр", ""))
        if rev and rev < today:
            red.append(f"{entry['id']} просрочен пересмотр {f.get('Пересмотр')}")
    if len(active) > MAX_ACTIVE:
        red.append(f"активный долг {len(active)} > {MAX_ACTIVE}")
    active.sort(key=lambda e: (
        PRIORITIES.index(e["fields"]["Приоритет"])
        if e["fields"].get("Приоритет") in PRIORITIES else 99,
        e["id"]))
    queue = ", ".join(e["id"] for e in active) if active else "нет"
    inactive_total = sum(counts[s] for s in STATUSES_INACTIVE)
    active_total = sum(counts[s] for s in STATUSES_ACTIVE)
    lines = [
        f"Активный долг: {active_total} (ОТКРЫТ {counts['ОТКРЫТ']}, "
        f"В РАБОТЕ {counts['В РАБОТЕ']}, ЗАБЛОКИРОВАН {counts['ЗАБЛОКИРОВАН']})",
        f"Не активный: {inactive_total} (ПРИНЯТ {counts['ПРИНЯТ']}, "
        f"ПЕРЕДАНО {counts['ПЕРЕДАНО']}, ЗАКРЫТ {counts['ЗАКРЫТ']}, "
        f"ОТМЕНЁН {counts['ОТМЕНЁН']})",
        f"Очередь возврата (FIFO): {queue}",
        "Красный флаг: " + ("ДА — " + "; ".join(red) if red else "НЕТ"),
    ]
    return "\n".join(lines), active, red


def compute_index(entries):
    if not entries:
        return "Записей нет."
    rows = ["| ID | Файл | Приоритет | Статус |", "|---|---|---|---|"]
    for entry in sorted(entries, key=lambda e: int(ID_RE.match(e["id"]).group(1))):
        f = entry["fields"]
        status = f.get("Статус", "").replace("|", "/")
        priority = f.get("Приоритет", "").replace("|", "/")
        rows.append(
            f"| `{entry['id']}` | [{entry['file'][:4]}]({entry['file']}) | "
            f"{priority} | {status} |")
    return "\n".join(rows)


def extract_block(text, begin, end):
    if begin not in text or end not in text:
        return None
    part = text.split(begin, 1)[1]
    if end not in part:
        return None
    return part.split(end, 1)[0].strip("\n")


def replace_block(text, begin, end, body, before_pattern=None):
    if begin in text and end in text:
        before = text.split(begin, 1)[0]
        after = text.split(end, 1)[1]
        return f"{before}{begin}\n{body}\n{end}{after}"
    block = f"{begin}\n{body}\n{end}\n"
    if before_pattern:
        m = re.search(before_pattern, text, re.M)
        if m:
            prefix = text[:m.start()]
            if prefix and not prefix.endswith("\n\n"):
                prefix = prefix.rstrip("\n") + "\n\n"
            return prefix + block + "\n" + text[m.start():]
    return text.rstrip("\n") + "\n\n" + block


def check(root, today, update=False):
    path, text = read_registry(root)
    if path is None:
        return ["DB-05: no registry doc/ai/debt/TECH-DEBT.md"], []
    entries, findings = scan_records(root)
    # Старый монолитный формат записей в реестре запрещён.
    if not entries and re.search(r"(?m)^###\s+TD-\d{3,}\s*$", text):
        findings.append((
            "DB-01",
            "legacy registry entries: use doc/ai/debt/NNNN.<slug>.md files"))
    for entry in entries:
        for tid, field, why in validate_entry(entry, today):
            findings.append(("DB-02", f"{tid}: {field}: {why}"))
    summary, active, red = compute_summary(entries, today)
    index = compute_index(entries)
    has_summary = extract_block(text, BEGIN, END) is not None
    has_index = extract_block(text, INDEX_BEGIN, INDEX_END) is not None
    if not has_summary:
        if not update:
            findings.append(("DB-05", "summary markers missing"))
    elif extract_block(text, BEGIN, END) != summary:
        if not update:
            findings.append((
                "DB-03", "summary is stale; run debt_check.py --update"))
    if not has_index:
        if not update:
            findings.append(("DB-05", "index markers missing"))
    elif extract_block(text, INDEX_BEGIN, INDEX_END) != index:
        if not update:
            findings.append((
                "DB-03", "registry index is stale; run debt_check.py --update"))
    hard = [f for f in findings if f[0] in ("DB-01", "DB-02")]
    if update and not hard:
        new_text = replace_block(
            text, BEGIN, END, summary, before_pattern=r"(?m)^##\s+")
        new_text = replace_block(
            new_text, INDEX_BEGIN, INDEX_END, index,
            before_pattern=r"(?m)^##\s+Журнал")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new_text)
    for msg in red:
        findings.append(("DB-04", f"RED FLAG: {msg}"))
    return [f"{code}: {msg}" for code, msg in findings], active


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tech debt registry gate")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--root", default=".")
    ap.add_argument("--today", default="")
    args = ap.parse_args(argv)
    today = parse_date(args.today) if args.today else dt.datetime.now(
        dt.timezone.utc).date()
    if today is None:
        print("debt_check: bad --today (YYYY-MM-DD)", file=sys.stderr)
        return 2
    if args.brief:
        path, text = read_registry(args.root)
        if path is None:
            print("долг: нет реестра | красный флаг: НЕТ")
            return 0
        entries, _ = scan_records(args.root)
        if not entries:
            entries = parse_legacy_entries(text)
        for entry in entries:
            validate_entry(entry, today)
        summary, active, red = compute_summary(entries, today)
        ids = " [" + " ".join(e["id"] for e in active) + "]" if active else ""
        flag = "ДА" if red else "НЕТ"
        print(f"долг: {len(active)}{ids} | красный флаг: {flag}")
        return 0
    findings, active = check(args.root, today, update=args.update)
    if args.update:
        findings = [f for f in findings if not f.startswith("DB-03:")]
    for f in findings:
        print(f)
    print(f"debt-check: active={len(active)}, findings={len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
