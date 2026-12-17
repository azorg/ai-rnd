#!/usr/bin/env python3
"""Предкодовый контроль (REGULATION §5.3 Э3, §6.2): AC -> сценарий -> тест.

Проверяет, что набор сценариев выведен из критериев приёмки ДО кода,
что у каждого AC есть сценарий и типы проверок, что нет сценариев-сирот
и что сценарии, объявленные автоматизируемыми, действительно дошли до
тестов.

  python3 tools/pre-check.py --before-code <путь>
  python3 tools/pre-check.py --check <путь>
  python3 tools/pre-check.py --json --check <путь>

Режимы:
  --before-code  кода ещё нет: наборы обязаны существовать и иметь статус
                 готовности; тесты не требуются (гейт перед исполнителем);
  --check        этап исполнения/приёмки: сценарии обязаны иметь тесты
                 (или явную метку [MANUAL]/[DEFERRED]).

Коды находок: PRE-01..PRE-05. Выход: 0 — чисто, 1 — находки, 2 — ошибка.
"""
import json
import os
import re
import sys

SKIP_DIRS = {".git", "vendor", "node_modules", "dist", "build", "target",
             "bin", ".venv", "__pycache__", "doc/history", "tests/pilot"}
AC_RE = re.compile(r"\bAC-[A-Z0-9]+-[0-9]+\b")
REQ_RE = re.compile(r"\b(?:REQ|INV)-[A-Z0-9]+-[0-9]+\b")
TC_RE = re.compile(r"\bTC-[A-Z0-9]+-[0-9]{2,}\b")
VIEWS = {"позитивная": "happy", "граничная": "boundary",
         "отказная": "failure", "повторная": "idempotency",
         "безопасность": "security", "вручную": "manual",
         "отложено": "deferred"}
MARKERS = ("[вручную]", "[отложено]")
ENFORCED = ("готово к реализации", "в ревью", "реализовано", "выпущено")
STATUS_RE = re.compile(r"^\|\s*Статус\s*\|\s*([^|]+?)\s*\|", re.M)
TRACK_DIRS = ("TODO.md", "PLAN.md", "doc/ai/debt", "doc/ai/bugs",
              "doc/ai/plans", "doc/ai/audit")


def walk(root, pred):
    out = []
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root)
        dirs[:] = [d for d in sorted(dirs) if d not in SKIP_DIRS
                   and not os.path.join(rel, d).replace(os.sep, "/").startswith(
                       ("doc/history", "tools/research", "tests/pilot"))]
        for f in sorted(files):
            p = os.path.join(base, f)
            if pred(p, f):
                out.append(p)
    return out


def is_spec(p, f):
    rel = p.replace(os.sep, "/")
    return (f.startswith("SPEC") and f.endswith(".md")
            and ("/SPEC/" in "/" + rel or "/doc/SPEC/" in "/" + rel
                 or rel.count("/") == 0))


def is_test(p, f):
    return (f.endswith("_test.go") or (f.startswith("test_") and f.endswith(".py"))
            or (f.endswith(".sh") and "test" in f))


def case_status(text):
    m = STATUS_RE.search(text)
    return (m.group(1).strip().lower() if m else "")


def is_case(p, f):
    rel = p.replace(os.sep, "/")
    return f.endswith(".md") and ("test-plan" in rel or "cases" in rel
                                  or f.startswith("TC-"))


def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def collect_acs(root):
    """AC -> {'marker': MANUAL/DEFERRED/None, 'src': file:line}."""
    acs = {}
    for p in walk(root, is_spec):
        for i, line in enumerate(read(p).splitlines(), 1):
            for ac in AC_RE.findall(line):
                marker = next((m for m in MARKERS if m in line), None)
                prev = acs.get(ac)
                if prev is None or (prev["marker"] is None and marker):
                    acs[ac] = {"marker": marker, "src": f"{p}:{i}"}
    return acs


def collect_cases(root):
    """Список сценариев: id, acs, classes, src, ready."""
    cases, statuses = [], []
    for p in walk(root, is_case):
        text = read(p)
        statuses.append(case_status(text))
        for i, line in enumerate(text.splitlines(), 1):
            if not line.strip().startswith("|"):
                continue
            tc = TC_RE.search(line)
            if not tc:
                continue
            acs = AC_RE.findall(line)
            low = line.lower()
            classes = [v for k, v in VIEWS.items() if k in low]
            for m in MARKERS:
                if m.lower() in low:
                    classes.append("manual" if "вручную" in m else "deferred")
            cases.append({"id": tc.group(0), "acs": acs, "classes": classes,
                          "src": f"{p}:{i}"})
    return cases, statuses


SKIP_RE = re.compile(r"\.skip\b|\.todo\b|\bxit\b|\bxdescribe\b|"
                    r"t\.Skip|@unittest\.skip|@pytest\.mark\.skip")


def collect_tags(root):
    """AC из тегов spec:, кроме тегов над пропущенными тестами."""
    tagged, skipped = {}, {}
    for p in walk(root, is_test):
        lines = read(p).splitlines()
        for i, line in enumerate(lines, 1):
            if "spec:" not in line and "spec :" not in line:
                continue
            acs = AC_RE.findall(line.split("spec:", 1)[-1])
            if not acs:
                continue
            tail = lines[i:i + 4]
            if SKIP_RE.search(line) or any(SKIP_RE.search(t) for t in tail):
                for ac in acs:
                    skipped.setdefault(ac, f"{p}:{i}")
                continue
            for ac in acs:
                tagged.setdefault(ac, f"{p}:{i}")
    return tagged, skipped


