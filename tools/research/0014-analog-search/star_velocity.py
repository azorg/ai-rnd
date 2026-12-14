#!/usr/bin/env python3
"""Star velocity for the curated landscape (research 0014).

Metric requested by the owner: "stars per month after the first 10% of stars".
GitHub does not expose star history in the repo object, but the stargazers
endpoint can return `starred_at` with the `vnd.github.star+json` media type.
We fetch the page that contains the 10% percentile and measure the rate from
that timestamp to the snapshot date.

This is one API request per repository (not a full history crawl). For repos
whose 10% page exceeds the 400-page stargazers cap the metric is `n/a`.
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "doc/ai/research/artifacts/0014")
PER_PAGE = 100
CAP_PAGE = 400


def api_get(url, token):
    headers = {"User-Agent": "ai-rnd-research-0014",
               "Accept": "application/vnd.github.star+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.load(resp), resp.headers


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def months_between(a, b):
    return (b - a).total_seconds() / (86400 * 30.44)


def fetch_t10(repo, stars, token, retries=5):
    target = max(1, math.ceil(0.1 * stars))
    page = math.ceil(target / PER_PAGE)
    if page > CAP_PAGE:
        return None, "page>cap"
    idx = (target - 1) % PER_PAGE
    url = (f"https://api.github.com/repos/{repo}/stargazers"
           f"?per_page={PER_PAGE}&page={page}")
    for attempt in range(retries):
        try:
            items, _ = api_get(url, token)
            if not items:
                return None, "empty"
            if idx >= len(items):
                idx = len(items) - 1
            item = items[idx]
            ts = item.get("starred_at") if isinstance(item, dict) else None
            if not ts:
                return None, "no starred_at"
            return parse_ts(ts), None
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                reset = exc.headers.get("X-RateLimit-Reset")
                wait = max(5, int(reset) - int(time.time()) + 2) if reset else 30
                print(f"{repo}: {exc.code}, wait {min(wait, 120)}s", file=sys.stderr)
                time.sleep(min(wait, 120))
                continue
            return None, f"http {exc.code}"
        except Exception as exc:  # noqa: BLE001 - network fallback
            print(f"{repo}: {exc}", file=sys.stderr)
            time.sleep(5)
    return None, "retries"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--now", default="")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    now = (datetime.fromisoformat(args.now).replace(tzinfo=timezone.utc)
           if args.now else datetime.now(timezone.utc))

    path = os.path.join(ART, "landscape.tsv")
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))
    if args.limit:
        rows = rows[:args.limit]

    out = []
    for i, r in enumerate(rows, 1):
        repo = r["repo"]
        stars = int(r["stars"])
        created = parse_ts(r["created"] + "T00:00:00Z")
        age_months = months_between(created, now)
        avg = stars / max(age_months, 1.0)
        t10, err = fetch_t10(repo, stars, token)
        if t10:
            m = months_between(t10, now)
            spm10 = (stars * 0.9) / max(m, 0.5)
            note = ""
            at10 = t10.date().isoformat()
        else:
            spm10 = None
            note = err or ""
            at10 = ""
        maturity = "new" if age_months < 3 else ("young" if age_months < 12 else "mature")
        out.append({**r, "age_months": round(age_months, 1),
                    "spm_avg": round(avg, 1),
                    "spm_after10": (round(spm10, 1) if spm10 is not None else ""),
                    "t10": at10, "maturity": maturity, "vel_note": note})
        print(f"{i:2}/{len(rows)} {repo:<55} stars={stars:>7} "
              f"avg={avg:8.1f} after10={spm10 if spm10 is None else round(spm10,1)} {note}")
        time.sleep(args.sleep)

    cols = ["repo", "family", "verdict", "stars", "created", "age_months",
            "spm_avg", "spm_after10", "t10", "maturity", "vel_note", "url"]
    with open(os.path.join(ART, "velocity.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in out:
            fh.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")
    ok = [r for r in out if r["spm_after10"] != ""]
    ok.sort(key=lambda r: -float(r["spm_after10"]))
    print("\nTop by stars/month after first 10%:")
    for r in ok[:15]:
        print(f"  {r['spm_after10']:>8} {r['repo']:<55} stars={r['stars']:>7}")
    print(f"wrote {os.path.join(ART, 'velocity.tsv')} (exact={len(ok)}/{len(out)})")


if __name__ == "__main__":
    sys.exit(main())
