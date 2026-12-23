#!/usr/bin/env python3
"""Проверка свидетельств ai-rnd для ИИ-разработки по ГОСТ Р 56939—2024.

Каждый контроль привязан к процессу/пункту ГОСТ (без выдуманных
подпунктов) и к артефакту ai-rnd. Статус — наличие свидетельства в
репозитории, а не сертификационное соответствие.

Запуск:
  python3 tools/research/0024-gost-ai/audit_ai_controls.py --root . \
      --out doc/ai/research/artifacts/0024
"""
import argparse
import os
import re

# id, control, gost, evidence file, evidence regex, status, gap
CONTROLS = [
    ("AI-01", "Ответственность и утверждение результата человеком",
     "4.5, 5.1, 5.9", "templates/AGENTS.md", r"Ответственность на человеке",
     "PARTIAL", "P2-автокоммит разрешён агенту после make check; независимое ревью не обязательно для каждого изменения"),
    ("AI-02", "Роли, компетенции и обучение (человек/агент)",
     "5.2", "AGENTS.md", r"Режимы работы",
     "PARTIAL", "скилы/чек-листы есть; записей обучения и пересмотра компетенций нет"),
    ("AI-03", "Требования безопасности и трассировка",
     "5.3", "templates/SPEC-F-security.md", r"безопасност",
     "PARTIAL", "шаблон есть; полнота трассировки в проектах не подтверждена"),
    ("AI-04", "Управление конфигурацией и целостность версий",
     "5.4", "REGULATION.md", r"5\.9",
     "PARTIAL", "git/версии есть; перечень элементов конфигурации и базовая линия релиза не закреплены"),
    ("AI-05", "Управление недостатками и запросами на изменение",
     "5.5", "doc/ai/bugs/README.md", r"дефект",
     "DONE", "bugs/changes/debt/CAPA и реестры есть"),
    ("AI-06", "Архитектура и связанные решения",
     "5.6", "doc/ai/adr/README.md", r"ADR",
     "DONE", "SPEC-A/ADR/architecture-change и проверки есть"),
    ("AI-07", "Модель угроз и поверхность атаки, включая агента",
     "5.7", "templates/SPEC-F-security.md", r"Модель угроз",
     "PARTIAL", "агент, инструменты, MCP и prompt injection не обязательны в модели угроз (G-15)"),
    ("AI-08", "Правила безопасного кодирования и ИИ-кода",
     "5.8", "templates/CODING-STANDARD.md", r"безопасн",
     "PARTIAL", "правила кодирования есть; отдельного обязательного правила для кода, сгенерированного ИИ, нет"),
    ("AI-09", "Независимая экспертиза исходного кода",
     "5.9", "templates/AGENT-REVIEW.md", r"ревью",
     "PARTIAL", "ревью описано; защита от самоодобрения агентом не закреплена как гейт"),
    ("AI-10", "Статический анализ (включая ИИ-ошибки)",
     "5.10", "Makefile", r"safe-go-scan",
     "DONE", "SAST/секрет-скан/храповики и make check есть"),
    ("AI-11", "Динамический анализ и фаззинг",
     "5.11", "templates/scripts/itest.sh", r"",
     "PARTIAL", "itest/fuzz-smoke в шаблонах; регулярность и DAST не обязательны"),
    ("AI-12", "Безопасная сборка и среда CI",
     "5.12, 5.13", "Makefile", r"check:",
     "PARTIAL", "локальная сборка/гейты есть; изоляция и hardening CI-среды не описаны"),
    ("AI-13", "Доступ, ветки, целостность кода",
     "5.14", "templates/CODEOWNERS", r"",
     "PARTIAL", "git-flow/CODEOWNERS есть; защита веток и подписи не обязательны"),
    ("AI-14", "Секреты и изоляция агентских инструментов",
     "5.15", "SECURITY.md", r"секрет",
     "PARTIAL", "секрет-скан/правила есть; менеджер секретов и ротация вне репозитория"),
    ("AI-15", "Зависимости, инструменты и цепочка поставки ИИ",
     "5.16, 5.17", "templates/EXTERNAL.md", r"",
     "PARTIAL", "реестр внешних зависимостей/лицензии есть; модели/инструменты ИИ и их происхождение не учитываются"),
    ("AI-16", "Тестирование функциональное и нефункциональное",
     "5.18, 5.19", "templates/test-plan.md", r"",
     "DONE", "AC/тесты/протоколы; NFR/нагрузка — частично"),
    ("AI-17", "Выпуск и поставка",
     "5.20, 5.21", "Makefile", r"check:",
     "PARTIAL", "версия/журнал/контрольные суммы есть; подпись и хранение копий не обязательны"),
    ("AI-18", "Поддержка, уязвимости, реагирование и EOL",
     "5.22–5.25", "SECURITY.md", r"",
     "PARTIAL", "канал сообщений/CAPA есть; SLA/CVSS/advisory и мониторинг CVE/БДУ не обязательны"),
    ("AI-19", "Учёт ИИ-участия и прослеживаемость доказательств",
     "3.3, 4.11, 5.4", "doc/ai/quality/EVIDENCE.tsv", r"",
     "PARTIAL", "EVIDENCE/AGENT-LOG есть; модель/версия/промпт и ревизия не обязательны для каждого изменения"),
    ("AI-20", "Среда разработки: контроль версий, CI, задачи, ошибки",
     "4.13", "Makefile", r"gates:",
     "DONE", "git + make check + реестры задач/ошибок есть"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    rows = []
    for cid, control, gost, rel, pattern, status, gap in CONTROLS:
        p = os.path.join(root, rel)
        found = os.path.exists(p)
        if found and pattern:
            text = open(p, encoding="utf-8", errors="replace").read()
            found = re.search(pattern, text, re.I | re.M) is not None
        if not found:
            status = "MISSING"
        rows.append((cid, control, gost, rel, status, gap))
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "ai-controls.tsv"), "w", encoding="utf-8") as fh:
        fh.write("id\tcontrol\tgost\tai_rnd_evidence\tstatus\tgap\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    stats = {}
    for r in rows:
        stats[r[4]] = stats.get(r[4], 0) + 1
    with open(os.path.join(args.out, "ai-controls-summary.tsv"), "w", encoding="utf-8") as fh:
        fh.write("status\tcount\n")
        for k in sorted(stats):
            fh.write(f"{k}\t{stats[k]}\n")
    print("controls:", len(rows), "stats:", stats)


if __name__ == "__main__":
    main()
