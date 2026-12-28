#!/usr/bin/env python3
"""Check skill library: frontmatter, name=dir, size, targets, REQ refs."""
import os, re, subprocess, sys
from pathlib import Path


def project_root(skill_root):
    root = os.path.dirname(os.path.abspath(skill_root))
    if (os.path.basename(os.path.abspath(skill_root)) == "skills" and
            os.path.basename(root) == ".agents"):
        root = os.path.dirname(root)
    return root


def check(root_dir):
    bad = []
    count = 0
    for d in sorted(os.listdir(root_dir)):
        if d.startswith("_"):
            continue
        p = os.path.join(root_dir, d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        count += 1
        text = open(p, encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            bad.append(f"{p}: no frontmatter"); continue
        fm = m.group(1)
        name = re.search(r"^name:\s*(\S+)", fm, re.M)
        desc = re.search(r"^description:\s*(.+)", fm, re.M)
        if not name: bad.append(f"{p}: no name")
        elif name.group(1) != d: bad.append(f"{p}: name {name.group(1)} != dir {d}")
        if not desc or len(desc.group(1).strip()) < 20:
            bad.append(f"{p}: description too short/missing")
        if len(text.splitlines()) > 200:
            bad.append(f"{p}: {len(text.splitlines())} lines > 200")
    # PR-47: targets `make X` named in skills must exist.
    root = project_root(root_dir)
    kit_targets = set()
    for mk in (os.path.join(root, "Makefile"),
               os.path.join(root, "templates", "Makefile")):
        kit_targets |= read_targets(mk)
    for d in sorted(os.listdir(root_dir)):
        p = os.path.join(root_dir, d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        text = open(p, encoding="utf-8").read()
        for mkdir, target in parse_make_invocations(text):
            if mkdir is None:
                if not kit_targets:
                    continue
                if target not in kit_targets:
                    bad.append(
                        f"{p}: make {target} — цели нет в Makefile (PR-47)")
                continue
            base = os.path.realpath(root)
            cand = os.path.realpath(os.path.join(root, mkdir))
            if cand != base and not cand.startswith(base + os.sep):
                bad.append(f"{p}: make -C {mkdir} — вне корня (PR-47)")
                continue
            mk = os.path.join(cand, "Makefile")
            if not os.path.isfile(mk):
                bad.append(f"{p}: make -C {mkdir} — нет Makefile (PR-47)")
                continue
            if target not in read_targets(mk):
                bad.append(
                    f"{p}: make -C {mkdir} {target} — цели нет (PR-47)")

    # REQ drift: cited requirement IDs/ranges must match project SPEC.
    spec_ids = {}
    spec_dir = os.path.join(root, "doc", "SPEC")
    if os.path.isdir(spec_dir):
        for path in sorted(Path(spec_dir).rglob('*.md')):
            spec_text = path.read_text(encoding='utf-8')
            for m in re.finditer(r"\bREQ-([A-Z0-9]+)-(\d{3})\b", spec_text):
                spec_ids.setdefault(m.group(1), set()).add(int(m.group(2)))
        range_re = re.compile(
            r"\bREQ-([A-Z0-9]+)-(\d{3})\.\.(?:REQ-\1-)?(\d{3})\b")
        id_re = re.compile(r"\bREQ-([A-Z0-9]+)-(\d{3})\b")
        for d in sorted(os.listdir(root_dir)):
            p = os.path.join(root_dir, d, "SKILL.md")
            if not os.path.isfile(p):
                continue
            text = open(p, encoding="utf-8").read()
            for m in range_re.finditer(text):
                prefix, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
                ids = spec_ids.get(prefix)
                if ids is None:
                    bad.append(f"{p}: REQ-{prefix}-* — no such prefix in doc/SPEC")
                    continue
                if lo > hi or not ids.issuperset(range(lo, hi + 1)):
                    bad.append(
                        f"{p}: REQ-{prefix}-{lo:03d}..{hi:03d} — not in doc/SPEC")
                elif hi != max(ids):
                    bad.append(
                        f"{p}: REQ-{prefix}-{lo:03d}..{hi:03d} — stale, "
                        f"doc/SPEC ends at {max(ids):03d}")
            masked = range_re.sub(" ", text)
            for m in id_re.finditer(masked):
                prefix, num = m.group(1), int(m.group(2))
                ids = spec_ids.get(prefix)
                if not ids or num not in ids:
                    bad.append(f"{p}: REQ-{prefix}-{num:03d} — not in doc/SPEC")
    return count, bad


def self_test():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        spec = os.path.join(tmp, "doc", "SPEC")
        os.makedirs(spec)
        with open(os.path.join(spec, "SPEC.md"), "w", encoding="utf-8") as fh:
            fh.write("REQ-A-001\nREQ-A-002\nREQ-A-003\n")
        skill_dir = os.path.join(tmp, ".agents", "skills", "demo")
        os.makedirs(skill_dir)
        skill = os.path.join(skill_dir, "SKILL.md")
        base = ("---\nname: demo\ndescription: demo skill for req drift check\n"
                "---\n\n# Demo\n\n")
        cases = [
            ("REQ-A-001..003\n", 0, ""),
            ("REQ-A-001..002\n", 1, "stale"),
            ("REQ-A-009\n", 1, "not in doc/SPEC"),
        ]
        script = os.path.abspath(__file__)
        with open(os.path.join(spec, "B.md"), "w", encoding="utf-8") as fh:
            fh.write("REQ-B-001\nREQ-B-003\n")
        cases.extend([
            ("REQ-B-001", 0, ""),
            ("REQ-B-009", 1, "not in doc/SPEC"),
            ("REQ-Z-001", 1, "not in doc/SPEC"),
            ("REQ-B-001..003", 1, "not in doc/SPEC"),
        ])
        for text, code, needle in cases:
            with open(skill, "w", encoding="utf-8") as fh:
                fh.write(base + text)
            res = subprocess.run(
                [sys.executable, script,
                 os.path.join(tmp, ".agents", "skills")],
                capture_output=True, text=True)
            if res.returncode != code or (needle and needle not in res.stderr):
                print(f"self-test: FAIL {text.strip()} rc={res.returncode} "
                      f"stderr={res.stderr.strip()}", file=sys.stderr)
                ok = False
        os.remove(os.path.join(spec, "B.md"))
        os.remove(os.path.join(spec, "SPEC.md"))
        assert check(os.path.dirname(skill_dir))[1]
        os.rmdir(spec)
        assert not check(os.path.dirname(skill_dir))[1]
    print("check-skills self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1





def read_targets(path):
    targets = set()
    if not os.path.isfile(path):
        return targets
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"^([A-Za-z0-9_.-]+):", line)
        if m:
            targets.add(m.group(1))
    return targets


def parse_make_invocations(text):
    """Parse `make ...` invocations in skill text.

    Yields (dir_or_None, target). Reads options (-C/--directory, -f/--file)
    and takes the first non-option, non-assignment token as the target.
    Stops at shell operators so `make clean && make` yields only `clean`.
    """
    out = []
    for m in re.finditer(r"(?<![\w-])make\s+([^`;&|\n]+)", text):
        tokens = m.group(1).split()
        directory = None
        target = ""
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok in ("-C", "--directory"):
                if i + 1 < len(tokens):
                    directory = tokens[i + 1]
                    i += 2
                    continue
            if tok.startswith("-C") and len(tok) > 2:
                directory = tok[2:]
                i += 1
                continue
            if tok in ("-f", "--file"):
                i += 2
                continue
            if tok.startswith("-") or "=" in tok:
                i += 1
                continue
            target = tok
            break
        if target and re.match(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$", target):
            out.append((directory, target))
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    ROOT = sys.argv[1] if len(sys.argv) > 1 else "skills"
    count, bad = check(ROOT)
    for b in bad:
        print(b, file=sys.stderr)
    print(f"skills: checked={count}, bad={len(bad)}")
    sys.exit(1 if bad else 0)
