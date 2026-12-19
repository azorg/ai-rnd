#!/usr/bin/env python3
"""Check skill library: frontmatter, name=dir, size, targets, REQ refs."""
import os, re, subprocess, sys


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
    targets = set()
    # Skills describe project commands: take targets from the kit Makefile
    # and from the project template (templates/Makefile).
    for mk in (os.path.join(root, "Makefile"),
               os.path.join(root, "templates", "Makefile")):
        if not os.path.isfile(mk):
            continue
        for line in open(mk, encoding="utf-8"):
            m = re.match(r"^([A-Za-z0-9_.-]+):", line)
            if m:
                targets.add(m.group(1))

    if targets:
        for d in sorted(os.listdir(root_dir)):
            p = os.path.join(root_dir, d, "SKILL.md")
            if not os.path.isfile(p):
                continue
            text = open(p, encoding="utf-8").read()
            for m in re.finditer(r"`make\s+([A-Za-z0-9_.-]+)", text):
                if m.group(1) not in targets:
                    bad.append(f"{p}: make {m.group(1)} — цели нет в Makefile (PR-47)")

    # REQ drift: cited requirement IDs/ranges must match project SPEC.
    spec_ids = {}
    spec_dir = os.path.join(root, "doc", "SPEC")
    if os.path.isdir(spec_dir):
        for name in sorted(os.listdir(spec_dir)):
            if not name.startswith("SPEC") or not name.endswith(".md"):
                continue
            try:
                spec_text = open(os.path.join(spec_dir, name), encoding="utf-8").read()
            except OSError:
                continue
            for m in re.finditer(r"\bREQ-([A-Z0-9]+)-(\d{3})\b", spec_text):
                spec_ids.setdefault(m.group(1), set()).add(int(m.group(2)))
    if spec_ids:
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
                if lo > hi or lo not in ids or hi not in ids:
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
                if ids is not None and num not in ids:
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
    print("check-skills self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(self_test())
    ROOT = sys.argv[1] if len(sys.argv) > 1 else "skills"
    count, bad = check(ROOT)
    for b in bad:
        print(b, file=sys.stderr)
    print(f"skills: checked={count}, bad={len(bad)}")
    sys.exit(1 if bad else 0)
