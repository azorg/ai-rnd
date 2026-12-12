#!/usr/bin/env python3
"""Метрики по парам: стоимость одного содержания в двух стилях.

Ключевая метрика — токены на 100 содержательных слов (не зависит от
направления конвертации), плюс абсолютные токены/байты/строки.
"""
import json
import sys

sys.path.insert(0, "tools/research/0001-rfc-vs-md")
import tiktoken

from rfcstyle import content_words

ENC = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}


def stats(text: str) -> dict:
    lines = text.splitlines()
    words = len(content_words(text))
    tok = {n: len(e.encode(text)) for n, e in ENC.items()}
    return {
        "bytes": len(text.encode()),
        "lines": len(lines),
        "maxlen": max((len(x) for x in lines), default=0),
        "content_words": words,
        "tok": tok,
        "tok100w": {n: round(100 * v / max(words, 1), 1) for n, v in tok.items()},
    }


def main(pairs_path: str, out_path: str):
    pairs = json.load(open(pairs_path, encoding="utf-8"))
    rows = []
    for p in pairs:
        by_style = {}
        for side in ("a", "b"):
            by_style[p[side]["style"]] = stats(open(p[side]["file"], encoding="utf-8").read())
        if set(by_style) != {"md", "txt"}:
            continue
        md, txt = by_style["md"], by_style["txt"]
        rows.append({
            "doc": p["name"],
            "content_words": md["content_words"],
            "words_consistent": md["content_words"] == txt["content_words"],
            "md_tok100k": md["tok"]["cl100k_base"], "txt_tok100k": txt["tok"]["cl100k_base"],
            "md_tok200k": md["tok"]["o200k_base"], "txt_tok200k": txt["tok"]["o200k_base"],
            "md_tok100w": md["tok100w"]["cl100k_base"], "txt_tok100w": txt["tok100w"]["cl100k_base"],
            "md_tok100w_200k": md["tok100w"]["o200k_base"], "txt_tok100w_200k": txt["tok100w"]["o200k_base"],
            "md_lines": md["lines"], "txt_lines": txt["lines"],
            "md_maxlen": md["maxlen"], "txt_maxlen": txt["maxlen"],
            "md_bytes": md["bytes"], "txt_bytes": txt["bytes"],
        })
    json.dump(rows, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f'{"doc":16s} {"words":>6s} {"tok/100w md":>12s} {"txt":>7s} {"Δ%":>7s} '
          f'{"2k md":>7s} {"2k txt":>7s} {"lines md/txt":>13s} {"bytes md/txt":>16s}')
    for r in rows:
        d = 100 * (r["txt_tok100w"] - r["md_tok100w"]) / r["md_tok100w"]
        print(f'{r["doc"]:16s} {r["content_words"]:6d} {r["md_tok100w"]:12.1f} '
              f'{r["txt_tok100w"]:7.1f} {d:+7.1f} {r["md_tok100w_200k"]:7.1f} '
              f'{r["txt_tok100w_200k"]:7.1f} {str(r["md_lines"]) + "/" + str(r["txt_lines"]):>13s} '
              f'{str(r["md_bytes"]) + "/" + str(r["txt_bytes"]):>16s}')
    # агрегаты
    import statistics
    ds = [100 * (r["txt_tok100w"] - r["md_tok100w"]) / r["md_tok100w"] for r in rows]
    ds2 = [100 * (r["txt_tok100w_200k"] - r["md_tok100w_200k"]) / r["md_tok100w_200k"] for r in rows]
    agg = {"n": len(rows), "delta_txt_vs_md_tok100w_cl100k": {
        "mean": round(statistics.mean(ds), 2), "median": round(statistics.median(ds), 2),
        "min": round(min(ds), 2), "max": round(max(ds), 2)},
        "delta_txt_vs_md_tok100w_o200k": {
            "mean": round(statistics.mean(ds2), 2), "median": round(statistics.median(ds2), 2),
            "min": round(min(ds2), 2), "max": round(max(ds2), 2)},
        "lines_ratio_txt_vs_md": round(statistics.mean(
            [r["txt_lines"] / max(r["md_lines"], 1) for r in rows]), 2)}
    json.dump(agg, open(out_path.replace(".json", "-agg.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\naggregate:", json.dumps(agg, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
