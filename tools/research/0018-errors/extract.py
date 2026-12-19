#!/usr/bin/env python3
"""Извлечение кандидатов ошибок из документов пилотов (research 0018).

Сырьё содержит имена/пути пилотов, поэтому по умолчанию пишется ВНЕ
репозитория ai-rnd; в git попадает только агрегат (`inventory.tsv`).
Карта пилотов задаётся снаружи (в git не хранится):

  # pilots.tsv: <метка>\t<путь>
  P1\t/home/user/work/<проект1>
  ...
  python3 tools/research/0018-errors/extract.py \
      --map /path/pilots.tsv --out /path/raw-errors.tsv \
      --inventory out/inventory.tsv

Поля raw-errors.tsv: record_id, pilot, source_kind, source_path, date,
status, severity, class_hint, title, excerpt, tags.
"""
import argparse
import hashlib
import os
import re
import sys

DATE_RE = re.compile(r"(?:20\d{2}[.\-/]\d{2}[.\-/]\d{2}|\b\d{2}\.\d{2}\.20\d{2})")
STATUS_RE = re.compile(
    r"(?:\b(?:ИСПРАВЛЕН[О]?|ЗАКРЫТ[О]?|ОТКРЫТ[О]?|В РАБОТЕ|ПРИНЯТ[О]?|"
    r"ОТКЛОНЕН[О]?|ПРОВЕДЕН[О]?|ВЫПОЛНЕН[О]?|FAIL|PASS|DRAFT)\b)", re.I)
SEV_RE = re.compile(
    r"(?:\b(?:critical|high|medium|low|критическ\w*|высок\w*|средн\w*|низк\w*)\b)",
    re.I)
CLASS_RE = re.compile(r"\b(?:C-(?:0[1-9]|1[0-2])|CWE-\d+|AUD-[A-Za-z0-9-]+|BUG-\d+)\b")
ERR_WORDS = re.compile(
    r"(?i)(?:дефект|баг|ошибк|находк|уязвим|несоответств|проблем|"
    r"исправ|починен|устран|фикс|регресс|сбой|паник|утечк|обход|"
    r"риск|недостат|замечан|fail|bug|fix|error|defect|finding|issue|crash)")
STRONG_ERR = re.compile(
    r"(?i)(?:дефект|баг|ошибк|находк|уязвим|исправ|починен|устран|"
    r"сбой|паник|утечк|обход|fail|bug|fix|error|defect|finding)")
REG_CASE = re.compile(
    r"(?i)(?:регресси\w*\s*:|регрессия\s+[А-ЯA-Z]|"
    r"неполн\w*\s+(?:закрыт|исправлен|фикс)|исправлен\w*\s+неполно|"
    r"(?:повторно|снова|вновь)\s+(?:открыт|проявил|возник|воспроизв|найден)|"
    r"переоткрыт\w*\s+(?:ранее|закрыт|баг|дефект)|"
    r"ранее\s+(?:исправлен|закрыт|найден)\w*[^.\n]{0,80}"
    r"(?:снова|вновь|повторно)|"
    r"(?:сломал\w*)\s+(?:сборк|тест|гейт|регресс|машинн|справк|работу)|"
    r"(?:миграц|эксперимент|исправ|правк|доработк|изменен|автофикс|"
    r"фильтр|сделал)[^.\n]{0,100}сломал\w*)")
TEMPLATE_REG = re.compile(r"(?i)(?:неполное\s+исправление\s+прошлого\s+аудита|"
                          r"исправление\s+и\s+регресс-тест\s+внесены)")

# Источник -> шаблоны путей относительно корня пилота.
SOURCES = [
    ("bug", ("doc/ai/bugs/*.md",), "document"),
    ("finding", ("doc/ai/audit/findings/*.md",), "document"),
    ("audit", ("doc/ai/audit/*.md", "doc/ai/audit/**/*.md"), "extract"),
    ("qa", ("doc/ai/qa/**/*.md",), "extract"),
    ("plan", ("doc/ai/plans/**/*.md",), "extract"),
    ("quality", ("doc/ai/quality/*.md",), "extract"),
    ("notes", ("doc/ai/notes/**/*.md", "doc/ai/analyses/*.md"), "extract"),
    ("debt", ("doc/ai/debt/*.md", "doc/ai/TECH-DEBT.md"), "extract"),
    ("bugs_md", ("BUGS.md", "BUGS-*.md"), "extract"),
    ("changelog", ("CHANGELOG.md", "ChangeLog"), "lines"),
    ("agent_log", ("AGENT-LOG.md",), "lines"),
]
SKIP_NAMES = {"README.md", "README.txt", "__init__.py"}
SKIP_PREFIX = ("doc/ai/quality/DOC-WIDTH", "doc/ai/quality/EVIDENCE",
               "doc/ai/quality/SAST-", "doc/ai/quality/METRICS",
               "doc/ai/quality/AUDIT-WAIVERS", "doc/ai/quality/DECISION-QUEUE",
               "doc/ai/quality/MUTATION", "doc/ai/quality/COVERAGE")


