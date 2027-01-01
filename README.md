# ai-rnd — регламент и каркас ИИ-разработки

Комплект для перевода инженерных проектов на ИИ-рельсы: единый регламент,
сопоставление с известными аналогами, шесть сценариев внедрения, шаблоны
документов, чек-листы и инструмент аудита готовности.

| Поле | Значение |
|---|---|
| Версия | 0.0.3 (DRAFT) |
| Дата | 2026-12-15 |
| Статус | DRAFT; активная работа, пилоты |
| Среда | текущая — Linux; Windows — возможная будущая (переносимость учитывается) |
| База | обобщённый собственный опыт + внешние SDD-практики |
| Репозиторий | отдельный (вынесен); издание версий — тегами `vX.Y` при выпуске |
| Политика git | **P2**: auto-commit атомарных правок без `push`; `push` и релиз — по указанию владельца (`REGULATION.md` §5.12, D-05) |
| Самоприменение | ai-rnd ведётся по своим правилам: `doc/SPEC/`, `TODO/PLAN`, `doc/ai/`, история |

Презентация возможностей — [`FEATURES.md`](FEATURES.md) и [`FEATURES.pdf`](FEATURES.pdf).

---

## Теги проекта

Чтобы проект находили по тем же запросам, что и аналоги (исследование
[RS-0014](doc/ai/research/0014.github-analogs.md)), ниже — парный список
тегов. GitHub topics — латинские варианты; список отражает содержимое,
а не обещает того, чего в комплекте нет.

| English | Русский |
|---|---|
| spec-driven development | разработка от спецификации |
| specifications, requirements | спецификации и требования |
| requirements engineering | инженерия требований |
| requirements traceability | трассировка требований |
| acceptance criteria | критерии приёмки |
| AI agents | ИИ-агенты |
| agentic coding | агентная разработка |
| AI coding agent | ИИ-агент разработки |
| agent harness | обвязка агента |
| AGENTS.md | правила для агента |
| context engineering | инженерия контекста |
| agent skills | навыки агента |
| AI governance | управление ИИ |
| AI SDLC | ЖЦ разработки с ИИ |
| quality gates | шлюзы качества |
| technical debt | технический долг |
| multi-agent | мультиагентность |
| human-in-the-loop | человек в цикле |
| AI R&D | ИИ-НИОКР |
| knowledge base | база знаний |
| engineering methodology | инженерная методология |
| AI development (RU) | ИИ-разработка |

GitHub topics: `ai-rnd`, `spec-driven-development`, `sdd`,
`requirements-engineering`, `requirements-traceability`,
`acceptance-criteria`, `ai-agents`, `agentic-coding`, `ai-coding`,
`agents-md`, `context-engineering`, `agent-skills`, `ai-governance`,
`ai-sdlc`, `quality-gates`, `technical-debt`, `multi-agent`,
`human-in-the-loop`, `ai-development`, `engineering-methodology`.

Библиотека тегов и запросов, по которым искали аналоги, —
[`tags.tsv`](tools/research/0014-analog-search/tags.tsv) и
[`queries.tsv`](tools/research/0014-analog-search/queries.tsv).

---

## 1. Что внутри

