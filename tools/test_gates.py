#!/usr/bin/env python3
"""Гейты комплекта: терминология, предкодовый контроль, отчёт, TODO.

Каждый тест помечен `# spec: AC-SELF-N`; критерии — `doc/SPEC/SPEC.md` §4.
Запуск: `python3 tools/test_gates.py` (входит в `make tools-check`).
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def run(script, *args, cwd=None):
    return subprocess.run([PY, os.path.join(ROOT, "tools", script)] + list(args),
                          capture_output=True, text=True, cwd=cwd or ROOT)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


# spec: AC-SELF-1
def test_term_detector():
    """Синоним в нормативном документе — находка; упоминание в правилах — нет."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "templates", "x.md"),
              "# Шаблон\n\nРаздел про тест-кейс без переименования.\n")
        res = run("check-terms.py", tmp)
        assert res.returncode == 1, res.stdout + res.stderr
        assert "тест-кейс" in res.stdout, res.stdout
        # определение синонима (строка «не использовать») не считается
        write(os.path.join(tmp, "templates", "x.md"),
              "# Шаблон\n\n«тест-кейс» — синоним, не использовать.\n")
        res = run("check-terms.py", tmp)
        assert res.returncode == 0, res.stdout + res.stderr


# spec: AC-SELF-3
def test_json_clean_with_report():
    """Отчёт и JSON вместе: stdout — только JSON."""
    import json
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "TODO.md"), "# TODO\n\n[ ] AR-0001 один\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "ai-rnd-check.sh"),
             "--json", "--report", os.path.join(tmp, "r.md"), tmp],
            capture_output=True, text=True)
        data = json.loads(res.stdout)
        assert "score" in data, res.stdout[:200]


# spec: AC-SELF-2
def test_template_gates():
    """Заготовки гейтов: mutation SKIP без инструмента, инвентари валидны."""
    with tempfile.TemporaryDirectory() as tmp:
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "templates", "scripts", "mutation.sh")],
            capture_output=True, text=True, cwd=tmp)
        assert res.returncode == 0, res.stderr
        assert "SKIP" in res.stderr + res.stdout, res.stderr
        write(os.path.join(tmp, "UI-INVENTORY.tsv"),
              "# id\tэкран\tэлемент\tдействие\tкод\tстатус\n"
              "UI-1\tmain\tкнопка\tнажатие\tCHK-1\tесть\n")
        res = subprocess.run(["make", "-f", os.path.join(ROOT, "templates", "Makefile"),
                              "ui-inventory"], cwd=tmp, capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        write(os.path.join(tmp, "CONFIGS.tsv"),
              "# ключ\tкод\tдокумент\tстатус\nx\ta.go\tREADME.md\tok\n")
        res = subprocess.run(["make", "-f", os.path.join(ROOT, "templates", "Makefile"),
                              "confdocs-check"], cwd=tmp, capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr


# spec: AC-SELF-2
def test_precheck_fixtures():
    """Предкодовый контроль: чистая песочница — PASS, посеянные дефекты — FAIL."""
    bench = os.path.join(ROOT, "tools", "research", "0011-precode-gate")
    clean = run("pre-check.py", "--check", os.path.join(bench, "clean"))
    assert clean.returncode == 0, clean.stdout
    holes = run("pre-check.py", "--check", os.path.join(bench, "holes"))
    assert holes.returncode == 1, holes.stdout
    assert "PRE-01" in holes.stdout, holes.stdout
    legacy = run("pre-check.py", "--check", os.path.join(bench, "legacy"))
    assert legacy.returncode == 0 and "BLOCKED" in legacy.stdout, legacy.stdout


# spec: AC-SELF-3
def test_report_has_fields():
    """Отчёт проверки содержит код, шкалу, «учтено», дельту и раздел BLOCKED."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "TODO.md"),
              "# TODO\n\n" + "\n".join(f"[ ] AR-{i:04d} пункт" for i in range(7)))
        report = os.path.join(tmp, "report.md")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "ai-rnd-check.sh"),
             "--quiet", "--report", report, tmp],
            capture_output=True, text=True)
        assert os.path.isfile(report), res.stderr
        body = open(report, encoding="utf-8").read()
        for needle in ("| P | Код |", "Учтено", "Дельта", "Не проверено",
                       "AGENTS-02"):
            assert needle in body, f"нет «{needle}» в отчёте"
        # дельта: повторный прогон с базой помечает находку UNCHANGED
        write(os.path.join(tmp, "prev.json"),
              '{"p0":[],"p1":["AGENTS-02: нет AGENTS.md"],"p2":[]}')
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "ai-rnd-check.sh"), "--quiet",
             "--report", report, "--baseline",
             os.path.join(tmp, "prev.json"), tmp], capture_output=True, text=True)
        body = open(report, encoding="utf-8").read()
        assert "UNCHANGED" in body, body


# spec: AC-SELF-5
def test_anon_sources():
    """Обезличивание: путь проекта и внешний список запрещённых имён."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "templates", "x.md"),
              "Проект в `~/work/secret-proj` и адрес 192.168.1.5.\n")
        res = run("check-anon.py", tmp)
        assert res.returncode == 1, res.stdout
        assert "secret-proj" in res.stdout and "192.168.1.5" in res.stdout
        write(os.path.join(tmp, "templates", "x.md"), "Проект `~/work/projB`.\n")
        res = run("check-anon.py", tmp)
        assert res.returncode == 0, res.stdout
        deny = os.path.join(tmp, "deny.txt")
        write(deny, "secretcorp\n")
        write(os.path.join(tmp, "templates", "y.md"), "Опыт secretcorp.\n")
        os.environ["AI_RND_DENY_FILE"] = deny
        try:
            res = run("check-anon.py", tmp)
            assert res.returncode == 1 and "secretcorp" in res.stdout, res.stdout
            os.remove(os.path.join(tmp, "templates", "y.md"))
            res = run("check-anon.py", tmp)
            assert res.returncode == 0, res.stdout
        finally:
            del os.environ["AI_RND_DENY_FILE"]

    # персональные данные в идентичности коммита и в содержимом
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "config", "user.name", "Ivanov Ivan"],
                       check=True)
        subprocess.run(["git", "-C", tmp, "config", "user.email",
                        "i.ivanov@example-corp.tld"], check=True)
        write(os.path.join(tmp, "AGENTS.md"), "правила\n")
        subprocess.run(["git", "-C", tmp, "add", "."], check=True)
        subprocess.run(["git", "-C", tmp, "commit", "-qm", "init"], check=True)
        deny = os.path.join(tmp, "..", os.path.basename(tmp) + "-deny.txt")
        write(deny, "ivanov\n")
        os.environ["AI_RND_DENY_FILE"] = deny
        try:
            res = run("check-anon.py", "--history", tmp)
            assert res.returncode == 1, res.stdout
            assert "идентичность" in res.stdout, res.stdout
        finally:
            del os.environ["AI_RND_DENY_FILE"]
            os.remove(deny)


# spec: AC-SELF-4
def test_brief():
    """Справка: открытые пункты, долг, планы, аудиты, дефекты, ADR по статусам."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "TODO.md"),
              "# TODO\n\n| [ ] XL-0100 | одна |\n| [ ] XL-0101 | две |\n")
        write(os.path.join(tmp, "doc/ai/debt/TECH-DEBT.md"), "# Долг\n")
        write(os.path.join(tmp, "doc/ai/debt/0001.first.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-001\n- Приоритет: P2\n"
              "- Статус: ОТКРЫТ 2026-12-01\n- Тема: пример\n"
              "- Пакеты: pkg/x\n- Источник: тест\n"
              "- Симптом/место: x\n- Риск: x\n- Решение/объём: x\n"
              "- Пересмотр: 2027-01-01\n- Обновлено: 2026-12-01\n")
        write(os.path.join(tmp, "doc/ai/debt/0002.closed.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-002\n- Приоритет: P3\n"
              "- Статус: ЗАКРЫТ 2026-12-01\n- Тема: пример\n"
              "- Пакеты: pkg/x\n- Источник: тест\n"
              "- Доказательство: Test_X\n")
        write(os.path.join(tmp, "doc/ai/plans/0001.plan-x.md"),
              "# План\n\n| Статус | В РАБОТЕ |\n")
        write(os.path.join(tmp, "doc/ai/adr/0001.dec.md"),
              "# ADR\n\n| Статус | ПРЕДЛОЖЕНО |\n")
        write(os.path.join(tmp, "doc/ai/bugs/0001.open.md"),
              "# Дефект\n\n| Статус | ОТКРЫТ |\n")
        write(os.path.join(tmp, "doc/ai/bugs/0002.closed.md"),
              "# Дефект\n\n| Статус | ИСПРАВЛЕН |\n")
        write(os.path.join(tmp, "doc/ai/bugs/0003.prose.md"),
              "# Дефект\n\nСтатус: НЕ ВОСПРОИЗВЕДЁН.\n")
        write(os.path.join(tmp, "doc/ai/bugs/README.md"),
              "| [0001](0001.open.md) | пример | ОТКРЫТ |\n")
        write(os.path.join(tmp, "doc/ai/bugs/0004.missing.md"),
              "# Дефект\n\nИсправление и регресс: проверка ожидается.\n")
        write(os.path.join(tmp, "doc/ai/bugs/0005.history.md"),
              "# Дефект\n\nСтатус: неизвестен. Ранее закрыт.\n")
        write(os.path.join(tmp, "doc/ai/audit/0001.open.md"),
              "# Аудит\n\n| Статус | ОТКРЫТ |\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "templates/scripts/brief.sh"), tmp],
            capture_output=True, text=True)
        out = res.stdout
        assert "TODO: 2" in out, out
        assert "долг: 1" in out, out
        assert "Планы: 1" in out, out
        assert "аудиты: 1" in out, out
        assert "дефекты: 3 [0001 0004 0005]" in out, out
        assert "ADR: 1" in out, out


# spec: AC-SELF-1
def test_abbr_registry_complete():
    """Сокращения: перечень полон, неизвестное сокращение — находка."""
    assert run("check-abbr.py", ROOT).returncode == 0
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(os.path.join(ROOT, "ABBREVIATIONS.md"), tmp)
        write(os.path.join(tmp, "templates", "x.md"),
              "Требование с сокращением XYZQ без расшифровки.\n")
        res = run("check-abbr.py", tmp)
        assert res.returncode == 1 and "XYZQ" in res.stdout, res.stdout


# spec: AC-SELF-4
def test_todo_hygiene():
    """Гигиена списка: ≤ 6 пунктов — нет находки, 7 — находка TODO-01."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "TODO.md"),
              "# TODO\n\n" + "\n".join(f"[ ] AR-{i:04d} пункт" for i in range(7)))
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "TODO-01" in res.stdout + res.stderr, res.stdout + res.stderr
        write(os.path.join(tmp, "TODO.md"), "# TODO\n\n[ ] AR-0001 один\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools", "ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "TODO-01" not in res.stdout + res.stderr



# spec: AC-SELF-2
def test_change_package_gate():
    """Пакет изменения: валидный проходит, без дельты — CHG-01."""
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "doc/ai/changes/0001-test")
        write(os.path.join(base, "proposal.md"),
              "| Поле | Значение |\n|---|---|\n| CHG | CHG-0001 |\n"
              "| Статус | DRAFT |\n| Владелец | роль |\n"
              "| Дата | 2026-12-14 |\n| Решение | нет |\n"
              "| Основание | дефект |\n\n"
              "## 2a. Производное требование\n\n- Условия: тест.\n")
        write(os.path.join(base, "spec-delta.md"),
              "## ADDED\n\n### REQ-A-1\nТекст.\n\n- AC: AC-A-1\n"
              "- Сценарий: TC-A-1\n")
        write(os.path.join(base, "tasks.md"),
              "| Шаг | Что | Владелец | Проверка | Статус |\n"
              "|---|---|---|---|---|\n| 1 | x | роль | TC-A-1 | НЕ НАЧАТО |\n"
              "## Приёмка\n| AC | TC |\n|---|---|\n| AC-A-1 | TC-A-1 |\n")
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout
        os.remove(os.path.join(base, "spec-delta.md"))
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "CHG-01" in res.stdout, res.stdout


