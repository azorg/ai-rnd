#!/usr/bin/env python3
"""Validate the eval task registry and cards.

Checks eval/TASKS.tsv columns, unique/known IDs/levels/status, existing
TASK.md/EVAL.md cards, required sections, and no orphan task cards.

Usage:
  python3 tools/eval_check.py --check --root <path>
Exit: 0 — clean/SKIP, 1 — findings, 2 — error.
"""
import argparse
import os
import re
import sys

COLS = ("id", "level", "domain", "stack", "title", "card", "eval",
        "status", "order")
LEVELS = {"S", "M", "L", "XL"}
STATUSES = {"draft", "ready", "blocked", "done"}
TASK_SECTIONS = ("## Идея", "## Политика владельца",
                 "## Критерии приёмки")
EVAL_SECTIONS = (r"^## .*(ровер|томатическ|оманд)",
                 r"^## .*ловушк")


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    reg = os.path.join(root, "eval", "TASKS.tsv")
    if not os.path.isfile(reg):
        print("eval-check: SKIP (no eval/TASKS.tsv)")
        return 0
    findings = []
    ids, orders = set(), set()
    rows = []
    for n, line in enumerate(read(reg).splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if n == 1 or cells[0] == "id":
            if tuple(cells[:len(COLS)]) != COLS:
                findings.append(f"EVAL-01 line {n}: bad header")
            continue
        if len(cells) < len(COLS):
            findings.append(f"EVAL-01 line {n}: expected {len(COLS)} columns")
            continue
        row = dict(zip(COLS, cells[:len(COLS)]))
        rows.append(row)
        tid = row["id"]
        if tid in ids:
            findings.append(f"EVAL-02 {tid}: duplicate id")
        ids.add(tid)
        if not (tid.startswith("T-") and tid[2:].isdigit()):
            findings.append(f"EVAL-02 {tid}: id must be T-NNN")
        if row["level"] not in LEVELS:
            findings.append(f"EVAL-03 {tid}: bad level {row['level']}")
        if row["status"] not in STATUSES:
            findings.append(f"EVAL-03 {tid}: bad status {row['status']}")
        if row["order"] in orders:
            findings.append(f"EVAL-04 {tid}: duplicate order")
        orders.add(row["order"])
        for key in ("card", "eval"):
            p = os.path.join(root, row[key])
            if not os.path.isfile(p) or os.path.getsize(p) == 0:
                findings.append(f"EVAL-05 {tid}: missing {row[key]}")
                continue
            text = read(p)
            if key == "card":
                for s in TASK_SECTIONS:
                    if s not in text:
                        findings.append(f"EVAL-06 {tid}: {row[key]} lacks {s}")
            else:
                for pat in EVAL_SECTIONS:
                    if not re.search(pat, text, re.M | re.I):
                        findings.append(
                            f"EVAL-06 {tid}: {row[key]} lacks {pat}")
    task_dir = os.path.join(root, "eval", "tasks")
    if os.path.isdir(task_dir):
        for name in sorted(os.listdir(task_dir)):
            d = os.path.join(task_dir, name)
            if not os.path.isdir(d):
                continue
            if not os.path.isfile(os.path.join(d, "TASK.md")):
                findings.append(f"EVAL-07 {name}: no TASK.md")
            if not any(r["card"].endswith(f"{name}/TASK.md") for r in rows):
                findings.append(f"EVAL-07 {name}: not in TASKS.tsv")
    playbook = os.path.join(root, "playbooks", "G-eval-effectiveness.md")
    if not os.path.isfile(playbook):
        findings.append("EVAL-08 playbook G-eval-effectiveness.md missing")
    gi = os.path.join(root, ".gitignore")
    if not os.path.isfile(gi) or "/tests/pilot/" not in read(gi):
        findings.append("EVAL-09 .gitignore must ignore /tests/pilot/")
    for rel in ("eval/NOTES.md", "templates/eval-note.md"):
        if not os.path.isfile(os.path.join(root, rel)):
            findings.append(f"EVAL-10 missing {rel}")
    for f in findings:
        print(f)
    print(f"eval-check: tasks={len(rows)}, findings={len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
