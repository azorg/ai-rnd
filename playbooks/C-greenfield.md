# Сценарий C. Создание проекта и каркаса с нуля

| Поле | Значение |
|---|---|
| Версия | 0.1 |
| Для кого | владелец, техлид, агент |
| Вход | идея/задача, ещё нет кода (или есть пустой репозиторий) |
| Выход | каркас: дерево, IDEA, SPEC, AGENTS, стандарт, гейты, первый вертикальный срез |
| Ориентир | 3–10 дней до первого среза; далее волнами |
| Регламент | [`../REGULATION.md`](../REGULATION.md) |

> Принцип: **сначала каркас и идея, потом код**. Но не «водопад»: после
> SPEC-ядра сразу вертикальный срез, который проверяет рамку.

> Тесты: `patterns/testing.md` — автоматизация прежде ручной;
> ручной протокол только для неавтоматизируемого.

---

## C0. Решения до создания репозитория (0,5 дня)

Записать в `doc/ai/STATE.md` (или `README.md`):

| Вопрос | Пример |
|---|---|
| Что за продукт, для кого | «локальный контроль USB для АРМ» |
| Домен | софт / скрипты / HDL / PCB |
| Языки и тулчейн | Go 1.27, CGO; или Python 3.12; или VHDL-2008 |
| Среда разработки | текущая Linux; Windows — WSL/Git Bash/нативный путь (если нужна) |
| Целевые платформы | Linux amd64; Android; OpenWrt; Windows |
| Подпроекты сразу? | нет / да (какие) |
| Регуляторика | СЗИ/ФСТЭК (прил. S), ГОСТ, лицензии |
| Лицензия | проприетарная / MIT / … |
| Репозиторий | имя, владелец, приватность |
| CI | GitLab/GitHub/локально |
| Версия | `0.0.1`, схема `MAJOR.MINOR.BUILD[-pre]`: BUILD — по правке, MAJOR/MINOR — по указанию владельца, `-pre` — опционально |
| Кто утверждает | владелец, ревьюер, QA |

Не начинать с выбора фреймворка: сначала границы и способ проверки.

---

## C1. Создать репозиторий и дерево (0,5 дня)

Команды ниже — для Linux; на Windows использовать WSL/Git Bash (проверить
GNU `date`, `flock`, `soffice`, пути).

```bash
mkdir -p <project> && cd <project>
git init -b main

mkdir -p doc/SPEC doc/ai/{plans,bugs,audit,debt,research,adr,quality,qa,index} \
         doc/man doc/manual doc/release scripts tests agents \
         cmd internal pkg bin dist checklists templates .agents/skills tools

printf '0.0.1\n' > VERSION.txt
cp /path/to/ai-rnd/templates/AGENTS.md            AGENTS.md
cp /path/to/ai-rnd/templates/CODING-STANDARD.md   CODING-STANDARD.md
cp /path/to/ai-rnd/templates/IDEA.md             IDEA.md
cp /path/to/ai-rnd/templates/SPEC.md             doc/SPEC/SPEC.md
cp /path/to/ai-rnd/templates/SPEC-README.md      doc/SPEC/README.md
cp /path/to/ai-rnd/templates/SPEC-P-glossary.md   doc/SPEC/SPEC-P-glossary.md
cp /path/to/ai-rnd/templates/doc-ai-README.md    doc/ai/README.md
cp /path/to/ai-rnd/templates/scripts/build-docs.sh scripts/
cp /path/to/ai-rnd/templates/scripts/check-glossary.py scripts/
cp /path/to/ai-rnd/templates/scripts/check-regressions.py scripts/
cp /path/to/ai-rnd/templates/scripts/{index.sh,secdev-check.py,safe-go-scan.py} scripts/
cp /path/to/ai-rnd/templates/scripts/{gates,arch-check,itest}.sh scripts/
cp /path/to/ai-rnd/templates/scripts/{sast-gate,quality-metrics,checksums}.sh scripts/
cp /path/to/ai-rnd/templates/scripts/brief.sh scripts/
cp -r /path/to/ai-rnd/templates/tools/idx tools/idx
cp /path/to/ai-rnd/checklists/secure-development.md checklists/
cp /path/to/ai-rnd/templates/bug.md templates/bug.md
cp -r /path/to/ai-rnd/skills/{safe-go,security-audit,context-index} \
      .agents/skills/
cp /path/to/ai-rnd/templates/doc/ai/quality/*.tsv doc/ai/quality/
cp /path/to/ai-rnd/templates/gitlab-ci.yml .gitlab-ci.yml
cp /path/to/ai-rnd/templates/agents/{coord.sh,wait-continue.sh,.gitignore} agents/
cp /path/to/ai-rnd/templates/agents/README.md agents/
printf 'IDLE\n' > agents/STATUS && : > agents/locks/.gitkeep
cp /path/to/ai-rnd/templates/doc/release/release.conf doc/release/
cp /path/to/ai-rnd/templates/doc/release/release-docs.tsv doc/release/
chmod +x scripts/build-docs.sh scripts/check-glossary.py \
         scripts/index.sh scripts/secdev-check.py scripts/safe-go-scan.py \
         scripts/brief.sh
```

