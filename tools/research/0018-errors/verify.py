#!/usr/bin/env python3
"""S1-верификация сырья research 0018 (агрегаты; сырьё — вне git).

  python3 tools/research/0018-errors/verify.py \
      --raw /path/raw-errors.tsv --out doc/ai/research/artifacts/0018/s1-verification.tsv \
      [--dedup-out /path/raw-errors.verified.tsv]

Считает покрытие (structured bug+finding = 100 % файлов), дубли по
нормализованному содержанию, заполненность полей, шумовые кандидаты.
В git пишется только агрегат без путей/имён.
"""
import argparse
import collections
import csv
import hashlib
import os
import re
import sys


def norm(s):
    s = re.sub(r"[`*_#|>\[\]()]", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dedup-out")
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.raw, encoding="utf-8"), delimiter="\t"))
    content = {}
    for r in rows:
        key = norm(r.get("excerpt") or r.get("title") or "")
        r["_key"] = key
        content.setdefault(key, []).append(r)
    for k, group in content.items():
        group.sort(key=lambda x: x["record_id"])
        for i, r in enumerate(group):
            r["_dup_rank"] = i + 1
            r["_dup_group"] = len(group)
    total = len(rows)
    unique = len(content)
    duplicates = total - unique
    kinds = collections.Counter(r["source_kind"] for r in rows)
    structured = [r for r in rows if r["source_kind"] in ("bug", "finding")]
    structured_paths = {r["source_path"] for r in structured}
    noise = [r for r in rows if len(r.get("title", "").strip()) < 8
             and len(r.get("excerpt", "").strip()) < 25]
    out = [("section", "key", "value", "note")]

    def add(sec, key, val, note=""):
        out.append((sec, key, str(val), note))

    add("summary", "total_records", total, "все кандидаты сырья")
    add("summary", "unique_content", unique, "уникальные по содержанию")
    add("summary", "duplicate_extra", duplicates, "повторы содержания")
    add("summary", "structured_docs", len(structured), "bug+finding файлы")
    add("summary", "structured_paths", len(structured_paths), "уник. файлов bug+finding")
    add("summary", "likely_noise", len(noise), "короткий заголовок и фрагмент")
    for f in ("date", "status", "severity", "class_hint", "tags"):
        n = sum(1 for r in rows if (r.get(f) or "").strip())
        add("coverage", "field_" + f, n, f"{100*n/total:.1f}%")
    for kind, n in sorted(kinds.items()):
        group = [r for r in rows if r["source_kind"] == kind]
        uniq = len({r["_key"] for r in group})
        add("kind", kind, n, f"unique={uniq}")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        for row in out:
            fh.write("\t".join(row) + "\n")
    if args.dedup_out:
        fields = ["record_id", "pilot", "source_kind", "source_path", "date",
                  "status", "severity", "class_hint", "title", "excerpt",
                  "tags", "text_hash", "_dup_rank", "_dup_group"]
        with open(args.dedup_out, "w", encoding="utf-8") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n")
            w.writerow(fields + ["content_hash"])
            for r in rows:
                ch = hashlib.sha256(r["_key"].encode("utf-8")).hexdigest()[:16]
                w.writerow([r.get(f, "") for f in fields] + [ch])
    print(f"verify: records={total} unique={unique} dups={duplicates} "
          f"structured={len(structured)}/{len(structured_paths)} paths")
    return 0


if __name__ == "__main__":
    sys.exit(main())
