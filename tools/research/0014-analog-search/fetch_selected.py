#!/usr/bin/env python3
"""Fetch metadata and READMEs for the curated analog set (research 0014).

Uses candidates.tsv when possible; otherwise GitHub REST /repos/{name}.
README is taken from raw.githubusercontent.com (no API quota).
"""
import csv
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "doc/ai/research/artifacts/0014")
HERE = os.path.dirname(os.path.abspath(__file__))
README_NAMES = ("README.md", "readme.md", "README.MD", "Readme.md",
                "README.rst", "README.txt", "README", "README_EN.md")


def load_candidates():
    idx = {}
    path = os.path.join(ART, "candidates.tsv")
    if not os.path.exists(path):
        return idx
    csv.field_size_limit(10**7)
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            idx[row["full_name"]] = row
    return idx


def api_get(url, token):
    headers = {"User-Agent": "ai-rnd-research-0014",
               "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def get_repo(name, token):
    try:
        d = api_get("https://api.github.com/repos/" + name, token)
    except urllib.error.HTTPError as exc:
        print(f"{name}: metadata {exc.code}", file=sys.stderr)
        return None
    lic = d.get("license") or {}
    return {
        "full_name": d["full_name"], "html_url": d["html_url"],
        "description": d.get("description"), "stargazers_count": d.get("stargazers_count"),
        "forks_count": d.get("forks_count"), "language": d.get("language"),
        "topics": d.get("topics") or [], "created_at": d.get("created_at"),
        "pushed_at": d.get("pushed_at"), "archived": d.get("archived"),
        "default_branch": d.get("default_branch", "main"),
        "license": lic.get("spdx_id"),
    }


def get_readme(name, branch):
    for br in [branch, "main", "master"]:
        if not br:
            continue
        for fn in README_NAMES:
            url = f"https://raw.githubusercontent.com/{name}/{br}/{fn}"
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": "ai-rnd-research-0014"})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return fn, resp.read().decode("utf-8", "replace")
            except urllib.error.HTTPError:
                continue
            except Exception as exc:  # noqa: BLE001 - network fallback
                print(f"{name}: readme {exc}", file=sys.stderr)
                return None, ""
    return None, ""


def main():
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    idx = load_candidates()
    with open(os.path.join(HERE, "selected.tsv"), encoding="utf-8") as fh:
        rows = [r for r in fh.read().splitlines()
                if r and not r.startswith("#")][1:]
    selected = []
    excerpts = {}
    for line in rows:
        name, group, why = line.split("\t")[:3]
        meta = idx.get(name)
        if meta:
            meta = {
                "full_name": meta["full_name"], "html_url": meta["html_url"],
                "description": meta["description"],
                "stargazers_count": int(meta["stargazers_count"] or 0),
                "forks_count": int(meta["forks_count"] or 0),
                "language": meta["language"], "pushed_at": meta["pushed"],
                "archived": meta["archived"] == "1",
                "default_branch": "main",
                "license": None,
            }
        else:
            meta = get_repo(name, token)
            if not meta:
                continue
            time.sleep(0.5)
        fn, text = get_readme(name, meta["default_branch"])
        if text:
            excerpts[name] = {"file": fn, "chars": len(text),
                              "source": meta["html_url"],
                              "excerpt": text[:6000]}
        meta.update({"group": group, "why": why, "readme_file": fn,
                     "readme_chars": len(text)})
        selected.append(meta)
        print(f"{name:<55} stars={meta['stargazers_count']:>7} readme={len(text):>6} {fn}")
        time.sleep(0.6)
    with open(os.path.join(ART, "selected.json"), "w", encoding="utf-8") as fh:
        json.dump(selected, fh, ensure_ascii=False, indent=2)
    with gzip.open(os.path.join(ART, "readme-excerpts.json.gz"), "wt",
                   encoding="utf-8") as fh:
        json.dump(excerpts, fh, ensure_ascii=False, indent=1)
    print(f"selected={len(selected)} excerpts={len(excerpts)}")


if __name__ == "__main__":
    sys.exit(main())
