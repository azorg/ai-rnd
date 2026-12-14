#!/usr/bin/env python3
"""Rank GitHub search results for research 0014.

Input : doc/ai/research/artifacts/0014/raw.json.gz
Output: candidates.tsv (top N by relevance), summary.json, facets.tsv

Relevance is a transparent heuristic: matched tags from queries.tsv plus
keyword facets in name/description/topics. Stars only break ties inside a
tier; a marginal but relevant repo must not be lost because of low stars.
"""
import argparse
import gzip
import json
import math
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ART = os.path.join(ROOT, "doc/ai/research/artifacts/0014")

FACET_TERMS = {
    "SDD": ("spec-driven", "spec driven", "specification-driven", "spec-first",
            "spec kit", "sdd", "requirement", "traceability", "acceptance criteria",
            "rfc 2119", "ears", "user story", "prd"),
    "INSTR": ("agents.md", "claude.md", "cursor rules", "agent rules", "instructions",
              "constitution", "steering", "system prompt", "prompt", "guideline"),
    "AGENT": ("agentic", "coding agent", "ai coding", "software engineer agent",
              "agent harness", "coding harness", "orchestrator", "subagent",
              "multi-agent", "agent workflow", "autonomous agent", "claude code",
              "codex", "opencode"),
    "AUTO": ("autonomous", "self-improving", "human-in-the-loop", "minimal human",
             "auto", "ai scientist", "automated research", "r&d", "end-to-end"),
    "VERIFY": ("code review", "quality gate", "guardrail", "evaluation", "eval",
               "benchmark", "swe-bench", "test generation", "mutation", "static analysis",
               "linter", "ci/cd", "verification", "testing"),
    "CTX": ("context engineering", "memory", "agent skills", "skills", "rag",
            "retrieval", "index", "knowledge base", "prompt library"),
    "METHOD": ("methodology", "governance", "sdlc", "playbook", "framework",
               "template", "regulation", "process", "productivity", "best practices",
               "engineering", "workflow", "boilerplate", "starter"),
}
FACET_WEIGHT = {"SDD": 3.0, "INSTR": 3.0, "AGENT": 3.0, "AUTO": 2.0,
                "VERIFY": 2.0, "CTX": 2.0, "METHOD": 2.5}

NEGATIVE = (
    "free-for-dev", "interview", "leetcode", "course", "tutorial", "book",
    "awesome-llm", "paper list", "papers", "dataset", "cheat sheet", "roadmap",
    "job", "hiring", "prompt injection", "jailbreak", "uncensored",
)
COLLECTION = ("awesome", "curated list", "collection", "list of", "resources",
              "book", "papers", "course", "tutorial")
TOOL = ("cli", "tool", "toolkit", "agent", "assistant", "extension", "plugin",
        "server", "framework", "sdk", "library", "app")
METHOD = ("methodology", "method", "workflow", "process", "playbook", "template",
          "guidelines", "rules", "sdd", "spec-driven", "specification", "boilerplate")
RESEARCH = ("benchmark", "dataset", "evaluation", "eval", "paper", "survey", "research")

CJK = re.compile(r"[\u4e00-\u9fff]")
CYR = re.compile(r"[\u0400-\u04ff]")


def norm(text):
    return (text or "").lower()


def classify(desc, topics):
    blob = norm(desc) + " " + " ".join(topics or [])
    if any(w in blob for w in COLLECTION):
        return "collection"
    if any(w in blob for w in RESEARCH):
        return "research"
    if any(w in blob for w in METHOD):
        return "method"
    if any(w in blob for w in TOOL):
        return "tool"
    return "other"


def facet_hits(blob):
    hits = []
    for facet, terms in FACET_TERMS.items():
        n = sum(1 for t in terms if t in blob)
        if n:
            hits.append((facet, n))
    return hits


