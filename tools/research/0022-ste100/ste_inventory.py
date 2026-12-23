#!/usr/bin/env python3
"""Извлекает базовую инвентаризацию ASD-STE100 Issue 9 из текста PDF.

Запуск:
  python3 tools/research/0022-ste100/ste_inventory.py \
      --source /path/to/ASD-STE100-ISSUE9.txt \
      --out doc/ai/research/artifacts/0022
"""
import argparse
import os
import re

RULE_RE = re.compile(r"^\s*Rule (\d+)\.(\d+)\s+(.*)$")


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    text = read(args.source)
    lines = text.splitlines()
    rules = {}
    for line in lines:
        m = RULE_RE.match(line)
        if m:
            key = f"{m.group(1)}.{m.group(2)}"
            if key not in rules:
                rules[key] = m.group(3).strip()
    # только Part 1 (в Highlights до Part 1 тоже есть Rule, но других формулировок)
    # берём последние/содержательные вхождения после General introduction
    # (в тексте Issue 9 первое содержательное вхождение — в summary Part 1)
    rules2 = {}
    in_part1 = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if "Guide to the writing rules" in line:
            in_part1 = True
            i += 1
            continue
        if in_part1 and "Part 2 – Dictionary" in line:
            break
        m = RULE_RE.match(line)
        if m and in_part1:
            key = f"{m.group(1)}.{m.group(2)}"
            text_part = [m.group(3).strip()]
            j = i + 1
            while j < len(lines) and lines[j].strip():
                nxt = lines[j]
                if re.match(r"^\s*(Rule \d+\.\d+|Page |Issue |ASD|Section |Part )", nxt):
                    break
                if not re.match(r"^\s{6,}\S", nxt):
                    break
                text_part.append(nxt.strip())
                j += 1
            if key not in rules2:
                rules2[key] = " ".join(text_part)
            i = j
            continue
        i += 1
    approved = None
    nonapproved = None
    m = re.search(r"\((\d+)\s+approved words\)", text)
    if m:
        approved = int(m.group(1))
    m = re.search(r"not approved\s*\((\d+)\s+words\)", text)
    if m:
        nonapproved = int(m.group(1))
    if nonapproved is None:
        m = re.search(r"\((\d+)\s+words\)", text)
        if m:
            nonapproved = int(m.group(1))

    def sort_key(k):
        a, b = k.split(".")
        return int(a), int(b)

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "ste-rules.tsv"), "w", encoding="utf-8") as fh:
        fh.write("rule\tsection\ttext\n")
        for k in sorted(rules2, key=sort_key):
            fh.write(f"{k}\t{k.split('.')[0]}\t{rules2[k]}\n")
    with open(os.path.join(args.out, "ste-inventory.tsv"), "w", encoding="utf-8") as fh:
        fh.write("metric\tvalue\n")
        fh.write(f"issue\t9\n")
        fh.write(f"date\t2025-01-15\n")
        fh.write(f"sections\t{len(set(k.split('.')[0] for k in rules2))}\n")
        fh.write(f"rules\t{len(rules2)}\n")
        fh.write(f"approved_words\t{approved}\n")
        fh.write(f"nonapproved_words\t{nonapproved}\n")
    print("rules:", len(rules2), "approved:", approved, "nonapproved:", nonapproved)


if __name__ == "__main__":
    main()
