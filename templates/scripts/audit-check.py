#!/usr/bin/env python3
"""Гейт согласованности карточек аудита и доказательности закрытия.

Источник истины — реестр находок `doc/ai/audit/FINDINGS.tsv`; карточки
`doc/ai/audit/findings/<ID>.md` генерируются из него (`--generate`), а
руками правятся только вне блока `<!-- audit-card:auto:begin -->`.

Использование:
  scripts/audit-check.py [--check | --generate]
                         [--root PATH] [--registry FILE] [--cards DIR]
                         [--self-test]

Коды находок:
  AC-01 строка реестра: колонки, поле, дубль ID, неизвестный статус
  AC-02 карточка: нет карточки, лишняя карточка, пропуск номера
  AC-03 карточка: заголовок/файл/ID не совпадают со строкой реестра
  AC-04 карточка: статус не совпадает со строкой реестра
  AC-05 закрытая карточка с placeholder (`<...>`, `ГГГГ-ММ-ДД`, TODO)
  AC-06 закрытая строка без закрытого баг-отчёта с доказательством
  AC-07 закрытая карточка без даты независимой перепроверки
  AC-08 закрытый статус конфликтует с открытым (ЧАСТИЧНО и др.)

Выход: 0 — чисто/SKIP, 1 — находки, 2 — ошибка.
"""
import argparse
import datetime as dt
import os
import re
import shutil
import sys
import tempfile

COLS = ("ID", "Критичность", "Класс", "Заголовок", "Файл", "Статус",
        "Баг-отчёт")
