#!/usr/bin/env python3
"""Change package gate: proposal + spec delta + tasks (research 0014).

Usage:
  python3 tools/change_check.py --check [--root PATH]
  python3 tools/change_check.py --archive CHG-0001 [--root PATH]

Codes: CHG-01..CHG-06. Exit: 0 clean, 1 findings, 2 usage/error.
"""
import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys

ID_RE = re.compile(r"\bCHG-\d{4}\b")
REQ_RE = re.compile(r"\b(?:REQ|INV)-[A-Z0-9]+-\d+\b")
AC_RE = re.compile(r"\bAC-[A-Z0-9]+-\d+\b")
TC_RE = re.compile(r"\bTC-[A-Z0-9]+-\d+\b")
STATUSES = {"DRAFT", "READY", "APPLIED", "ARCHIVED"}
REQUIRED = ("CHG", "Статус", "Владелец", "Дата", "Решение", "Основание")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def field(text, name):
    m = re.search(r"^\|\s*" + re.escape(name) + r"\s*\|\s*([^|]*?)\s*\|", text, re.M)
    return m.group(1).strip() if m else ""


def sections(text):
    out = {}
    cur = None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip().upper()
            out.setdefault(cur, [])
        elif cur:
            out[cur].append(line)
    return out


def blocks(lines):
    out, cur = [], None
    for line in lines:
        if line.startswith("### "):
            if cur is not None:
                out.append(cur)
            cur = [line]
        elif cur is not None:
            cur.append(line)
    if cur is not None:
        out.append(cur)
    return ["\n".join(b) for b in out]


def check_package(path):
    bad = []
    prop = os.path.join(path, "proposal.md")
    delta = os.path.join(path, "spec-delta.md")
    tasks = os.path.join(path, "tasks.md")
    for f in (prop, delta, tasks):
        if not os.path.isfile(f) or os.path.getsize(f) == 0:
            bad.append(f"CHG-01 missing/empty: {f}")
    if bad:
        return bad
    ptext, dtext, ttext = read(prop), read(delta), read(tasks)
    cid = field(ptext, "CHG")
    status = field(ptext, "Статус").upper()
    if not ID_RE.fullmatch(cid or ""):
        bad.append(f"CHG-01 proposal CHG invalid: {cid!r}")
    elif os.path.basename(path)[:4] != cid.split("-")[1]:
        bad.append(f"CHG-01 dir prefix != {cid}: {os.path.basename(path)}")
    if status not in STATUSES:
        bad.append(f"CHG-02 status invalid: {status!r}")
    for name in REQUIRED:
        if not field(ptext, name) or field(ptext, name).startswith("<"):
            bad.append(f"CHG-02 proposal field empty: {name}")
    sec = sections(dtext)
    if not any(sec.get(k) for k in ("ADDED", "MODIFIED", "REMOVED")):
        bad.append("CHG-03 no ADDED/MODIFIED/REMOVED sections")
        return bad
    seen = set()
    for name in ("ADDED", "MODIFIED", "REMOVED"):
        for block in blocks(sec.get(name, [])):
            ids = REQ_RE.findall(block)
            if not ids:
                bad.append(f"CHG-03 {name}: block without REQ/INV: {block.splitlines()[0][:60]}")
            for ident in ids:
                if ident in seen:
                    bad.append(f"CHG-03 duplicate id: {ident}")
                seen.add(ident)
            if name in ("ADDED", "MODIFIED"):
                if not AC_RE.search(block):
                    bad.append(f"CHG-03 {name}: no AC in {block.splitlines()[0][:50]}")
                if not TC_RE.search(block) and not TC_RE.search(ttext):
                    bad.append(f"CHG-03 {name}: no TC for {block.splitlines()[0][:50]}")
                if name == "MODIFIED" and ("До:" not in block or "После:" not in block):
                    bad.append(f"CHG-03 MODIFIED without До/После: {block.splitlines()[0][:50]}")
            if name == "REMOVED" and "Причина:" not in block:
                bad.append(f"CHG-03 REMOVED without Причина: {block.splitlines()[0][:50]}")
    if not TC_RE.search(ttext):
        bad.append("CHG-04 tasks: no TC-*")
    derived = sections(ptext).get("2A. ПРОИЗВОДНОЕ ТРЕБОВАНИЕ", [])
    if not any(line.strip() and not line.strip().startswith("#") for line in derived):
        bad.append("CHG-06 proposal: no section 2a «Производное требование»")
    if status == "APPLIED":
        if "НЕ НАЧАТО" in ttext or "[ ]" in ttext:
            bad.append("CHG-04 APPLIED with unfinished tasks")
        if "Приёмка" not in ttext:
            bad.append("CHG-04 APPLIED without acceptance table")
    return bad


