#!/usr/bin/env python3
"""Проверка библиотеки скилов: frontmatter, имя=каталог, размер."""
import os, re, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "skills"
bad = []
count = 0
for d in sorted(os.listdir(ROOT)):
    if d.startswith("_"):
        continue
    p = os.path.join(ROOT, d, "SKILL.md")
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
# PR-47: цели `make X`, названные в скилах, должны существовать.
import subprocess
root = os.path.dirname(os.path.abspath(ROOT))
targets = set()
# Скилы описывают команды проекта: цели берём из Makefile комплекта и
# из шаблона проекта (templates/Makefile).
for mk in (os.path.join(root, "Makefile"),
           os.path.join(root, "templates", "Makefile")):
    if not os.path.isfile(mk):
        continue
    for line in open(mk, encoding="utf-8"):
        m = re.match(r"^([A-Za-z0-9_.-]+):", line)
        if m:
            targets.add(m.group(1))

if targets:
    for d in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        text = open(p, encoding="utf-8").read()
        for m in re.finditer(r"`make\s+([A-Za-z0-9_.-]+)", text):
            if m.group(1) not in targets:
                bad.append(f"{p}: make {m.group(1)} — цели нет в Makefile (PR-47)")
for b in bad: print(b, file=sys.stderr)
print(f"skills: checked={count}, bad={len(bad)}")
sys.exit(1 if bad else 0)