def glob_files(root, pats):
    import glob
    out = []
    for pat in pats:
        out.extend(glob.glob(os.path.join(root, pat), recursive=True))
    res = []
    for p in sorted(set(out)):
        if not os.path.isfile(p):
            continue
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        if os.path.basename(p) in SKIP_NAMES:
            continue
        if any(rel.startswith(x) for x in SKIP_PREFIX):
            continue
        res.append((rel, p))
    return res


def norm(s, limit=400):
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit]


def first_heading(text, fallback):
    for line in text.splitlines():
        m = re.match(r"^\s*#{1,3}\s+(.+)$", line)
        if m:
            return norm(m.group(1), 200)
    for line in text.splitlines():
        if line.strip():
            return norm(line, 200)
    return fallback


def doc_title(rel, text):
    """Заголовок документа: stem файла + тема/заголовок (для дедупа)."""
    stem = os.path.splitext(os.path.basename(rel))[0]
    m = re.search(r"(?im)^\s*Тема:\s*(.+)$", text)
    if m:
        return norm(stem + " — " + m.group(1), 200)
    h = first_heading(text, "")
    return norm(stem + (" — " + h if h else ""), 200)


def meta(text):
    d = DATE_RE.search(text[:3000])
    st = STATUS_RE.search(text[:3000])
    sv = []
    for m in re.finditer(r"(?im)^\|\s*(?:Severity|Критичность)\s*\|\s*([^|]+)",
                         text):
        sv.append(norm(m.group(1), 60))
    if not sv:
        m = SEV_RE.search(text[:3000])
        if m:
            sv.append(m.group(0))
    hints = sorted(set(CLASS_RE.findall(text)))
    return (d.group(0) if d else "", st.group(0) if st else "",
            ";".join(sv)[:120], ",".join(hints[:12]))


def line_title(line):
    line = line.strip()
    line = re.sub(r"^\s*(?:[-*+]|\d+[.)]|\|)\s*", "", line)
    return norm(line, 240)


def extract_items(text):
    """Кандидаты из документа: строки-маркеры, таблицы, заголовки."""
    items = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not line.strip():
            continue
        low = line.strip()
        if low.startswith("|"):
            if set(low) <= set("|-: "):
                continue
            cells = [c.strip() for c in low.strip("|").split("|")]
            if not cells:
                continue
            if not ERR_WORDS.search(low) and not CLASS_RE.search(low):
                continue
            if re.match(r"(?i)^(ID|№|Severity|Поле|Класс|Автор|Статус|"
                        r"Дата|Файл|Основание|Задача|Ветка|Приоритет|"
                        r"Объект|Триаж|Закрытие|Инвариант|Происхождение|"
                        r"Повтор|Мера|Sweep)\b", cells[0]):
                continue
            items.append(norm(" | ".join(cells), 400))
            continue
        if re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line):
            if STRONG_ERR.search(line) or CLASS_RE.search(line):
                items.append(norm(line, 400))
            continue
        if re.match(r"^\s*#{2,4}\s+", line):
            clean = re.sub(r"^\s*#{2,4}\s*", "", line).strip()
            if re.match(r"(?i)^(?:\d+[.)]?\s*)?"
                        r"(?:находки|ошибки|дефекты|риски|проблемы|итоги|"
                        r"результаты|проверки|причины|исправления|"
                        r"регресс|выводы|остаток)\s*$", clean):
                continue
            if STRONG_ERR.search(line):
                items.append(norm(line, 400))
    # Дополнительный проход: строки-признаки регрессий/повторов,
    # даже если это обычный абзац (для S2a/RG-01, RG-02).
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("```") or s.startswith("|"):
            continue
        if TEMPLATE_REG.search(s) or "регресс-тест" in s.lower():
            continue
        if REG_CASE.search(s):
            items.append(norm(s, 400))
    # Дедуп внутри документа
    seen, out = set(), []
    for it in items:
        k = it.lower()
        if k not in seen:
            seen.add(k)
            out.append(it)
    return out


def extract_lines(text):
    """Кандидаты из журналов/CHANGELOG: маркеры, заголовки, регрессии."""
    items = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not line.strip():
            continue
        s = line.strip()
        is_marker = (re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line)
                     or re.match(r"^\s*#{1,4}\s+", line) or s.startswith("|"))
        if not is_marker and not REG_CASE.search(line):
            continue
        if TEMPLATE_REG.search(line):
            continue
        if STRONG_ERR.search(line) or CLASS_RE.search(line) or REG_CASE.search(line):
            items.append(norm(line, 400))
    seen, out = set(), []
    for it in items:
        k = it.lower()
        if k not in seen:
            seen.add(k)
            out.append(it)
    return out


