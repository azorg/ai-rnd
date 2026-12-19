#!/usr/bin/env python3
"""S2-агрегат повторяемости research 0018 (эвристика по тегам/подсказкам).

  python3 tools/research/0018-errors/recurrence.py \
      --raw /path/raw-errors.tsv --open P1,P2,P3,P4 \
      --out doc/ai/research/artifacts/0018/recurrence.tsv

Считает вхождения классов по нормализованным тегам и class_hint.
Это индикатор для S2 (не точная ручная классификация): запись может
попадать в несколько классов. В git — только агрегаты.
"""
import argparse
import collections
import csv
import sys

TAG_CLASS = {
    "path": "C-01", "bounds": "C-02", "auth": "C-03", "crypto": "C-04",
    "ffi": "C-05", "race": "C-06", "escape": "C-07", "secrets": "C-08",
    "platform": "C-09", "build": "C-10", "failopen": "C-11",
    "resources": "C-12", "test": "T-01", "doc": "P-01",
}
CLASSES = [f"C-{i:02d}" for i in range(1, 13)] + ["F-01", "T-01", "P-01", "B-01"]
CAT = {"bug": "structured", "finding": "structured", "audit": "audit",
       "qa": "qa", "plan": "plan", "agent_log": "journal",
       "changelog": "journal", "quality": "other", "notes": "other",
       "debt": "other", "bugs_md": "other"}


def classes_of(r):
    out = {x.strip() for x in (r.get("class_auto") or "").split(",")
           if x.strip() in CLASSES}
    if out:
        return out
    for part in (r.get("class_hint") or "").split(","):
        part = part.strip()
        if part in CLASSES:
            out.add(part)
    for tag in (r.get("tags") or "").split(","):
        c = TAG_CLASS.get(tag.strip())
        if c:
            out.add(c)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--open", default="", help="метки открытых пилотов")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    opened = {x.strip() for x in args.open.split(",") if x.strip()}
    rows = list(csv.DictReader(open(args.raw, encoding="utf-8"), delimiter="\t"))
    counts = collections.Counter()
    for r in rows:
        scope = "open" if r["pilot"] in opened else "closed"
        cat = CAT.get(r["source_kind"], "other")
        for c in classes_of(r):
            counts[("all", "all", c)] += 1
            counts[(scope, "all", c)] += 1
            counts[("all", cat, c)] += 1
            counts[(scope, cat, c)] += 1
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("scope\tsource_cat\tclass_id\trecords\n")
        for scope in ("all", "open", "closed"):
            for cat in ("all", "structured", "audit", "qa", "plan",
                        "journal", "other"):
                for c in CLASSES:
                    n = counts.get((scope, cat, c), 0)
                    if n:
                        fh.write(f"{scope}\t{cat}\t{c}\t{n}\n")
    print(f"recurrence: rows={len(counts)}, classes={len(CLASSES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
