#!/usr/bin/env python3
"""Evidence pack: run a command, fingerprint tested files, detect STALE.

Usage:
  python3 tools/evidence.py record --plan 0005 --ac AC-X-1 --risk "..." \
      [--files a,b] -- <command...>
  python3 tools/evidence.py check [--file PATH]

Fingerprint = SHA-256 of sorted `path:sha256(file)` for the recorded files.
Commits do not stale evidence; a change to a recorded file does.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import subprocess
import sys

AC_RE = re.compile(r"^AC-[A-Z0-9]+-\d+$")
PLAN_RE = re.compile(r"^\d{4}$")
HEADER = ("id", "date", "plan", "ac", "command", "exit", "duration_s", "head",
          "files", "fingerprint", "artifact", "residual_risk", "verifier")


def sh(args, cwd):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    except Exception:
        return None


def git(root, *args):
    p = sh(["git"] + list(args), root)
    return p.stdout.strip() if p and p.returncode == 0 else ""


def file_hash(root, path):
    p = os.path.join(root, path)
    if not os.path.isfile(p):
        return "missing"
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(root, files):
    parts = [f"{f}:{file_hash(root, f)}" for f in files]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def changed_files(root):
    out = git(root, "diff", "--name-only", "HEAD").splitlines()
    out += git(root, "ls-files", "--others", "--exclude-standard").splitlines()
    return sorted({x for x in out if x})


def read_rows(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            p = line.split("\t")
            if len(p) != len(HEADER):
                rows.append((n, None, p))
            else:
                rows.append((n, dict(zip(HEADER, p)), p))
    return rows


def record(args):
    root = os.path.abspath(args.root) if args.root else os.getcwd()
    if not os.path.isdir(root):
        print(f"EV-01 root is not a directory: {root}")
        return 2
    plan, ac = args.plan, args.ac
    if not PLAN_RE.match(plan):
        print("EV-01 plan must be NNNN")
        return 1
    if not AC_RE.match(ac):
        print("EV-01 ac must be AC-...")
        return 1
    if not args.command:
        print("EV-01 command is empty")
        return 1
    files = ([x.strip() for x in args.files.split(",") if x.strip()]
             if args.files else changed_files(root))
    started = dt.datetime.now()
    proc = subprocess.run(args.command, cwd=root, capture_output=True, text=True)
    dur = (dt.datetime.now() - started).total_seconds()
    eid = "EV-" + started.strftime("%Y%m%d-%H%M%S") + f"-{os.getpid() % 1000:03d}"
    art = args.artifact or os.path.join("doc/ai/qa/artifacts", eid + ".log")
    art_path = art if os.path.isabs(art) else os.path.join(root, art)
    os.makedirs(os.path.dirname(art_path), exist_ok=True)
    with open(art_path, "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(args.command) + "\n")
        fh.write(f"exit={proc.returncode} duration={dur:.3f}s\n")
        fh.write("--- stdout ---\n" + proc.stdout)
        fh.write("--- stderr ---\n" + proc.stderr)
    row = {
        "id": eid, "date": started.date().isoformat(), "plan": plan, "ac": ac,
        "command": " ".join(args.command).replace("\t", " ").replace("\n", " "),
        "exit": str(proc.returncode), "duration_s": f"{dur:.3f}",
        "head": git(root, "rev-parse", "--short=12", "HEAD") or "nogit",
        "files": ",".join(files),
        "fingerprint": fingerprint(root, files),
        "artifact": art if not os.path.isabs(art) else os.path.relpath(art, root),
        "residual_risk": args.risk.replace("\t", " ").replace("\n", " "),
        "verifier": args.verifier,
    }
    path = args.file if os.path.isabs(args.file) else os.path.join(root, args.file)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.isfile(path)
    with open(path, "a", encoding="utf-8") as fh:
        if new:
            fh.write("#" + "\t".join(HEADER) + "\n")
        fh.write("\t".join(row[c] for c in HEADER) + "\n")
    print(f"evidence: {eid} exit={proc.returncode} files={len(files)}")
    return 0 if proc.returncode == 0 else 1


def check(args):
    root = args.root
    path = args.file if os.path.isabs(args.file) else os.path.join(root, args.file)
    bad = []
    rows = read_rows(path)
    latest = {}
    for n, rec, raw in rows:
        if rec is not None:
            latest[(rec.get("plan"), rec.get("ac"))] = rec.get("id")
    for n, rec, raw in rows:
        if rec is None:
            bad.append(f"EV-02 line {n}: {len(raw)} cols")
            continue
        if rec.get("id") != latest.get((rec.get("plan"), rec.get("ac"))):
            continue
        for key in ("id", "plan", "ac", "fingerprint", "artifact"):
            if not rec.get(key):
                bad.append(f"EV-02 line {n}: empty {key}")
        files = [x for x in rec["files"].split(",") if x]
        if fingerprint(root, files) != rec["fingerprint"]:
            bad.append(f"EV-03 STALE {rec['id']} ({rec['ac']})")
        art = rec["artifact"]
        if art and not os.path.isfile(art if os.path.isabs(art) else os.path.join(root, art)):
            bad.append(f"EV-04 missing artifact {rec['id']}: {art}")
    for b in bad:
        print(b)
    print(f"evidence-check: rows={len(read_rows(path))}, findings={len(bad)}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--plan", required=True)
    rec.add_argument("--ac", required=True)
    rec.add_argument("--risk", required=True)
    rec.add_argument("--verifier", default="agent")
    rec.add_argument("--files", default="")
    rec.add_argument("--artifact", default="")
    rec.add_argument("--root", default=None)
    rec.add_argument("--file", default="doc/ai/quality/EVIDENCE.tsv")
    rec.add_argument("command", nargs=argparse.REMAINDER)
    chk = sub.add_parser("check")
    chk.add_argument("--root", default=None)
    chk.add_argument("--file", default="doc/ai/quality/EVIDENCE.tsv")
    args = ap.parse_args()
    if args.root is None:
        args.root = os.getcwd()
    if args.cmd == "record":
        cmd = args.command
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        if not cmd:
            print("EV-01 no command after --")
            return 2
        args.command = cmd
        return record(args)
    return check(args)


if __name__ == "__main__":
    sys.exit(main())
