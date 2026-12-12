#!/usr/bin/env python3
"""Токены по токенизатору реальной модели (OpenAI-совместимый сервер).

Отправляем документ как промпт с max_tokens=1 и читаем usage.prompt_tokens.
Это «настоящий» расход контекста, а не оценка сторонним кодировщиком.
"""
import json
import sys
import urllib.request

BASE = sys.argv[1]
MODEL = sys.argv[2]
PAIRS = json.load(open(sys.argv[3], encoding="utf-8"))


def count_tokens(text: str) -> int:
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": text}],
        "temperature": 0, "max_tokens": 1,
    }).encode()
    req = urllib.request.Request(BASE.rstrip("/") + "/chat/completions",
                                 data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.load(r)
    return d["usage"]["prompt_tokens"]


rows = []
for p in PAIRS:
    r = {"doc": p["name"]}
    for side in ("a", "b"):
        text = open(p[side]["file"], encoding="utf-8").read()
        r[p[side]["style"]] = count_tokens(text)
    r["delta_pct"] = round(100 * (r["txt"] - r["md"]) / max(r["md"], 1), 2)
    rows.append(r)
    print(f'{p["name"]:16s} md={r["md"]:6d} txt={r["txt"]:6d} Δ={r["delta_pct"]:+6.2f}%')

import statistics
ds = [r["delta_pct"] for r in rows]
print(f'\naggregate: n={len(rows)} mean={statistics.mean(ds):+.2f}% '
      f'median={statistics.median(ds):+.2f}% min={min(ds):+.2f}% max={max(ds):+.2f}%')
json.dump(rows, open("/tmp/model-tokens.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
