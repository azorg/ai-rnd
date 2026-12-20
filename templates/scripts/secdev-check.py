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

Usage: scripts/secdev-check.py [--root DIR]
All messages and comments are English.
"""
import argparse
import glob
import os
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    errors = []

    def read(rel):
        path = os.path.join(root, rel)
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def require_file(rel):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            errors.append("missing %s" % rel)
            return ""
        return read(rel)

    spec_f = require_file("doc/SPEC/SPEC-F-security.md")
    for tok in ("Активы", "Модель угроз", "C-01", "C-12",
                "Внутренний аудит", "SSDF", "ASVS"):
        if spec_f and tok not in spec_f:
            errors.append("SPEC-F-security.md: missing %r" % tok)

    spec_j = require_file("doc/SPEC/SPEC-J-external-norms.md")
    for tok in ("4a.", "SSDF", "ASVS", "4b.", "C-01", "NOT_APPLICABLE"):
        if spec_j and tok not in spec_j:
            errors.append("SPEC-J-external-norms.md: missing %r" % tok)

    require_file("doc/SPEC/SPEC-U-normative-refs.md")

    checklist = require_file("checklists/secure-development.md")
    for tok in ("Внутренний аудит", "Повторяющийся класс", "C-01", "C-12"):
        if checklist and tok not in checklist:
            errors.append("checklists/secure-development.md: missing %r" % tok)

    bug = require_file("templates/bug.md")
    for tok in ("Классификация ошибки", "Класс/CWE",
                "Мера предотвращения класса", "Повтор класса?"):
        if bug and tok not in bug:
            errors.append("templates/bug.md: missing %r" % tok)

    spec = require_file("doc/SPEC/SPEC.md")
    for tok in ("REQ-SEC-001", "REQ-SEC-002", "REQ-SEC-003",
                "REQ-SEC-004", "REQ-SEC-005"):
        if spec and tok not in spec:
            errors.append("doc/SPEC/SPEC.md: missing %r" % tok)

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


if __name__ == "__main__":
    sys.exit(main())
