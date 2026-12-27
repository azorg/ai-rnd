#!/usr/bin/env python3
"""Проверка ссылок шаблонов/чек-листов на поставляемые скрипты и цели make.

Шаблоны и чек-листы ссылаются на скрипты (`scripts/...`, `tools/...`) и
цели `make`. Промах по пути/цели — молчаливый мёртвый гейт. Скрипт
проверяет, что каждый упомянутый путь существует в комплекте (как
файл `templates/...` или `tools/...`), а цель `make X` есть в
`templates/Makefile` или корневом `Makefile`.

Пометка «только шаблон» (`(только шаблон)` или `template-only`) рядом
со ссылкой снимает требование существования.

Использование:
  python3 tools/check-template-refs.py [--root PATH] [--self-test]

Выход: 0 — чисто, 1 — находки, 2 — ошибка.
"""
import argparse
import os
import re
import sys

SCAN_GLOBS = ("templates", "checklists", "patterns", "playbooks")
SCRIPT_RE = re.compile(
    r"(?<![\w/.-])((?:templates/scripts|scripts|tools|templates/tools)/"
    r"[A-Za-z0-9_./-]+\.(?:py|sh))")
MAKE_RE = re.compile(r"`make\s+([A-Za-z0-9_.-]+)`")
SKIP_FILES = ("check-template-refs.py",)
MARKER = re.compile(r"только шаблон|template-only", re.I)
# Цели, которые описывает сам проект-потребитель, а не комплект:
# примеры команд в шаблонах и плейбуках — не поставка.
PROJECT_TARGETS = {"all", "doc", "arch", "release", "build", "run",
                   "test", "clean", "install", "help", "demo"}


def read(path):
    try:
        return open(path, encoding="utf-8").read()
    except OSError:
        return ""


def targets(root):
    out = set()
    for rel in ("Makefile", os.path.join("templates", "Makefile")):
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            continue
        for line in read(path).splitlines():
            m = re.match(r"^([A-Za-z0-9_.-]+):", line)
            if m:
                out.add(m.group(1))
    return out


def check(root):
    bad = []
    mk = targets(root)
    for top in SCAN_GLOBS:
        base = os.path.join(root, top)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__",)]
            for name in sorted(filenames):
                if not name.endswith(".md") or name in SKIP_FILES:
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                lines = read(path).splitlines()
                for no, line in enumerate(lines, 1):
                    if MARKER.search(line):
                        continue
                    for m in SCRIPT_RE.finditer(line):
                        ref = m.group(1)
                        cands = [os.path.join(root, ref)]
                        if ref.startswith("scripts/"):
                            cands.append(os.path.join(
                                root, "templates", ref))
                        if ref.startswith("tools/") and not os.path.isfile(
                                cands[0]):
                            cands.append(os.path.join(
                                root, "templates", ref))
                        if not any(os.path.isfile(p) for p in cands):
                            bad.append(
                                f"{rel}:{no}: script not in kit: {ref}")
                    for m in MAKE_RE.finditer(line):
                        t = m.group(1)
                        if t.startswith("-") or t in PROJECT_TARGETS:
                            continue
                        if mk and t not in mk:
                            bad.append(
                                f"{rel}:{no}: make target not in Makefile: {t}")
    return bad


def self_test():
    import tempfile
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "templates"))
        os.makedirs(os.path.join(tmp, "checklists"))
        open(os.path.join(tmp, "templates", "Makefile"), "w",
             encoding="utf-8").write("check: ok\n")
        open(os.path.join(tmp, "templates", "scripts-demo.py"), "w",
             encoding="utf-8").write("pass\n")
        os.makedirs(os.path.join(tmp, "templates", "scripts"))
        open(os.path.join(tmp, "templates", "scripts", "real.py"), "w",
             encoding="utf-8").write("pass\n")
        p = os.path.join(tmp, "templates", "x.md")
        open(p, "w", encoding="utf-8").write(
            "Файл `templates/scripts/real.py`, цель `make check`.\n")
        if check(tmp):
            print("template-refs self-test: FAIL valid rejected")
            ok = False
        open(p, "w", encoding="utf-8").write(
            "Файл `scripts/missing.py` и цель `make absent`.\n")
        res = check(tmp)
        if not any("missing.py" in b for b in res) or \
                not any("absent" in b for b in res):
            print("template-refs self-test: FAIL broken not detected")
            ok = False
        open(p, "w", encoding="utf-8").write(
            "Файл `scripts/missing.py` (только шаблон) и `templates/scripts/real.py`.\n")
        if check(tmp):
            print("template-refs self-test: FAIL marker ignored")
            ok = False
    print("template-refs self-test: " + ("ok" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    root = os.path.abspath(args.root)
    bad = check(root)
    for b in bad:
        print(b, file=sys.stderr)
    print(f"template-refs: findings={len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