`.gitignore` (минимум):

```gitignore
/bin/
/dist/
*.log
*.out
*.test
.venv/
__pycache__/
build/
.idea/
.vscode/
```

`Makefile` (минимум, расширять по мере роста):

```make
.PHONY: brief check test docs release clean
brief: ## справка первой реплики: TODO, долг, планы, аудиты, дефекты, ADR (§5.1)
	@bash scripts/brief.sh .
check: ## L0+L1
	@bash -n scripts/*.sh
	@go build ./...
	@go test ./...
test:
	@go test ./...
docs:
	@bash scripts/build-docs.sh
release: check
	@bash scripts/release-check.sh # только шаблон
clean:
	@rm -rf bin dist
```

Для не-Go проектов заменить `go build/test` на реальные команды
(`cargo`, `cmake --build`, `pytest`, `make -C hdl`, `kicad-cli`).

**DoD C1:** `make check` проходит на пустом/минимальном коде; `git status`
чистый после первого коммита.

---

## C2. IDEA: замысел (1–2 дня)

Пишет человек, агент интервьюирует и оформляет. Шаблон:
[`../templates/IDEA.md`](../templates/IDEA.md).

Минимум:

* проблема и пользователи;
* 3–5 главных сценариев;
* что **не** входит;
* альтернативы и почему нет;
* ограничения (платформа, регуляторика, железо);
* критерии успеха;
* риски и открытые вопросы;
* история (если проект вырос из другого);
* принципы и обязательные подходы (`I-NN`), достаточность для
  производной SPEC, оценка эффективности с фактами/ограничениями;
* карта `idea:spec-map` на требования/инварианты SPEC (после C3).

IDEA.md и IDEA.pdf — в корне проекта: `make idea-pdf` собирает `IDEA.pdf`;
`make idea-check` (входит в `make check`) проверяет структуру, карту и
отпечаток PDF. Требование приходит шаблонами `templates/IDEA.md`,
`templates/SPEC.md`, `templates/Makefile`.

Проверка: прочитать вслух; если нельзя за 3 минуты объяснить «зачем» —
переписать.

**DoD C2:** IDEA прочитана владельцем, помечена «информативный», не
содержит `MUST`; принципы и карта заполнены; `make idea-check` PASS.

---

## C3. SPEC-ядро: первый черновик (2–4 дня)

Агент пишет черновик **из IDEA**, человек уточняет. Шаблон:
[`../templates/SPEC.md`](../templates/SPEC.md).

Порядок:

