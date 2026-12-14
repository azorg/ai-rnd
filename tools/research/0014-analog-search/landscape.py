#!/usr/bin/env python3
"""Join the curated landscape with the search snapshot (research 0014)."""
import csv
import gzip
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "doc/ai/research/artifacts/0014")
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    meta = {}
    with gzip.open(os.path.join(ART, "raw.json.gz"), "rt", encoding="utf-8") as fh:
        data = json.load(fh)
    for q in data["queries"]:
        for it in q["items"]:
            meta.setdefault(it["full_name"], it)
    spath = os.path.join(ART, "selected.json")
    if os.path.exists(spath):
        for it in json.load(open(spath, encoding="utf-8")):
            meta.setdefault(it["full_name"], it)

    rows = []
    missing = []
    with open(os.path.join(HERE, "landscape.tsv"), encoding="utf-8") as fh:
        lines = [l for l in fh.read().splitlines() if l and not l.startswith("#")]
    for line in lines[1:]:
        repo, family, role, verdict, note = line.split("\t")
        m = meta.get(repo)
        if not m:
            missing.append(repo)
            m = {}
        rows.append({
            "repo": repo, "family": family, "role": role, "verdict": verdict,
            "note": note,
            "stars": m.get("stargazers_count", ""),
            "pushed": (m.get("pushed_at") or "")[:10],
            "license": m.get("license") or "",
            "created": (m.get("created_at") or "")[:10],
            "url": m.get("html_url") or f"https://github.com/{repo}",
        })

    out = os.path.join(ART, "landscape.tsv")
    with open(out, "w", encoding="utf-8") as fh:
        cols = list(rows[0])
        fh.write("\t".join(cols) + "\n")
        for r in rows:
            fh.write("\t".join(str(r[c]).replace("\t", " ") for c in cols) + "\n")
    print(f"rows={len(rows)} missing={len(missing)} -> {out}")
    for r in missing:
        print(f"missing metadata: {r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
