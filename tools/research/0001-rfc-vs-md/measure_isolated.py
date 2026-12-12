#!/usr/bin/env python3
"""Изолированный замер: одинаковое содержание, одинаковая политика inline.

Обе версии без inline-разметки (в RFC-стиле её нет и в Markdown-версии
она снимается) — тогда разница = стоимость «структуры»: нумерация vs
решётки, отступная таблица vs `|`, перенос 72 vs сплошная строка.
"""
import json
import statistics
import sys

sys.path.insert(0, "tools/research/0001-rfc-vs-md")
import tiktoken

from rfcstyle import content_words, md_to_txt, strip_inline, txt_to_md

ENC = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}


def plain_md(text: str) -> str:
    """Markdown без inline-разметки (структура сохранена)."""
    out = []
    in_fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        out.append(line if in_fence else strip_inline(line))
    return "\n".join(out) + "\n"


def tok(text: str, enc: str) -> int:
    return len(ENC[enc].encode(text))


def main(pairs_path: str, out_path: str):
    pairs = json.load(open(pairs_path, encoding="utf-8"))
    rows = []
    for p in pairs:
        by_style = {p[s]["style"]: open(p[s]["file"], encoding="utf-8").read()
                    for s in ("a", "b")}
        if set(by_style) != {"md", "txt"}:
            continue
        md_plain = plain_md(by_style["md"])
        txt = by_style["txt"]
        w = len(content_words(md_plain))
        row = {"doc": p["name"], "words": w,
               "words_eq": content_words(md_plain) == content_words(txt)}
        for enc in ("cl100k_base", "o200k_base"):
            tm, tt = tok(md_plain, enc), tok(txt, enc)
            row[f"md_{enc}"] = tm
            row[f"txt_{enc}"] = tt
            row[f"md100_{enc}"] = round(100 * tm / max(w, 1), 1)
            row[f"txt100_{enc}"] = round(100 * tt / max(w, 1), 1)
            row[f"d_{enc}"] = round(100 * (tt - tm) / max(tm, 1), 2)
        rows.append(row)

    json.dump(rows, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f'{"doc":16s} {"words":>6s} {"eq":>6s} {"md100":>7s} {"txt100":>7s} {"Δ%":>7s} '
          f'{"md100_2k":>9s} {"txt100_2k":>9s} {"Δ2k%":>7s}')
    for r in rows:
        print(f'{r["doc"]:16s} {r["words"]:6d} {str(r["words_eq"]):>6s} '
              f'{r["md100_cl100k_base"]:7.1f} {r["txt100_cl100k_base"]:7.1f} '
              f'{r["d_cl100k_base"]:+7.2f} {r["md100_o200k_base"]:9.1f} '
              f'{r["txt100_o200k_base"]:9.1f} {r["d_o200k_base"]:+7.2f}')

    for enc in ("cl100k_base", "o200k_base"):
        ds = [r[f"d_{enc}"] for r in rows]
        print(f'aggregate {enc}: mean={statistics.mean(ds):+.2f}% '
              f'median={statistics.median(ds):+.2f}% min={min(ds):+.2f}% max={max(ds):+.2f}%')


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
