#!/usr/bin/env python3
"""Тест понимания на OpenAI-совместимом сервере (llama.cpp / vLLM / ollama).

Один документ в двух стилях, одинаковые вопросы, temperature 0.
Меряем: точность, токены промпта (токенизатор самой модели), время.
Запуск:
  python comprehension_openai.py <base_url> <model> <docA> <docB> \
         <labelA> <labelB> [--qa=file.json] [--runs=N]
"""
import json
import os
import re
import sys
import time
import urllib.request

QA = None


def call(base, model, doc, question, max_tokens=2000, timeout=600):
    prompt = ("Документ:\n\n" + doc + "\n\nВопрос: " + question +
              "\nОтветь кратко, одной фразой, только по тексту документа.")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "max_tokens": max_tokens,
    }).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    msg = d["choices"][0]["message"]
    return {
        "content": (msg.get("content") or "").strip(),
        "reasoning": (msg.get("reasoning_content") or "").strip(),
        "usage": d.get("usage", {}),
        "wall_s": round(time.time() - t0, 2),
    }


def normalize(s):
    s = s.lower().replace("ё", "е").replace("**", "").replace("`", "")
    return re.sub(r"[^0-9a-zа-яё.+/ -]+", " ", s).strip()


def score(answer, expected):
    a = normalize(answer)
    return int(any(normalize(e) in a for e in expected))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    qa_path = next((a.split("=", 1)[1] for a in sys.argv[1:]
                    if a.startswith("--qa=")), None)
    runs = int(next((a.split("=", 1)[1] for a in sys.argv[1:]
                     if a.startswith("--runs=")), "1"))
    qa = [tuple(x) for x in json.load(open(qa_path, encoding="utf-8"))] if qa_path else QA
    base, model, fa, fb, la, lb = args[:6]
    docs = {la: open(fa, encoding="utf-8").read(),
            lb: open(fb, encoding="utf-8").read()}

    rows, summary = [], {}
    for label in (la, lb):
        hit = total = 0
        ptoks, walls = [], []
        for run in range(runs):
            for q, exp in qa:
                r = call(base, model, docs[label], q)
                s = score(r["content"], exp)
                hit += s
                total += 1
                ptoks.append(r["usage"].get("prompt_tokens"))
                walls.append(r["wall_s"])
                rows.append({"format": label, "run": run, "q": q,
                             "expected": exp, "answer": r["content"][:400],
                             "reasoning": r["reasoning"][:400], "ok": s,
                             "prompt_tokens": r["usage"].get("prompt_tokens"),
                             "usage": r["usage"], "wall_s": r["wall_s"]})
                print(f'[{label}] {"OK " if s else "ERR"} {q[:46]:46s} -> '
                      f'{r["content"][:70]!r}')
        summary[label] = {
            "accuracy": round(hit / max(total, 1), 3), "hits": hit, "n": total,
            "prompt_tokens_mean": round(sum(ptoks) / len(ptoks), 1),
            "wall_s_mean": round(sum(walls) / len(walls), 2),
        }
    tag = os.path.basename(qa_path or "qa").split(".")[0]
    out = f"/tmp/comprehension-openai-{tag}-{la}{lb}.json"
    json.dump({"base": base, "summary": summary, "rows": rows},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nsummary:", json.dumps(summary, ensure_ascii=False))
    print("saved:", out)


if __name__ == "__main__":
    main()