| Файл | Что это |
|---|---|
| [`REGULATION.md`](REGULATION.md) | **единый регламент**: принципы, артефакты, проект/подпроекты, формат SPEC, процессы, качество, правила агента, уроки, метрики |
| [`COMPARISON.md`](COMPARISON.md) | **сопоставление с аналогами**: собственный опыт (профили), Spec Kit, Kiro, Tessl, AGENTS.md, ISO 29148/12207/15288, ADR, BDD, OpenAPI, DORA, Diátaxis; карта «велосипед или нет» |
| [`FAQ.md`](FAQ.md) | гейты, терминология, ГОСТ/ФСТЭК |
| [`NORMS.md`](NORMS.md) | **коллекция нормативных ссылок**: на чём стоят методологии качественной, надёжной и безопасной разработки ПО, аппаратного обеспечения и документации (требования, процессы, тесты, документация, безопасность, функц. безопасность, PCB/HDL/ЭМС, поставка, ЕСПД/АС) |
| [`playbooks/A-legacy-to-ai.md`](playbooks/A-legacy-to-ai.md) | сценарий **А**: старый проект → ИИ-рельсы (as-built SPEC, каркас, baseline, пилот) |
| [`playbooks/B-improve-existing.md`](playbooks/B-improve-existing.md) | сценарий **Б**: улучшение существующей схемы (оценка зрелости, roadmap 30/90/180, анти-дрейф) |
| [`playbooks/C-greenfield.md`](playbooks/C-greenfield.md) | сценарий **В**: новый проект с нуля (дерево, IDEA, SPEC, гейты, первый срез) |
| [`playbooks/D-txt-to-md.md`](playbooks/D-txt-to-md.md) | сценарий **D**: перевод документов TXT → Markdown |
| [`playbooks/E-changelog-migration.md`](playbooks/E-changelog-migration.md) | сценарий **E**: миграция журналов (`ChangeLog.ai` и др.) к нормативу §2.7 (инвентарь, карта, переименование, гейты) |
| [`playbooks/F-audit-and-harvest.md`](playbooks/F-audit-and-harvest.md) | сценарий **F**: аудит проекта и обратный перенос практик (отчёт, план, `PR-*`) |
| [Формы](templates/ARTIFACTS.md) | выбор формы и проверка переходов |
| [`templates/`](templates/) | заготовки: `AGENTS.md`, `CODING-STANDARD.md`, `IDEA.md`, `SPEC.md`, приложения J/R/S/U/G/N, отчёты (`qa-report`, `audit-report`, `CODE-INVARIANTS`, `pitfall`, `bench-log`, `drift-audit`, `notice`), решения, CR/ADR, риски/CAPA/baselines, `CLI-HELP.md`, `EXTERNAL.md`, `tracker-export.md`, `loop-prompt.md` |
| [`patterns/`](patterns/) | процессные паттерны: архитектура, CR/CCB, ISO/ГОСТ, риски/CAPA, тестирование, TODO/PLAN, справка CLI, **цикл агента (loop)**, **git-поток**, **портфель практик `PR-NN`** |
| [`templates/scripts/`](templates/scripts/) | гейты и артефакты: `gates.sh` (уровни fast/full/night), `arch-check.sh` (границы), `itest.sh` (наборы + известные падения), `sast-gate.sh` (секреты+SAST с базой), `quality-metrics.sh` (история метрик), `checksums.sh` (суммы/подпись), `check-glossary.py` (глоссарий RU/EN: жаргонизмы + негативный self-test), `build-docs.sh` (TXT/ODT/PDF) |
| [`templates/gitlab-ci.yml`](templates/gitlab-ci.yml) | CI теми же целями, что локально (§6.3) |
| [`templates/scripts/index.sh`](templates/scripts/index.sh), [`templates/tools/idx/`](templates/tools/idx/) | DEPRECATED: заготовка индекса (SQLite FTS5); замена — карты + `we idx` (§7.5) |
| [`templates/agents/`](templates/agents/) | координация агентов: STATUS, locks, chat, sweep, watcher, HANDOFF |
| [`templates/Makefile`](templates/Makefile), [`templates/gitignore.template`](templates/gitignore.template) | единые цели `check/gates/index/docs/hooks` и игнор артефактов |
| [`templates/githooks/`](templates/githooks/) | `commit-msg` (Conventional Commits, §5.12.1) и лимит размера commit/push (16 МиБ, `AI_RND_MAX_MB`) |
| [`skills/`](skills/) | библиотека скилов Agent Skills: `spec-first`, `test-automation`, `bugfix-regression`, `architecture-change`, `release`, `git-flow`, `android-quality`, `security-review`, `context-index`, `multi-agent`, `legacy-adoption`, `jira-confluence`, `safe-go`, `security-audit`, `full-project-audit`, языковые `lang-go`, `lang-python`, `lang-c`, `lang-cpp`, `lang-typescript`, `lang-rust`, `lang-lua`, `lang-bash`, `lang-make` |
| [`checklists/`](checklists/) | чек-листы: сессия, дефект, возможность, архитектура, ревью SPEC, тестирование, аудит, выпуск, **цикл агента** |
| [`tools/ai-rnd-check.sh`](tools/ai-rnd-check.sh) | аудит готовности проекта: оценка, P0/P1/P2, следующий шаг |
| [`pilot/2026-12-12-cterm-xlog.md`](pilot/2026-12-12-cterm-xlog.md) | пилот на двух проектах: что сработало, какой долг появился, что исправлено в регламенте |
| [`pilot/2026-12-12-cdialog.md`](pilot/2026-12-12-cdialog.md) | пилот на Go-проекте: паритет, гейты, уроки |
| [`pilot/2026-12-13-txt-migration.md`](pilot/2026-12-13-txt-migration.md) | инвентарь TXT-документов на 5 проектах и план миграции на Markdown (очередь, объём, риски) |

