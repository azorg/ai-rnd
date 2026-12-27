#!/usr/bin/env python3
"""Check applicability matrix doc/SPEC/NORM-MAP.tsv (SPEC-J).

Required columns:
  id source clause title status artifact evidence owner review reason

Allowed status: APPLIED, INFORMATIVE, NOT_APPLICABLE, DEPRECATED.
Every APPLIED row needs artifact and evidence.
Every NOT_APPLICABLE row needs reason.
Placeholders (<...>, TBD, заполнить) are rejected.

Usage:
  scripts/check-norm-map.py [--root DIR] [--file PATH] [--self-test]
"""
import argparse
import csv
import os
import sys
import tempfile

COLS = ("id", "source", "clause", "title", "status", "artifact",
        "evidence", "owner", "review", "reason")
STATUSES = {"APPLIED", "INFORMATIVE", "NOT_APPLICABLE", "DEPRECATED"}
BAD = ("<...>", "tbd", "заполнить", "todo")
SOURCES = {"GOST", "SSDF", "NIST-800-188"}


def check(path):
    errors = []
    with open(path, encoding="utf-8") as fh:
        lines = [ln for ln in fh if ln.strip() and not ln.startswith("#")]
    if not lines:
        return ["norm-map: empty file"]
    rows = list(csv.DictReader(lines, delimiter="\t"))
    if not rows:
        return ["norm-map: no rows"]
    if tuple(rows[0].keys()) != COLS:
        return [f"norm-map: header {list(rows[0].keys())} != {list(COLS)}"]
    seen = set()
    for n, row in enumerate(rows, 2):
        rid = (row.get("id") or "").strip()
        if not rid:
            errors.append(f"line {n}: empty id")
            continue
        if rid in seen:
            errors.append(f"line {n}: duplicate id {rid}")
        seen.add(rid)
        if (row.get("source") or "").strip() not in SOURCES:
            errors.append(f"line {n}: bad source")
        status = (row.get("status") or "").strip()
        if status not in STATUSES:
            errors.append(f"line {n}: bad status {status!r}")
        for col in ("title", "owner", "review"):
            if not (row.get(col) or "").strip():
                errors.append(f"line {n}: empty {col}")
        for col in ("title", "artifact", "evidence", "reason"):
            val = (row.get(col) or "").strip()
            if val.lower() in BAD:
                errors.append(f"line {n}: placeholder {col}")
        if status == "APPLIED":
            for col in ("artifact", "evidence"):
                val = (row.get(col) or "").strip()
                if not val or val in ("—", "-", "–"):
                    errors.append(f"line {n}: APPLIED needs {col}")
        if status == "NOT_APPLICABLE" and not (row.get("reason") or "").strip():
            errors.append(f"line {n}: NOT_APPLICABLE needs reason")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--file")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        ok = "id\tsource\tclause\ttitle\tstatus\tartifact\tevidence\towner\treview\treason\n"
        ok += ("N-01\tGOST\t5.9\tРевью\tAPPLIED\tchecklists/\tлог\treviewer\t2026-12-21\t\n")
        bad = ok.replace("\tAPPLIED\tchecklists/\tлог", "\tAPPLIED\t\tлог")
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "ok.tsv")
            p2 = os.path.join(tmp, "bad.tsv")
            open(p1, "w", encoding="utf-8").write(ok)
            open(p2, "w", encoding="utf-8").write(bad)
            if check(p1):
                print("norm-map self-test: FAIL valid sample")
                return 1
            if not check(p2):
                print("norm-map self-test: FAIL invalid accepted")
                return 1
        print("norm-map self-test: ok")
        return 0
    path = args.file or os.path.join(
        args.root, "doc/SPEC/NORM-MAP.tsv")
    if not os.path.isfile(path):
        if args.file:
            print(f"norm-map-check: FAIL (explicit file not found: {path})",
                  file=sys.stderr)
            return 2
        print("norm-map-check: SKIP (no doc/SPEC/NORM-MAP.tsv)")
        return 0
    errors = check(path)
    for e in errors:
        print(f"FAIL: {e}", file=sys.stderr)
    print(f"norm-map-check: {'FAIL' if errors else 'ok'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