def tags_for(text):
    tags = []
    low = text.lower()
    checks = [
        ("path", ("симлинк", "symlink", "путь", "path", "toctou", "/tmp")),
        ("bounds", ("границ", "переполн", "overflow", "panic", "паник", "утечк", "oom", "лимит")),
        ("auth", ("аутентиф", "авторизац", "пароль", "токен", "подпис", "сертификат", "pki", "acl")),
        ("crypto", ("крипт", "crypto", "tls", "гост", "gost", "hmac", "iv", "mac", "ключ")),
        ("ffi", ("ffi", "cgo", "unsafe", "abi", "x11", "xlib", "jni")),
        ("race", ("гонк", "race", "поток", "mutex", "мьютекс", "горутин", "deadlock")),
        ("escape", ("escape", "инъекц", "санитайз", "bidi", "osc", "csi", "escape", "вставк", "paste")),
        ("secrets", ("секрет", "пароль", "pin", "redact", "лог", "журнал")),
        ("platform", ("windows", "android", "wayland", "aurora", "astra", "armv7", "mips")),
        ("build", ("сборк", "installer", "установ", "ci", "rpm", "deb", "docker", "package")),
        ("failopen", ("fail-open", "умолчан", "конфиг", "флаг", "опци", "env")),
        ("resources", ("лимит", "очеред", "таймаут", "памят", "cpu", "ddos", "нагрузк")),
        ("test", ("флейк", "flake", "тест", "test")),
        ("doc", ("документ", "readme", "отчёт", "регламент", "план")),
    ]
    for tag, words in checks:
        if any(w in low for w in words):
            tags.append(tag)
    return ",".join(tags)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True, help="TSV <метка>\\t<путь>")
    ap.add_argument("--out", required=True, help="сырой TSV (вне git)")
    ap.add_argument("--inventory", help="агрегат по метке/источнику")
    args = ap.parse_args()

    pilots = []
    for line in open(args.map, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 2:
            pilots.append((parts[0].strip(), parts[1].strip()))

    rows = []
    counters = {}
    seq = 0
    for label, root in pilots:
        if not os.path.isdir(root):
            print(f"skip: {label}: not a directory", file=sys.stderr)
            continue
        for kind, pats, mode in SOURCES:
            for rel, path in glob_files(root, pats):
                if kind == "audit" and "/audit/findings/" in ("/" + rel):
                    continue
                try:
                    text = open(path, encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                if not text.strip():
                    continue
                m_date, m_status, m_sev, m_hints = meta(text)
                if mode == "document":
                    items = [first_heading(text, os.path.basename(rel))]
                elif mode == "lines":
                    items = extract_lines(text)
                else:
                    items = extract_items(text)
                    if kind == "audit" and not items:
                        # отчёт без выделенных строк: берём заголовок,
                        # если он про ошибку/аудит
                        h = first_heading(text, "")
                        if h and ERR_WORDS.search(h + " " + text[:500]):
                            items = [h]
                for item in items:
                    # Для документов excerpt — шапка; для элементов — сам текст
                    excerpt = norm(item if mode != "document" else text[:500], 500)
                    title = (doc_title(rel, text) if mode == "document"
                             else line_title(item))
                    if not title:
                        title = os.path.basename(rel)
                    seq += 1
                    rid = f"R-{label}-{seq:06d}"
                    h = hashlib.sha256((label + "|" + rel + "|" + item)
                                       .encode("utf-8", "ignore")).hexdigest()[:12]
                    rows.append((rid, label, kind, rel, m_date, m_status,
                                 m_sev, m_hints, title, excerpt,
                                 tags_for(item + " " + title), h))
                    key = (label, kind)
                    counters[key] = counters.get(key, 0) + 1

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("record_id\tpilot\tsource_kind\tsource_path\tdate\tstatus\t"
                 "severity\tclass_hint\ttitle\texcerpt\ttags\ttext_hash\n")
        for r in rows:
            fh.write("\t".join(str(x).replace("\t", " ").replace("\n", " ")
                               for x in r) + "\n")
    if args.inventory:
        os.makedirs(os.path.dirname(os.path.abspath(args.inventory)),
                    exist_ok=True)
        with open(args.inventory, "w", encoding="utf-8") as fh:
            fh.write("pilot\tsource_kind\trecords\n")
            for (lab, kind), n in sorted(counters.items()):
                fh.write(f"{lab}\t{kind}\t{n}\n")
    print(f"extracted: records={len(rows)}, pilots={len(pilots)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
