# Пилот `we`: плейбук C не переносит безопасную разработку Go и индекс

| Поле | Значение |
|---|---|
| Дата | 2026-12-20 |
| Объект | публичный пилот `we` (0.0.1, `develop`) |
| Задача | урок: безопасная разработка и индекс |
| Основание | `AGENTS.md` §0, `D-06`, REGULATION §6.9 |
| Дефект | `bugs/0017` (doc/ai) |

## 1. Что обнаружено

При создании `we` по сценарию C (`playbooks/C-greenfield.md`) скелет
проекта не включал:

1. **Скилы безопасной разработки и навигации** `safe-go`,
   `security-audit`, `context-index` (в `we` был только проектный
   `we-tui-testing`). При этом `doc/CODING-STANDARD.md` ссылался на
   `skills/safe-go`, которого в проекте не было.
2. **Требования и контроль безопасной разработки:** не было
   `checklists/secure-development.md`, `templates/bug.md` с блоком
   классификации; в `SPEC-F` отсутствовали классы C-01..C-12, Go-профиль
   и внутренний аудит всех ошибок, в `SPEC-J` — §4a/§4b (NIST SSDF,
   OWASP ASVS, классы и повторяемость); в `check` не было гейтов
   `secdev-check`/`safe-go-scan`.
3. **Индекс кода и документации:** каталог `doc/ai/index` создавался
   пустым, цели `make index` не было, хотя комплект уже содержал
   `templates/scripts/index.sh` и `templates/tools/idx/idx.py` (подход
   `ai-rnd`: SQLite FTS5, кэш вне git, 0600, `check/search/sym/refs/
   file/map/stats`). В публичном Go-пилоте `cterm` это решено нативным
   инструментом `tools/ctermidx` (AST объявлений Go, заголовки
   документов, карта пакетов, `doc/ai/index/{PACKAGES,DOCS,README}.txt`).

Причина: C1 не копировал перечисленные шаблоны/скилы/чек-лист, новых
шаблонов `secdev-check.py`/`safe-go-scan.py` и базы-храповика в комплекте
не было; C6 пункт 6 был декларативным («Индекс: `doc/ai/index` или
инструмент поиска; генерируется») без команды, заготовки и критерия DoD;
C4 не требовал §4a/4b и классов в F.

## 2. Что изменено в `ai-rnd`

- `playbooks/C-greenfield.md`: C1 копирует `scripts/{index.sh,
  secdev-check.py,safe-go-scan.py}`, `tools/idx/`, `checklists/
  secure-development.md`, `templates/bug.md`,
  `.agents/skills/{safe-go,security-audit,context-index}`; C4 требует
  F с классами C-01..C-12/Go-профилем/§12 и J §4a/4b; C6 — конкретные
  шаги индекса (заготовка `index.sh`/`idx.py` или нативный Go-инструмент,
  `index-check` в `make check`) и гейтов `secdev-check`/`safe-go-scan`;
  C10/C11 дополнены.
- `templates/Makefile`: переменные `SECDEV`/`SAFEGO`/`SAFEGO_BASE`,
  цели `secdev-check`/`safe-go-scan` в `check`.
- Добавлены `templates/scripts/secdev-check.py`,
  `templates/scripts/safe-go-scan.py`,
  `templates/doc/ai/quality/SAFE-GO-BASELINE.tsv`.
- `doc/ai/bugs/0017.skeleton-secdev.md` — дефект комплекта.

## 3. Результат в пилоте `we`

- `.agents/skills/{safe-go,security-audit,context-index}/SKILL.md`;
  `checklists/secure-development.md`; `templates/bug.md`;
  `doc/SPEC/SPEC-F-security.md` §5–§6 (C-01..C-12, class-sweep,
  валидация требования, Go-профиль, внутренний аудит);
  `doc/SPEC/SPEC-J-external-norms.md` §4/§4a/§4b; `SPEC-U` дополнен
  ISO 9001/ГОСТ Р 56939/NIST SSDF/OWASP ASVS/CWE;
  `doc/ai/audit/2026-12-internal-audit.md` (первый проход).
- `scripts/secdev-check.py` (`make secdev-check`),
  `tools/safe_go_scan.py` (`make safe-go-scan`,
  `doc/ai/quality/SAFE-GO-BASELINE.tsv`: D-001=7, D-014=10, D-022=39);
  оба в `make check`.
- `tools/weidx` (Go, только stdlib; `index/reindex/search/sym/refs/
  file/map/docs/stats/check`, кэш `~/.cache/we-idx/index.json` 0600 вне
  git, `O_NOFOLLOW`, отсев симлинков/бинарников, redaction секретов);
  `make index`/`make index-test` (в `make check`), сгенерированы
  `doc/ai/index/{PACKAGES,DOCS,README}.txt`; `AGENTS.md`, `SPEC-R`,
  `CODING-STANDARD` обновлены.
- Проверки: `make secdev-check`, `make safe-go-scan`, `make index`,
  `make index-test`, `make glossary-check` и цели `make check`, не
  затронутые параллельной работой /energy, — PASS
  (`we/doc/ai/qa/secdev-index.md`).

## 4. Урок

Скелет проекта должен с первого коммита включать не только документы и
общие скрипты, но и **операционный контур безопасной разработки и
навигации**:

* скилы (`safe-go`, `security-audit`, `context-index`) и чек-лист
  классов ошибок лежат в проекте, а не только в комплекте;
* нормы классов/Go-профиля/внутреннего аудита — в SPEC-F/J, гейты
  `secdev-check` и `safe-go-scan` с базой-храповиком — в `make check`;
* индекс обязан иметь конкретную команду сборки, карту и DoD
  (`make index`, `doc/ai/index/`, `check` свежести), а не только каталог.

C6 «Индекс генерируется» без команды и заготовки — недостаточное
требование; для Go-проектов нативный инструмент (AST + карта пакетов)
предпочтительнее Python-заготовки из `templates/tools/idx`.

## 5. Остатки

Новые проекты по сценарию C получают контур автоматически по C1/C4/C6;
уже созданные пилоты (`we`, другие) переносят его при ближайшей правке
скелета. В `we` 56 известных error-находок `safe-go-scan` зафиксированы
храповиком на 0.0.2 (рост запрещён).