# spec: AC-DOC-2
def test_derived_requirement_gate():
    """Пакет изменения: без секции «Производное требование» — CHG-06."""
    with tempfile.TemporaryDirectory() as tmp:
        base = os.path.join(tmp, "doc/ai/changes/0001-test")
        write(os.path.join(base, "proposal.md"),
              "| Поле | Значение |\n|---|---|\n| CHG | CHG-0001 |\n"
              "| Статус | DRAFT |\n| Владелец | роль |\n"
              "| Дата | 2026-12-14 |\n| Решение | нет |\n"
              "| Основание | дефект |\n")
        write(os.path.join(base, "spec-delta.md"),
              "## ADDED\n\n### REQ-A-1\nТекст.\n\n- AC: AC-A-1\n"
              "- Сценарий: TC-A-1\n")
        write(os.path.join(base, "tasks.md"),
              "| Шаг | Что | Владелец | Проверка | Статус |\n"
              "|---|---|---|---|---|\n| 1 | x | роль | TC-A-1 | НЕ НАЧАТО |\n"
              "## Приёмка\n| AC | TC |\n|---|---|\n| AC-A-1 | TC-A-1 |\n")
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "CHG-06" in res.stdout, res.stdout
        with open(os.path.join(base, "proposal.md"), "a", encoding="utf-8") as fh:
            fh.write("\n## 2a. Производное требование\n\n- Условия: тест.\n")
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout


