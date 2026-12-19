#!/usr/bin/env python3
"""Сборка обезличенной сырой базы и сводок research 0018.

  python3 tools/research/0018-errors/build_base.py \
      --raw /path/raw-errors.tsv \
      --raw-out doc/ai/research/artifacts/0018/raw-errors.tsv \
      --recurrence-out doc/ai/research/artifacts/0018/recurrence-by-pilot.tsv

В git попадает только обезличенная проекция: метка пилота (P1..P7),
вид источника, дата, статус, критичность, класс-подсказка (только
C-XX/CWE), теги, ранг/группа дубля, content_hash. Текст, пути, имена
проектов, домены и коды задач НЕ выгружаются (сырьё с текстом — вне git).
"""
import argparse
import collections
import csv
import hashlib
import os
import re
import sys

TAGS = ("path", "bounds", "auth", "crypto", "ffi", "race", "escape",
        "secrets", "platform", "build", "failopen", "resources", "test",
        "doc")
TAG_CLASS = {
    "path": "C-01", "bounds": "C-02", "auth": "C-03", "crypto": "C-04",
    "ffi": "C-05", "race": "C-06", "escape": "C-07", "secrets": "C-08",
    "platform": "C-09", "build": "C-10", "failopen": "C-11",
    "resources": "C-12", "test": "T-01", "doc": "P-01",
}
CLASSES = [f"C-{i:02d}" for i in range(1, 13)] + ["F-01", "T-01", "P-01", "B-01"]
STATUS_OK = {"CLASSIFIED", "CLASSIFIED_FALLBACK", "NEEDS_ANALYSIS", "NOISE"}
REG_OK = {"REPEAT_AFTER_FIX", "FIX_CAUSED_NEW"}
AUTO_OK = set(CLASSES) | {"N-01", "U-01"}


def clean_auto(s):
    return ",".join(x for x in (s or "").split(",") if x in AUTO_OK)
SEV_OK = {"critical": "critical", "критическ": "critical",
          "high": "high", "высок": "high", "medium": "medium",
          "средн": "medium", "low": "low", "низк": "low"}


def norm_text(s):
    s = re.sub(r"[`*_#|>\[\]()]", " ", (s or "").lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s[:200]


def clean_class_hint(s):
    vals = []
    for part in (s or "").split(","):
        part = part.strip()
        if re.fullmatch(r"C-(?:0[1-9]|1[0-2])|CWE-\d+", part):
            vals.append(part)
    return ",".join(vals[:12])


def clean_tags(s):
    vals = [x.strip() for x in (s or "").split(",") if x.strip() in TAGS]
    return ",".join(sorted(set(vals)))


def clean_severity(s):
    low = (s or "").strip().lower()
    for key, val in SEV_OK.items():
        if low.startswith(key):
            return val
    return ""


def clean_status(s):
    s = (s or "").strip().upper()
    if re.fullmatch(r"[A-ZА-ЯЁ -]{2,20}", s):
        return s
    return ""


def clean_date(s):
    m = re.search(r"20\d{2}[.\-/]\d{2}[.\-/]\d{2}|\d{2}\.\d{2}\.20\d{2}", s or "")
    return m.group(0) if m else ""


def classes_of(row):
    out = set()
    for c in (row.get("class_auto") or "").split(","):
        if c.strip() in CLASSES:
            out.add(c.strip())
    if out:
        return out
    for p in (row.get("class_hint") or "").split(","):
        if p.strip() in CLASSES:
            out.add(p.strip())
    for t in (row.get("tags") or "").split(","):
        if TAG_CLASS.get(t.strip()):
            out.add(TAG_CLASS[t.strip()])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--raw-out", required=True)
    ap.add_argument("--recurrence-out", required=True)
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.raw, encoding="utf-8"), delimiter="\t"))

    # дедуп по нормализованному содержанию (тот же ключ, что verify.py)
    groups = collections.defaultdict(list)
    for r in rows:
        key = norm_text(r.get("excerpt") or r.get("title") or "")
        groups[key].append(r)
    dup_rank, dup_group, content_hash = {}, {}, {}
    for k, g in groups.items():
        g.sort(key=lambda x: x["record_id"])
        h = hashlib.sha256(k.encode("utf-8")).hexdigest()[:16]
        for i, r in enumerate(g, 1):
            rid = r["record_id"]
            dup_rank[rid] = i
            dup_group[rid] = len(g)
            content_hash[rid] = h

    os.makedirs(os.path.dirname(os.path.abspath(args.raw_out)), exist_ok=True)
    with open(args.raw_out, "w", encoding="utf-8") as fh:
        fh.write("record_id\tpilot\tsource_kind\tdate\tstatus\tseverity\t"
                 "class_hint\ttags\tclass_auto\tclass_status\t"
                 "regression_type\tregression_rule\tdup_rank\t"
                 "dup_group\tcontent_hash\n")
        for r in rows:
            rid = r["record_id"]
            fh.write("\t".join((rid, r.get("pilot", ""), r.get("source_kind", ""),
                                clean_date(r.get("date", "")),
                                clean_status(r.get("status", "")),
                                clean_severity(r.get("severity", "")),
                                clean_class_hint(r.get("class_hint", "")),
                                clean_tags(r.get("tags", "")),
                                clean_auto(r.get("class_auto", "")),
                                (r.get("class_status", "")
                                 if r.get("class_status", "") in STATUS_OK
                                 else ""),
                                ",".join(x for x in
                                         (r.get("regression_type", "") or "").split(",")
                                         if x in REG_OK),
                                r.get("regression_rule", ""),
                                str(dup_rank[rid]), str(dup_group[rid]),
                                content_hash[rid])) + "\n")

    counts = collections.Counter()
    for r in rows:
        pilot = r.get("pilot", "")
        cat = {"bug": "structured", "finding": "structured",
               "audit": "audit", "qa": "qa", "plan": "plan",
               "agent_log": "journal", "changelog": "journal"}.get(
                   r.get("source_kind", ""), "other")
        for c in classes_of(r):
            counts[(pilot, "all", c)] += 1
            counts[(pilot, cat, c)] += 1
            counts[("ALL", "all", c)] += 1
            counts[("ALL", cat, c)] += 1
    with open(args.recurrence_out, "w", encoding="utf-8") as fh:
        fh.write("pilot\tsource_cat\tclass_id\trecords\n")
        pilots = sorted({r["pilot"] for r in rows} | {"ALL"})
        for p in pilots:
            for cat in ("all", "structured", "audit", "qa", "plan",
                        "journal", "other"):
                for c in CLASSES:
                    n = counts.get((p, cat, c), 0)
                    if n:
                        fh.write(f"{p}\t{cat}\t{c}\t{n}\n")
    print(f"base: raw={len(rows)} rows, recurrence={len(counts)} cells")
    return 0


if __name__ == "__main__":
    sys.exit(main())
