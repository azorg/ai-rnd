#!/usr/bin/env python3
"""Проверка ссылок `§N.M` на разделы внутри того же документа.

После перенумерации приложения SPEC ссылки `§10.8`, `§15–§63` в тексте
становятся мёртвыми, а `check-links.py` их не видит. Скрипт собирает
номера заголовков (`## N.`, `### N.M.`, `#### N.M`) самого файла и
проверяет ссылки `§N`/`§N.M`/`§N.M–K.M` в строках, которые не называют
другой документ (`REGULATION`, `templates/`, `checklists/`, `doc/SPEC/`,
`patterns/`, `playbooks/`, `прил.`, «регламент», `SPEC`).

Игнор: строка с `section-refs:ignore`; fenced-блоки.

Использование:
  python3 tools/check-section-refs.py --root PATH [--glob GLOB ...] [--self-test]

Выход: 0 — чисто, 1 — находки, 2 — ошибка.
"""
import argparse
import fnmatch
import os
import re
import sys

DEFAULT_GLOBS = ("doc/SPEC/*.md", "doc/ai/changes/*/*.md",
                 "doc/ai/plans/*.md", "templates/*.md",
                 "checklists/*.md", "patterns/*.md")
HEAD_RE = re.compile(r"^#{2,4}\s+(\d+(?:\.\d+[a-zа-я]?)?)\.?\s")
REF_RE = re.compile(r"§\s*(\d+(?:\.\d+[a-zа-я]?)?)(?:\s*[–-]\s*(\d+(?:\.\d+[a-zа-я]?)?))?")
OTHER_DOC = re.compile(
    r"REGULATION|templates/|checklists/|doc/SPEC|patterns/|playbooks/|"
    r"приложени|прил\.|регламент|\bSPEC\b|SPEC-|CODING-STANDARD|"
    r"ядро §|стандарт", re.I)
IGNORE = re.compile(r"section-refs:ignore")


def norm(num):
    """Приводит '5.14a' → '5.14a', '05' → '5'."""
    return num.strip().lower()


def sections(text):
    out = set()
    fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        m = HEAD_RE.match(line)
        if m:
            out.add(norm(m.group(1)))
    return out


def section_ok(ref, secs):
    ref = norm(ref)
    if ref in secs:
        return True
    # §10.5 допустим, если есть 10.5 или 10.5.*; §10 — если 10 или 10.x
    for s in secs:
        if s.startswith(ref + ".") or s.startswith(ref + "a"):
            return True
        if ref.startswith(s + ".") or ref.startswith(s + "a"):
            return True
    return False


def check_file(path, root, extra_secs=None):
    bad = []
    text = open(path, encoding="utf-8").read()
    secs = sections(text) | set(extra_secs or ())
    if not secs:
        return bad
    rel = os.path.relpath(path, root).replace(os.sep, "/")
    fence = False
    for no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence or IGNORE.search(line):
            continue
        if OTHER_DOC.search(line):
            continue
        for m in REF_RE.finditer(line):
            a, b = m.group(1), m.group(2)
            ok = section_ok(a, secs)
            if ok and b:
                # диапазон: обе границы должны быть в документе
                ok = section_ok(b, secs)
            if not ok:
                bad.append(f"{rel}:{no}: section ref not found: {m.group(0)}")
    return bad


def collect(root, globs):
    import glob as g
    out = []
    for pattern in globs:
        out.extend(sorted(g.glob(os.path.join(root, pattern))))
    return out


def check(root, globs=DEFAULT_GLOBS):
    bad = []
    reg = os.path.join(root, "REGULATION.md")
    reg_secs = set()
    if os.path.isfile(reg):
        reg_secs = sections(open(reg, encoding="utf-8").read())
    for path in collect(root, globs):
        if os.path.isfile(path):
            # Ссылки на разделы регламента (`REGULATION.md §N`) корректны
            # и из других документов: разрешаем номера регламента тоже.
            bad.extend(check_file(path, root, reg_secs))
    return bad


def self_test():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "doc", "SPEC")
        os.makedirs(d)
        p = os.path.join(d, "SPEC.md")
        open(p, "w", encoding="utf-8").write(
            "# SPEC\n\n## 1. Один\n\n### 1.2. Два\n\n"
            "Ссылка на §1.2 корректна.\n"
            "Ссылка на §9.9 мёртвая.\n"
            "Ссылка на §1.2 из REGULATION.md не проверяется здесь.\n")
        res = check(tmp)
        bad_lines = [b for b in res if "9.9" in b]
        good_lines = [b for b in res if "1.2" in b]
        if len(bad_lines) != 1 or good_lines:
            print("section-refs self-test: FAIL: " + repr(res))
            ok = False
    print("section-refs self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--glob", action="append", default=[])
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    root = os.path.abspath(args.root)
    globs = tuple(args.glob) if args.glob else DEFAULT_GLOBS
    bad = check(root, globs)
    for b in bad:
        print(b, file=sys.stderr)
    print(f"section-refs: findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
