#!/usr/bin/env python3
"""Тест понимания: один документ, два стиля, одинаковые вопросы.

Модель — локальная (ollama), temperature 0, фиксированный seed.
Меряем: точность ответов, токены промпта (токенизатор модели), время.
Запуск: python comprehension.py <model> <docA> <docB> [labelA labelB]
"""
import json
import re
import sys
import time
import urllib.request

API = "http://localhost:11434/api/generate"

QA = [
    ("Какая редакция ISO 9001 указана в коллекции?", ["2015"]),
    ("Какая редакция ГОСТ Р 56939 указана?", ["2024"]),
    ("Какой статус присвоен IEC 61508?", ["условно"]),
    ("Какой статус присвоен стандарту Diátaxis?", ["ориентир"]),
    ("Какой стандарт даёт модель качества продукта (SQuaRE)?", ["25010"]),
    ("Какая версия SemVer указана?", ["2.0.0"]),
    ("Что нужно указывать для каждой строки каталога про редакцию?",
     ["редакц"]),
    ("В каком приложении SPEC проекта фиксируется применимость норм?",
     ["j", "прил. j", "spec-j", "приложении j"]),
    ("Что означает статус БАЗА?", ["из него взяты правила", "правила комплекта",
                                   "правила"]),
    ("Как часто сверяется дата для строк каталога (не старше)?", ["год", "года"]),
]


def ask(model, doc, question, timeout=180):
    prompt = ("Текст документа:\n\n" + doc + "\n\nВопрос: " + question +
              "\nОтветь одной фразой, кратко, по тексту документа.")
    body = json.dumps({
        "model": model, "prompt": prompt, "stream": False,
        "options": {"temperature": 0, "seed": 42, "num_predict": 40,
                    "num_ctx": 16384},
    }).encode()
    req = urllib.request.Request(API, data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    return {
        "answer": d.get("response", "").strip(),
        "prompt_tokens": d.get("prompt_eval_count"),
        "eval_count": d.get("eval_count"),
        "wall_s": round(time.time() - t0, 2),
        "load_ms": round(d.get("load_duration", 0) / 1e6, 1),
        "prompt_ms": round(d.get("prompt_eval_duration", 0) / 1e6, 1),
    }


def normalize(s):
    return re.sub(r"\s+", " ", s.lower().replace("ё", "е")).strip()


def score(answer, expected):
    a = normalize(answer)
    return int(any(normalize(e) in a for e in expected))


def main():
    argv = [a for a in sys.argv[1:] if not a.startswith("--qa=")]
    qa_path = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--qa=")), None)
    global QA
    if qa_path:
        QA = [tuple(x) for x in json.load(open(qa_path, encoding="utf-8"))]
    model, fa, fb = argv[0], argv[1], argv[2]
    la = argv[3] if len(argv) > 3 else "A"
    lb = argv[4] if len(argv) > 4 else "B"
    docs = {la: open(fa, encoding="utf-8").read(), lb: open(fb, encoding="utf-8").read()}
    rows, summary = [], {}
    for label in (la, lb):
        hit = 0
        ptoks, times = [], []
        for q, exp in QA:
            r = ask(model, docs[label], q)
            s = score(r["answer"], exp)
            hit += s
            ptoks.append(r["prompt_tokens"])
            times.append(r["wall_s"])
            rows.append({"model": model, "format": label, "q": q,
                         "expected": exp, "answer": r["answer"], "ok": s,
                         "prompt_tokens": r["prompt_tokens"],
                         "wall_s": r["wall_s"], "prompt_ms": r["prompt_ms"]})
            print(f'[{label}] {"OK " if s else "ERR"} {q[:52]:52s} -> {r["answer"][:60]}')
        summary[label] = {
            "accuracy": round(hit / len(QA), 2), "hits": hit, "n": len(QA),
            "prompt_tokens_mean": round(sum(ptoks) / len(ptoks), 1),
            "wall_s_mean": round(sum(times) / len(times), 2),
        }
    out = f"/tmp/comprehension-{model.replace(':', '-')}-{la}{lb}.json"
    json.dump({"summary": summary, "rows": rows}, open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\nsummary:", json.dumps(summary, ensure_ascii=False))
    print("saved:", out)


if __name__ == "__main__":
    main()
