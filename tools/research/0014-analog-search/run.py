#!/usr/bin/env python3
"""GitHub analog search for research 0014.

Reads queries.tsv, calls GitHub Search API, stores a compact snapshot.
Reproducible: same queries, but stars/pushed_at change over time.

Usage:
  python3 tools/research/0014-analog-search/run.py [--out DIR] [--per-page N]

Auth: set GITHUB_TOKEN to raise rate limits (search: 30/min instead of 10/min).
Without a token the script sleeps between requests and respects 403/429.
"""
import argparse
import gzip
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DEFAULT_OUT = os.path.join(ROOT, "doc/ai/research/artifacts/0014")
FIELDS = (
    "full_name", "html_url", "description", "stargazers_count", "forks_count",
    "open_issues_count", "language", "topics", "created_at", "pushed_at",
    "updated_at", "archived", "fork", "default_branch", "homepage",
)


def read_queries(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 6:
                raise SystemExit(f"bad query row: {line!r}")
            qid, facet, lang, query, sort, tags = parts[:6]
            rows.append({"qid": qid, "facet": facet, "lang": lang,
                         "query": query, "sort": sort, "tags": tags})
    return rows


def api_get(url, token):
    headers = {
        "User-Agent": "ai-rnd-research-0014",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.load(resp)


def compact(item):
    out = {k: item.get(k) for k in FIELDS}
    lic = item.get("license") or {}
    out["license"] = lic.get("spdx_id")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--per-page", type=int, default=100)
    ap.add_argument("--sleep", type=float, default=0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    # Unauthenticated search is 10 req/min; keep a safe interval.
    interval = args.sleep or (0.8 if token else 6.5)
    qpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "queries.tsv")
    queries = read_queries(qpath)
    rawdir = os.path.join(args.out, "raw")
    os.makedirs(rawdir, exist_ok=True)

    combined = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "auth": bool(token), "queries": []}
    failures = 0
    for i, q in enumerate(queries, 1):
        fpath = os.path.join(rawdir, f"{q['qid']}.json")
        if os.path.exists(fpath) and not args.force:
            with open(fpath, encoding="utf-8") as fh:
                record = json.load(fh)
            combined["queries"].append(record)
            print(f"{q['qid']} skip (already fetched)")
            continue
        url = ("https://api.github.com/search/repositories?q="
               + urllib.parse.quote(q["query"])
               + f"&sort={q['sort']}&order=desc&per_page={args.per_page}")
        for attempt in range(6):
            try:
                data = api_get(url, token)
                break
            except urllib.error.HTTPError as exc:
                if exc.code in (403, 429):
                    reset = exc.headers.get("X-RateLimit-Reset")
                    wait = max(10, int(reset) - int(time.time()) + 2) if reset else 30
                    wait = min(wait, 120)
                    print(f"{q['qid']}: {exc.code}, wait {wait}s", file=sys.stderr)
                    time.sleep(wait)
                    continue
                if exc.code == 422:
                    print(f"{q['qid']}: 422 invalid query: {q['query']}", file=sys.stderr)
                    data = {"total_count": 0, "items": [], "error": "422"}
                    break
                raise
            except (urllib.error.URLError, TimeoutError, http.client.HTTPException,
                    ConnectionError) as exc:
                print(f"{q['qid']}: network {exc}, retry", file=sys.stderr)
                time.sleep(10)
        else:
            failures += 1
            print(f"{q['qid']}: giving up", file=sys.stderr)
            continue

        items = [compact(x) for x in data.get("items", [])]
        record = {"qid": q["qid"], "facet": q["facet"], "lang": q["lang"],
                  "query": q["query"], "sort": q["sort"], "tags": q["tags"],
                  "total_count": data.get("total_count", 0),
                  "fetched_at": combined["generated_at"],
                  "items": items}
        with open(fpath, "w", encoding="utf-8") as fh:
            json.dump(record, fh, ensure_ascii=False, indent=1)
        combined["queries"].append(record)
        print(f"{q['qid']} {q['facet']:<6} total={record['total_count']:>8} kept={len(items):>3}")
        if i < len(queries):
            time.sleep(interval)

    with gzip.open(os.path.join(args.out, "raw.json.gz"), "wt", encoding="utf-8") as fh:
        json.dump(combined, fh, ensure_ascii=False)
    print(f"queries={len(queries)} failures={failures} -> {args.out}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
