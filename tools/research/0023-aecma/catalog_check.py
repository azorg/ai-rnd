#!/usr/bin/env python3
"""Проверка полноты и согласованности каталога AECMA/ASD (artifacts/0023).

Проверяет уникальность ID, допустимые статусы/применимость, наличие
обоснования; считает распределение. Выход: catalog-summary.tsv.

Запуск:
  python3 tools/research/0023-aecma/catalog_check.py \
      --catalog doc/ai/research/artifacts/0023/aecma-catalog.tsv \
      --domains doc/ai/research/artifacts/0023/domains.tsv \
      --out doc/ai/research/artifacts/0023
"""
import argparse
import os

STATUS_OK = {"ACTIVE", "ACTIVE_DERIVED", "LEGACY", "DEPRECATED"}
APPL_OK = {"DIRECT", "PARTIAL", "INFORMATIVE", "NOT_APPLICABLE"}


def read_tsv(path):
    with open(path, encoding="utf-8") as fh:
        lines = [ln.rstrip("\n").split("\t") for ln in fh if ln.strip()]
    return lines[0], [dict(zip(lines[0], r)) for r in lines[1:]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--domains", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    hdr, rows = read_tsv(args.catalog)
    dhdr, drows = read_tsv(args.domains)
    errors = []
    ids = set()
    for r in rows:
        if r["id"] in ids:
            errors.append(f"duplicate id {r['id']}")
        ids.add(r["id"])
        if r["status"] not in STATUS_OK:
            errors.append(f"bad status {r['id']}: {r['status']}")
        if r["applicability"] not in APPL_OK:
            errors.append(f"bad applicability {r['id']}: {r['applicability']}")
        for k in hdr:
            if not r.get(k, "").strip():
                errors.append(f"empty {r['id']}.{k}")
    dids = set()
    for r in drows:
        if r["id"] in dids:
            errors.append(f"duplicate domain {r['id']}")
        dids.add(r["id"])
        if r["verdict"] not in APPL_OK:
            errors.append(f"bad domain verdict {r['id']}: {r['verdict']}")
    dist = {}
    for r in rows:
        dist[r["applicability"]] = dist.get(r["applicability"], 0) + 1
    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, "catalog-summary.tsv")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("metric\tvalue\n")
        fh.write(f"catalog_rows\t{len(rows)}\n")
        fh.write(f"domains\t{len(drows)}\n")
        fh.write(f"errors\t{len(errors)}\n")
        for k in sorted(dist):
            fh.write(f"applicability_{k}\t{dist[k]}\n")
        for e in errors:
            fh.write(f"error\t{e}\n")
    print("rows:", len(rows), "domains:", len(drows), "errors:", len(errors))
    if errors:
        for e in errors:
            print("ERROR:", e)


if __name__ == "__main__":
    main()
