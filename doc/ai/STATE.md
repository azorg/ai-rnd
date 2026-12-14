# STATE ai-rnd

| Поле | Значение |
|---|---|
| Версия | 0.0.2 DRAFT |
| Дата | 2026-12-14 |
| Статус | долг закрыт, TODO ≤ 6 |
| Сделано | git-поток (§5.12.1, D-25), `agents/` (дефект 0003, D-22),
аудит `AG-01..AG-03`, разбор 0005 (14 кандидатов `PR-14..PR-27`); портфель практик `PR-NN` (`patterns/adoption.md`), триада
инварианта (`templates/SPEC.md` §3), слой окружения
(`templates/TOOLS.md`), детектор фантомных `spec:` (`TR-03`); REGULATION/COMPARISON/NORMS/playbooks/patterns/templates/checklists/skills/audit; doc/SPEC; TODO/PLAN; doc/ai; исследование 0001 (RFC vs Markdown); внедрение RSCH-0001: §4.10, REQ-SELF-008/009, REQ-DOC-005/006/007, шаблоны в Markdown, `make doc-metrics`, плейбук D; журналы: `AGENT-LOG.md`, `CHANGELOG.md` (D-09), уровни (D-10), playbook E; doc/ai/adr (D-12); миграция cterm/xlog/cdialog на Markdown + журналы (D-15/D-16); исследование 0002 и план 0003: `tools/godocmd` (README Go-пакетов) внедрён, пилот на всех пакетах, режимы ссылок relative/file/remote/none; D-20: README-гейт MD+TXT; исследование 0006 (тест Джоуэла): строго 6–10/12, адаптированно 6–10/12, 5 кандидатов `PR-J1..J5`; исследование 0010 (обзор каркаса коллег, обезличенно): 12 совпадений, 8 пробелов, кандидаты `PR-36..PR-44`; внедрено: `PR-36` (предкодовый контроль, `make pre-check`), `PR-37` (отчёт `--report/--baseline`), `PR-44` (`CODEOWNERS`), `P-18` + `TERM-01`; исследование 0011 (стенд 4/4, 0 ложных); исследование 0014 (90 запросов, 7278 репозиториев, 58 в ландшафте; 4 внедрены); план 0005 выполнен: `PR-49..PR-52` (change-check, plan-check, decisions, evidence-check); дефект 0007 и корректирующие мероприятия (запрос проекта-потребителя): машинные реестры — TXT безусловно (§4.10), инвентарь потребителей и полный гейт-набор проекта (плейбук D), защита `txt2md.py`, сканер и находка `FMT-04`, 7 регресс-тестов |
| Открыто | `AR-0037` (FEATURES); `TD-008` закрыт; 0007 закрыт |
| Проверки | `make check`, `make hooks`, `make readme-all` |