def tracked(root, ac):
    """Уже учтено в реестрах? Возвращает 'файл:строка' или None."""
    for sub in TRACK_DIRS:
        base = os.path.join(root, sub)
        files = [base] if os.path.isfile(base) else walk(base, lambda p, f: f.endswith(".md"))
        for p in files:
            for i, line in enumerate(read(p).splitlines(), 1):
                if ac in line:
                    return f"{os.path.relpath(p, root)}:{i}"
    return None


def main(argv):
    mode = None
    root = "."
    as_json = False
    for a in argv:
        if a == "--before-code":
            mode = "before-code"
        elif a == "--check":
            mode = "check"
        elif a == "--json":
            as_json = True
        elif a in ("-h", "--help"):
            print(__doc__.strip())
            return 0
        elif a.startswith("-"):
            print(f"pre-check: неизвестный ключ {a}", file=sys.stderr)
            return 2
        else:
            root = a
    if mode is None:
        print("pre-check: нужен режим --before-code или --check", file=sys.stderr)
        return 2
    if not os.path.isdir(root):
        print(f"pre-check: нет каталога {root}", file=sys.stderr)
        return 2

    reqs = set()
    for p in walk(root, is_spec):
        reqs.update(REQ_RE.findall(read(p)))
    acs = collect_acs(root)
    cases, statuses = collect_cases(root)
    tagged, skipped = collect_tags(root)
    enforced = bool(statuses) and all(
        any(e in st for e in ENFORCED) for st in statuses)
    draft = bool(statuses) and not enforced
    code = bool(walk(root, lambda p, f: f.endswith((".go", ".py", ".rs", ".c", ".cpp"))
                     and not is_test(p, f))[:1])

    findings = []
    blocked = []

    def add(sev, code_id, text, ac=None):
        findings.append({"severity": sev, "code": code_id, "text": text,
                         "ac": ac, "tracked_by": tracked(root, ac) if ac else None})

    known = set(acs)
    if not known:
        blocked.append("в SPEC нет AC-*: уровень «только REQ» — контроль "
                       "вывести из REQ (предкодовый контроль не применим, не FAIL)")

    if mode == "before-code" or known:
        if known and not cases:
            add("P0", "PRE-04", "нет тест-плана (tests/test-plan/*.md) при наличии AC — код начинать нельзя")
        if mode == "before-code" and known and cases and not enforced:
            add("P1", "PRE-04", "тест-план без статуса «готово к реализации»")
    if draft:
        blocked.append(f"тест-план в статусе «{statuses[0] or 'нет'}»: "
                       "покрытие не требуется до готовности")

    for ac, meta in sorted(acs.items()):
        own = [c for c in cases if ac in c["acs"]]
        if meta["marker"] in MARKERS:
            continue
        if draft and not own:
            continue
        if not own and not draft:
            add("P0", "PRE-01", f"{ac}: нет сценария (и нет [вручную]/[отложено])", ac)
            continue
        classes = {c for case in own for c in case["classes"]}
        if draft:
            continue
        if not classes & {"happy"}:
            add("P1", "PRE-03", f"{ac}: нет позитивной проверки", ac)
        if not classes & {"boundary", "failure", "security"}:
            add("P1", "PRE-03", f"{ac}: нет отказной/граничной проверки", ac)
        if mode == "check" and not any(c["classes"] and "manual" not in c["classes"]
                                       for c in own):
            blocked.append(f"{ac}: сценарии только ручные")
        if mode == "check" and ac not in tagged:
            auto = [c for c in own if "manual" not in c["classes"]
                    and "deferred" not in c["classes"]]
            if auto and not draft:
                add("P1", "PRE-05", f"{ac}: сценарий автоматизируемый, "
                                       f"но тега spec: в тестах нет", ac)

    for c in cases:
        if not c["acs"]:
            add("P1", "PRE-02", f"{c['id']}: тестовый сценарий без AC (сирота)")
            continue
        for ac in c["acs"]:
            if ac not in known:
                add("P1", "PRE-02", f"{c['id']}: ссылка на несуществующий {ac}")
        if not c["classes"]:
            add("P2", "PRE-03", f"{c['id']}: не указан вид проверки")

    result = {"tool": "pre-check", "mode": mode, "root": os.path.abspath(root),
              "enforced": enforced, "plan_status": statuses[0] if statuses else "",
              "counts": {"req": len(reqs), "ac": len(acs), "tc": len(cases),
                         "tagged": len(tagged), "code": int(code)},
              "findings": findings, "blocked": blocked, "skipped_tags": skipped,
              "status": "FAIL" if findings else ("BLOCKED" if blocked else "PASS")}

    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"pre-check: {root} [{mode}] — {result['status']}")
        print(f"REQ={len(reqs)} AC={len(acs)} TC={len(cases)} "
              f"тегов={len(tagged)} код={'есть' if code else 'нет'}")
        for f in findings:
            tr = f" (учтено: {f['tracked_by']})" if f["tracked_by"] else ""
            print(f"  {f['severity']:7} {f['code']} {f['text']}{tr}")
        for ac, src in skipped.items():
            print(f"  заметка: тег у пропущенного теста не считается ({src})")
        for b in blocked:
            print(f"  BLOCKED {b}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
