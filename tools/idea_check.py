#!/usr/bin/env python3
"""Gate IDEA <-> SPEC: structure, principle map, PDF fingerprint.

Checks:
  - IDEA.md has informative status, principles, effectiveness and
    "relation to SPEC" sections and the machine blocks
    `idea:principles` / `idea:spec-map`;
  - every principle is mapped to an existing SPEC `REQ/INV/AC` or, for a
    meta-project with an external normative core, to an existing
    `REGULATION` section;
  - SPEC references IDEA; IDEA does not use normative keywords (`MUST`);
  - IDEA.pdf in the project root exists and carries `IDEA-SHA256:<sha256 of IDEA.md>`; if
    `pdftotext` is missing the fingerprint check is reported as SKIP.

Usage:
  python3 tools/idea_check.py --check --root <path>
Exit: 0 — clean (SKIP allowed), 1 — findings, 2 — error.
"""
import argparse
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys

IDEA_RE = r"<!--\s*idea:principles\s*-->(.*?)<!--\s*/idea:principles\s*-->"
MAP_RE = r"<!--\s*idea:spec-map\s*-->(.*?)<!--\s*/idea:spec-map\s*-->"
ID_RE = re.compile(r"^- `(I-\d+)`", re.M)
MAP_RE_LINE = re.compile(r"^\s*-\s*`(I-\d+)`\s*(?:→|->)\s*(.+)$")
TARGET_RE = re.compile(r"`([^`]+)`")
SPEC_ID_RE = re.compile(r"\b(?:REQ|INV|AC)-[A-Z0-9]+-[0-9]+\b")


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def spec_files(root):
    patterns = (
        "doc/SPEC/SPEC.md", "doc/SPEC/SPEC-*.md",
        "SPEC/SPEC.md", "SPEC/SPEC-*.md", "SPEC.md",
    )
    out = []
    for pat in patterns:
        out.extend(sorted(glob.glob(os.path.join(root, pat))))
    seen, files = set(), []
    for p in out:
        rel = os.path.relpath(p, root)
        if rel not in seen and os.path.basename(p).startswith(("SPEC", "SPEC-")):
            seen.add(rel)
            files.append(p)
    return files


def has_section(text, token):
    return re.search(r"^#{1,4}\s+" + re.escape(token) + r"(?:\.|\s)",
                     text, re.M) is not None


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print(f"idea-check: no directory: {root}", file=sys.stderr)
        return 2
    idea = os.path.join(root, "IDEA.md")
    specs = spec_files(root)
    legacy = os.path.join(root, "doc", "SPEC", "IDEA.md")
    if not os.path.isfile(idea):
        if not specs and not os.path.isfile(legacy):
            print("idea-check: SKIP (no IDEA.md and no SPEC)")
            return 0
        print("idea-check: FAIL")
        if os.path.isfile(legacy):
            print("IDEA-G01 legacy location doc/SPEC/IDEA.md: "
                  "move to root IDEA.md")
        else:
            print("IDEA-G01 missing root IDEA.md while SPEC exists")
        return 1
    text = read(idea)
    findings = []
    notes = []

    def add(code, msg):
        findings.append(f"{code} {msg}")

    # Structure and status.
    if "ИНФОРМАТИВНЫЙ" not in text:
        add("IDEA-G01", "IDEA.md: no ИНФОРМАТИВНЫЙ status")
    for label, pattern in (
        ("principles section", r"^##\s+.*Принципы"),
        ("effectiveness section", r"^##\s+.*Оценка эффективности"),
        ("SPEC link section", r"^##\s+.*Связь со SPEC"),
    ):
        if not re.search(pattern, text, re.M | re.I):
            add("IDEA-G01", f"IDEA.md: missing {label}")

    # Principles block.
    pm = re.search(IDEA_RE, text, re.S)
    principles = ID_RE.findall(pm.group(1)) if pm else []
    if not pm:
        add("IDEA-G02", "IDEA.md: missing idea:principles block")
    elif not principles:
        add("IDEA-G02", "IDEA.md: no principles `I-NN` in block")
    elif len(principles) != len(set(principles)):
        add("IDEA-G02", "IDEA.md: duplicate principle IDs")

    # Map block.
    mm = re.search(MAP_RE, text, re.S)
    mapping = {}
    if not mm:
        add("IDEA-G03", "IDEA.md: missing idea:spec-map block")
    else:
        for line in mm.group(1).splitlines():
            m = MAP_RE_LINE.match(line)
            if not m:
                continue
            pid, rhs = m.group(1), m.group(2)
            targets = TARGET_RE.findall(rhs)
            if not targets:
                add("IDEA-G03", f"{pid}: map line without backticked targets")
                continue
            mapping.setdefault(pid, []).extend(targets)

    for pid in principles:
        if pid not in mapping:
            add("IDEA-G03", f"{pid}: principle has no spec-map entry")
    for pid in mapping:
        if pid not in principles:
            add("IDEA-G03", f"{pid}: spec-map entry for unknown principle")

    # Check mapping targets against SPEC IDs and REGULATION sections.
    spec_text = "\n".join(read(p) for p in specs)
    spec_ids = set(SPEC_ID_RE.findall(spec_text))
    if specs and "IDEA" not in spec_text:
        add("IDEA-G08", "SPEC does not reference IDEA")
    if not specs:
        add("IDEA-G04", "no SPEC files found for spec-map validation")
    reg_path = os.path.join(root, "REGULATION.md")
    reg_text = read(reg_path)
    for pid, targets in sorted(mapping.items()):
        if not targets:
            add("IDEA-G04", f"{pid}: no targets")
        for target in targets:
            if target.startswith("REGULATION "):
                token = target.split("§", 1)[1].strip() if "§" in target else ""
                if not reg_text or not token or not has_section(reg_text, token):
                    add("IDEA-G04", f"{pid}: unknown target `{target}`")
            elif SPEC_ID_RE.fullmatch(target):
                if target not in spec_ids:
                    add("IDEA-G04", f"{pid}: target `{target}` not in SPEC")
            else:
                add("IDEA-G04", f"{pid}: unsupported target `{target}`")

    # Informative document must not contain normative MUST.
    body_no_code = re.sub(r"```.*?```", "", text, flags=re.S)
    body_no_code = re.sub(r"`[^`]*`", "", body_no_code)
    if re.search(r"\bMUST\b", body_no_code):
        add("IDEA-G07", "IDEA.md contains normative keyword MUST")

    # PDF artifact and source fingerprint.
    pdf = os.path.join(root, "IDEA.pdf")
    if not os.path.isfile(pdf) or os.path.getsize(pdf) == 0:
        add("IDEA-G05", "IDEA.pdf is missing or empty")
    else:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        marker = f"IDEA-SHA256:{digest}"
        extractor = shutil.which("pdftotext")
        if not extractor:
            notes.append("SKIP pdf fingerprint (pdftotext not found)")
        else:
            proc = subprocess.run([extractor, pdf, "-"],
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                add("IDEA-G06", "IDEA.pdf: pdftotext failed")
            elif marker not in proc.stdout:
                add("IDEA-G06",
                    "IDEA.pdf is stale: fingerprint does not match IDEA.md")

    print(f"idea-check: {os.path.relpath(idea, root)} "
          f"principles={len(principles)} mapped={len(mapping)}")
    for n in notes:
        print(f"  {n}")
    for f in findings:
        print(f"  {f}")
    if findings:
        print("idea-check: FAIL")
        return 1
    print("idea-check: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