1. Границы и субъекты.
2. Инварианты (`INV-*`) — 3–10 штук.
3. Домены и `REQ-<ДОМ>-*` для первого среза.
4. NFR: таймауты, память, нагрузка, деградация.
5. Интерфейсы/контракты (CLI/API/файлы).
6. Совместимость/миграции (если есть).
7. Упаковка/поставка.
8. Безопасность/сертификация (если применимо).
9. `OPEN` — всё, что не решено.
10. Источники.

Правила: EARS, RFC 2119, один ID — один смысл, каждый `MUST` — с
проверкой. Не писать «на всё»: только первый срез + инварианты.

**DoD C3:** ядро согласовано с IDEA (карта `idea:spec-map` обновлена,
`make idea-check` PASS); у каждого `MUST` есть проверка или `OPEN`;
владелец прочитал.

---

## C3a. Глоссарий RU/EN (0,5–1 день, обязательный этап)

До первого вертикального среза оформить `doc/SPEC/SPEC-P-glossary.md` по
шаблону [`../templates/SPEC-P-glossary.md`](../templates/SPEC-P-glossary.md):

* пары терминов RU/EN; для каждого — одно проверяемое определение,
  допустимые синонимы и жаргонизм чата;
* жаргонизмы (разговорные сокращения, например для «исполняемого файла»
  и «файла конфигурации») в нормативной и пользовательской
  документации запрещены, в чате — допустимы;
* машинный блок `<!-- glossary:jargon -->` — regex и нормативная замена;
* скрипт `scripts/check-glossary.py` (из
  `templates/scripts/check-glossary.py`) и цель `make glossary-check`
  в `make check`: скан документации + негативный `--self-test`.

**DoD C3a:** глоссарий заполнен (без пустых терминов), `make
glossary-check` PASS (self-test + скан), новые термины внесены в P до
кода; без этого C4/C7 не начинаются (`P-19`, `REQ-SELF-026`,
`REGULATION` §4.7/§5.3).

---

## C4. Приложения (2–5 дней, волнами)

Стартовый минимум: A (архитектура), B (данные), C (правила), D
(интерфейсы), E (NFR), F (безопасность), G (тесты), I (открытые), J
(внешние нормы), N (дерево), P (глоссарий RU/EN), R (инструменты), S
(сертификация — кратко), U (каталог ссылок).

Каждое приложение — 1–3 страницы, без воды. Ссылки на код/тесты — по мере
появления. Шаблоны приложений — в комплекте ai-rnd:
`templates/SPEC-<буква>-<тема>.md` (A–U, перечень — REGULATION §2.4);
копировать нужные в `doc/SPEC/` и заполнять. В `doc/SPEC/README.md` —
только состав и правила проекта; таблицу шаблонов комплекта не копировать
(путей `templates/SPEC-*` в проекте нет). В F обязательны
модель угроз, классы C-01..C-12, Go-профиль (§7.3) и внутренний аудит
(§12); в J — §4a (минимальный чек-лист SSDF/ASVS) и §4b (классы, аудит,
повторяемость).

**DoD C4:** приложения не противоречат ядру; A/B/D/E/F прочитаны
владельцем/архитектором.

---

## C5. AGENTS.md и CODING-STANDARD (1 день)

* `AGENTS.md` — тонкий (≤500 строк): главное, вход, язык, документы,
  порядок работы, команды, архитектура (кратко), запреты, git, чек-лист,
  агенты, ссылки.
* `CODING-STANDARD.md` — только реальные правила: язык комментариев,
  структура файла, именование, ошибки/логи, конкурентность, тесты,
  конфиги/контракты, секреты, документация, сборка, платформы.
* Процессы: `patterns/change-control.md` (CR/CCB), `patterns/architecture-change.md`
  (ADR), `patterns/iso-gost.md` (ISO 9001/ГОСТ), `patterns/risk-capa.md`.
  Завести `doc/ai/quality/{CHANGE-CONTROL,DECISIONS,RISKS,CAPA,BASELINES}.txt`.
