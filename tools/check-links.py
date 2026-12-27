#!/usr/bin/env python3
"""Проверка относительных Markdown-ссылок и категорий документов ai-rnd."""
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
LINK = re.compile(r"\[([^]]*)]\(([^)]+)\)")
DOC_REF = re.compile(
    r"(?:^|/)(?:doc/ai)/(adr|audit|backlog|lessons|plans|bugs|research|debt|qa)/"
    r"(\d{3,5})")
# Строгие метки ссылок: префикс класса и номер (PLAN-0021, BUG-0167).
CAT_LABEL = {
    "adr": [r"ADR-(\d+)", r"adr/(\d+)"],
    "audit": [r"AUDIT-(\d+)", r"audit/(\d+)"],
    "backlog": [r"BL-(\d+)", r"backlog/(\d+)"],
    "plans": [r"PLAN-(\d+)", r"plans/(\d+)"],
    "bugs": [r"BUG-(\d+)", r"bugs/(\d+)"],
    "research": [r"RS-(\d+)", r"research/(\d+)"],
    "debt": [r"DEPT-(\d+)", r"debt/(\d+)"],
    "qa": [r"QA-(\d+)", r"qa/(\d+)"],
    "lessons": [r"LESSON-(\d+)", r"lessons/(\d+)"],
}
bad = []
checked = 0


def doc_ref_label_ok(label: str, cat: str, num: str) -> bool:
    patterns = CAT_LABEL[cat] + [rf"{re.escape(cat)}/(\d+)"]
    for pat in patterns:
        for m in re.finditer(pat, label, re.IGNORECASE):
            if int(m.group(1)) == int(num):
                return True
    return False


def code_spans(text: str):
    """Диапазоны inline-кода: примеры ссылок внутри кода не проверяются."""
    for m in re.finditer(r"(`+)[^`\n]*?\1", text):
        yield m.start(), m.end()


for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {".git", "dist", "bin", "build", ".cache", "testdata"}]
    if os.path.relpath(dirpath, ROOT).replace(os.sep, "/") == "tests/pilot":
        dirnames[:] = []
        continue
    for name in filenames:
        if not name.endswith(".md"):
            continue
        path = os.path.join(dirpath, name)
        text = re.sub(r"```.*?```", "", open(path, encoding="utf-8").read(), flags=re.S)
        spans = list(code_spans(text))
        for m in LINK.finditer(text):
            if any(start <= m.start() < end for start, end in spans):
                continue
            label, target = m.group(1), m.group(2)
            target = target.strip().split()[0]
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1].strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0].strip("<>")
            if not target:
                continue
            checked += 1
            resolved = os.path.normpath(os.path.join(dirpath, target))
            if not os.path.exists(resolved):
                bad.append(f"{path}: broken link -> {target}")
            m = DOC_REF.search(target)
            if m and not target.endswith("TECH-DEBT.md"):
                cat, num = m.group(1), m.group(2)
                if not doc_ref_label_ok(label, cat, num):
                    bad.append(f"{path}: doc reference label lacks category/number ({cat}/{num}): [{label}]({target})")

for item in bad:
    print(item, file=sys.stderr)
print(f"links: checked={checked}, broken={len(bad)}")
sys.exit(1 if bad else 0)
