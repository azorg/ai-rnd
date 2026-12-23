#!/usr/bin/env python3
"""Метрики документов ai-rnd по правилам УТР ГОСТ Р 58049—2017 §8.2.

Эвристика, не сертификация и не «соответствие ГОСТ»:
  * длина предложения (порог 20 слов — §8.2.5/§8.2.6, 25 — запас);
  * длина абзаца (порог 6 предложений — §8.2.6);
  * доля одно-предложенческих абзацев (ограничение §8.2.6).

Запуск:
  python3 tools/research/0021-gost-58049/utr_metrics.py --root . \
      --out doc/ai/research/artifacts/0021
  python3 tools/research/0021-gost-58049/utr_metrics.py --root . --scope
"""
import argparse
import glob
import os
import re

CODE_RE = re.compile(r"```.*?```", re.S)
INLINE_CODE_RE = re.compile(r"`[^`]*`")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
URL_RE = re.compile(r"https?://\S+")
CYT_RE = re.compile(r"[А-Яа-яЁё]")
LAT_RE = re.compile(r"[A-Za-z]")
WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:[-/][A-Za-zА-Яа-яЁё0-9]+)*")
SENT_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
HEADING_RE = re.compile(r"^\s*#{1,6}\s+")
TABLE_RE = re.compile(r"^\s*\|")

SCOPE_TERMS = [
    ("эксплуатационная документация", r"эксплуатационн\w*\s+документац"),
    ("ГОСТ 18675", r"ГОСТ\s+18675"),
    ("авиационная техника", r"авиационн\w*\s+техник"),
    ("письменный перевод", r"письменн\w*\s+перевод"),
    ("поставщик переводческих услуг", r"поставщик\w*\s+переводческ\w*\s+услуг"),
]


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def corpus(root):
    files = ["REGULATION.md", "COMPARISON.md", "README.md", "FAQ.md",
             "AGENTS.md", "NORMS.md", "doc/SPEC/SPEC.md"]
    for pat in ("playbooks/*.md", "templates/*.md", "patterns/*.md",
                "checklists/*.md", "eval/prompts/*.md",
                "skills/*/SKILL.md"):
        files.extend(glob.glob(os.path.join(root, pat)))
    out = []
    for f in sorted(set(files)):
        p = f if os.path.isabs(f) else os.path.join(root, f)
        if os.path.isfile(p):
            out.append(os.path.relpath(p, root))
    return out


def clean(text):
    text = CODE_RE.sub(" ", text)
    text = INLINE_CODE_RE.sub(" ", text)
    text = HTML_COMMENT_RE.sub(" ", text)
    text = URL_RE.sub(" ", text)
    return text


def words(s):
    return WORD_RE.findall(s)


def sentence_count(chunk):
    chunk = chunk.strip()
    if not chunk:
        return 0
    return len([s for s in SENT_SPLIT_RE.split(chunk) if words(s)])


def blocks(text):
    """Смысловые блоки: абзац, пункт списка, заголовок (для метрик).

    Возвращает (kind, text): kind = prose | list | heading | table.
    """
    text = clean(text)
    out, cur = [], []
    def flush():
        if cur:
            out.append(("prose", " ".join(cur)))
            cur.clear()
    for line in text.splitlines():
        if TABLE_RE.match(line):
            flush()
            out.append(("table", line.strip()))
            continue
        if not line.strip():
            flush()
            continue
        if HEADING_RE.match(line):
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


def sentences(text):
    out = []
    for kind, block in blocks(text):
        if kind in ("heading", "table"):
            continue
        out.extend(p.strip() for p in SENT_SPLIT_RE.split(block) if words(p))
    return out


def metrics(path):
    raw = read(path)
    text = clean(raw)
    ss = sentences(text)
    ws = [len(words(s)) for s in ss]
    ws = [w for w in ws if w > 0]
    bs = [t for k, t in blocks(raw) if k == "prose"]
    b_sent = [sentence_count(b) for b in bs]
    cyr = len(CYT_RE.findall(text))
    lat = len(LAT_RE.findall(text))
    return {
        "file": path,
        "letters_cyr": cyr,
        "letters_lat": lat,
        "cyr_share": round(cyr / (cyr + lat), 3) if cyr + lat else 0.0,
        "sentences": len(ws),
        "words": sum(ws),
        "word_avg": round(sum(ws) / len(ws), 2) if ws else 0.0,
        "word_max": max(ws) if ws else 0,
        "over20": sum(1 for w in ws if w > 20),
        "over25": sum(1 for w in ws if w > 25),
        "paragraphs": len(b_sent),
        "para_over6": sum(1 for n in b_sent if n > 6),
        "para_one": sum(1 for n in b_sent if n == 1),
    }


def summarize(rows):
    s = sum(r["sentences"] for r in rows)
    one = sum(r["para_one"] for r in rows)
    p = sum(r["paragraphs"] for r in rows)
    return [
        ("files", len(rows)),
        ("sentences", s),
        ("sentences_over20", sum(r["over20"] for r in rows)),
        ("sentences_over20_pct", round(100 * sum(r["over20"] for r in rows) / s, 1) if s else 0),
        ("sentences_over25", sum(r["over25"] for r in rows)),
        ("sentences_over25_pct", round(100 * sum(r["over25"] for r in rows) / s, 1) if s else 0),
        ("word_avg", round(sum(r["words"] for r in rows) / s, 2) if s else 0),
        ("paragraphs", p),
        ("paragraphs_over6", sum(r["para_over6"] for r in rows)),
        ("paragraphs_over6_pct", round(100 * sum(r["para_over6"] for r in rows) / p, 1) if p else 0),
        ("one_sentence_paragraphs", one),
        ("one_sentence_share_pct", round(100 * one / p, 1) if p else 0),
    ]


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\t".join(header) + "\n")
        for row in rows:
            fh.write("\t".join(str(row.get(k, "")) for k in header) + "\n")


def scope_scan(root):
    hits = []
    for f in corpus(root):
        text = read(os.path.join(root, f))
        for name, pat in SCOPE_TERMS:
            rx = re.compile(pat, re.I)
            n = len(rx.findall(text))
            if n:
                hits.append((f, name, n))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="doc/ai/research/artifacts/0021")
    ap.add_argument("--scope", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    if args.scope:
        hits = scope_scan(root)
        print("scope terms in corpus:", len(hits))
        for f, name, n in hits:
            print(f"{f}\t{name}\t{n}")
        return
    rows = [metrics(f) for f in corpus(root)]
    os.makedirs(args.out, exist_ok=True)
    hdr = ["file", "letters_cyr", "letters_lat", "cyr_share", "sentences",
           "words", "word_avg", "word_max", "over20", "over25",
           "paragraphs", "para_over6", "para_one"]
    write_tsv(os.path.join(args.out, "utr-metrics.tsv"), hdr, rows)
    summary = summarize(rows)
    with open(os.path.join(args.out, "utr-summary.tsv"), "w", encoding="utf-8") as fh:
        fh.write("metric\tvalue\n")
        for k, v in summary:
            fh.write(f"{k}\t{v}\n")
    print("files:", len(rows), "summary:", summary)


if __name__ == "__main__":
    main()
