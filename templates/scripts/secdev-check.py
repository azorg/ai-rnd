#!/usr/bin/env python3
"""File: "secdev-check.py"

Secure development requirements gate (ai-rnd REGULATION 6.9).

Checks presence and completeness of normative artifacts:
  * doc/SPEC/SPEC-F-security.md - threat model, classes C-01..C-12,
    internal audit of errors;
  * doc/SPEC/SPEC-J-external-norms.md - section 4a SSDF/ASVS, 4b classes;
  * doc/SPEC/SPEC-U-normative-refs.md - normative references;
  * checklists/secure-development.md - class and audit checklist;
  * templates/bug.md - "0. Classification" block;
  * doc/SPEC/SPEC.md - REQ-SEC-001..005 requirements;
  * internal audit report doc/ai/audit/*internal-audit*.md
    (when bugs/findings exist).

Profiles: canonical layout is checked by default. A project with an
alternative (but valid) secure-development layout may declare a mapping
in `doc/SPEC/secdev-check.conf` (key=value, keys: security_spec,
external_norms, normative_refs, checklist, bug_template, req_prefix)
and pass `--profile auto` (or set SECDEV_PROFILE=auto). Then the gate
looks for files matching the declared/alternative globs instead of the
canonical paths; declared files that do not exist are a FAIL.

Usage: scripts/secdev-check.py [--root DIR] [--profile canonical|auto]
                               [--self-test]
All messages and comments are English.
"""
import argparse
import glob
import os
import subprocess
import sys
import tempfile

CONF_REL = os.path.join("doc", "SPEC", "secdev-check.conf")
KEYS = ("security_spec", "external_norms", "normative_refs", "checklist",
        "bug_template", "req_prefix")


def read_conf(root):
    path = os.path.join(root, CONF_REL)
    conf = {}
    if not os.path.isfile(path):
        return conf
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k in KEYS:
            conf[k] = v.strip()
    return conf