ACTIVE = ("ОТКРЫТ", "В РАБОТЕ", "ТРЕБУЕТ_ПЕРЕПРОВЕРКИ")
CLOSED = ("ЗАКРЫТ", "ИСПРАВЛЕН", "ПРИНЯТ", "ОТКЛОНЁН", "ВНЕСЁН")
BLOCKED_WORDS = ("ЧАСТИЧНО", "ТРЕБУЕТ_ПЕРЕПРОВЕРКИ")
AUTO_BEGIN = "<!-- audit-card:auto:begin -->"
AUTO_END = "<!-- audit-card:auto:end -->"
PLACEHOLDER_RE = re.compile(
    r"<[^>]*>|ГГГГ-ММ-ДД|\bTODO\b|\bTBD\b|\bFIXME\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
ID_RE = re.compile(r"^[A-Z][A-Z0-9]{1,15}-(?:AUD|CHAIN|FP|NV)-\d{3,5}$")
DEFAULT_REGISTRY = os.path.join("doc", "ai", "audit", "FINDINGS.tsv")
DEFAULT_CARDS = os.path.join("doc", "ai", "audit", "findings")


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def read_registry(path):
    """Возвращает (rows, findings); rows — список dict с _line."""
    rows, findings = [], []
    if not os.path.isfile(path):
        return None, findings
    seen = set()
    seq = {}
    for no, line in enumerate(read_text(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in line.split("\t")]
        if no == 1 or parts[0].upper() == "ID":
            if tuple(parts[:len(COLS)]) != COLS:
                findings.append(("AC-01", f"{path}: шапка {COLS}"))
            continue
        if len(parts) != len(COLS):
            findings.append(("AC-01", f"{path}:{no}: колонок {len(parts)}"))
            continue
        row = dict(zip(COLS, parts))
        row["_line"] = no
        bad = [k for k in COLS if not row[k]
               or PLACEHOLDER_RE.search(row[k])]
        if bad:
            findings.append(("AC-01", f"{path}:{no}: пусто/placeholder: "
                                       + ", ".join(bad)))
        if not ID_RE.match(row["ID"]):
            findings.append(("AC-01", f"{path}:{no}: ID {row['ID']}"))
        if row["ID"] in seen:
            findings.append(("AC-01", f"{path}:{no}: дубль ID {row['ID']}"))
        seen.add(row["ID"])
        status = row["Статус"].upper()
        if status not in ACTIVE + CLOSED:
            findings.append(("AC-01", f"{path}:{no}: статус {row['Статус']}"))
        if status in CLOSED and any(w in status for w in BLOCKED_WORDS):
            findings.append(("AC-08", f"{path}:{no}: {row['Статус']}"))
        m = re.search(r"(\d{3,5})$", row["ID"])
        if m:
            pref = row["ID"][:m.start()].rstrip("-")
            seq.setdefault(pref, []).append(int(m.group(1)))
        rows.append(row)
    return rows, findings


def check_sequence(rows):
    findings = []
    seq = {}
    for row in rows:
        m = re.search(r"(\d{3,5})$", row["ID"])
        if m:
            pref = row["ID"][:m.start()].rstrip("-")
            seq.setdefault(pref, []).append(int(m.group(1)))
    for pref, nums in sorted(seq.items()):
        want = set(range(1, max(nums) + 1))
        for missing in sorted(want - set(nums)):
            findings.append(("AC-02", f"{pref}: пропуск {missing:03d}"))
    return findings


def parse_card(text):
    fields = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) == 2 and parts[0] in COLS:
            fields[parts[0]] = parts[1]
    return fields


def card_body(text):
    """Текст карточки вне автоматического блока."""
    start = text.find(AUTO_BEGIN)
    end = text.find(AUTO_END)
    if start == -1 or end == -1 or end < start:
        return text
    return text[:start] + text[end + len(AUTO_END):]


def recheck_ok(text):
    blocks = re.split(r"^## ", text, flags=re.M)
    for block in blocks:
        if not block.lower().startswith("перепроверка"):
            continue
        body = "\n".join(block.splitlines()[1:])
        if DATE_RE.search(body) and not PLACEHOLDER_RE.search(body):
            return True
    return False


def bug_closed(root, bug_ref):
    if not bug_ref or bug_ref.upper() in ("НЕТ", "—", "-", "N/A"):
        return False, "no bug reference"
    bugs_dir = os.path.join(root, "doc", "ai", "bugs")
    if not os.path.isdir(bugs_dir):
        return False, "no doc/ai/bugs"
    m = re.match(r"BUG-(\d{4})", bug_ref.upper())
    if not m:
        return False, f"bad bug reference {bug_ref}"
    for name in sorted(os.listdir(bugs_dir)):
        if not name.startswith(m.group(1) + ".") or not name.endswith(".md"):
            continue
        text = read_text(os.path.join(bugs_dir, name))
        head = "\n".join(text.splitlines()[:28])
        sm = re.search(r"\|\s*Статус\s*\|\s*([^|]+)\|", head)
        status = sm.group(1).strip().upper() if sm else ""
        if not status.startswith(("ИСПРАВЛЕН", "ЗАКРЫТ")):
            return False, f"{bug_ref}: статус {status or 'нет'}"
        close = re.search(r"\|\s*Закрытие\s*\|\s*([^|]+)\|", head)
        proof = close.group(1) if close else ""
        has_proof = (DATE_RE.search(proof)
                     and re.search(r"[0-9a-f]{7,40}|make |test|тест|"
                                   r"проверк|коммит|commit", proof, re.I))
        if not has_proof:
            return False, f"{bug_ref}: закрытие без доказательства"
        return True, ""
    return False, f"{bug_ref}: баг-отчёт не найден"


def check(root, registry=None, cards=None):
    registry = registry or os.path.join(root, DEFAULT_REGISTRY)
    cards = cards or os.path.join(root, DEFAULT_CARDS)
    rows, findings = read_registry(registry)
    if rows is None:
        print("audit-check: SKIP (no FINDINGS.tsv)")
        return 0
    findings.extend(check_sequence(rows))
    by_id = {r["ID"]: r for r in rows}
    on_disk = {}
    if os.path.isdir(cards):
        for name in sorted(os.listdir(cards)):
            if name.endswith(".md"):
                on_disk[name[:-3]] = os.path.join(cards, name)
    for row in rows:
        fid = row["ID"]
        path = on_disk.get(fid)
        if path is None:
            findings.append(("AC-02", f"{fid}: нет карточки"))
            continue
        text = read_text(path)
        fields = parse_card(text)
        for key in ("ID", "Заголовок", "Файл"):
            if fields.get(key) != row[key]:
                findings.append(
                    ("AC-03", f"{fid}: {key} карточки != реестра"))
        if fields.get("Статус") != row["Статус"]:
            findings.append(("AC-04", f"{fid}: статус карточки != реестра"))
        if row["Статус"].upper() in CLOSED:
            if PLACEHOLDER_RE.search(card_body(text)):
                findings.append(("AC-05", f"{fid}: placeholder в закрытой"))
            ok, why = bug_closed(root, row["Баг-отчёт"])
            if not ok:
                findings.append(("AC-06", f"{fid}: {why}"))
            if not recheck_ok(text):
                findings.append(("AC-07", f"{fid}: нет перепроверки"))
    for fid in sorted(set(on_disk) - set(by_id)):
        findings.append(("AC-02", f"{fid}: карточка без строки реестра"))
    for code, msg in findings:
        print(f"{code} {msg}")
    print(f"audit-check: findings={len(findings)}, rows={len(rows)}")
    return int(bool(findings))


def auto_block(row):
    lines = [AUTO_BEGIN, "| Поле | Значение |", "|---|---|"]
    lines += [f"| {col} | {row[col]} |" for col in COLS]
    lines.append(AUTO_END)
    return "\n".join(lines)


def render(row, old=None):
    """Карточка из строки реестра; ручной текст вне блока сохраняется."""
    block = auto_block(row)
    if old is None:
        return (f"# Finding {row['ID']}: {row['Заголовок']}\n\n"
                f"{block}\n\n## Описание\n\n<симптом и граница>\n\n"
                f"## Перепроверка\n\n<дата, кто, команда/артефакт>\n")
    start, end = old.find(AUTO_BEGIN), old.find(AUTO_END)
    if start != -1 and end != -1 and end > start:
        return old[:start] + block + old[end + len(AUTO_END):]
    return old.rstrip() + "\n\n" + block + "\n"


def generate(root, registry=None, cards=None):
    registry = registry or os.path.join(root, DEFAULT_REGISTRY)
    cards = cards or os.path.join(root, DEFAULT_CARDS)
    rows, findings = read_registry(registry)
    if rows is None:
        print("audit-check: SKIP (no FINDINGS.tsv)")
        return 0
    os.makedirs(cards, exist_ok=True)
    changed = 0
    for row in rows:
        path = os.path.join(cards, row["ID"] + ".md")
        old = read_text(path) if os.path.isfile(path) else None
        new = render(row, old)
        if new != old:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new)
            changed += 1
            print(f"generate: {row['ID']} ({'updated' if old else 'new'})")
    print(f"audit-check: generated={changed}, rows={len(rows)}")
    return 0 if not findings else 1


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def self_test():
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        reg = os.path.join(tmp, DEFAULT_REGISTRY)
        cards = os.path.join(tmp, DEFAULT_CARDS)
        bugs = os.path.join(tmp, "doc", "ai", "bugs")
        os.makedirs(bugs, exist_ok=True)
        write(os.path.join(bugs, "0001.x.md"),
              "# BUG-0001: x\n\n| Поле | Значение |\n|---|---|\n"
              "| Дата | 2026-12-30 |\n| Статус | ИСПРАВЛЕН |\n"
              "| Закрытие | 2026-12-30, make check PASS |\n")
        header = "\t".join(COLS) + "\n"
        row = ("PROJ-AUD-001\tP1\tC-01\tЗаголовок\tpkg/a.go:1\t"
               "ОТКРЫТ\tBUG-0001\n")
        write(reg, header + row)
        if generate(tmp) != 0 or check(tmp) != 0:
            print("audit-check self-test: FAIL generate/check"); ok = False
        # идемпотентность и сохранение ручного текста
        card = os.path.join(cards, "PROJ-AUD-001.md")
        with open(card, "a", encoding="utf-8") as fh:
            fh.write("\nРучной фрагмент.\n")
        before = read_text(card)
        generate(tmp)
        if read_text(card) != before:
            print("audit-check self-test: FAIL idempotent"); ok = False
        # закрытие без перепроверки, баг-отчёта и с placeholder
        write(reg, header + row.replace("ОТКРЫТ", "ЗАКРЫТ"))
        generate(tmp)
        if check(tmp) == 0:
            print("audit-check self-test: FAIL closed accepted"); ok = False
        # подмена заголовка/статуса и дубль
        write(reg, header + row + row)
        if check(tmp) == 0:
            print("audit-check self-test: FAIL duplicate accepted"); ok = False
        # пропуск номера
        row2 = row.replace("001", "003")
        write(reg, header + row2)
        generate(tmp)
        # remove old card to avoid orphan, check gap
        os.remove(card)
        if check(tmp) == 0:
            print("audit-check self-test: FAIL gap accepted"); ok = False
        # закрытая карточка: баг закрыт, перепроверка с датой, без placeholder
        def clean_cards():
            for n in os.listdir(cards):
                os.remove(os.path.join(cards, n))

        clean_cards()
        row_closed = row.replace("ОТКРЫТ", "ЗАКРЫТ")
        write(reg, header + row_closed)
        generate(tmp)
        text = read_text(card)
        text = text.replace("<дата, кто, команда/артефакт>",
                            "2026-12-30, QA, make check PASS")
        text = text.replace("<симптом и граница>", "Симптом.")
        write(card, text)
        if check(tmp) != 0:
            print("audit-check self-test: FAIL closed ok rejected"); ok = False
        # подмена заголовка в карточке
        write(card, text.replace("| Заголовок | Заголовок |",
                                 "| Заголовок | Другой |"))
        if check(tmp) == 0:
            print("audit-check self-test: FAIL title accepted"); ok = False
        write(card, text)
        # несоответствие статуса карточки реестру
        write(reg, header + row)
        if check(tmp) == 0:
            print("audit-check self-test: FAIL status accepted"); ok = False
        # закрытая строка без закрытого баг-отчёта
        write(os.path.join(bugs, "0001.x.md"),
              "# BUG-0001: x\n\n| Поле | Значение |\n|---|---|\n"
              "| Дата | 2026-12-30 |\n| Статус | ОТКРЫТ |\n")
        write(reg, header + row_closed)
        if check(tmp) == 0:
            print("audit-check self-test: FAIL open bug accepted"); ok = False
    print("audit-check self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit cards consistency gate")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--root", default=".")
    ap.add_argument("--registry", default="")
    ap.add_argument("--cards", default="")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    reg = args.registry or None
    cards = args.cards or None
    if args.generate:
        return generate(args.root, reg, cards)
    return check(args.root, reg, cards)


if __name__ == "__main__":
    sys.exit(main())
