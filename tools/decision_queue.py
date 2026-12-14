#!/usr/bin/env python3
"""Decision queue: valid TSV and a leverage-ordered brief (research 0014)."""
import argparse
import os
import re
import sys

ID_RE = re.compile(r"^Q-\d{3}$")
COLS = ("id", "class", "question", "impact", "owner", "status", "due", "decision")
STATUS = {"OPEN", "CLOSED", "DEFERRED"}
IMPACT = {"P0", "P1", "P2"}


def rows(path):
    out = []
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            out.append((n, parts))
    return out


def check(path):
    bad, ids = [], set()
    for n, p in rows(path):
        if len(p) != len(COLS):
            bad.append(f"QUEUE-01 line {n}: {len(p)} cols, want {len(COLS)}")
            continue
        rec = dict(zip(COLS, p))
        if not ID_RE.match(rec["id"]):
            bad.append(f"QUEUE-02 line {n}: id {rec['id']!r}")
        if rec["id"] in ids:
            bad.append(f"QUEUE-02 duplicate id: {rec['id']}")
        ids.add(rec["id"])
        if rec["class"] not in ("A", "B", "C"):
            bad.append(f"QUEUE-02 line {n}: class {rec['class']!r}")
        if rec["status"] not in STATUS:
            bad.append(f"QUEUE-02 line {n}: status {rec['status']!r}")
        if rec["impact"] not in IMPACT:
            bad.append(f"QUEUE-02 line {n}: impact {rec['impact']!r}")
        if not rec["question"] or not rec["owner"]:
            bad.append(f"QUEUE-03 line {n}: empty question/owner")
        if rec["status"] == "CLOSED" and not rec["decision"]:
            bad.append(f"QUEUE-03 line {n}: CLOSED without decision")
        if rec["status"] != "CLOSED" and not rec["due"]:
            bad.append(f"QUEUE-03 line {n}: open/deferred without due")
    return bad


def brief(path):
    data = []
    for _, p in rows(path):
        if len(p) != len(COLS):
            continue
        rec = dict(zip(COLS, p))
        if rec["status"] == "OPEN" and rec["class"] == "B":
            data.append(rec)
    data.sort(key=lambda r: (r["impact"], r["due"], r["id"]))
    if not data:
        print("decisions: none")
        return 0
    for r in data:
        print(f"{r['id']} {r['impact']} due={r['due']} owner={r['owner']} {r['question']}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()
    path = os.path.join(args.root, "doc/ai/quality/DECISION-QUEUE.tsv")
    if args.brief:
        return brief(path)
    bad = check(path)
    for b in bad:
        print(b)
    print(f"decisions: checked={len(rows(path))}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