Стенд оценки эффективности — [`eval/`](eval/README.md): реестр идей,
карточки задач, методика Q/C/цены, промпты ролей; процедура —
[`playbooks/G-eval-effectiveness.md`](playbooks/G-eval-effectiveness.md).

Текущее состояние (0.0.3): план [PLAN-0007](doc/ai/plans/0007.plan-harness-borrowings.md)
выполнен — практики RS-0016 (`PR-53..PR-62`) и единая терминология;
6 пилотных проектов мигрированы на этот каркас (отчёт
`pilot/2026-12-15-ai-rnd-0007-migration.md`, обезличенно; код пилотов
не менялся). Единая терминология: [`REGULATION.md`](REGULATION.md)
§13.F — нормативные определения, [`FAQ.md`](FAQ.md) — развёрнутые
объяснения и аналоги, [`ABBREVIATIONS.md`](ABBREVIATIONS.md) —
сокращения. Новые заготовки: `pitfall.md`, `bench-log.md`,
`CODE-INVARIANTS.md`, `drift-audit.md`, `notice.md`.
Термины: **каркас** — готовая структура проекта; **заготовка** — шаблон
файла; **сценарий внедрения** — пошаговая инструкция (плейбук);
**комплект** — всё перечисленное выше. «Скелетон»/«болванка» — только
разговорные синонимы, в документах не используются.

---

## 2. Быстрый старт

### 2.1. Запустить агента (быстрый вход)

Откройте проект в своём агенте (Claude Code, Codex, Cursor, OpenCode, …)
и дайте одну из команд. Агент сам прочитает `AGENTS.md` и нужный плейбук,
проверит дерево и предложит план; командный режим ниже остаётся для
ручной работы и CI.

* **Оценить и выбрать сценарий** — «Прочитай
  `<путь-к-ai-rnd>/AGENTS.md` и `README.md`. Оцени этот проект скриптом
  `tools/ai-rnd-check.sh`, определи уровень зрелости и предложи один
  сценарий A/B/C/D/E/F с первым шагом».
* **Внедрить в существующий проект** — «Внедри ai-rnd по сценарию A или
  B: прочитай плейбук, составь план и покажи его до правок; начни с
  as-built SPEC и аудита».
* **Аудит и перенос практик** — «Проведи аудит по сценарию F: отчёт с
  P0/P1/P2, диспозицией и планом переноса; без подтверждения ничего не
  меняй».
* **Новый проект** — «Разверни каркас ai-rnd по сценарию C: дерево,
  IDEA, SPEC-ядро, гейты, первый вертикальный срез; покажи план».

### 2.2. Оценить текущий проект

```bash
cd <путь-к-ai-rnd>
./tools/ai-rnd-check.sh <путь-к-проекту>
# строгий режим: P1 тоже считаются блокирующими
./tools/ai-rnd-check.sh --strict <путь-к-проекту>
# машиночитаемо
./tools/ai-rnd-check.sh --json <путь-к-проекту>
```

Скрипт ничего не меняет. Он печатает оценку, уровень зрелости, находки
P0/P1/P2 и следующий шаг. По находкам — соответствующий сценарий.

### 2.3. Выбрать сценарий

| Ситуация | Сценарий |
|---|---|
| код есть, SPEC/IDEA нет или устарели, агенты работают «по памяти» | **A** — [`playbooks/A-legacy-to-ai.md`](playbooks/A-legacy-to-ai.md) |
| SPEC/AGENTS есть, но дрейф, долг, слабые гейты, несколько агентов | **Б** — [`playbooks/B-improve-existing.md`](playbooks/B-improve-existing.md) |
| идея есть, кода нет (или пустой репозиторий) | **В** — [`playbooks/C-greenfield.md`](playbooks/C-greenfield.md) |
| дерево документов живёт в TXT, а документы правятся часто | **D** — [`playbooks/D-txt-to-md.md`](playbooks/D-txt-to-md.md) |
| журналы ведутся стихийно (несколько `ChangeLog*`, `ChangeLog.ai`, смешаны роли) | **E** — [`playbooks/E-changelog-migration.md`](playbooks/E-changelog-migration.md) |
| аудит и перенос практик | **F** — [`playbooks/F-audit-and-harvest.md`](playbooks/F-audit-and-harvest.md) |

Проверка эффективности методов на тестовой задаче без человека —
сценарий **G**:
[`playbooks/G-eval-effectiveness.md`](playbooks/G-eval-effectiveness.md).

### 2.4. Развернуть каркас в новом проекте