def find_active(root):
    base = os.path.join(root, "doc/ai/changes")
    if not os.path.isdir(base):
        return []
    out = []
    for name in sorted(os.listdir(base)):
        p = os.path.join(base, name)
        if os.path.isdir(p) and name != "archive" and re.match(r"^\d{4}-", name):
            out.append(p)
    return out


def archive(root, cid):
    for path in find_active(root):
        prop = os.path.join(path, "proposal.md")
        if os.path.isfile(prop) and field(read(prop), "CHG") == cid:
            bad = check_package(path)
            if bad:
                for b in bad:
                    print(b)
                return 1
            dest = os.path.join(root, "doc/ai/changes/archive",
                                dt.date.today().isoformat() + "-" + os.path.basename(path))
            if os.path.exists(dest):
                print(f"CHG-05 archive exists: {dest}")
                return 1
            try:
                subprocess.run(["git", "-C", root, "mv", path, dest], check=True,
                               capture_output=True, text=True)
            except Exception:
                shutil.move(path, dest)
            print(f"archived: {cid} -> {dest}")
            return 0
    print(f"CHG-01 package not found: {cid}")
    return 1


def spec_diff_ids(root):
    """REQ/AC/INV ids added or edited in doc/SPEC since HEAD (incl. untracked)."""
    import glob
    changed_ids = set()
    def collect(text):
        return set(re.findall(
            r"\b(?:REQ|AC|INV)-[A-Z0-9]+-\d+\b", text or ""))
    for path in sorted(glob.glob(os.path.join(root, "doc", "SPEC", "*.md"))):
        rel = os.path.relpath(path, root)
        try:
            p = subprocess.run(["git", "-C", root, "diff", "-U0", "HEAD", "--", rel],
                               capture_output=True, text=True)
        except Exception:
            return None
        cur = read(path)
        if p.returncode == 0 and p.stdout.strip():
            lines = p.stdout.splitlines()
            before = "\n".join(l[1:] for l in lines
                                if l.startswith("-") and not l.startswith("---"))
            after = "\n".join(l[1:] for l in lines
                               if l.startswith("+") and not l.startswith("+++"))
            added = collect(after) - collect(before)
            changed_ids |= added
        # untracked SPEC file: all ids are new
        q = subprocess.run(["git", "-C", root, "ls-files", "--others",
                            "--exclude-standard", "--", rel],
                           capture_output=True, text=True)
        if q.returncode == 0 and q.stdout.strip():
            changed_ids |= collect(cur)
    return changed_ids


def package_ids(path):
    ids = set()
    for name in ("proposal.md", "spec-delta.md"):
        p = os.path.join(path, name)
        if os.path.isfile(p):
            ids |= set(REQ_RE.findall(read(p))) | set(AC_RE.findall(read(p)))
    return ids


def check_spec_delta(root):
    """CHG-07: changed REQ/AC/INV in doc/SPEC must belong to an active package."""
    changed = spec_diff_ids(root)
    if not changed:
        return []
    covered = set()
    for path in find_active(root):
        covered |= package_ids(path)
    missing = sorted(changed - covered)
    if not missing:
        return []
    return [f"CHG-07: changed SPEC ids outside active CHG package: "
            + ", ".join(missing[:8])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--archive", metavar="CHG")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--no-spec-diff", action="store_true",
                    help="skip CHG-07 (SPEC diff coverage) check")
    args = ap.parse_args()
    if args.archive:
        return archive(args.root, args.archive)
    bad = []
    for path in find_active(args.root):
        bad.extend(f"{os.path.basename(path)}: {b}" for b in check_package(path))
    if not args.no_spec_diff:
        bad.extend(check_spec_delta(args.root))
    for b in bad:
        print(b)
    print(f"change-check: packages={len(find_active(args.root))}, findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