* Проверка: дать агенту пустой контекст и задачу «добавь флаг» — он должен
  найти команды и правила без чтения всего репозитория.

**DoD C5:** новый агент стартует по AGENTS; стандарт не противоречит SPEC;
команды проверены.

---

## C6. Гейты и CI (1–2 дня)

1. L0: формат/линт/сборка; L1: unit; L2: интеграция (если есть).
2. `make check` = L0+L1; `make gates` = +L2.
3. Baseline (покрытие, время) — с датой/ревизией; храповик «не хуже».
4. CI: те же команды; красный — блокирует merge; без `allow_failure`.
5. Секреты: скан (grep/secret scanner), `.gitignore`, запрет в логах.
6. Навигация и индекс: статические карты `doc/ai/index/` одной
   командой `make index` + гейт свежести `index-check` в `make check`
   (сверка без записи, изменчивые штампы вне сравнения, заголовок без
   YAML front matter, набор карт проверяется атомарно); для `we` —
   `we idx` (CLI/MCP) и вставка `templates/NAVIGATION.md` в `AGENTS.md`;
   скил `context-index` в `.agents/skills/`. Заготовки
   `scripts/index.sh` + `templates/tools/idx/` — DEPRECATED (fallback,
   если `we` недоступен); свой индекс-инструмент не заводится.
7. Безопасная разработка: скилы `.agents/skills/{safe-go,security-audit}`,
   `checklists/secure-development.md`, `templates/bug.md` (блок
   «0. Классификация ошибки»), требования `SPEC-F` §7/§7.3/§12 и
   `SPEC-J` §4a/4b; гейты `make secdev-check` и `make safe-go-scan`
   (база-храповик `doc/ai/quality/SAFE-GO-BASELINE.tsv`) в `make check`.

**DoD C6:** `make gates` зелёный; CI повторяет; baseline зафиксирован;
`make index-check` и `make secdev-check`/`make safe-go-scan` входят в
`make check`, скилы и чек-лист скопированы.

---

## C7. Первый вертикальный срез (2–5 дней)

Одна маленькая возможность целиком, чтобы проверить рамку:

1. `FEAT-NNNN` + `REQ/AC` (в SPEC).
2. Тест с `// spec:`, падает без кода.
3. Минимальная реализация.
4. Гейты L0–L2, артефакты.
5. Документация (go-doc/README/man — по применимости).
6. `AGENT-LOG.md` (корень — сводка, пакет — детали), `STATE`, `TODO`.
7. Ретро: что в каркасе мешает → правка шаблона/гейта.

**DoD C7:** срез работает, REQ→тест→код→гейт→документ связаны; рамка
проверена на практике.

---

## C8. Подпроекты (когда и как)

Создавать, если ≥2 условий из §3.5 регламента (другая ОС/платформа/UI/
команда/объём).

Порядок:

```bash
mkdir -p <sub>/doc/ai/<...>
cp templates/IDEA.md        <sub>/IDEA.md
cp templates/subproject-SPEC.md <sub>/doc/SPEC/SPEC.md
cp templates/AGENTS.md       <sub>/AGENTS.md   # локальный оверлей, кратко
```

В `<sub>/doc/SPEC/SPEC.md` обязательно:

* родительский SPEC и версия;
* «общие требования применяются по умолчанию»;
* таблица отклонений (`ID | отклонение | причина | D-* | срок`);
* свои домены `REQ-<SUB>-*`;
* платформенная матрица (§3.4);
* свои приёмка/выпуск (не слабее родителя);
* свой глоссарий RU/EN (`SPEC-P`) и гейт `glossary-check` либо явная
  ссылка на P родителя с таблицей отклонений (`REQ-SELF-026`).

**DoD C8:** подпроект собирается/тестируется отдельно; наследование
объявлено; отклонения утверждены; общие контракты не форкнуты.

