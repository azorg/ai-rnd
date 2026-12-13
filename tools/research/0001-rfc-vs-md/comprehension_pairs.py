#!/usr/bin/env python3
"""E5+: парный тест понимания на нескольких документах (Markdown vs TXT).

Отличие от `comprehension_openai.py`: несколько документов за один прогон,
возобновляемый прогон (--resume), парная статистика: точность по документам,
точный критерий Мак-Немара на несогласованных парах и бутстрэп-ДИ разницы.

Запуск:
  python3 comprehension_pairs.py <base> <model> --items=items.json \
      --out=/tmp/e5-ext.json [--runs=1] [--resume]

items.json: [{"name": "norms", "md": "/tmp/.../norms.md",
              "txt": "/tmp/.../norms.txt", "qa": "qa/norms.json"}, ...]
"""
import json
import math
import os
import random
import re
import statistics
import sys
import time
import urllib.request

PROMPT = ("Документ:\n\n{}\n\nВопрос: {}\n"
          "Ответь кратко, одной фразой, только по тексту документа.")


def call(base, model, doc, question, timeout=900):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(doc, question)}],
        "temperature": 0, "max_tokens": 1200,
    }).encode()
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    msg = d["choices"][0]["message"]
    return {"content": (msg.get("content") or "").strip(),
            "usage": d.get("usage", {}),
            "wall_s": round(time.time() - t0, 2)}


def normalize(s):
    s = s.lower().replace("ё", "е").replace("**", "").replace("`", "")
    return re.sub(r"[^0-9a-zа-яё.+/ -]+", " ", s).strip()


def score(answer, expected):
    a = normalize(answer)
    return int(any(normalize(e) in a for e in expected))


# --- статистика -----------------------------------------------------------

def mcnemar_exact(b, c):
    """Двусторонний точный критерий Мак-Немара (биномиальный, p=0.5)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def wilson(hits, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = hits / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4))


def paired_diff_ci(pairs, iters=5000, seed=1):
    """Бутстрэп ДИ разницы точности (парная пересортировка)."""
    if not pairs:
        return (0.0, 0.0)
    rnd = random.Random(seed)
    n = len(pairs)
    diffs = []
    for _ in range(iters):
        s = [pairs[rnd.randrange(n)] for _ in range(n)]
        diffs.append(sum(a - b for a, b in s) / n)
    diffs.sort()
    return (round(diffs[int(0.025 * iters)], 4), round(diffs[int(0.975 * iters)], 4))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = {a.split("=", 1)[0][2:]: a.split("=", 1)[1]
           for a in sys.argv[1:] if a.startswith("--") and "=" in a}
    resume = "--resume" in sys.argv
    runs = int(opt.get("runs", "1"))
    base, model = args[0], args[1]
    items = json.load(open(opt["items"], encoding="utf-8"))
    out_path = opt.get("out", "/tmp/e5-ext.json")

    rows = []
    if resume and os.path.isfile(out_path):
        rows = json.load(open(out_path, encoding="utf-8"))
        print(f"resume: {len(rows)} готовых ответов", flush=True)
    done = {(r["doc"], r["q"], r["format"], r["run"]) for r in rows}

    for it in items:
        qa = [tuple(x) for x in json.load(open(it["qa"], encoding="utf-8"))]
        docs = {"md": open(it["md"], encoding="utf-8").read(),
                "txt": open(it["txt"], encoding="utf-8").read()}
        for fmt in ("md", "txt"):
            for run in range(runs):
                for q, exp in qa:
                    key = (it["name"], q, fmt, run)
                    if key in done:
                        continue
                    r = call(base, model, docs[fmt], q)
                    ok = score(r["content"], exp)
                    rows.append({"doc": it["name"], "format": fmt, "run": run,
                                 "q": q, "ok": ok,
                                 "answer": r["content"][:300],
                                 "prompt_tokens": r["usage"].get("prompt_tokens"),
                                 "wall_s": r["wall_s"]})
                    json.dump(rows, open(out_path, "w", encoding="utf-8"),
                              ensure_ascii=False, indent=1)
                    print(f'{it["name"]:12s} [{fmt}] {"OK " if ok else "ERR"} '
                          f'{q[:40]:40s} -> {r["content"][:50]!r}', flush=True)

    # --- агрегаты ---
    by = {}
    for r in rows:
        by.setdefault((r["doc"], r["format"]), []).append(r["ok"])
    table = {}
    for (doc, fmt), oks in sorted(by.items()):
        table.setdefault(doc, {})[fmt] = {
            "hits": sum(oks), "n": len(oks),
            "accuracy": round(sum(oks) / len(oks), 3),
            "ci95": wilson(sum(oks), len(oks)),
        }
    # парные пары (вопрос, run) -> (md, txt)
    pairs_all = []
    for doc in table:
        idx = {(r["q"], r["run"]): r["ok"] for r in rows
               if r["doc"] == doc and r["format"] == "md"}
        for r in rows:
            if r["doc"] != doc or r["format"] != "txt":
                continue
            k = (r["q"], r["run"])
            if k in idx:
                pairs_all.append((doc, idx[k], r["ok"]))
    b = sum(1 for _, m, t in pairs_all if m and not t)
    c = sum(1 for _, m, t in pairs_all if t and not m)
    pooled = {
        "n": len(pairs_all),
        "md": round(sum(m for _, m, _ in pairs_all) / len(pairs_all), 3),
        "txt": round(sum(t for _, _, t in pairs_all) / len(pairs_all), 3),
        "discordant_md_only": b, "discordant_txt_only": c,
        "mcnemar_p": round(mcnemar_exact(b, c), 3),
        "diff_ci95": paired_diff_ci([(m, t) for _, m, t in pairs_all]),
    }
    summary = {"by_doc": table, "pooled": pooled}
    json.dump(summary, open(out_path.replace(".json", "-summary.json"), "w",
                            encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