```bash
mkdir -p <project> && cd <project>
git init -b main
mkdir -p doc/{SPEC,ai,release,man,manual} scripts tests agents bin dist

cp <ai-rnd>/templates/AGENTS.md          AGENTS.md
cp <ai-rnd>/templates/CODING-STANDARD.md CODING-STANDARD.md
cp <ai-rnd>/templates/IDEA.md           IDEA.md
cp <ai-rnd>/templates/SPEC.md           doc/SPEC/SPEC.md
cp <ai-rnd>/templates/SPEC-README.md    doc/SPEC/README.md
cp <ai-rnd>/templates/SPEC-*.md         doc/SPEC/   # приложения A–U
# переименовать по SPEC-README §2: SPEC-R-tools.md → R.tools.md
cp <ai-rnd>/templates/doc-ai-README.md  doc/ai/README.md
cp <ai-rnd>/templates/scripts/build-docs.sh scripts/
cp <ai-rnd>/templates/scripts/check-glossary.py scripts/
cp <ai-rnd>/templates/doc/release/release.conf doc/release/
cp <ai-rnd>/templates/doc/release/release-docs.tsv doc/release/
cp <ai-rnd>/templates/Makefile                   Makefile
cp <ai-rnd>/templates/gitignore.template         .gitignore
cp -r <ai-rnd>/templates/agents                  agents
# DEPRECATED (fallback без we): инструмент индекса и его обёртка
cp -r <ai-rnd>/templates/tools/idx               tools/idx
cp <ai-rnd>/templates/scripts/index.sh           scripts/index.sh
cp -r <ai-rnd>/templates/githooks                .githooks
cp <ai-rnd>/templates/scripts/install-hooks.sh   scripts/install-hooks.sh
cp -r <ai-rnd>/skills                            .agents/skills
chmod +x scripts/build-docs.sh scripts/check-glossary.py \
  scripts/index.sh scripts/install-hooks.sh agents/*.sh .githooks/*
scripts/install-hooks.sh
printf '0.0.1\n' > VERSION.txt
```

Далее — по сценарию В: IDEA → SPEC-ядро → приложения → AGENTS/стандарт →
гейты → первый вертикальный срез.

### 2.5. Собрать релизные документы

```bash
PRODUCT="Мой продукт" ./scripts/build-docs.sh --formats txt,odt,pdf --book
# результат: dist/docs/<версия>/{*.txt,*.odt,*.pdf,MANIFEST.txt,SHA256SUMS}
```

Подстановка: `{{VERSION}}`, `{{PRODUCT}}`, `{{DATE}}`, `{{YEAR}}`,
`{{BUILD}}`. Исходники Markdown не изменяются. TXT собирается всегда
(pandoc или встроенный python-конвертер); ODT/PDF требуют `pandoc` +
`libreoffice`/`soffice` (fallback: `weasyprint`, `xelatex`). Перечень
утилит — приложение R SPEC.

---

## 3. Что считается нормой (кратко)

1. **IDEA → SPEC → код.** IDEA — информативный живой артефакт
   (Markdown + производный PDF, карта `idea:spec-map`, гейт
   `make idea-check`). SPEC — источник истины. Нормативные требования —
   только в SPEC и приложениях.
2. **Проект и подпроекты.** У проекта есть корневой SPEC; подпроект
   наследует его по умолчанию и объявляет отклонения. Форк контрактов
   запрещён.
3. **Доказательство, а не заявление.** PASS = команда + артефакт +
   ревизия. Дефект без регресс-теста не закрывается.
4. **Минимальный дифф.** Ручной код и комментарии не переписываются;
   архитектура/контракты — отдельной задачей с `D-*`.
5. **Сначала ошибки, потом возможности.** Остатки имеют диспозицию и дату
   пересмотра.
6. **AGENTS.md — тонкий индекс** (≤500 строк), SPEC — источник истины,
   CODING-STANDARD — правила кода. Одного файла недостаточно: нужны
   требования, конфигурационный учёт, V&V, change control и релизы.
7. **Готовность к сертификации СЗИ/ФСТЭК** (прил. S) — с первого дня, даже
   если сертификация не планируется.
8. **Генерируемое не правится руками**, история не удаляется, секреты не
   попадают в артефакты.
9. **Процессы — из паттернов, а не каждый раз с нуля:** CR/CCB, ADR,
   baselines, риски/CAPA; ISO 9000/9001, безопасная разработка и ФСТЭК —
   в приложениях J/U (проект может исключить с причиной).
10. **Знания и измерения — классами:** инварианты реализации (куплено
    дефектом), ловушки (что врёт молча), журнал значимых замеров; старые
    записи и числа не переписываются, отзыв — статусом с причиной.
