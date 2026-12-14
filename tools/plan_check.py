#!/usr/bin/env python3
"""Plan gate: DoR, waves, findings (research 0014). Applies to plans 0005+."""
import argparse
import os
import re
import sys

REQ_FIELDS = ("Владелец", "Решения B", "AC/тест-план", "Откат", "Доказательства")
WAVE_COLS = ("Волна", "Вход", "Шаги", "Выход", "Проверка", "Свежая сессия")
Q_RE = re.compile(r"\bQ-\d{3}\b")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def field(text, name):
    m = re.search(r"^\|\s*" + re.escape(name) + r"\s*\|\s*([^|]*?)\s*\|", text, re.M)
    return m.group(1).strip() if m else ""


def section(text, word):
    lines, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            on = word.lower() in line.lower()
            continue
        if on:
            lines.append(line)
    return lines


def table(lines):
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or set("".join(cells)) <= {"-", ":", " "}:
            continue
        if cells[0] in ("Поле", "Волна"):
            continue
        rows.append(cells)
    return rows


def queue_status(root):
    path = os.path.join(root, "doc/ai/quality/DECISION-QUEUE.tsv")
    out = {}
    if os.path.isfile(path):
        for line in read(path).splitlines():
            if not line or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) >= 6:
                out[p[0]] = p[5]
    return out


def check_plan(path, root):
    bad = []
    text = read(path)
    base = os.path.basename(path)
    for name in REQ_FIELDS:
        val = field(text, name)
        if not val or val.startswith("<"):
            bad.append(f"PLAN-01 {base}: empty {name}")
    decisions = field(text, "Решения B")
    if decisions.lower() not in ("нет", "—", "-", ""):
        q = queue_status(root)
        for qid in Q_RE.findall(decisions):
            if q.get(qid) != "CLOSED":
                bad.append(f"PLAN-02 {base}: {qid} not CLOSED")
    waves = table(section(text, "Волны"))
    if not waves:
        bad.append(f"PLAN-03 {base}: no waves table")
    for n, row in enumerate(waves, 1):
        if len(row) != len(WAVE_COLS):
            bad.append(f"PLAN-03 {base}: wave {n} has {len(row)} cols")
            continue
        if any(not c for c in row[:5]):
            bad.append(f"PLAN-03 {base}: wave {n} empty cell")
        if row[5].lower() not in ("да", "yes"):
            bad.append(f"PLAN-03 {base}: wave {n} not fresh")
    findings = os.path.join(os.path.dirname(path), base[:4] + ".findings.md")
    if not os.path.isfile(findings):
        bad.append(f"PLAN-04 {base}: no {os.path.basename(findings)}")
    else:
        ft = read(findings)
        if "## Факты" not in ft or "## Ссылки" not in ft:
            bad.append(f"PLAN-04 {os.path.basename(findings)}: no Факты/Ссылки")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--since", type=int, default=5,
                    help="check plans with NNNN >= since (default 5)")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    root = args.root
    plans = os.path.join(root, "doc/ai/plans")
    bad, checked = [], 0
    if os.path.isdir(plans):
        for name in sorted(os.listdir(plans)):
            m = re.match(r"^(\d{4})\.plan-.*\.md$", name)
            if not m or int(m.group(1)) < args.since:
                continue
            checked += 1
            bad.extend(check_plan(os.path.join(plans, name), root))
    for b in bad:
        print(b)
    print(f"plan-check: checked={checked}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