def resolve(root, conf, key, canonical, alt_globs):
    """Return (relative_path or "", errors). Conf wins; else canonical;
    else first alternative glob match (relative, sorted)."""
    if key in conf and conf[key]:
        rel = conf[key]
        if not os.path.isfile(os.path.join(root, rel)):
            return "", [f"{key}: declared in {CONF_REL} but missing: {rel}"]
        return rel, []
    if os.path.isfile(os.path.join(root, canonical)):
        return canonical, []
    for pattern in alt_globs:
        matches = sorted(glob.glob(os.path.join(root, pattern)))
        if matches:
            return os.path.relpath(matches[0], root), []
    return "", []


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--profile", default=os.environ.get("SECDEV_PROFILE",
                                                        "canonical"))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    root = os.path.abspath(args.root)
    errors = []
    conf = read_conf(root) if args.profile == "auto" else {}
    if args.profile not in ("canonical", "auto"):
        print("secdev-check: bad profile (canonical|auto)", file=sys.stderr)
        return 2

    def read(rel):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            return ""
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def require_file(rel):
        if not rel:
            errors.append("missing secure-development artifact")
            return ""
        if not os.path.isfile(os.path.join(root, rel)):
            errors.append("missing %s" % rel)
            return ""
        return read(rel)

    alt = args.profile == "auto"
    spec_f_rel, errs = resolve(
        root, conf, "security_spec", "doc/SPEC/SPEC-F-security.md",
        ["doc/SPEC/SPEC-*security*.md", "doc/SPEC/*-security*.md"] if alt
        else [])
    errors += errs
    if alt and not spec_f_rel:
        errors.append("missing doc/SPEC/SPEC-F-security.md")
    spec_f = require_file(spec_f_rel)
    for tok in ("Активы", "Модель угроз", "C-01", "C-12",
                "Внутренний аудит", "SSDF", "ASVS"):
        if spec_f and tok not in spec_f:
            errors.append("%s: missing %r" % (spec_f_rel, tok))

    spec_j_rel, errs = resolve(
        root, conf, "external_norms", "doc/SPEC/SPEC-J-external-norms.md",
        ["doc/SPEC/SPEC-*norm*.md", "doc/SPEC/SPEC-J*.md"] if alt else [])
    errors += errs
    if alt and not spec_j_rel:
        errors.append("missing doc/SPEC/SPEC-J-external-norms.md")
    spec_j = require_file(spec_j_rel)
    for tok in ("4a.", "SSDF", "ASVS", "4b.", "C-01", "NOT_APPLICABLE"):
        if spec_j and tok not in spec_j:
            errors.append("%s: missing %r" % (spec_j_rel, tok))

    spec_u_rel, errs = resolve(
        root, conf, "normative_refs", "doc/SPEC/SPEC-U-normative-refs.md",
        ["doc/SPEC/SPEC-*U*.md", "doc/SPEC/SPEC-*ref*.md"] if alt else [])
    errors += errs
    require_file(spec_u_rel)

    chk_rel, errs = resolve(
        root, conf, "checklist", "checklists/secure-development.md",
        ["checklists/*secur*.md", "doc/ai/quality/CHECKLISTS.md"] if alt
        else [])
    errors += errs
    if alt and not chk_rel:
        errors.append("missing checklists/secure-development.md")
    checklist = require_file(chk_rel)
    for tok in ("Внутренний аудит", "Повторяющийся класс", "C-01", "C-12"):
        if checklist and tok not in checklist:
            errors.append("%s: missing %r" % (chk_rel, tok))

    bug_rel, errs = resolve(
        root, conf, "bug_template", "templates/bug.md",
        ["templates/*bug*.md"] if alt else [])
    errors += errs
    bug = require_file(bug_rel) if (not alt or bug_rel) else ""
    for tok in ("Классификация ошибки", "Класс/CWE",
                "Мера предотвращения класса", "Повтор класса?"):
        if bug and tok not in bug:
            errors.append("%s: missing %r" % (bug_rel, tok))

    # REQ-SEC requirements: canonical SPEC.md or, in auto profile, any
    # SPEC*.md; own prefix from conf (`req_prefix`) is accepted too.
    prefix = conf.get("req_prefix", "SEC") if alt else "SEC"
    spec = require_file("doc/SPEC/SPEC.md")
    spec_all = spec
    if alt and not spec:
        spec_all = "\n".join(
            open(p, encoding="utf-8").read()
            for p in sorted(glob.glob(os.path.join(root, "doc/SPEC/*.md"))))
    want = ["REQ-%s-%03d" % (prefix, i) for i in range(1, 6)]
    if spec_all or alt:
        present = [w for w in want if w in spec_all]
        if not alt and spec and len(present) < 5:
            for w in want:
                if w not in spec:
                    errors.append("doc/SPEC/SPEC.md: missing %r" % w)
        elif alt and len(present) < 5:
            # Alternative project: accept any REQ-<PREFIX>-* ids in the
            # security appendix itself (own numbering scheme).
            own = len(set(glob_re_find(spec_f)))
            if own < 5:
                errors.append(
                    "no security requirements (%d found; expected %s..%s "
                    "or own REQ-* in %s)" % (own, want[0], want[-1],
                                             spec_f_rel or "security spec"))

    # Internal audit of all errors: report required when bugs/findings exist.
    bugs = glob.glob(os.path.join(root, "doc/ai/bugs/[0-9]*.md"))
    findings = glob.glob(os.path.join(root, "doc/ai/audit/findings/*.md"))
    reports = glob.glob(os.path.join(
        root, "doc/ai/audit/*internal-audit*.md"))
    if bugs or findings:
        if not reports:
            errors.append(
                "missing internal audit report "
                "doc/ai/audit/YYYY-MM-internal-audit-*.md")
        else:
            text = "\n".join(open(p, encoding="utf-8").read() for p in reports)
            for tok in ("C-01", "Охват", "Повтор"):
                if tok not in text:
                    errors.append(
                        "internal audit report: missing %r" % tok)

    if errors:
        for e in errors:
            print("FAIL: %s" % e, file=sys.stderr)
        return 1
    print("secdev-check: ok")
    return 0