---

## C9. Релиз и документы (1–2 дня)

1. `VERSION.txt` — единственный источник; в коде не дублировать.
2. `RELEASE-NOTES` — что сделано для пользователя.
3. Документы: `doc/release/*.md` + `doc/release/release-docs.tsv`.
4. Сборка:
   ```bash
   ./scripts/build-docs.sh --formats txt,odt,pdf --book
   ```
   Проверить: версия подставлена, плейсхолдеров нет, PDF читается,
   кириллица корректна.
5. `make release` / `release-check`.
6. Коммит `release: <product> <version>`, тег `v<version>`.
7. Артефакты — из тега, не из рабочего дерева.

**DoD C9:** тег совпадает с `VERSION.txt`; документы собраны; откат
описан.

---

## C10. Чек-лист первого месяца

- [ ] IDEA, SPEC-ядро, приложения A–G, I, N, P, R (S) есть.
- [ ] Глоссарий RU/EN (`SPEC-P`) заполнен; `make glossary-check` PASS
      (self-test + скан), цель в `make check` (`REQ-SELF-026`).
- [ ] IDEA.pdf собран, `make idea-check` PASS и входит в `make check`.
- [ ] AGENTS/стандарт проверены новым агентом.
- [ ] `make check`/`gates` работают; baseline есть.
- [ ] `make brief` работает: TODO, долг, планы, аудиты, незакрытые
      дефекты, ADR.
- [ ] Первый срез закрыт по DoD; трассировка работает.
- [ ] `doc/ai` ведётся; `CHANGELOG.md`/`ChangeLog` не тронуты без указания.
- [ ] Релиз и документы собираются одной командой.
- [ ] Подпроекты (если есть) с наследованием и матрицей.
- [ ] Секреты/лицензии/регуляторика проверены.
- [ ] Скилы `safe-go`/`security-audit`/`context-index`, чек-лист
      `secure-development.md`, `templates/bug.md`, гейты
      `secdev-check`/`safe-go-scan` и индекс (`make index`) на месте.
- [ ] Роли и приёмка назначены.
- [ ] Уроки первого месяца внесены в правила/гейты.

---

## C11. Типичные ошибки старта

| Ошибка | Последствие | Как избежать |
|---|---|---|
| Сразу писать код «потом опишем» | SPEC догоняет и врёт | IDEA → SPEC-ядро → срез |
| Гигантский SPEC до кода | остановка, фантазии | только первый срез + инварианты |
| Копировать чужой каркас целиком | мёртвые правила, лишние каталоги | адаптировать, удалять лишнее |
| Таблица шаблонов ai-rnd в README | битые ссылки | только состав проекта |
| Нет `VERSION.txt` | версии расходятся | один источник с первого дня |
| Нет релизной сборки документов | PDF руками, расхождения | `build-docs.sh` сразу |
| Подпроект «потом выделим» | хаос в SPEC | решить в C0/C8 |
| Нет владельца/приёмки | SPEC не утверждён | RACI сразу |
| Игнорировать сертификацию | переделка ФБ | прил. S с первого дня (если СЗИ) |
| Нет скилов/гейтов/индекса | навигация/классы позже | C1/C6: копировать артефакты |

---

## C12. Промпт агенту на старте

```
Ты создаёшь каркас нового проекта <имя> по сценарию C
(ai-rnd/playbooks/C-greenfield.md). Сначала прочитай REGULATION.md §2–§6
и шаблоны в ai-rnd/templates.
Не пиши код, пока человек не утвердит IDEA и SPEC-ядро.
Шаг 1: помоги человеку заполнить IDEA (вопросы из C2), оформи черновик.
Шаг 2: предложи SPEC-ядро (INV/REQ/AC) для первого среза, с проверками.
Шаг 3: создай дерево и скопируй шаблоны (C1), покажи git status.
Остановись после каждого шага для подтверждения.
```
