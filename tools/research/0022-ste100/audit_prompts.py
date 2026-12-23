#!/usr/bin/env python3
"""Метрики промптов/инструкций ai-rnd для оценки применимости ASD-STE100.

Запуск:
  python3 tools/research/0022-ste100/audit_prompts.py --root . \
      --out doc/ai/research/artifacts/0022
"""
import argparse
import glob
import os
import re

CODE_RE = re.compile(r"```.*?```", re.S)
INLINE_RE = re.compile(r"`[^`]*`")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
URL_RE = re.compile(r"https?://\S+")
CYR_RE = re.compile(r"[А-Яа-яЁё]")
LAT_RE = re.compile(r"[A-Za-z]")
WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:[-/][A-Za-zА-Яа-яЁё0-9]+)*")
SENT_RE = re.compile(r"(?<=[.!?…])\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
HEAD_RE = re.compile(r"^\s*#{1,6}\s+")
TABLE_RE = re.compile(r"^\s*\|")


def clean(t):
    t = CODE_RE.sub(" ", t)
    t = INLINE_RE.sub(" ", t)
    t = COMMENT_RE.sub(" ", t)
    t = URL_RE.sub(" ", t)
    return t


def words(s):
    return WORD_RE.findall(s)


def blocks(raw):
    out, cur = [], []
    def flush():
        if cur:
            out.append(("prose", " ".join(cur)))
            cur.clear()
    for line in clean(raw).splitlines():
        if TABLE_RE.match(line):
            flush()
            out.append(("table", line.strip()))
            continue
        if not line.strip():
            flush()
            continue
        if HEAD_RE.match(line):
            flush()
            out.append(("heading", line.strip()))
            continue
        if BULLET_RE.match(line):
            flush()
            out.append(("list", BULLET_RE.sub("", line).strip()))
            continue
        cur.append(line.strip())
    flush()
    return [(k, t) for k, t in out if words(t)]


def file_metrics(rel, kind):
    raw = open(rel, encoding="utf-8", errors="replace").read()
    text = clean(raw)
    bs = blocks(raw)
    sent = []
    for k, b in bs:
        if k in ("prose", "list"):
            sent.extend(p.strip() for p in SENT_RE.split(b) if words(p))
    ws = [len(words(s)) for s in sent]
    paras = [b for k, b in bs if k == "prose"]
    ps = [len([s for s in SENT_RE.split(b) if words(s)]) for b in paras]
    cyr, lat = len(CYR_RE.findall(text)), len(LAT_RE.findall(text))
    return {
        "file": rel,
        "kind": kind,
        "letters_cyr": cyr,
        "letters_lat": lat,
        "cyr_share": round(cyr / (cyr + lat), 3) if cyr + lat else 0,
        "sentences": len(ws),
        "words": sum(ws),
        "word_avg": round(sum(ws) / len(ws), 2) if ws else 0,
        "word_max": max(ws) if ws else 0,
        "over20": sum(1 for w in ws if w > 20),
        "over25": sum(1 for w in ws if w > 25),
        "list_items": sum(1 for k, _ in bs if k == "list"),
        "headings": sum(1 for k, _ in bs if k == "heading"),
        "paragraphs": len(ps),
        "para_over6": sum(1 for n in ps if n > 6),
    }


def corpus(root):
    items = []
    for f in sorted(glob.glob(os.path.join(root, "eval/prompts/*.md"))):
        items.append((f, "role-prompt"))
    for f, kind in (
        ("templates/loop-prompt.md", "loop-prompt"),
        ("templates/AGENTS.md", "instruction-template"),
        ("AGENTS.md", "instruction-project"),
    ):
        p = os.path.join(root, f)
        if os.path.isfile(p):
            items.append((p, kind))
    for f in sorted(glob.glob(os.path.join(root, "skills/*/SKILL.md"))):
        items.append((f, "skill-instruction"))
    return [(os.path.relpath(p, root), k) for p, k in items]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    rows = [file_metrics(os.path.join(root, f), k) for f, k in corpus(root)]
    os.makedirs(args.out, exist_ok=True)
    hdr = ["file", "kind", "letters_cyr", "letters_lat", "cyr_share",
           "sentences", "words", "word_avg", "word_max", "over20", "over25",
           "list_items", "headings", "paragraphs", "para_over6"]
    with open(os.path.join(args.out, "prompt-corpus.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\t".join(hdr) + "\n")
        for r in rows:
            fh.write("\t".join(str(r.get(k, "")) for k in hdr) + "\n")
    s = sum(r["sentences"] for r in rows)
    eng = [r["file"] for r in rows if r["cyr_share"] < 0.5]
    summary = [
        ("prompt_files", len(rows)),
        ("english_dominant_files", len(eng)),
        ("russian_dominant_files", len(rows) - len(eng)),
        ("sentences", s),
        ("sentences_over20", sum(r["over20"] for r in rows)),
        ("sentences_over20_pct", round(100 * sum(r["over20"] for r in rows) / s, 1) if s else 0),
        ("sentences_over25", sum(r["over25"] for r in rows)),
        ("sentences_over25_pct", round(100 * sum(r["over25"] for r in rows) / s, 1) if s else 0),
        ("word_avg", round(sum(r["words"] for r in rows) / s, 2) if s else 0),
        ("list_items", sum(r["list_items"] for r in rows)),
        ("prose_paragraphs", sum(r["paragraphs"] for r in rows)),
        ("prose_paragraphs_over6", sum(r["para_over6"] for r in rows)),
    ]
    with open(os.path.join(args.out, "prompt-summary.tsv"), "w", encoding="utf-8") as fh:
        fh.write("metric\tvalue\n")
        for k, v in summary:
            fh.write(f"{k}\t{v}\n")
    print("prompt files:", len(rows), "summary:", summary)


if __name__ == "__main__":
    main()