# spec: AC-SELF-2
def test_plan_dor_waves():
    """План 0005+: DoR, волны и findings; открытый B — PLAN-02."""
    with tempfile.TemporaryDirectory() as tmp:
        plans = os.path.join(tmp, "doc/ai/plans")
        write(os.path.join(plans, "0005.plan-x.md"),
              "| Поле | Значение |\n|---|---|\n| Дата | 2026-12-14 |\n"
              "| Статус | К ИСПОЛНЕНИЮ |\n\n## 2a. Готовность (DoR)\n\n"
              "| Поле | Значение |\n|---|---|\n| Владелец | роль |\n"
              "| Решения B | нет |\n| AC/тест-план | AC-A-1 |\n"
              "| Откат | revert |\n| Доказательства | make check |\n\n"
              "## 2b. Волны\n\n| Волна | Вход | Шаги | Выход | Проверка | Свежая сессия |\n"
              "|---|---|---|---|---|---|\n| 1 | план | шаг | итог | make check | да |\n")
        write(os.path.join(plans, "0005.findings.md"),
              "# Находки\n\n## Факты\n\n- факт\n\n## Ссылки\n\n- план\n")
        res = run("plan_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout
        write(os.path.join(tmp, "doc/ai/quality/DECISION-QUEUE.tsv"),
              "# id\tclass\tquestion\timpact\towner\tstatus\tdue\tdecision\n"
              "Q-001\tB\tвопрос\tP1\tроль\tOPEN\t2026-12-31\t\n")
        text = open(os.path.join(plans, "0005.plan-x.md"), encoding="utf-8").read()
        write(os.path.join(plans, "0005.plan-x.md"),
              text.replace("| Решения B | нет |", "| Решения B | Q-001 |"))
        res = run("plan_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "PLAN-02" in res.stdout, res.stdout


# spec: AC-SELF-2
def test_decision_queue_gate():
    """Очередь решений: класс/статус проверяются, brief сортирует B."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "doc/ai/quality/DECISION-QUEUE.tsv")
        write(path, "# id\tclass\tquestion\timpact\towner\tstatus\tdue\tdecision\n"
                    "Q-001\tX\tвопрос\tP1\tроль\tOPEN\t2026-12-31\t\n")
        res = run("decision_queue.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "QUEUE-02" in res.stdout, res.stdout
        write(path, "# id\tclass\tquestion\timpact\towner\tstatus\tdue\tdecision\n"
                    "Q-001\tB\tвопрос\tP1\tроль\tOPEN\t2026-12-31\t\n")
        res = run("decision_queue.py", "--brief", "--root", tmp)
        assert res.returncode == 0 and "Q-001" in res.stdout, res.stdout


# spec: AC-SELF-2
def test_evidence_stale():
    """Evidence: запись проходит, правка файла делает STALE."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "f.txt"), "one\n")
        reg = os.path.join(tmp, "EVIDENCE.tsv")
        res = run("evidence.py", "record", "--root", tmp, "--file", reg,
                  "--plan", "0005", "--ac", "AC-A-1", "--risk", "none",
                  "--files", "f.txt", "--", PY, "-c", "print('ok')")
        assert res.returncode == 0, res.stdout + res.stderr
        res = run("evidence.py", "check", "--root", tmp, "--file", reg)
        assert res.returncode == 0, res.stdout
        write(os.path.join(tmp, "f.txt"), "two\n")
        res = run("evidence.py", "check", "--root", tmp, "--file", reg)
        assert res.returncode == 1 and "STALE" in res.stdout, res.stdout


# spec: AC-SELF-2
def test_md_list_preflight():
    """MD -> PDF: список после абзаца без пустой строки — MD-01."""
    with tempfile.TemporaryDirectory() as tmp:
        bad = os.path.join(tmp, "bad.md")
        write(bad, "Текст:\n* пункт\n")
        res = run("check-md-lists.py", "--check", bad)
        assert res.returncode == 1 and "MD-01" in res.stdout, res.stdout
        good = os.path.join(tmp, "good.md")
        write(good, "Текст:\n\n* пункт\n")
        res = run("check-md-lists.py", "--check", good)
        assert res.returncode == 0, res.stdout


# spec: AC-SELF-6
def test_changelog_order():
    """CHANGELOG: старые записи ниже новых; обратный порядок — CL-01."""
    with tempfile.TemporaryDirectory() as tmp:
        bad = os.path.join(tmp, "CHANGELOG.md")
        write(bad, "# Changelog\n\n## 2026.01.01\n\n- old\n\n## 2026.02.01\n\n- new\n")
        res = run("check_changelog_order.py", "--check", bad)
        assert res.returncode == 1 and "CL-01" in res.stdout, res.stdout
        good = os.path.join(tmp, "CHANGELOG.md")
        write(good, "# Changelog\n\n## 2026.02.01\n\n- new\n\n## 2026.01.01\n\n- old\n")
        res = run("check_changelog_order.py", "--check", good)
        assert res.returncode == 0, res.stdout


# spec: AC-DOC-1
def test_bug_closure_gate():
    """Закрытый дефект нового образца: без поля «Закрытие» — BUG-03."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "doc/ai/bugs/0011.x.md"),
              "# Дефект\n\n| Поле | Значение |\n|---|---|\n"
              "| Статус | ИСПРАВЛЕН |\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "BUG-03" in res.stdout + res.stderr, res.stdout + res.stderr
        write(os.path.join(tmp, "doc/ai/bugs/0011.x.md"),
              "# Дефект\n\n| Поле | Значение |\n|---|---|\n"
              "| Статус | ИСПРАВЛЕН |\n| Закрытие | коммит abc; 2026-12-14 |\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "BUG-03" not in res.stdout + res.stderr, res.stdout + res.stderr


# spec: AC-DOC-3
def test_protocol_method_link():
    """Новый протокол: без поля «Методика» со ссылкой — QA-02."""
    with tempfile.TemporaryDirectory() as tmp:
        qa = os.path.join(tmp, "doc/ai/qa")
        base = ("# Протокол\n| Поле | Значение |\n|---|---|\n"
                "| Дата | 2026-12-14 |\n| Время | сессия |\n"
                "| Место | host |\n| Объект | сборка |\n"
                "| Средства | tool |\n| Основание | план |\n"
                "## 1. Воспроизводимость\nok\n## 2. Условия\nok\n"
                "## 3. Методика\n1. шаг\n"
                "## 4. Ожидаемый и полученный результат\nok\n"
                "## 5. Недостатки\nнет\n## 6. Метрики\n1\n"
                "## 7. Выводы и рекомендации\nPASS\n## 9. Evidence\nlog\n")
        write(os.path.join(qa, "0002.protocol-x.md"), base)
        res = run("protocol_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "QA-02" in res.stdout, res.stdout
        write(os.path.join(qa, "0002.protocol-x.md"),
              base.replace("| Основание | план |\n",
                           "| Основание | план |\n"
                           "| Методика | skill/spec-first шаг 1 |\n"))
        res = run("protocol_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout


# spec: AC-DOC-4
def test_old_school_templates():
    """Шаблоны содержат основание, действия, возражения, приёмку."""
    required = {
        "templates/decision.md": ("Основание", "Пункты решения",
                                  "Возражения", "Исполнение"),
        "templates/adr.md": ("Основание", "Пункты решения",
                             "Возражения", "Исполнение"),
        "templates/review-protocol.md": ("Повестка", "Решения",
                                         "Возражения", "Следующий обзор"),
        "templates/plan.md": ("Заменяет/снимает", "ответственная роль"),
        "templates/test-plan.md": ("Методика", "Нештатные случаи"),
        "templates/protocol.md": ("| Методика |", "Шаг", "повторить", "Сдал", "Принял"),
        "templates/acceptance.md": ("Основание", "Объём", "Сдал", "Принял"),
        "templates/qa-report.md": ("Исходная задача", "Недостатки"),
    }
    def missing(text, needles):
        return [n for n in needles if n not in text]
    for rel, needles in required.items():
        path = os.path.join(ROOT, rel)
        assert os.path.isfile(path), rel
        text = open(path, encoding="utf-8").read()
        assert not missing(text, needles), (rel, missing(text, needles))
    assert missing("# Файл\n", ("Основание",)) == ["Основание"]


# spec: AC-SELF-6
def test_protocol_fields():
    """Протокол qa/: полный PASS, без поля — QA-01."""
    with tempfile.TemporaryDirectory() as tmp:
        qa = os.path.join(tmp, "doc/ai/qa")
        full = """# Протокол
| Поле | Значение |
|---|---|
| Дата | 2026-12-14 |
| Время | сессия |
| Место | host |
| Объект | сборка |
| Средства | tool |
| Основание | план |
## 1. Воспроизводимость
ok
## 2. Условия
ok
## 3. Методика
ok
## 4. Ожидаемый и полученный результат
ok
## 5. Недостатки
нет
## 6. Метрики
1
## 7. Выводы и рекомендации
PASS
## 9. Evidence
log
"""
        write(os.path.join(qa, "0001.protocol-x.md"), full)
        res = run("protocol_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout
        write(os.path.join(qa, "0001.protocol-x.md"), full.replace("| Место | host |\n", ""))
        res = run("protocol_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "QA-01" in res.stdout, res.stdout


# spec: AC-DOC-5
def test_knowledge_records():
    """Классы знания: шаблоны полны, неполная запись — INV/PIT/BENCH-01."""
    req = {
        "templates/CODE-INVARIANTS.md": ("Правило", "Куплено", "Граница", "Регресс-тест"),
        "templates/pitfall.md": ("Симптом", "Как поймать", "Правильный замер", "Регресс"),
        "templates/bench-log.md": ("Статус", "Профиль", "Результат", "Репро"),
    }
    for rel, needles in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for n in needles:
            assert n in text, (rel, n)
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "doc/ai/quality/CODE-INVARIANTS.md"),
              "# Инварианты\n\nПравило без причины.\n")
        write(os.path.join(tmp, "doc/ai/quality/PITFALLS.md"),
              "# Ловушки\n\nСимптом есть, остальное нет.\n")
        write(os.path.join(tmp, "doc/ai/load/BENCH-LOG.md"),
              "# Журнал\n\nСтатус есть.\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        out = res.stdout + res.stderr
        for code in ("INV-01", "PIT-01", "BENCH-01"):
            assert code in out, (code, out)
        write(os.path.join(tmp, "doc/ai/quality/CODE-INVARIANTS.md"),
              "# Инварианты\nПравило. Куплено. Граница. Регресс-тест.\n")
        write(os.path.join(tmp, "doc/ai/quality/PITFALLS.md"),
              "# Ловушки\nСимптом. Как поймать. Правильный замер. Регресс.\n")
        write(os.path.join(tmp, "doc/ai/load/BENCH-LOG.md"),
              "# Журнал\nСтатус. Профиль. Результат. Репро.\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        out = res.stdout + res.stderr
        for code in ("INV-01", "PIT-01", "BENCH-01"):
            assert code not in out, (code, out)


# spec: AC-DOC-6
def test_gate_artifacts_stamp():
    """Самопроверка и штамп: шаблоны полны, приёмка без штампа — ACC-01."""
    req = {
        "templates/baseline.md": ("Железо/ОС", "Серия/шум", "измеренного разброса"),
        "templates/acceptance.md": ("Штамп артефакта", "Чистота контура", "Точка раскатки"),
        "templates/protocol.md": ("Штамп артефакта", "Чистота контура", "Точка раскатки"),
        "checklists/testing.md": ("негативную фикстуру", "мутанта", "отрицательный"),
    }
    for rel, needles in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for n in needles:
            assert n in text, (rel, n)
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "doc/ai/qa/0001.acceptance-x.md"),
              "# Приёмка\n\n| Поле | Ревизия |\n|---|---|\n| Ревизия | abc |\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "ACC-01" in res.stdout + res.stderr, res.stdout + res.stderr
        write(os.path.join(tmp, "doc/ai/qa/0001.acceptance-x.md"),
              "# Приёмка\n\nШтамп артефакта. Чистота контура. Точка раскатки.\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        assert "ACC-01" not in res.stdout + res.stderr, res.stdout + res.stderr


# spec: AC-DOC-7
def test_handoff_notice_state():
    """HANDOFF/HAND-01, записка/CONS-01, развилка и дрейф в шаблонах."""
    req = {
        "templates/decision.md": ("Варианты и цена", "Рекомендация", "блокирует"),
        "templates/drift-audit.md": ("Доказано", "покраснеет", "Опровержение"),
        "templates/notice.md": ("Что делать потребителю", "Памятка интеграции"),
    }
    for rel, needles in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for n in needles:
            assert n in text, (rel, n)
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "docs/HANDOFF-state.md"), "состояние\n")
        write(os.path.join(tmp, "agents/HANDOFF-active.md"), "передача\n")
        write(os.path.join(tmp, "doc/ai/changes/0003-x/proposal.md"),
              "Предлагаемое изменение: меняется внешний контракт API.\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        out = res.stdout + res.stderr
        assert "HAND-01" in out, out
        assert "CONS-01" in out, out
        os.remove(os.path.join(tmp, "docs/HANDOFF-state.md"))
        write(os.path.join(tmp, "doc/ai/changes/0003-x/proposal.md"),
              "внешний контракт API; потребители и записка потребителю.\n")
        res = subprocess.run(
            ["bash", os.path.join(ROOT, "tools/ai-rnd-check.sh"), "--quiet", tmp],
            capture_output=True, text=True)
        out = res.stdout + res.stderr
        assert "HAND-01" not in out, out
        assert "CONS-01" not in out, out


# spec: AC-SELF-1
def test_terminology_unified():
    """Единая терминология: §13.F, FAQ, ABBREVIATIONS согласованы."""
    reg = open(os.path.join(ROOT, "REGULATION.md"), encoding="utf-8").read()
    faq = open(os.path.join(ROOT, "FAQ.md"), encoding="utf-8").read()
    abbr = open(os.path.join(ROOT, "ABBREVIATIONS.md"), encoding="utf-8").read()
    terms = ("инвариант реализации", "ловушка", "журнал значимых замеров",
             "негативный контроль", "штамп артефакта", "пакет развилки",
             "аудит дрейфа", "записка потребителю")
    for t in terms:
        assert t.lower() in reg.lower(), ("REGULATION §13.F", t)
        assert t.lower() in faq.lower(), ("FAQ", t)
    for a in ("`INV`", "`PIT`", "`PITFALLS`", "`CHG`"):
        assert a in abbr, ("ABBREVIATIONS", a)


def _min_pdf(path, marker):
    """Minimal ASCII PDF with one text line (for pdftotext tests)."""
    stream = f"BT /F1 10 Tf 20 700 Td ({marker}) Tj ET\n"
    pdf = f"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj
4 0 obj
<< /Length {len(stream)} >>
stream
{stream}endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
trailer
<< /Root 1 0 R >>
%%EOF
"""
    with open(path, "w", encoding="latin1") as fh:
        fh.write(pdf)


# spec: AC-DOC-8
def test_idea_spec_gate():
    """IDEA↔SPEC: структура, карта принципов, отпечаток PDF."""
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "doc/SPEC/SPEC.md"),
              "# SPEC\n\nСсылка на IDEA.md.\n\n"
              "- REQ-A-001 (MUST) Первое требование.\n")
        idea = """# IDEA

| Поле | Значение |
|---|---|
| Статус | ИНФОРМАТИВНЫЙ; PDF — производный |

## 2. Принципы и обязательные подходы

<!-- idea:principles -->

- `I-01` **Первый принцип.** Следствие.
- `I-02` **Второй принцип.** Следствие.
<!-- /idea:principles -->

## 4. Оценка эффективности и доказательная база

Текст оценки.

## 9. Связь со SPEC

<!-- idea:spec-map -->

- `I-01` → `REQ-A-001`
- `I-02` → `REQ-A-001`
<!-- /idea:spec-map -->
"""
        idea_path = os.path.join(tmp, "IDEA.md")
        write(idea_path, idea)
        marker = "IDEA-SHA256:" + hashlib.sha256(idea.encode("utf-8")).hexdigest()
        pdf_path = os.path.join(tmp, "IDEA.pdf")
        _min_pdf(pdf_path, marker)
        res = run("idea_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout + res.stderr

        # Principle without mapping -> IDEA-G03.
        write(idea_path, idea.replace("- `I-02` → `REQ-A-001`\n", ""))
        res = run("idea_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "IDEA-G03" in res.stdout, res.stdout

        # Mapping to a missing SPEC requirement -> IDEA-G04.
        write(idea_path, idea.replace("`I-02` → `REQ-A-001`",
                                      "`I-02` → `REQ-A-999`"))
        res = run("idea_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "IDEA-G04" in res.stdout, res.stdout

        # Stale PDF fingerprint -> IDEA-G06 (when pdftotext is available).
        write(idea_path, idea + "\nДополнение.\n")
        res = run("idea_check.py", "--check", "--root", tmp)
        if shutil.which("pdftotext"):
            assert res.returncode == 1 and "IDEA-G06" in res.stdout, res.stdout

        # Normative keyword in IDEA -> IDEA-G07.
        write(idea_path, idea + "\nMUST менять поведение.\n")
        res = run("idea_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "IDEA-G07" in res.stdout, res.stdout


# spec: AC-DOC-9
def test_debt_gate():
    """Техдолг: файлы NNNN.<тема>.md; сводка/индекс/поля/статусы/флаги — находки."""
    REG = """# Долг

<!-- DEBT-SUMMARY:BEGIN -->
<!-- DEBT-SUMMARY:END -->

## Реестр

<!-- DEBT-INDEX:BEGIN -->
<!-- DEBT-INDEX:END -->
"""

    def closed(tid="TD-001"):
        return ("- Приоритет: P2\n"
                "- Статус: ЗАКРЫТ 2026-12-01\n"
                "- Тема: пример\n"
                "- Пакеты: pkg/x\n"
                "- Источник: тест\n"
                "- Доказательство: Test_X\n")

    def active(tid="TD-002", status="ОТКРЫТ", date="2026-12-10"):
        extra = ("- Симптом/место: file.go:1\n"
                 "- Риск: пример\n"
                 "- Решение/объём: правка\n"
                 "- Пересмотр: 2027-01-10\n"
                 "- Обновлено: 2026-12-10\n")
        if status == "ЗАБЛОКИРОВАН":
            extra += "- Условие/блокер: нужен стенд\n- Владелец: владелец\n"
        return ("- Приоритет: P2\n"
                f"- Статус: {status} {date}\n"
                "- Тема: пример\n"
                "- Пакеты: pkg/x\n"
                "- Источник: тест\n" + extra)

    def set_records(tmp, records):
        d = os.path.join(tmp, "doc/ai/debt")
        os.makedirs(d, exist_ok=True)
        for name in os.listdir(d):
            if name.endswith(".md") and name != "TECH-DEBT.md":
                os.remove(os.path.join(d, name))
        for tid, body in records.items():
            num = int(tid.split("-")[1])
            name = f"{num:04d}.example.md"
            write(os.path.join(d, name),
                  f"# ТЕХНИЧЕСКИЙ ДОЛГ {tid}\n\n{body}")
        return os.path.join(d, "TECH-DEBT.md")

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "doc/ai/debt/TECH-DEBT.md")
        write(path, REG)
        set_records(tmp, {"TD-001": closed()})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout

        # Сводка не совпадает — DB-03.
        text = open(path, encoding="utf-8").read()
        write(path, text.replace("Не активный: 1", "Не активный: 9"))
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-03" in res.stdout, res.stdout
        write(path, text)

        # Индекс не совпадает — DB-03.
        write(path, text.replace("0001.example.md", "0001.other.md"))
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-03" in res.stdout, res.stdout
        write(path, text)

        # Закрыт без доказательства — DB-02.
        set_records(tmp, {"TD-001": closed().replace(
            "- Доказательство: Test_X", "- Доказательство: —")})
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-02" in res.stdout, res.stdout

        # Передано без подтверждения получателя — DB-02.
        transferred = ("- Приоритет: P3\n- Статус: ПЕРЕДАНО 2026-12-02\n"
                       "- Тема: пример\n- Пакеты: pkg/x\n- Источник: тест\n"
                       "- Куда: projB\n- Подтверждение: нет\n")
        set_records(tmp, {"TD-003": transferred})
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-02" in res.stdout, res.stdout
        set_records(tmp, {"TD-003": transferred.replace(
            "Подтверждение: нет", "Подтверждение: projB:TD-001@2026-12-18")})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout

        # Активный: очередь FIFO и обязательные поля.
        set_records(tmp, {"TD-002": active()})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout
        out = open(path, encoding="utf-8").read()
        assert "Очередь возврата (FIFO): TD-002" in out, out
        set_records(tmp, {"TD-002": active().replace("- Пересмотр: 2027-01-10\n", "")})
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-02" in res.stdout, res.stdout

        # Заблокирован — красный флаг DB-04.
        set_records(tmp, {"TD-002": active(status="ЗАБЛОКИРОВАН")})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-04" in res.stdout, res.stdout

        # > 3 активных — красный флаг DB-04.
        set_records(tmp, {f"TD-{i:03d}": active(f"TD-{i:03d}")
                          for i in range(10, 14)})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-04" in res.stdout, res.stdout

        # > 30 дней без движения и просроченный пересмотр — DB-04.
        old = active(date="2026-10-01").replace(
            "Обновлено: 2026-12-10", "Обновлено: 2026-10-01").replace(
            "Пересмотр: 2027-01-10", "Пересмотр: 2026-11-01")
        set_records(tmp, {"TD-002": old})
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-04" in res.stdout, res.stdout

        # Legacy-записи ### TD-NNN в реестре — DB-01.
        set_records(tmp, {})
        write(path, REG + "\n### TD-001\n- Приоритет: P2\n")
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-01" in res.stdout, res.stdout

        # Неверное имя файла и несоответствие номера/ID — DB-01.
        write(path, REG)
        write(os.path.join(tmp, "doc/ai/debt/example.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-001\n\n" + closed())
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-01" in res.stdout, res.stdout
        os.remove(os.path.join(tmp, "doc/ai/debt/example.md"))
        write(os.path.join(tmp, "doc/ai/debt/0002.example.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-001\n\n" + closed())
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "DB-01" in res.stdout, res.stdout


# spec: AC-DOC-9
def test_idx_template_security():
    """Заготовка индексатора: tmp/права 0600, симлинки вне корня, лимиты."""
    import stat as statmod
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "repo")
        write(os.path.join(root, "ok.md"), "# ok\n\nтекст\n")
        outside = os.path.join(tmp, "outside.txt")
        write(outside, "SECRET-OUTSIDE")
        os.symlink(outside, os.path.join(root, "link.txt"))
        db = os.path.join(root, ".cache/idx/index.db")
        res = run("idx_template", "--root", root, "--db", db, "index") if False else subprocess.run(
            [PY, os.path.join(ROOT, "templates/tools/idx/idx.py"),
             "--root", root, "--db", db, "index"],
            capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        assert os.path.isfile(db), res.stdout
        assert statmod.S_IMODE(os.stat(db).st_mode) == 0o600, oct(os.stat(db).st_mode)
        con = __import__("sqlite3").connect(db)
        paths = [r[0] for r in con.execute("SELECT path FROM files")]
        con.close()
        assert "ok.md" in paths, paths
        assert "link.txt" not in paths, paths
        res = subprocess.run(
            [PY, os.path.join(ROOT, "templates/tools/idx/idx.py"),
             "--root", root, "--db", db, "search", "текст", "-n", "999999999999999999999"],
            capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr



# spec: AC-DOC-9
def test_eval_check_rejects_zero_impl():
    """Чекер T-000: нулевая реализация — FAIL F-14/F-15 (не PASS/NaN)."""
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "ws")
        write(os.path.join(ws, "go.mod"), "module logscale\n\ngo 1.22\n")
        write(os.path.join(ws, "logscale.go"),
              "package logscale\n\nfunc Encode(v int) uint8 { return 0 }\n"
              "func Decode(c uint8) int { return 0 }\n")
        res = subprocess.run(
            [PY, os.path.join(ROOT, "eval/checks/T000-logscale/check.py"), ws],
            capture_output=True, text=True, timeout=180)
        assert res.returncode == 1, res.stdout + res.stderr
        assert "F-14 FAIL" in res.stdout, res.stdout
        assert "F-15 FAIL" in res.stdout, res.stdout
        # F-14 и F-15 раздельные: провал F-14 не скрывает F-15.
        assert "TestF15Precision" in res.stdout or "F-15 FAIL" in res.stdout, res.stdout


# spec: AC-DOC-9
def test_eval_check_module_path():
    """Чекер T-000: модуль с многосегментным путём (github.com/...) — PASS."""
    with tempfile.TemporaryDirectory() as tmp:
        ws = os.path.join(tmp, "ws")
        shutil.copytree(os.path.join(ROOT, "eval/etalons/T000-logscale"), ws)
        gomod = os.path.join(ws, "go.mod")
        write(gomod, "module github.com/example/logscale\n\ngo 1.22\n")
        res = subprocess.run(
            [PY, os.path.join(ROOT, "eval/checks/T000-logscale/check.py"), ws],
            capture_output=True, text=True, timeout=180)
        assert res.returncode == 0, res.stdout + res.stderr
        assert "F-02 PASS" in res.stdout, res.stdout


# spec: AC-SELF-7
def test_research_security_validation():
    """Класс/норма/скилы/база: полный комплект и валидация присутствуют."""
    for rel in ("skills/safe-go/SKILL.md", "skills/security-audit/SKILL.md",
                "doc/ai/research/0018.secure-go.md",
                "doc/ai/research/0018.final-report.md",
                "doc/ai/research/0018.final-report.pdf",
                "doc/ai/research/artifacts/0018/classes.tsv",
                "doc/ai/research/artifacts/0018/practices.tsv",
                "doc/ai/research/artifacts/0018/inventory-pilots.tsv",
                "doc/ai/research/artifacts/0018/s1-verification.tsv",
                "doc/ai/research/artifacts/0018/recurrence.tsv",
                "doc/ai/research/artifacts/0018/recurrence-by-pilot.tsv",
                "doc/ai/research/artifacts/0018/processed-base.tsv",
                "doc/ai/research/artifacts/0018/root-causes.tsv",
                "doc/ai/research/artifacts/0018/raw-errors.tsv",
                "doc/ai/research/artifacts/0018/detectors.tsv",
                "doc/ai/research/artifacts/0018/classification-audit.tsv",
                "doc/ai/research/artifacts/0018/classify-stats.tsv",
                "doc/ai/research/artifacts/0018/regressions.tsv",
                "doc/ai/research/artifacts/0018/regressions-summary.tsv",
                "doc/ai/research/artifacts/0018/regression-cases.tsv",
                "doc/ai/research/artifacts/0018/regression-cluster-map.tsv",
                "doc/ai/research/artifacts/0018/regression-types.tsv",
                "tools/research/0018-errors/extract.py",
                "tools/research/0018-errors/verify.py",
                "tools/research/0018-errors/recurrence.py",
                "tools/research/0018-errors/build_base.py",
                "tools/research/0018-errors/processed_base.py",
                "tools/research/0018-errors/classification_audit.py",
                "tools/research/0018-errors/classify.py",
                "tools/research/0018-errors/detect_regressions.py",
                "tools/research/0018-errors/cluster_regressions.py",
                "tools/research/0018-errors/validate_detectors.py"):
        assert os.path.isfile(os.path.join(ROOT, rel)), rel
    spec = open(os.path.join(ROOT, "doc/SPEC/SPEC.md"), encoding="utf-8").read()
    for req in ("REQ-SELF-018", "REQ-SELF-019", "REQ-SELF-020",
                "REQ-SELF-021", "REQ-SELF-022", "REQ-SELF-023", "REQ-SELF-024"):
        assert req in spec, req
    sf = open(os.path.join(ROOT, "templates/SPEC-F-security.md"),
              encoding="utf-8").read()
    for kw in ("Safety, security", "Go-профиль", "class-sweep", "Валидация"):
        assert kw in sf, kw
    reg = open(os.path.join(ROOT, "REGULATION.md"), encoding="utf-8").read()
    assert "| safety |" in reg and "| security |" in reg
    print("ok   research 0018: требования, скилы, база и safety/security")


# spec: AC-DOC-9
def test_glossary_playbook_gate():
    """Плейбук в подконтрольном проекте: без глоссария GLOSS-01, с гейтом — чисто."""
    with tempfile.TemporaryDirectory() as tmp:
        script = os.path.join(ROOT, "tools", "ai-rnd-check.sh")
        res = subprocess.run(["bash", script, tmp], capture_output=True, text=True)
        out = res.stdout + res.stderr
        assert "GLOSS-01" in out, out
        write(os.path.join(tmp, "doc", "SPEC", "SPEC-P-glossary.md"),
              open(os.path.join(ROOT, "templates", "SPEC-P-glossary.md"),
                   encoding="utf-8").read())
        os.makedirs(os.path.join(tmp, "scripts"), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, "templates", "scripts",
                                     "check-glossary.py"),
                        os.path.join(tmp, "scripts", "check-glossary.py"))
        write(os.path.join(tmp, "Makefile"),
              "check: glossary-check\n\t@true\n"
              "glossary-check:\n\t@python3 scripts/check-glossary.py --root . --self-test\n")
        res = subprocess.run(["bash", script, tmp], capture_output=True, text=True)
        out = res.stdout + res.stderr
        for code in ("GLOSS-01", "GLOSS-02", "GLOSS-03", "GLOSS-04", "GLOSS-05"):
            assert code not in out, (code, out)


# spec: AC-SELF-7
def test_doc_header_filename():
    """Шапка | Файл | совпадает с именем файла (дефект 0016)."""
    import glob
    checked = 0
    for rf in sorted(glob.glob(os.path.join(ROOT, "doc/ai/research/*.md")) +
                     glob.glob(os.path.join(
                         ROOT, "doc/ai/research/artifacts/*/README.md"))):
        text = open(rf, encoding="utf-8").read()
        m = re.search(r"^\|\s*Файл\s*\|\s*`?([^|`]+?)`?\s*\|", text, re.M)
        if not m:
            continue
        val = m.group(1).strip()
        if val.endswith(".md"):
            checked += 1
            assert os.path.basename(val) == os.path.basename(rf), (rf, val)
    assert checked > 0




# spec: AC-SELF-7
def test_research_final_report():
    """Итоговый отчёт: MD+PDF и отпечаток REPORT-SHA256."""
    import hashlib
    import shutil
    md = os.path.join(ROOT, "doc/ai/research/0018.final-report.md")
    pdf = os.path.join(ROOT, "doc/ai/research/0018.final-report.pdf")
    assert os.path.isfile(md) and os.path.getsize(md) > 0
    assert os.path.isfile(pdf) and os.path.getsize(pdf) > 0
    ext = shutil.which("pdftotext")
    if ext:
        txt = subprocess.run([ext, pdf, "-"], capture_output=True,
                             text=True).stdout
        digest = hashlib.sha256(open(md, "rb").read()).hexdigest()
        assert f"REPORT-SHA256:{digest}" in txt, "PDF stale"




# spec: AC-SELF-7
def test_safe_go_scan():
    """Детекторы Go research 0018: self-test и --gate на фикстурах."""
    script = os.path.join(ROOT, "tools/safe_go_scan.py")
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "bad.go"),
              "package p\nimport \"crypto/tls\"\n"
              "var c = tls.Config{InsecureSkipVerify: true}\n")
        res = subprocess.run([PY, script, "--root", tmp, "--gate"],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr
        assert "D-006" in res.stdout, res.stdout
        base = os.path.join(tmp, "baseline.tsv")
        res = subprocess.run([PY, script, "--root", tmp,
                              "--baseline", base, "--update-baseline"],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        res = subprocess.run([PY, script, "--root", tmp, "--gate",
                              "--baseline", base],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        write(os.path.join(tmp, "more.go"),
              "package p\nfunc f(err error) { _ = err }\n")
        res = subprocess.run([PY, script, "--root", tmp, "--gate",
                              "--baseline", base],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr



# spec: AC-DOC-9
def test_norm_map_gate():
    """Матрица применимости: APPLIED с доказательством, N/A с причиной."""
    script = os.path.join(ROOT, "templates/scripts/check-norm-map.py")
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    res = subprocess.run([PY, script, "--file",
                          os.path.join(ROOT, "templates/NORM-MAP.tsv")],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "doc/SPEC"))
        p = os.path.join(tmp, "doc/SPEC/NORM-MAP.tsv")
        write(p, "id\tsource\tclause\ttitle\tstatus\tartifact\tevidence\towner\treview\treason\n")
        res = subprocess.run([PY, script, "--root", tmp],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr


# spec: AC-DOC-9
def test_secure_process_artifacts():
    """Артефакты плана 0011: advisory, SBOM, роли/обучение, SLA."""
    need = {
        "templates/SECURITY-ADVISORY.md": ["CVSS", "SLA", "Регресс"],
        "templates/SPEC-K-roles.md": ["Записи ролей", "onboarding"],
        "templates/SPEC-F-security.md": ["Триггеры пересмотра", "10.5"],
        "templates/SPEC-M-release-process.md": ["sbom.py", "EOL"],
        "checklists/secure-development.md": ["SBOM", "CVE/БДУ"],
        "checklists/release.md": ["SBOM", "advisory"],
        "SECURITY.md": ["SLA", "Мониторинг CVE"],
    }
    bad = []
    for rel, toks in need.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for tok in toks:
            if tok not in text:
                bad.append(f"{rel}: missing {tok!r}")
    assert not bad, "\n".join(bad)
    script = os.path.join(ROOT, "templates/scripts/sbom.py")
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, "go.mod"), "w").write(
            "module example.com/x\nrequire github.com/a/b v1.2.3\n")
        out = os.path.join(tmp, "sbom.json")
        res = subprocess.run([PY, script, "--root", tmp, "--out", out],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        res = subprocess.run([PY, script, "--root", tmp, "--out", out,
                              "--check"], capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        open(os.path.join(tmp, "go.mod"), "a").write(
            "require github.com/c/d v0.1.0\n")
        res = subprocess.run([PY, script, "--root", tmp, "--out", out,
                              "--check"], capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr


# spec: AC-DOC-9
def test_deidentification_gate():
    """Обезличивание данных: self-test, реестр выпусков, оценка."""
    script = os.path.join(ROOT, "tools/check-anon.py")
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    res = subprocess.run([PY, script, "--release"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    for rel, toks in {
        "templates/DEIDENTIFICATION.md": ["Five Safes", "DRB", "Малые"],
        "checklists/deidentification.md": ["Five Safes", "check-anon"],
        "doc/ai/research/DEID-ASSESSMENT.md": ["Риск", "Мониторинг"],
    }.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for tok in toks:
            assert tok in text, (rel, tok)


# spec: AC-DOC-9
def test_agent_review_fields():
    """Ревью: неподходящий снимок, самоодобрение и пропуски отклоняются."""
    script = os.path.join(ROOT, 'templates/scripts/check-agent-review.py')
    valid = dict(author='author-a', reviewer='reviewer-b', reviewed='snap-1',
                 candidate='snap-1', decision='PASS', evidence='EV-001')
    cases = [({}, 0), ({'reviewer': 'author-a'}, 1), ({'candidate': 'snap-2'}, 1),
             ({'decision': 'FAIL'}, 1), ({'evidence': ''}, 1), ({'reviewer': None}, 2)]
    for change, expected in cases:
        args = [arg for key, value in (valid | change).items() if value is not None
                for arg in (f'--{key}', value)]
        result = subprocess.run([PY, script, *args], capture_output=True, text=True)
        assert result.returncode == expected, (change, result.stderr)


# spec: AC-DOC-9
def test_agent_adaptation_gate():
    """Агентская адаптация: SPEC-F §8a, §7.13, чек-лист и записи."""
    need = {
        "templates/SPEC-F-security.md": ["8a.", "prompt injection",
                                         "AGENT-REVIEW.md"],
        "templates/SPEC-K-roles.md": ["7a.4", "AGENT-REVIEW.md"],
        "REGULATION.md": ["7.13.", "prompt injection", "AGENT-REVIEW"],
        "checklists/agent-development.md": ["prompt injection",
                                            "Автор не утверждает"],
        "templates/AGENT-REVIEW.md": ["Независимое ревью",
                                      "свидетельства"],
        "skills/multi-agent/SKILL.md": ["§7.13", "AGENT-REVIEW"],
        "skills/security-audit/SKILL.md": ["§8a", "agent-development"],
    }
    bad = []
    for rel, toks in need.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for tok in toks:
            if tok not in text:
                bad.append(f"{rel}: missing {tok!r}")
    assert not bad, "\n".join(bad)


def test_ai_review_gate_docs():
    """ИИ-ревью-гейт: паттерн, чек-лист, запись и self-test скрипта."""
    req = {
        "REGULATION.md": ["Автоматический ИИ-ревью-гейт", "fail-safe",
                          "авто-подавление", "Advisory ≠ гейт"],
        "patterns/ai-review.md": ["## 1.", "Fail-safe", "защищённой ветки",
                                  "Override", "Антипаттерны"],
        "checklists/ai-review.md": ["## Включение", "## Гейт",
                                    "## Обратная связь", "## DoD"],
        "templates/AGENT-REVIEW.md": ["Режим ревью", "Rubric/скрипт", "3.4."],
        "checklists/agent-development.md": ["ИИ-ревью-гейт", "fail-safe",
                                            "ai-review.md"],
        "patterns/README.md": ["ai-review.md"],
    }
    for rel, tokens in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for token in tokens:
            assert token in text, (rel, token)
    res = subprocess.run(
        [PY, os.path.join(ROOT, "templates/scripts/check-agent-review.py"),
         "--self-test"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_testing_seams_and_evals():
    """Швы/стабы, LLM-судья отдельно, advisory и path-фильтры CI."""
    req = {
        "REGULATION.md": ["Швы и недетерминизм", "неизвестный вызов — FAIL",
                          "одиночный прогон не блокирует merge"],
        "patterns/testing.md": ["## 12.", "Тесты швов", "неописанном вызове",
                                "независимым судьёй", "path-фильтры"],
        "checklists/testing.md": ["Швы, LLM и фильтры CI", "строгим стабом",
                                   "N≥3", "новый путь без фильтра"],
        "templates/SPEC-G-test-basis.md": ["## 6a.", "blackbox-тестом",
                                            "LLM-поведение", "не гейт"],
        "patterns/architecture-change.md": ["датой сверки"],
    }
    for rel, tokens in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for token in tokens:
            assert token in text, (rel, token)


def test_decision_facts():
    """Факты решения/ADR: источник, дата сверки, уверенность."""
    req = {
        "REGULATION.md": ["Факты решения.", "дата сверки", "уверенность"],
        "templates/decision.md": ["Факты и источники", "Дата сверки",
                                   "Уверенность", "не применимо"],
        "templates/adr.md": ["1a. Факты и источники", "Дата сверки",
                             "Уверенность", "не применимо"],
        "checklists/architecture-change.md": ["дата сверки", "уверенность"],
        "checklists/spec-review.md": ["дата сверки", "уверенность"],
    }
    for rel, tokens in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for token in tokens:
            assert token in text, (rel, token)


def test_known_regressions_gate():
    """Реестр известных регрессий: self-test, шаблон и негативная фикстура."""
    script = os.path.join(ROOT, "templates/scripts/check-regressions.py")
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    res = subprocess.run(
        [PY, script, "--check", os.path.join(ROOT, "templates/KNOWN-REGRESSIONS.tsv")],
        capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    for rel, tokens in {
        "REGULATION.md": ["KNOWN-REGRESSIONS.tsv", "blocking"],
        "templates/SPEC-M-release-process.md": ["KNOWN-REGRESSIONS.tsv",
                                                "regressions-check"],
        "checklists/release.md": ["regressions-check", "ship_with_note"],
        "skills/release/SKILL.md": ["regressions-check", "blocking"],
        "templates/Makefile": ["regressions-check", "KNOWN-REGRESSIONS.tsv"],
    }.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for token in tokens:
            assert token in text, (rel, token)
    with tempfile.TemporaryDirectory() as tmp:
        header = ("id\tstatus\tarea\tsymptom\tfirst_bad\tlast_good\t"
                  "resolved_in\tworkaround\tfix\towner\tdue\n")
        bad = os.path.join(tmp, "bad.tsv")
        open(bad, "w", encoding="utf-8").write(
            header + "REG-001\tblocking\tapi\tx\t1.0\t0.9\t\t\t\towner\t\n")
        res = subprocess.run([PY, script, "--check", bad],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr
        assert "blocking needs due" in res.stderr, res.stderr


# spec: AC-DOC-9
def test_pilot_lessons_0_0_3():
    """Уроки пилота 0.0.3: debt --migrate, pin-tools, secdev self-test."""
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "doc/ai/debt")
        os.makedirs(d)
        reg = ("# Долг\n\n<!-- DEBT-SUMMARY:BEGIN -->\n<!-- DEBT-SUMMARY:END -->\n\n"
               "## Реестр\n\n<!-- DEBT-INDEX:BEGIN -->\n<!-- DEBT-INDEX:END -->\n\n"
               "### TD-001\n- Приоритет: P2\n- Статус: ЗАКРЫТ 2026-12-01\n"
               "- Тема: пример\n- Пакеты: p\n- Источник: t\n"
               "- Доказательство: Test_X\n")
        write(os.path.join(d, "TECH-DEBT.md"), reg)
        # legacy-запись всегда DB-01, даже при наличии файлов
        write(os.path.join(d, "0002.other.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-002\n\n- Приоритет: P2\n"
              "- Статус: ЗАКРЫТ 2026-12-01\n- Тема: x\n- Пакеты: p\n"
              "- Источник: t\n- Доказательство: d\n")
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1 and "legacy" in res.stdout, res.stdout
        # --migrate переносит запись в файл и обновляет реестр
        res = run("debt_check.py", "--migrate", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout + res.stderr
        assert os.path.isfile(os.path.join(d, "0001.legacy.md")), os.listdir(d)
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout
    script = os.path.join(ROOT, "templates/scripts/pin-tools.py")
    res = subprocess.run([PY, script, "--self-test"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    script = os.path.join(ROOT, "templates/scripts/secdev-check.py")
    res = subprocess.run([PY, script, "--self-test"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    print("ok   test_pilot_lessons_0_0_3: --migrate, pin-tools, secdev профили")


# spec: AC-DOC-2
def test_change_spec_diff_coverage():
    """CHG-07: правка REQ/AC в SPEC вне активного пакета — находка."""
    import subprocess as sp
    with tempfile.TemporaryDirectory() as tmp:
        sp.run(["git", "init", "-q", tmp], check=True)
        sp.run(["git", "-C", tmp, "config", "user.email", "a@b.c"], check=True)
        sp.run(["git", "-C", tmp, "config", "user.name", "t"], check=True)
        write(os.path.join(tmp, "doc/SPEC/SPEC.md"), "REQ-A-001 текст\n")
        sp.run(["git", "-C", tmp, "add", "-A"], check=True)
        sp.run(["git", "-C", tmp, "commit", "-qm", "init"], check=True)
        # без пакета: изменение REQ — CHG-07
        write(os.path.join(tmp, "doc/SPEC/SPEC.md"),
              "REQ-A-001 текст\nREQ-A-002 новое\n")
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "CHG-07" in res.stdout, res.stdout
        # с активным пакетом, покрывающим REQ-A-002 — чисто
        base = os.path.join(tmp, "doc/ai/changes/0001-test")
        write(os.path.join(base, "proposal.md"),
              "| Поле | Значение |\n|---|---|\n| CHG | CHG-0001 |\n"
              "| Статус | DRAFT |\n| Владелец | роль |\n"
              "| Дата | 2026-12-27 |\n| Решение | нет |\n"
              "| Основание | дефект |\n\n"
              "## 2a. Производное требование\n\n- Условия: тест.\n")
        write(os.path.join(base, "spec-delta.md"),
              "## ADDED\n\n### REQ-A-002\nТекст.\n\n- AC: AC-A-2\n"
              "- Сценарий: TC-A-2\n")
        write(os.path.join(base, "tasks.md"),
              "| Шаг | Что | Владелец | Проверка | Статус |\n"
              "|---|---|---|---|---|\n| 1 | x | роль | TC-A-2 | НЕ НАЧАТО |\n"
              "## Приёмка\n| AC | TC |\n|---|---|\n| AC-A-2 | TC-A-2 |\n")
        res = run("change_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout


# spec: AC-DOC-9
def test_template_and_section_refs():
    """Ссылки шаблонов на скрипты/цели и §N.M внутри документа."""
    for script in ("check-template-refs.py", "check-section-refs.py"):
        res = run(script, "--self-test")
        assert res.returncode == 0, res.stdout + res.stderr
    res = run("check-template-refs.py", "--root", ROOT)
    assert res.returncode == 0, res.stdout + res.stderr
    res = run("check-section-refs.py", "--root", ROOT)
    assert res.returncode == 0, res.stdout + res.stderr


# spec: AC-DOC-12
def test_lessons_gate():
    """Уроки: карточки LESSON-NNNN, статусы, LN-01..LN-05, brief, SKIP."""
    with tempfile.TemporaryDirectory() as tmp:
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 0 and "SKIP" in res.stdout, res.stdout
        d = os.path.join(tmp, "doc/ai/lessons")
        good = ("# УРОК LESSON-0001: пример\n\n- Номер: LESSON-0001\n"
                "- Статус: ОТКРЫТ 2026-12-27\n- Дата: 2026-12-27\n"
                "- Источник: пилот\n- Класс: процесс\n"
                "- Наблюдение: факт\n- Урок: правило\n"
                "- Запрос на изменение: правка\n- Мера: правка\n"
                "- Обновлено: 2026-12-27\n")
        write(os.path.join(d, "0001.one.md"), good)
        write(os.path.join(d, "README.md"),
              "# УРОКИ\n\n<!-- LESSONS-SUMMARY:BEGIN -->\n"
              "<!-- LESSONS-SUMMARY:END -->\n\n"
              "<!-- LESSONS-INDEX:BEGIN -->\n<!-- LESSONS-INDEX:END -->\n")
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "LN-05" in res.stdout, res.stdout
        res = run("lessons_check.py", "--update", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("lessons_check.py", "--brief", "--root", tmp)
        assert res.stdout.strip() == "Уроки: 1 [LESSON-0001]", res.stdout
        # LN-02: пустое поле
        write(os.path.join(d, "0001.one.md"),
              good.replace("- Урок: правило", "- Урок:"))
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "LN-02" in res.stdout, res.stdout
        # LN-03: ВНЕСЁН без Где применено/Проверки
        write(os.path.join(d, "0001.one.md"),
              good.replace("ОТКРЫТ 2026-12-27", "ВНЕСЁН 2026-12-27"))
        run("lessons_check.py", "--update", "--root", tmp)
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "LN-03" in res.stdout, res.stdout
        # LN-01: заголовок/номер
        write(os.path.join(d, "0001.one.md"),
              good.replace("LESSON-0001", "LS-0001"))
        res = run("lessons_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "LN-01" in res.stdout, res.stdout
    print("ok   test_lessons_gate: карточки, статусы, LN-01..LN-05, brief, SKIP")


# spec: AC-DOC-9
def test_gate_boundaries():
    """Границы гейтов: 0000-метка, --update при ошибке, `make -C`, NORM-MAP, --root."""
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "doc/ai/debt")
        os.makedirs(d)
        reg = ("# Долг\n\n<!-- DEBT-SUMMARY:BEGIN -->\n<!-- DEBT-SUMMARY:END -->\n\n"
               "## Реестр\n\n<!-- DEBT-INDEX:BEGIN -->\n<!-- DEBT-INDEX:END -->\n")
        write(os.path.join(d, "TECH-DEBT.md"), reg)
        # 0000 без метки — настоящая запись TD-0000, попадает в сводку.
        write(os.path.join(d, "0000.example.md"),
              "# ТЕХНИЧЕСКИЙ ДОЛГ TD-0000\n\n"
              "- Приоритет: P2\n- Статус: ЗАКРЫТ 2026-12-01\n- Тема: x\n"
              "- Пакеты: p\n- Источник: t\n- Доказательство: d\n")
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 0, res.stdout
        text = open(os.path.join(d, "TECH-DEBT.md"), encoding="utf-8").read()
        assert "TD-0000" in text, text
        # Явно помеченная заготовка — пропускается.
        write(os.path.join(d, "0000.example.md"),
              "<!-- debt:template -->\n# ТЕХНИЧЕСКИЙ ДОЛГ TD-0000\n")
        res = run("debt_check.py", "--check", "--today", "2026-12-18", "--root", tmp)
        assert "DB-01" not in res.stdout, res.stdout
        # --update при DB-01/DB-02 не перезаписывает сводку.
        write(os.path.join(d, "0001.bad.md"), "# не тот заголовок\n")
        before = open(os.path.join(d, "TECH-DEBT.md"), encoding="utf-8").read()
        res = run("debt_check.py", "--update", "--today", "2026-12-18", "--root", tmp)
        assert res.returncode == 1, res.stdout
        assert open(os.path.join(d, "TECH-DEBT.md"), encoding="utf-8").read() == before
    # check-norm-map: явный отсутствующий файл — FAIL (не SKIP), «—» в APPLIED — FAIL.
    script = os.path.join(ROOT, "templates/scripts/check-norm-map.py")
    res = subprocess.run([PY, script, "--file",
                          "/nonexistent-ai-rnd-norm-map.tsv"],
                         capture_output=True, text=True)
    assert res.returncode == 2, res.stdout + res.stderr
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "n.tsv")
        write(p, "id\tsource\tclause\ttitle\tstatus\tartifact\tevidence\towner\treview\treason\n"
                 "N-01\tGOST\t5.9\tРевью\tAPPLIED\t—\t—\towner\t2026-12-21\t\n")
        res = subprocess.run([PY, script, "--file", p],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr
    # check-skills: `make -C demo verify` — цель in, -C разбирается, вне корня — FAIL.
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "Makefile"), "check:\n\t@true\n")
        write(os.path.join(tmp, "demo", "Makefile"), "verify:\n\t@true\n")
        sk = os.path.join(tmp, "skills", "demo")
        os.makedirs(sk)
        base = ("---\nname: demo\ndescription: demo skill for Makefile target check\n---\n\n# Demo\n\n")
        write(os.path.join(sk, "SKILL.md"), base + "`make check`\n")
        script = os.path.join(ROOT, "tools/check-skills.py")
        res = subprocess.run([PY, script, os.path.join(tmp, "skills")],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        write(os.path.join(sk, "SKILL.md"), base + "`make -C demo verify`\n")
        res = subprocess.run([PY, script, os.path.join(tmp, "skills")],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        write(os.path.join(sk, "SKILL.md"), base + "`make -C demo absent`\n")
        res = subprocess.run([PY, script, os.path.join(tmp, "skills")],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr
        write(os.path.join(sk, "SKILL.md"), base + "`make -C ../outside verify`\n")
        res = subprocess.run([PY, script, os.path.join(tmp, "skills")],
                             capture_output=True, text=True)
        assert res.returncode == 1, res.stdout + res.stderr
    # evidence.py record без --root пишет в cwd, а не в корень комплекта.
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "a.txt"), "x\n")
        res = subprocess.run(
            [PY, os.path.join(ROOT, "tools", "evidence.py"), "record",
             "--plan", "0005", "--ac", "AC-A-1", "--risk", "none",
             "--files", "a.txt", "--", PY, "-c", "pass"],
            capture_output=True, text=True, cwd=tmp)
        assert res.returncode == 0, res.stdout + res.stderr
        assert os.path.isfile(os.path.join(tmp, "doc/ai/quality/EVIDENCE.tsv"))


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"ok   {fn.__name__}: {fn.__doc__.splitlines()[0]}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL {fn.__name__}: {exc}")
    print(f"gates: {len(tests) - failed}/{len(tests)}")
    return 1 if failed else 0


# spec: AC-DOC-9
def test_index_playbooks():
    """Индекс кода/документации перенесён во все playbook'и с командами."""
    need = {
        "playbooks/A-legacy-to-ai.md": [
            "templates/scripts/index.sh", "templates/tools/idx/",
            "make index", "index-check", "context-index",
        ],
        "playbooks/B-improve-existing.md": [
            "templates/scripts/index.sh", "templates/tools/idx/",
            "make index", "index-check", "context-index",
        ],
        "playbooks/C-greenfield.md": [
            "scripts/index.sh", "templates/tools/idx",
            "make index", "index-check", "context-index",
        ],
        "playbooks/D-txt-to-md.md": [
            "make index", "make index-check", "context-index",
        ],
        "playbooks/E-changelog-migration.md": [
            "make index", "index-check",
        ],
        "playbooks/F-audit-and-harvest.md": [
            "scripts/index.sh check", "make index-check",
            "doc/ai/index/", "context-index", "IDX-01",
        ],
        "playbooks/G-eval-effectiveness.md": [
            "make index", "context-index",
        ],
        "REGULATION.md": ["Навигация агента (обязательна в каркасе проекта", "IDX-01", "we idx", "patterns/navigation.md"],
        "templates/AGENTS.md": [
            "scripts/index.sh check", "make index", "context-index",
        ],
    }
    bad = []
    for rel, tokens in need.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for tok in tokens:
            if tok not in text:
                bad.append(f"{rel}: missing {tok!r}")
    assert not bad, "\n".join(bad)
    print("ok   test_index_playbooks: индекс перенесён в playbook'и")


# spec: AC-DOC-9
def test_spec_readme_template_clean():
    """Шаблон SPEC-README не содержит путей templates/SPEC-* и ссылок ai-rnd."""
    tpl = open(os.path.join(ROOT, "templates/SPEC-README.md"),
               encoding="utf-8").read()
    bad = []
    for tok in ("Шаблоны приложений", "templates/SPEC-", "`REGULATION.md`",
                "`playbooks/"):
        if tok in tpl:
            bad.append(f"templates/SPEC-README.md: leftover {tok!r}")
    c = open(os.path.join(ROOT, "playbooks/C-greenfield.md"),
             encoding="utf-8").read()
    for tok in ("`templates/SPEC-<буква>-<тема>.md`",
                "таблицу шаблонов комплекта не копировать"):
        if tok not in c:
            bad.append(f"playbooks/C-greenfield.md: missing {tok!r}")
    assert not bad, "\n".join(bad)
    print("ok   test_spec_readme_template_clean: шаблон README без путей комплекта")


# spec: AC-DOC-10
def test_backlog_gate():
    """Бэклог: валидный PASS, нарушения BL-01..BL-05, brief и SKIP."""
    with tempfile.TemporaryDirectory() as tmp:
        items = [("0001.one.md", "В ПЛАНАХ"),
                 ("0002.two.md", "ВНЕДРЕНО")]
        for name, status in items:
            bid = "BL-" + name[:4]
            extra = ("- Доказательство: тест\n" if status == "ВНЕДРЕНО"
                     else "")
            write(os.path.join(tmp, "doc/ai/backlog", name),
                  f"# БЭКЛОГ {bid}: тема\n\n"
                  f"- Номер: {bid}\n- Статус: {status} 2026-12-27\n"
                  "- Приоритет: P2\n- Тема: тема\n- Владелец: владелец\n"
                  "- Источник: тест\n- Обновлено: 2026-12-27\n"
                  "- Обоснование/ценность: выгода\n- Объём: малый\n"
                  + extra)
        write(os.path.join(tmp, "doc/ai/backlog/README.md"),
              "# Бэклог\n\n<!-- BACKLOG-SUMMARY:BEGIN -->\n"
              "<!-- BACKLOG-SUMMARY:END -->\n\n"
              "<!-- BACKLOG-INDEX:BEGIN -->\n"
              "<!-- BACKLOG-INDEX:END -->\n")
        res = run("backlog_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "BL-05" in res.stdout, res.stdout
        res = run("backlog_check.py", "--update", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("backlog_check.py", "--check", "--root", tmp)
        assert res.returncode == 0, res.stdout
        res = run("backlog_check.py", "--brief", "--root", tmp)
        assert res.stdout.strip() == "Бэклог: 1 [BL-0001]", res.stdout
        # BL-02: пустое поле
        p = os.path.join(tmp, "doc/ai/backlog/0001.one.md")
        text = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(
            text.replace("- Тема: тема", "- Тема:"))
        res = run("backlog_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "BL-02" in res.stdout, res.stdout
        # BL-03: В ПРОЦЕССЕ без Плана
        open(p, "w", encoding="utf-8").write(
            text.replace("В ПЛАНАХ 2026-12-27",
                         "В ПРОЦЕССЕ РЕАЛИЗАЦИИ 2026-12-27"))
        run("backlog_check.py", "--update", "--root", tmp)
        res = run("backlog_check.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "BL-03" in res.stdout, res.stdout
        # BL-01: номер 10000
        write(os.path.join(tmp, "doc/ai/backlog/10000.bad.md"),
              "# БЭКЛОГ BL-10000: x\n\n- Номер: BL-10000\n")
        res = run("backlog_check.py", "--check", "--root", tmp)
        assert "BL-01" in res.stdout, res.stdout
        os.remove(os.path.join(tmp, "doc/ai/backlog/10000.bad.md"))
        # SKIP без каталога
        with tempfile.TemporaryDirectory() as empty:
            res = run("backlog_check.py", "--check", "--root", empty)
            assert res.returncode == 0 and "SKIP" in res.stdout, res.stdout
    print("ok   test_backlog_gate: бэклог PASS/FAIL/BL-01..05/brief/SKIP")


# spec: AC-DOC-11
def test_doc_ids_gate():
    """Строгие ID: ID-01/02/05, fix, suggest, baseline-храповик."""
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "doc/ai/plans"), exist_ok=True)
        os.makedirs(os.path.join(tmp, "doc/ai/bugs"), exist_ok=True)
        write(os.path.join(tmp, "doc/ai/plans/0007.plan-x.md"),
              "# PLAN-0007: x\n")
        write(os.path.join(tmp, "doc/ai/bugs/0003.x.md"),
              "# BUG-0003: x\n")
        p = os.path.join(tmp, "doc/ai/STATE.md")
        write(p, "по плану 0007, дефект 0003 и RSCH-0002; TD-001.\n")
        res = run("doc_ids.py", "--check", "--root", tmp)
        assert res.returncode == 1, res.stdout
        assert "ID-01" in res.stdout and "ID-02" in res.stdout, res.stdout
        res = run("doc_ids.py", "--fix", "--root", tmp)
        assert res.returncode == 0, res.stdout
        text = open(p, encoding="utf-8").read()
        assert "PLAN-0007" in text and "BUG-0003" in text, text
        assert "RS-0002" in text, text
        # голый номер — ID-03; baseline храповик
        write(p, "ссылка на 0007 без префикса\n")
        res = run("doc_ids.py", "--check", "--root", tmp)
        assert res.returncode == 1, res.stdout
        bl = os.path.join(tmp, "bl.tsv")
        run("doc_ids.py", "--write-baseline", bl, "--root", tmp)
        res = run("doc_ids.py", "--check", "--baseline", bl, "--root", tmp)
        assert res.returncode == 0, res.stdout
        # рост находок — FAIL
        write(p, "ссылка на 0007 и 0003\n")
        res = run("doc_ids.py", "--check", "--baseline", bl, "--root", tmp)
        assert res.returncode == 1, res.stdout
        # несовпадение заголовка и файла — ID-05
        write(p, "чисто\n")
        write(os.path.join(tmp, "doc/ai/bugs/0003.x.md"),
              "# BUG-0009: x\n")
        res = run("doc_ids.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "ID-05" in res.stdout, res.stdout
    print("ok   test_doc_ids_gate: строгие ID, fix, baseline, ID-05")


# spec: AC-SELF-1
def test_external_audit_ids():
    """Внешние ID аудита не legacy; внутренний AUD-NNN мигрирует."""
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "templates"), exist_ok=True)
        shutil.copy(os.path.join(ROOT, "templates", "DOC-IDS.tsv"),
                    os.path.join(tmp, "templates", "DOC-IDS.tsv"))
        p = os.path.join(tmp, "doc", "ai", "STATE.md")
        write(p, "Внешние: PROJ-AUD-012, PROJ-CHAIN-003, PROJ-FP-7, "
                 "PROJ-NV-002\nвнутренний AUD-0005\n")
        res = run("doc_ids.py", "--check", "--root", tmp)
        assert res.returncode == 1 and "ID-02" in res.stdout, \
            res.stdout + res.stderr
        assert "PROJ-AUD-012" not in res.stdout, res.stdout
        res = run("doc_ids.py", "--fix", "--root", tmp)
        text = open(p, encoding="utf-8").read()
        assert "PROJ-AUD-012" in text and "PROJ-FP-7" in text, text
        assert "AUDIT-0005" in text, text
    print("ok   test_external_audit_ids: внешние ID аудита не legacy")


# spec: AC-SELF-1
def test_audit_check_template():
    """audit-check: самотест, SKIP без реестра, генерация, негатив AC-04."""
    script = os.path.join(ROOT, "templates", "scripts", "audit-check.py")
    res = subprocess.run([PY, script, "--self-test"], capture_output=True,
                         text=True)
    assert res.returncode == 0 and "self-test: ok" in res.stdout, \
        res.stdout + res.stderr
    with tempfile.TemporaryDirectory() as tmp:
        res = subprocess.run([PY, script, "--check", "--root", tmp],
                             capture_output=True, text=True)
        assert res.returncode == 0 and "SKIP" in res.stdout, res.stdout
        write(os.path.join(tmp, "doc/ai/audit/FINDINGS.tsv"),
              "ID\tКритичность\tКласс\tЗаголовок\tФайл\tСтатус\tБаг-отчёт\n"
              "PROJ-AUD-001\tP2\tC-01\tТема\tpkg/a.go:1\tОТКРЫТ\t"
              "BUG-0001\n")
        res = subprocess.run([PY, script, "--generate", "--root", tmp],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr
        res = subprocess.run([PY, script, "--check", "--root", tmp],
                             capture_output=True, text=True)
        assert res.returncode == 0, res.stdout
        card = os.path.join(tmp, "doc/ai/audit/findings/PROJ-AUD-001.md")
        write(card, open(card, encoding="utf-8").read().replace(
            "| Статус | ОТКРЫТ |", "| Статус | ЗАКРЫТ |"))
        res = subprocess.run([PY, script, "--check", "--root", tmp],
                             capture_output=True, text=True)
        assert res.returncode == 1 and "AC-04" in res.stdout, res.stdout
    print("ok   test_audit_check_template: карточки аудита и негатив")


QUALITY_GATES = {"audit-check", "agent-review-check", "doc-ids-check",
                 "plan-check", "secdev-check", "change-check",
                 "glossary-check", "skills-check", "platform-check"}


def _quality_contract(makefile, ci):
    """Проверка состава quality-gates: цель, рецепт и job CI."""
    problems = []
    lines, body, grab = makefile.splitlines(), [], False
    for line in lines:
        if re.match(r"^quality-gates:", line):
            grab = True
            body.append(line.split(":", 1)[1])
            continue
        if grab:
            if line.startswith(("\t", " ")):
                body.append(line)
            else:
                break
    text = " ".join(body)
    present = {t for t in QUALITY_GATES
               if re.search(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])",
                            text)}
    missing = QUALITY_GATES - present
    if missing:
        problems.append("missing gates: " + ", ".join(sorted(missing)))
    for t in sorted(QUALITY_GATES):
        if not re.search(r"^" + re.escape(t) + r":", makefile, re.M):
            problems.append("target not defined: " + t)
    job = re.search(r"^g0-quality-gates:.*?(?=^\S|\Z)", ci, re.M | re.S)
    if not job or "make quality-gates" not in job.group(0):
        problems.append("CI job g0-quality-gates missing")
    pjob = re.search(r"^g0-platform:.*?(?=^\S|\Z)", ci, re.M | re.S)
    if not pjob or "make platform-check" not in pjob.group(0):
        problems.append("CI job g0-platform missing")
    return problems


# spec: AC-SELF-1
def test_quality_gates_contract():
    """quality-gates: все цели в Makefile и CI; негатив на пропуск."""
    mk = open(os.path.join(ROOT, "templates", "Makefile"),
              encoding="utf-8").read()
    ci = open(os.path.join(ROOT, "templates", "gitlab-ci.yml"),
              encoding="utf-8").read()
    assert not _quality_contract(mk, ci), _quality_contract(mk, ci)
    broken = mk.replace("skills-check platform-check", "skills-check")
    assert _quality_contract(broken, ci), "missing gate accepted"
    broken_ci = ci.replace("make quality-gates", "make check")
    assert _quality_contract(mk, broken_ci), "missing CI job accepted"
    print("ok   test_quality_gates_contract: контракт состава гейтов")


# spec: AC-DOC-9
def test_agent_review_records_gate():
    """Записи ревью: конвенция, ссылки, --require и baseline (LESSON-0036)."""
    script = os.path.join(ROOT, 'templates/scripts/check-agent-review.py')
    res = subprocess.run([PY, script, "--self-test"],
                         capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    req = {
        "templates/AGENT-REVIEW.md": ["Хранение записи и гейт",
                                      "AGENT-REVIEW-BASELINE.tsv",
                                      "Перепроверка"],
        "REGULATION.md": ["AGENT-REVIEW-BASELINE.tsv", "Два уровня"],
        "checklists/agent-development.md": ["AGENT-REVIEW-BASELINE.tsv",
                                            "Перепроверка"],
        "patterns/ai-review.md": ["AGENT-REVIEW-BASELINE.tsv",
                                  "agent-review-check"],
        "templates/Makefile": ["agent-review-check:",
                               "AGENT-REVIEW-BASELINE.tsv"],
    }
    for rel, tokens in req.items():
        text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        for token in tokens:
            assert token in text, (rel, token)
    baseline = os.path.join(ROOT, "templates/doc/ai/quality",
                            "AGENT-REVIEW-BASELINE.tsv")
    assert os.path.isfile(baseline), baseline
    # Экземпляр с реестром-разделом, ссылкой и отдельным файлом записи.
    record = ("# Запись CHG-0001\n\n| Поле | Значение |\n|---|---|\n"
              "| Задача/ID | CHG-0001 |\n| Роль агента | dev |\n"
              "| Модель/версия | model-x |\n"
              "| Инструменты/MCP | bash; MCP — нет |\n"
              "| Скилы/правила | AGENTS.md |\n"
              "| Дата/снимок | 2026-12-31: HEAD abcdef1 |\n"
              "| Режим ревью | агент |\n"
              "| Rubric/скрипт | templates/AGENT-REVIEW.md |\n\n"
              "3.1. Автор: `author-a`. Ревьюер: `reviewer-b`.\n"
              "3.2. Решение: PASS.\n")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        quality = os.path.join(tmp, "doc", "ai", "quality")
        os.makedirs(quality)
        open(os.path.join(quality, "AGENT-REVIEW-2026-12-31-chg-0001.md"),
             "w", encoding="utf-8").write(record)
        os.makedirs(os.path.join(tmp, "doc", "ai", "changes", "0001-demo"))
        open(os.path.join(tmp, "doc", "ai", "changes", "0001-demo",
                          "proposal.md"), "w", encoding="utf-8").write(
            "| Поле | Значение |\n|---|---|\n| CHG | CHG-0001 |\n"
            "| Статус | APPLIED |\n\nЗапись: "
            "`doc/ai/quality/AGENT-REVIEW-2026-12-31-chg-0001.md`.\n")
        open(os.path.join(quality, "AGENT-REVIEW-BASELINE.tsv"), "w",
             encoding="utf-8").write("# ID\n")
        r = subprocess.run(
            [PY, script, "--records", "--require", "--root", tmp,
             "--baseline", os.path.join(quality,
                                        "AGENT-REVIEW-BASELINE.tsv")],
            capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        os.remove(os.path.join(quality,
                               "AGENT-REVIEW-2026-12-31-chg-0001.md"))
        r = subprocess.run(
            [PY, script, "--records", "--require", "--root", tmp,
             "--baseline", os.path.join(quality,
                                        "AGENT-REVIEW-BASELINE.tsv")],
            capture_output=True, text=True)
        assert r.returncode == 1 and "missing record" in r.stderr, r.stderr
    print("ok   test_agent_review_records_gate: записи ревью и baseline")


if __name__ == "__main__":
    sys.exit(main())