11. **Приёмка и терминология:** на живом контуре — штамп исполняемого
    артефакта, чистота и точка раскатки; единая терминология и
    глоссарий без дублей (§13.F, FAQ, ABBREVIATIONS); глоссарий RU/EN
    (термины, синонимы, жаргонизмы чата, машинный блок) обязателен до
    первого вертикального среза, а при проигрывании playbook — в самом
    подконтрольном проекте вместе с `glossary-check` в `make check`
    (`P-19`, `REQ-SELF-026`).

---

## 4. Сопоставление с аналогами: главное

Подробно — [`COMPARISON.md`](COMPARISON.md). Коротко:

* ~60% регламента — проверенная инженерия (ISO 29148/12207/15288, ADR,
  CM, V&V, SemVer, DORA, Diátaxis);
* ~25% — адаптация к агенту (машинная трассировка, снимки контрактов,
  бюджет инструкций, зоны записи, протокол нескольких агентов);
* ~15% — действительно новое (иерархия проект/подпроект с наследованием
  SPEC, урок → гейт, связка IDEA→SPEC→агент).

Мы **не** используем spec-as-source (код из SPEC) как основной режим:
история MDD/MDA и наблюдаемый недетерминизм генерации. Мы используем
**spec-anchored**: SPEC живёт вместе с кодом, расхождение ловится гейтами.

---

## 5. Как поддерживать комплект

* Изменение регламента — через CR: причина, источник (проект/урок/аналог),
  влияние, миграция. Версия — `MAJOR.MINOR.BUILD` (`REGULATION.md`
  §5.9.1): коммит — не сборка; номер — при сборке, BUILD — по указанию владельца.
* Изменение регламента → в том же изменении обновить шаблоны, чек-листы,
  плейбуки и `COMPARISON.md`, если меняется сопоставление.
* Раз в квартал — обзор: метрики, уроки, изменения аналогов, упрощение.
* Устаревшие правила не удаляются: `DEPRECATED`, дата, замена.
* Версии — `MAJOR.MINOR.BUILD` (`REGULATION.md` §5.9.1): обычная
  законченная правка увеличивает только BUILD; MAJOR/MINOR — только по
  отдельному указанию владельца. Агент версию не «округляет».
* Коммит — по политике проекта (`REGULATION.md` §5.12). Для ai-rnd — **P2**:
  auto-commit атомарных законченных правок после `make check`; `push` и
  релиз — по указанию владельца (D-05).

## 6. Источники

* Собственный опыт нескольких проектов разного профиля (обобщённо, без
  имён и путей — `COMPARISON.md` §2 и §8.2).
* Внешние: GitHub Spec Kit, AWS Kiro, Tessl, AGENTS.md, Thoughtworks
  (B. Böckeler), ISO/IEC/IEEE 29148/12207/15288, ISO 9001, ADR, BDD,
  OpenAPI/CDC, SemVer/Conventional Commits, DORA, Diátaxis, OpenSSF/SLSA,
  Common Criteria/ГОСТ Р 56939 (подробно — `COMPARISON.md` §8.1).

## 7. Участие, лицензия, безопасность

* Участие и порядок правок — [`CONTRIBUTING.md`](CONTRIBUTING.md):
  одна правка — одна причина, `make check`, обезличенные примеры.
* Уязвимости — [`SECURITY.md`](SECURITY.md), приватно (GitHub Advisory).
* Лицензия — MIT ([`LICENSE`](LICENSE)).
* Документальная гигиена: в текстах нет имён, путей, доменов и хостов
  конкретных проектов и организаций; опыт — профилями A–D и
  обезличенными пилотами (`REQ-SELF-015`, требование).

## 8. Статус и следующий шаг

Комплект — черновик для обсуждения. Перед принятием:

1. прогнать `tools/ai-rnd-check.sh` по проектам-пилотам и сверить находки
   с реальностью (скрипт эвристический);
2. провести пилот сценария A или B на одном проекте (2–4 недели);
3. собрать уроки пилота и обновить регламент/шаблоны;
4. сменить линию версии (`MAJOR`/`MINOR`) — только по отдельному указанию
   владельца (сейчас `0.0.3` DRAFT; коммит версию не меняет — только
   сборка, `D-27`/`D-28`).

Текущее состояние (2026-12-15): 6 пилотных проектов мигрированы на
актуальный каркас (PLAN-0007; обезличенно, код пилотов не менялся); выполнен
обзор RS-0016 → PLAN-0007 (`PR-53..PR-62`, единая терминология).
Следующие шаги — повторный аудит пилотов через 2–4 недели, обратная
связь и подготовка приёмки 1.0; релизный тег — по решению владельца.
