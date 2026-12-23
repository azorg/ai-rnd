#!/usr/bin/env python3
"""Скан заявлений о соответствии/применении ГОСТ в документах ai-rnd.

Ищет формулировки-риски («соответствует ГОСТ» без сертификата) и
нейтральные отсылки. Выход: claims-scan.tsv.

Запуск:
  python3 tools/research/0024-gost-ai/claims_scan.py --root . \
      --out doc/ai/research/artifacts/0024
"""
import argparse
import glob
import os
import re

PATTERNS = [
    ("claim_sootvetstvuet", r"соответствует\s+ГОСТ"),
    ("claim_sootvetstvie", r"соответствие\s+ГОСТ"),
    ("claim_uchityvaet", r"учитыва\w*\s+ГОСТ"),
    ("ref_56939", r"ГОСТ\s+Р\s+56939"),
    ("claim_primenyaem", r"применя\w*\s+положения"),
]


def files(root):
    out = ["REGULATION.md", "NORMS.md", "AGENTS.md", "FAQ.md", "COMPARISON.md"]
    for pat in ("templates/*.md", "checklists/*.md", "patterns/*.md",
                "playbooks/*.md", "doc/SPEC/*.md", "doc/ai/research/0019*.md"):
        out += [os.path.relpath(p, root) for p in glob.glob(os.path.join(root, pat))]
    return sorted(set(f for f in out if os.path.isfile(os.path.join(root, f))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    rows = []
    for rel in files(root):
        text = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read()
        for name, pat in PATTERNS:
            for m in re.finditer(pat, text, re.I):
                a = max(0, m.start() - 50)
                b = min(len(text), m.end() + 70)
                ctx = text[a:b].replace("\n", " ").replace("\t", " ")
                rows.append((name, rel, ctx.strip()))
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "claims-scan.tsv"), "w", encoding="utf-8") as fh:
        fh.write("pattern\tfile\tcontext\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    print("matches:", len(rows))


if __name__ == "__main__":
    main()