def tier(stars):
    if stars >= 10000:
        return "S"
    if stars >= 2000:
        return "A"
    if stars >= 200:
        return "B"
    if stars >= 20:
        return "C"
    return "D"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=200)
    args = ap.parse_args()
    path = os.path.join(ART, "raw.json.gz")
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        data = json.load(fh)

    repos = {}
    tag_hits = defaultdict(set)
    for q in data["queries"]:
        tags = [t.strip() for t in q["tags"].split(",") if t.strip()]
        for item in q["items"]:
            name = item["full_name"]
            rec = repos.get(name)
            if rec is None:
                rec = dict(item)
                rec["queries"] = []
                rec["tags"] = set()
                repos[name] = rec
            rec["queries"].append(q["qid"])
            rec["tags"].update(tags)
            # keep the freshest star count seen in any query
            rec["stargazers_count"] = max(rec.get("stargazers_count") or 0,
                                          item.get("stargazers_count") or 0)

    rows = []
    for name, r in repos.items():
        desc = r.get("description") or ""
        topics = r.get("topics") or []
        blob = norm(name.replace("/", " ")) + " " + norm(desc) + " " + " ".join(topics)
        fhits = facet_hits(blob)
        tags = r.get("tags", set())
        relevance = 0.0
        # Query tag hits are stronger evidence than free-text keyword hits.
        relevance += 4.0 * len(tags)
        for facet, n in fhits:
            relevance += FACET_WEIGHT[facet] * min(n, 3)
        for w in NEGATIVE:
            if w in blob:
                relevance -= 4.0
        stars = int(r.get("stargazers_count") or 0)
        created = (r.get("created_at") or "")[:10]
        age_months = 0.0
        if created:
            try:
                age_months = (datetime.now(timezone.utc)
                              - datetime.fromisoformat(created + "T00:00:00Z")
                              ).total_seconds() / (86400 * 30.44)
            except ValueError:
                pass
        r["_spm_avg"] = round(stars / max(age_months, 1.0), 1)
        relevance -= 1.5 * math.log10(stars + 1)
        archived = bool(r.get("archived"))
        if archived:
            relevance -= 2.0
        pushed = (r.get("pushed_at") or "")[:10]
        fresh = 1.0 if pushed >= "2025-12-01" else 0.0
        score = round(relevance + fresh, 2)
        r["_score"] = score
        r["_tags"] = ",".join(sorted(tags))
        r["_facets"] = ",".join(f for f, _ in sorted(fhits, key=lambda x: -x[1]))
        r["_kind"] = classify(desc, topics)
        r["_tier"] = tier(stars)
        r["_pushed"] = pushed
        rows.append(r)

    rows.sort(key=lambda r: (-r["_score"], -int(r.get("stargazers_count") or 0)))
    cols = ("full_name", "html_url", "stargazers_count", "forks_count",
            "_tier", "_score", "_spm_avg", "_kind", "_tags", "_facets",
            "_pushed", "language", "archived", "description")
    out = os.path.join(ART, "candidates.tsv")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\t".join(c.lstrip("_") if c.startswith("_") else c for c in cols) + "\n")
        for r in rows[:args.top]:
            vals = []
            for c in cols:
                v = r.get(c)
                if isinstance(v, bool):
                    v = "1" if v else "0"
                v = "" if v is None else str(v)
                vals.append(v.replace("\t", " ").replace("\n", " "))
            fh.write("\t".join(vals) + "\n")

    # summary: unique repos per facet / tier / kind, plus language layers
    def counts(key):
        d = defaultdict(int)
        for r in rows:
            if key == "facet":
                for f in (r["_facets"] or "none").split(","):
                    d[f] += 1
            elif key == "lang":
                blob = norm(r.get("description")) + " " + " ".join(r.get("topics") or [])
                if CYR.search(r.get("description") or "") or CYR.search(" ".join(r.get("topics") or [])):
                    d["ru"] += 1
                elif CJK.search(r.get("description") or "") or CJK.search(" ".join(r.get("topics") or [])):
                    d["zh"] += 1
                else:
                    d["en"] += 1
            else:
                d[r["_" + key]] += 1
        return dict(sorted(d.items(), key=lambda x: (-x[1], x[0])))

    summary = {
        "generated_at": data["generated_at"],
        "queries": len(data["queries"]),
        "unique_repos": len(rows),
        "candidates_written": min(args.top, len(rows)),
        "tier": counts("tier"),
        "kind": counts("kind"),
        "facet": counts("facet"),
        "lang": counts("lang"),
        "relevant_marginal": [r["full_name"] for r in rows
                              if r["_tier"] in ("C", "D") and r["_score"] >= 8],
    }
    with open(os.path.join(ART, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    sys.exit(main())
