#!/usr/bin/env python3
"""Гейт управления техническим долгом (REGULATION §5.7).

Реестр — единственный источник состояния долга:
`doc/ai/debt/TECH-DEBT.md`. Сводка в файле генерируется этим инструментом
между маркерами `<!-- DEBT-SUMMARY:BEGIN -->` / `<!-- DEBT-SUMMARY:END -->`
и руками не правится; расхождение — находка `DB-03`.

Использование:
  python3 tools/debt_check.py [--check] [--update] [--brief] [--root PATH]
                              [--today YYYY-MM-DD]

  --check   проверить формат, поля, статусы, сводку и красные флаги (default)
  --update  перегенерировать сводку между маркерами
  --brief   одна строка для справки первой реплики (код 0)
  --today   дата для проверки сроков (по умолчанию текущая UTC)

Коды находок:
  DB-01 структура записи (нет заголовка/дубли ID/неизвестный формат)
  DB-02 поле или статус (нет обязательного поля, недопустимый статус/дата)
  DB-03 сводка не совпадает с реестром
  DB-04 красный флаг долга (блокер, > 3 активных, > 30 дней без движения,
        просрочен пересмотр)
  DB-05 нет реестра/маркеров сводки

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

REG_REL = os.path.join("doc", "ai", "debt", "TECH-DEBT.md")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"^TD-\d{3,}$")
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


def parse_entries(text):
    """Разбирает записи ### TD-NNN. Возвращает (entries, findings)."""
    findings = []
    entries = []
    current = None
    for line in text.splitlines():
        m = re.match(r"^###\s+(TD-\d{3,})\s*$", line)
        if m:
            if current is not None:
                entries.append(current)
            current = {"id": m.group(1), "lines": []}
            continue
        if line.startswith("## "):
            if current is not None:
                entries.append(current)
                current = None
            continue
        if current is not None:
            current["lines"].append(line)
    if current is not None:
        entries.append(current)

    seen = set()
    out = []
    for rec in entries:
        tid = rec["id"]
        if tid in seen:
            findings.append(("DB-01", f"{tid}: duplicate id"))
        seen.add(tid)
        fields, extra = parse_record_fields(rec["lines"])
        for err in extra:
            findings.append(("DB-01", f"{tid}: {err}"))
        out.append({"id": tid, "fields": fields})
    # Старый построчный формат (TD-NNN. ...) без ### запрещён.
    body = text
    if BEGIN in body:
        body = body.split(BEGIN, 1)[1]
    if END in body:
        body = body.split(END, 1)[1]
    if not entries and re.search(r"(?m)^TD-\d{3}\.", body):
        findings.append(("DB-01", "legacy format: use '### TD-NNN' blocks"))
    return out, findings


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


def extract_summary(text):
    if BEGIN not in text or END not in text:
        return None
    part = text.split(BEGIN, 1)[1]
    if END not in part:
        return None
    return part.split(END, 1)[0].strip("\n")


def replace_summary(text, summary):
    if BEGIN not in text or END not in text:
        # Вставляем блок сводки после шапки (перед первым ## Реестр).
        block = f"{BEGIN}\n{summary}\n{END}\n\n"
        m = re.search(r"(?m)^##\s+", text)
        if m:
            return text[:m.start()] + block + text[m.start():]
        return text.rstrip("\n") + "\n\n" + block
    before = text.split(BEGIN, 1)[0]
    after = text.split(END, 1)[1]
    return f"{before}{BEGIN}\n{summary}\n{END}{after}"


def check(root, today, update=False):
    path, text = read_registry(root)
    if path is None:
        return ["DB-05: no registry doc/ai/debt/TECH-DEBT.md"], []
    entries, findings = parse_entries(text)
    for entry in entries:
        for tid, field, why in validate_entry(entry, today):
            findings.append(("DB-02", f"{tid}: {field}: {why}"))
    if not entries:
        findings.append(("DB-01", "no '### TD-NNN' entries"))
    summary, active, red = compute_summary(entries, today)
    if BEGIN not in text or END not in text:
        findings.append(("DB-05", "summary markers missing"))
    elif extract_summary(text) != summary:
        findings.append(("DB-03", "summary is stale; run debt_check.py --update"))
    if update:
        new_text = replace_summary(text, summary)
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
        entries, _ = parse_entries(text)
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
