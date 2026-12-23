#!/usr/bin/env python3
"""Скан ГОСТ Р 56939—2024 на термины ИИ/агентов/автоматизации.

Запуск:
  python3 tools/research/0024-gost-ai/gost_ai_scan.py \
      --source /path/to/ASD-STE100-ISSUE9.txt \
      --out doc/ai/research/artifacts/0024
"""
import argparse
import os
import re

TERMS = [
    ("искусственный интеллект", r"искусственн\w*"),
    ("нейросеть", r"нейросет\w*"),
    ("машинное обучение", r"машинн\w*\s+обучен\w*"),
    ("LLM", r"\bLLM\b"),
    ("AI-агент", r"агент(?!\s*ств)\w*"),
    ("автоматизация", r"автоматиз\w*"),
    ("инструментальное средство", r"инструментальн\w*"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    text = open(args.source, encoding="utf-8", errors="replace").read()
    # переносы слов через дефис и мягкий перенос
    norm = re.sub(r"-\s*\n\s*", "", text)
    norm = norm.replace("\u00ad", "")
    norm = re.sub(r"\s+", " ", norm)
    rows = []
    for name, pat in TERMS:
        ms = list(re.finditer(pat, norm, re.I))
        samples = []
        for m in ms[:3]:
            a = max(0, m.start() - 40)
            b = min(len(norm), m.end() + 40)
            samples.append(norm[a:b].strip())
        rows.append((name, len(ms), " | ".join(samples)))
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "gost-ai-terms.tsv"), "w", encoding="utf-8") as fh:
        fh.write("term\tcount\tsamples\n")
        for r in rows:
            fh.write(f"{r[0]}\t{r[1]}\t{r[2]}\n")
    print("terms:", rows)


if __name__ == "__main__":
    main()
