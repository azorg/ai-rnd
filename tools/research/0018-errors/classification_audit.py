#!/usr/bin/env python3
"""S2-verify: контрольный проход классификации research 0018.

  python3 tools/research/0018-errors/classification_audit.py \
      --raw doc/ai/research/artifacts/0018/raw-errors.tsv \
      --classes doc/ai/research/artifacts/0018/classes.tsv \
      --out doc/ai/research/artifacts/0018/classification-audit.tsv

Проверяет: у каждой записи сырья есть явный класс (C-01..C-12, CWE из
classes.tsv, теги) или она помечается unclassified и требует ручного
разбора/нового класса. Повторять проход до unclassified=0 (кроме явно
вынесенных «на анализ» с ID).
"""
import argparse
import collections
import csv
import re
import sys

TAG = {
    "path": "C-01", "bounds": "C-02", "auth": "C-03", "crypto": "C-04",
    "ffi": "C-05", "race": "C-06", "escape": "C-07", "secrets": "C-08",
    "platform": "C-09", "build": "C-10", "failopen": "C-11",
    "resources": "C-12", "test": "T-01", "doc": "P-01",
}
KINDS = ("bug", "finding", "audit", "qa", "plan", "agent_log",
         "changelog", "quality", "notes", "debt", "bugs_md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--classes", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    raw = list(csv.DictReader(open(args.raw, encoding="utf-8"),
                              delimiter="\t"))
    classes = list(csv.DictReader(open(args.classes, encoding="utf-8"),
                                  delimiter="\t"))
    cwe_map = collections.defaultdict(set)
    for c in classes:
        for w in re.findall(r"CWE-\d+", c.get("cwe", "")):
            cwe_map[w].add(c["class_id"])

    def mapped(r):
        out = set()
        for p in (r.get("class_hint") or "").split(","):
            p = p.strip()
            if re.fullmatch(r"C-(?:0[1-9]|1[0-2])", p):
                out.add(p)
            elif p.startswith("CWE-"):
                out |= cwe_map.get(p, set())
        for t in (r.get("tags") or "").split(","):
            if t in TAG:
                out.add(TAG[t])
        return out

    stats = collections.defaultdict(collections.Counter)
    for r in raw:
        k = r.get("source_kind", "other")
        cs = mapped(r)
        stats[k]["total"] += 1
        stats["ALL"]["total"] += 1
        if cs:
            stats[k]["classified"] += 1
            stats["ALL"]["classified"] += 1
        else:
            stats[k]["unclassified"] += 1
            stats["ALL"]["unclassified"] += 1
        if len(cs) > 1:
            stats[k]["multi"] += 1
            stats["ALL"]["multi"] += 1
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("source_kind\ttotal\tclassified\tunclassified\tmulti\t"
                 "unclassified_pct\tstatus\n")
        for k in ("ALL",) + KINDS:
            c = stats.get(k)
            if not c or not c["total"]:
                continue
            pct = 100.0 * c["unclassified"] / c["total"]
            status = "PASS" if c["unclassified"] == 0 else "NEEDS_S2_VERIFY"
            fh.write(f"{k}\t{c['total']}\t{c['classified']}\t"
                     f"{c['unclassified']}\t{c['multi']}\t{pct:.1f}\t{status}\n")
    allc = stats["ALL"]
    print(f"classification-audit: classified={allc['classified']}/"
          f"{allc['total']} unclassified={allc['unclassified']} "
          f"({100*allc['unclassified']/allc['total']:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
