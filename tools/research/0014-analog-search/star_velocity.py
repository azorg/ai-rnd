#!/usr/bin/env python3
"""Star velocity for the curated landscape (research 0014).

Owner metric: "stars per month after the first 10% of stars". Uses the
privacy-safe GitHub endpoint `GET /repos/{owner}/{repo}/stargazers/history`
(weekly totals, newest first), so the exact 10% point can be located
without user data and without the old 40k stargazers cap.

The script walks history pages backward until 90% of current stars are
covered (i.e. the oldest 10% is reached), finds the week/day where 10% was
crossed, and divides the remaining stars by the months since that moment.

Output: artifacts/0014/velocity.tsv and star-history.json.gz (snapshot).
"""
import argparse
import csv
import gzip
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "doc/ai/research/artifacts/0014")
PER_PAGE = 30          # weeks per page (API maximum)
MAX_PAGES = 100        # ~57 years, per API docs


def api_get(url, token, retries=5):
    headers = {"User-Agent": "ai-rnd-research-0014",
               "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                reset = exc.headers.get("X-RateLimit-Reset")
                wait = max(5, int(reset) - int(time.time()) + 2) if reset else 30
                print(f"{url}: {exc.code}, wait {min(wait, 120)}s", file=sys.stderr)
                time.sleep(min(wait, 120))
                continue
            raise
        except Exception as exc:  # noqa: BLE001 - network fallback
            print(f"{url}: {exc}, retry", file=sys.stderr)
            time.sleep(5)
    raise RuntimeError("retries exhausted")


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def months_between(a, b):
    return (b - a).total_seconds() / (86400 * 30.44)


def fetch_history(repo, stars, token):
    """Return (weeks oldest->newest, note). Stops after 90% coverage."""
    weeks, total = [], 0
    target = 0.9 * stars
    for page in range(1, MAX_PAGES + 1):
        url = (f"https://api.github.com/repos/{repo}/stargazers/history"
               f"?per_page={PER_PAGE}&page={page}")
        data = api_get(url, token)
        if not data:
            break
        weeks.extend(data)
        total += sum(int(w.get("total") or 0) for w in data)
        if total >= target:
            break
        if len(data) < PER_PAGE:
            break
    if not weeks:
        return [], "empty history"
    weeks.sort(key=lambda w: int(w["week"]))
    return weeks, ("ok" if total >= target else f"short history {total}/{stars}")


def locate_10pct(weeks, stars):
    target = 0.1 * stars
    cum = 0
    for w in weeks:
        days = w.get("days") or []
        total = int(w.get("total") or sum(days))
        if cum + total >= target:
            add = 0
            for i, d in enumerate(days):
                d = int(d or 0)
                if cum + add + d >= target:
                    frac = (target - cum - add) / max(d, 1)
                    return int(w["week"]) + i * 86400 + frac * 86400, w, i
                add += d
            return int(w["week"]) + 7 * 86400, w, 7
        cum += total
    return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.15)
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

    out, history = [], {}
    for i, r in enumerate(rows, 1):
        repo = r["repo"]
        stars = int(r["stars"])
        created = parse_ts(r["created"] + "T00:00:00Z")
        age_months = months_between(created, now)
        avg = stars / max(age_months, 1.0)
        note = ""
        t10 = None
        weeks = []
        try:
            weeks, note = fetch_history(repo, stars, token)
            history[repo] = {"stars": stars, "weeks": weeks, "note": note}
            t10, _, _ = locate_10pct(weeks, stars) if weeks else (None, None, None)
        except Exception as exc:  # noqa: BLE001 - keep the snapshot usable
            note = f"error {type(exc).__name__}"
            print(f"{repo}: {note} {exc}", file=sys.stderr)

        if t10:
            t10dt = datetime.fromtimestamp(t10, tz=timezone.utc)
            window = months_between(t10dt, now)
            spm10 = (stars * 0.9) / max(window, 0.05)
            at10 = t10dt.date().isoformat()
        else:
            window, spm10, at10 = None, None, ""
        maturity = "new" if age_months < 3 else ("young" if age_months < 12 else "mature")
        out.append({**r,
                    "age_months": round(age_months, 2),
                    "spm_avg": round(avg, 1),
                    "spm_after10": (round(spm10, 1) if spm10 is not None else ""),
                    "t10": at10,
                    "window_months": (round(window, 2) if window is not None else ""),
                    "maturity": maturity, "vel_note": note})
        print(f"{i:2}/{len(rows)} {repo:<55} stars={stars:>7} "
              f"avg={avg:8.1f} after10={spm10 if spm10 is None else round(spm10,1)} "
              f"t10={at10} {note}")
        time.sleep(args.sleep)

    cols = ["repo", "family", "verdict", "stars", "created", "age_months",
            "spm_avg", "spm_after10", "t10", "window_months", "maturity",
            "vel_note", "url"]
    with open(os.path.join(ART, "velocity.tsv"), "w", encoding="utf-8") as fh:
        fh.write("\t".join(cols) + "\n")
        for r in out:
            fh.write("\t".join(str(r.get(c, "")) for c in cols) + "\n")
    with gzip.open(os.path.join(ART, "star-history.json.gz"), "wt",
                   encoding="utf-8") as fh:
        json.dump({"fetched_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "repos": history}, fh, ensure_ascii=False)

    ok = [r for r in out if r["spm_after10"] != ""]
    ok.sort(key=lambda r: -float(r["spm_after10"]))
    print("\nTop by stars/month after first 10%:")
    for r in ok[:15]:
        print(f"  {r['spm_after10']:>9} {r['repo']:<55} stars={r['stars']:>7} "
              f"t10={r['t10']} window={r['window_months']}mo")
    print(f"wrote velocity.tsv (exact={len(ok)}/{len(out)})")


if __name__ == "__main__":
    sys.exit(main())