def glob_re_find(text):
    import re
    return re.findall(r"\bREQ-[A-Z0-9]+-\d{3}\b", text or "")


def self_test():
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        # canonical layout
        for rel, text in {
            "doc/SPEC/SPEC-F-security.md":
                "Активы Модель угроз C-01 C-12 Внутренний аудит SSDF ASVS\n",
            "doc/SPEC/SPEC-J-external-norms.md":
                "4a. SSDF ASVS 4b. C-01 NOT_APPLICABLE\n",
            "doc/SPEC/SPEC-U-normative-refs.md": "refs\n",
            "checklists/secure-development.md":
                "Внутренний аудит Повторяющийся класс C-01 C-12\n",
            "templates/bug.md":
                "Классификация ошибки Класс/CWE Мера предотвращения класса "
                "Повтор класса?\n",
            "doc/SPEC/SPEC.md":
                "REQ-SEC-001 REQ-SEC-002 REQ-SEC-003 REQ-SEC-004 REQ-SEC-005\n",
        }.items():
            p = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(text)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--root", tmp],
                capture_output=True, text=True)
        if r.returncode != 0:
            print("secdev self-test: FAIL canonical: " + r.stderr.strip())
            ok = False
        # alternative layout via conf mapping and own REQ prefix
        alt = os.path.join(tmp, "alt")
        os.makedirs(os.path.join(alt, "doc/SPEC"))
        os.makedirs(os.path.join(alt, "checklists"))
        os.makedirs(os.path.join(alt, "templates"))
        open(os.path.join(alt, "doc/SPEC/SPEC-F-security.md"),
             "w", encoding="utf-8").write(
                 "Активы Модель угроз C-01 C-12 Внутренний аудит SSDF ASVS\n"
                 "REQ-PROT-001 REQ-PROT-002 REQ-PROT-003 REQ-PROT-004 "
                 "REQ-PROT-005\n")
        open(os.path.join(alt, "doc/SPEC/SPEC-J-external-norms.md"),
             "w", encoding="utf-8").write(
                 "4a. SSDF ASVS 4b. C-01 NOT_APPLICABLE\n")
        open(os.path.join(alt, "doc/SPEC/SPEC-U-normative-refs.md"),
             "w", encoding="utf-8").write("refs\n")
        open(os.path.join(alt, "checklists/secure-development.md"),
             "w", encoding="utf-8").write(
                 "Внутренний аудит Повторяющийся класс C-01 C-12\n")
        open(os.path.join(alt, "templates/bug.md"),
             "w", encoding="utf-8").write(
                 "Классификация ошибки Класс/CWE Мера предотвращения класса "
                 "Повтор класса?\n")
        open(os.path.join(alt, "doc/SPEC/SPEC.md"),
             "w", encoding="utf-8").write(
                 "REQ-DOC-001\n")
        open(os.path.join(alt, "doc/SPEC/secdev-check.conf"),
             "w", encoding="utf-8").write(
                 "req_prefix=PROT\n")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--root", alt,
                 "--profile", "auto"], capture_output=True, text=True)
        if r.returncode != 0:
            print("secdev self-test: FAIL alt: " + r.stderr.strip())
            ok = False
        # missing declared file is a FAIL
        open(os.path.join(alt, "doc/SPEC/secdev-check.conf"),
             "w", encoding="utf-8").write(
                 "checklist=checklists/missing.md\n")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--root", alt,
                 "--profile", "auto"], capture_output=True, text=True)
        if r.returncode != 1:
            print("secdev self-test: FAIL missing declared accepted")
            ok = False
    print("secdev-check self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
