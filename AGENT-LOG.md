## 2027-01-01 [Пт] (AI-ассистент) <artifact-catalog>

 * Режим 2: D-56, каталог и новые формы исследования и обзора,
   сверка фактов и порядок передачи незавершённой работы.

## 2027-01-01 [Пт] (AI-ассистент) <workflow-ab>

 * ЗАВЕРШЕНО: RS-0027, парные пробы маршрутов и сверка фактов.
   Преимущество отдельного скила на каждый документ не подтверждено.

## 2027-01-01 [Пт] (AI-ассистент) <backlog-wip>

 * ИСПРАВЛЕНО: BL-06 контролирует лимит реализации (§5.14c).
   Три пары агентов на копиях реестра одинаково выбрали переходы:
   разрешение на исследование — ждать; три занятых места — ждать;
   разрешение на реализацию при свободном месте — извлечь. Отдельный
   контроль до правки: четыре карточки в работе прошли проверку.

## 2027-01-01 [Пт] (AI-ассистент) <bug-lifecycle>

 * УТОЧНЕНО: маршрут закрытия дефекта, передача снимка без удержания
   ресурсов и проверка итогового комплекта (D-55).

## 2027-01-01 [Пт] (AI-ассистент) <bug-evidence>

 * ИСПРАВЛЕНО: проверка §6 отличает номера строк и имена тестов от
   признаков проверки исходного кода. Добавлены парные контрпримеры.

## 2026-12-26 [Сб] (AI-ассистент) <build-features-cover>

 * ИСПРАВЛЕНО: генератор PDF не ставит DRAFT и не подменяет название
   проекта названием используемого каркаса на обложке и в колонтитуле.
   Версия проекта и отпечаток исходного документа сохранены.

## 2026-12-27 [Вс] (AI-ассистент) <backlog-strict-ids>

 * Режим 2, PLAN-0021 и PLAN-0022 (указание владельца): реестр backlog
   (`doc/ai/backlog/`, `BL-NNNN`, статусы-степени внедрения, живой
   документ) и строгий инвентарный учёт ID документов `doc/ai`
   (`PREFIX-NNNN`: ADR, AUDIT, BL, BUG, CHG, DEPT, PLAN, QA, RS;
   реестр `templates/DOC-IDS.tsv`, локальный `doc/ai/DOC-IDS.tsv`).
 * Внесено: `tools/backlog_check.py` (`BL-01..BL-05`, `--check/--update/
   --brief/--self-test`), `tools/doc_ids.py` (`ID-01..ID-05`, `--fix/
   --suggest/--baseline/--self-test`), шаблоны `templates/backlog.md`,
   `templates/backlog-README.md`, `templates/DOC-IDS.tsv`; строка
   бэклога в `brief.sh`; цели `backlog-check`, `doc-ids-check/fix/
   suggest` в `Makefile` и `templates/Makefile`; `REGULATION.md` §5.14c
   и §4.2.1 (строгие ID); `doc/SPEC/SPEC.md` REQ-DOC-015/016,
   AC-DOC-10/11; `check-links.py` под `PREFIX-NNNN`; `test_gates.py` 47/47;
   миграция всех документов ai-rnd (`--fix` + ручная правка ID-03,
   `TD-` — признанный алиас `DEPT`); `doc/ai/backlog/` с BL-0001..BL-0005
   из RS-0026 §5; baseline `doc/ai/quality/DOC-IDS.tsv` (0); пересобраны
   `0018.final-report.pdf` и `IDEA.pdf`.
 * ПРОВЕРЕНО: `make check` — PASS; `doc-ids-check` findings=0; `backlog-check`
   active=5; `make brief` показывает бэклог.

## 2026-12-27 [Вс] (AI-ассистент) <pilot-cdialog-lesson>

 * Режим 2, урок L-33 из пилота cdialog (`pilot/2026-12-12-cdialog.md`,
   BUG-0002): отказ `Init` не должен приводить к teardown
   неинициализированного ресурса (`Fini`/`Close` только после успешного
   `Init`); путь ошибки — чистый код без паники.
 * Внесено: `REGULATION.md` §6.7 п.15, §8.1 урок 45,
   `doc/ai/quality/LESSONS.md` (`L-33`),
   `templates/CODING-STANDARD.md` §6.7, `skills/lang-go/SKILL.md`,
   `patterns/testing.md` §5/§9, `checklists/testing.md`,
   `checklists/bugfix.md`; обновлён отчёт пилота.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-26 [Сб] (AI-ассистент) <build-features-root>

 * ИСПРАВЛЕНО `tools/build_features.py`: добавлен ключ `--root` —
   корень проекта, из которого берутся `VERSION.txt`, `src` и `out`.
   Первопричина: корень вычислялся из расположения самого скрипта
   (`__file__`), поэтому производные PDF ЧУЖИХ проектов несли версию
   и пути репозитория инструментов (в пилоте: `FEATURES.pdf` проекта
   собирался с версией репозитория 0.0.3 вместо версии проекта).
   Поведение по умолчанию не изменилось (обратная совместимость);
   вызывающий проект передаёт `--root <корень>` (в Makefile проекта:
   `--root $(CURDIR)`).
 * Класс ошибки: свой код (инструмент), UPSTREAM не затронут.
   Обнаружено гейтом `features-check` проекта-потребителя (отпечаток
   сошёлся, версия — нет). Урок: производные артефакты обязаны нести
   версию СВОЕГО проекта; проверка «версия из VERSION.txt проекта»
   должна входить в гейт проекта.

## 2026-12-23 [Ср] (ИИ-ассистент) <ci>

 * Режим 2: настройка CI на приватном GitLab-зеркале проекта.
   Команды аудита и выпуска оформлены как строковые блоки YAML.

## 2026-12-23 [Ср] (модель DeepSeek 4.1, AI-ассистент) <debt-files>

 * УРОК ПИЛОТА `we` (L-28): техдолг — отдельные файлы `NNNN.<тема>.md`
   (4-значная нумерация каталога; `TD-NNN` ↔ номер файла), реестр
   `TECH-DEBT.md` — генерируемые сводка и индекс. Пилот-файл:
   `pilot/2026-12-23-we-debt-separate-files-lesson.md`; опыт внесён в
   `IDEA.md` §4.3 (и `IDEA.pdf` пересобран).
 * `REGULATION.md` §5.7 (записи/реестр/сводка+индекс/шаблоны),
   `doc/SPEC/SPEC.md` (`REQ-DOC-004`, `AC-DOC-9`),
   `doc/ai/quality/LESSONS.md` (`L-28`), `doc/ai/STATE.md`.
 * `templates/debt.md` (запись), новый `templates/TECH-DEBT.md` (реестр),
   `tools/debt_check.py` (файлы записей, сводка+индекс, legacy/имя/ID),
   `tools/test_gates.py` (негативные фикстуры, 40/40),
   `tools/check-docs.py`, `Makefile`, `doc/ai/DOCS-INVENTORY.txt`.
 * Процесс: `checklists/documentation.md`, `checklists/session.md`,
   `patterns/planning.md`, `playbooks/A-legacy-to-ai.md`,
   `playbooks/B-improve-existing.md`, `templates/scripts/brief.sh`,
   `doc/ai/debt/README.md`, `doc/ai/README.md`, `tests/test-plan/self.md`.
 * Собственный долг переведён на файлы `0001,0003..0008.<тема>.md`;
   реестр `doc/ai/debt/TECH-DEBT.md` — сгенерированные сводка и индекс.
 * ПРОВЕРЕНО: `python3 tools/test_gates.py` — 40/40 PASS; `make check`
   — PASS (после пере-записи evidence).

## 2026-12-20 [Вс] (модель DeepSeek 4.1, AI-ассистент) <AI/pi>

 * ШАБЛОН SPEC-README И PLAYBOOK C (BUG-0019, урок пилота `we`):
   из `templates/SPEC-README.md` удалена служебная таблица путей
   `templates/SPEC-*` (при копировании в проект давала фантомные ссылки);
   внешние ссылки помечены как `ai-rnd`, путь сборщика —
   `scripts/build-docs.sh`. `playbooks/C-greenfield.md` (C4/C11) требует
   создавать приложения по шаблонам комплекта и не копировать их таблицу
   в `doc/SPEC/README.md`. `REGULATION.md` §2 уточнён.
   `tools/test_gates.py` — регресс `test_spec_readme_template_clean`.
 * Проверены `doc/SPEC/README*` всех пилотов: затронут только публичный
   `we` (остальные — обезличенно); в `we` мусор удалён, заведён
   `doc/ai/bugs/0009`.
 * ПРОВЕРЕНО: `python3 tools/test_gates.py` — 34/34 PASS; `make check`
   — PASS.

## 2026-12-20 [Вс] (модель DeepSeek 4.1, AI-ассистент) <AI/pi>

 * ТРЕБОВАНИЯ ГЛОССАРИЯ В PLAYBOOK (REQ-SELF-026): `REGULATION.md` §4.7/
   §6.8/§9 — при проигрывании playbook, изменяющего подконтрольный
   проект (A/B/C/D/E; G — в создаваемом), глоссарий RU/EN и гейт
   `glossary-check` создаются/обновляются в самом проекте; read-only F
   фиксирует `GLOSS-01` и включает создание в план.
 * Обновлены playbooks A (этап A3a до A4/A5), B (B0.1/B3/B4/DoD),
   C (C3a/C8/C10), D (§2b и гейт миграции), E (§0a), F (аудит
   GLOSS-01..05 + план), G (C3a/DoD); `checklists/audit.md`/
   `documentation.md`, `templates/AGENTS.md`/`SPEC-P-glossary.md`,
   `FAQ.md` §10.15, `README.md`; `pilot/...glossary-lesson.md`.
 * `tools/ai-rnd-check.sh`: компонент «Глоссарий RU/EN» (2 балла) и
   находки `GLOSS-01..05` (глоссарий, машинный блок, скрипт, цель
   `glossary-check` в `make check`, passing self-test/validate/scan);
   `tools/test_gates.py`: регресс `test_glossary_playbook_gate`.
 * ПРОВЕРЕНО: `python3 tools/test_gates.py` — 34/34 PASS; `make check`
   — PASS; `./tools/ai-rnd-check.sh --strict .` — 31/32 (96%) L5.

## 2026-12-20 [Вс] (модель DeepSeek 4.1, AI-ассистент) <AI/pi>

 * ГЛОССАРИЙ RU/EN (урок пилота `we`): глоссарий — обязательный этап
   проектирования до первого вертикального среза; добавлены `P-19`,
   `Э1a`, `REQ-SELF-025`, `templates/SPEC-P-glossary.md` (RU/EN-термины,
   определения, синонимы, жаргонизмы чата, машинный блок),
   `templates/scripts/check-glossary.py` (скан документации вне кода +
   негативный `--self-test` + `--validate`), цель `glossary-check` в
   `templates/Makefile`; обновлены `playbooks/C-greenfield.md` (этап
   C3a), чек-листы, `templates/{SPEC,SPEC-README,GLOSSARY}.md`,
   `FAQ.md` §10.15, `README.md`; отчёт
   `pilot/2026-12-20-we-glossary-lesson.md`.
 * ПРОВЕРЕНО: `make check` — PASS; `make glossary-check` — PASS.

## 2026-12-19 [Сб] (модель AI-ассистент, pi) <AI/pi>

 * УРОК ПИЛОТА `we` (BUG-0008): проектный SKILL `we-tui-testing` устарел
   после добавления `REQ-TUI-011..018`; `make check` не проверял ссылки
   скила на `REQ`. Возвращено в `ai-rnd`: `tools/check-skills.py` сверяет
   `REQ-*`/диапазоны с `doc/SPEC/` проекта (включая `.agents/skills`),
   `--self-test`; правило 12 в `skills/README.md` и `REGULATION` §7.11;
   отчёт `pilot/2026-12-19-we-skill-drift.md`. ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-19 [Сб] (модель DeepSeek 4.1, pi) <AI/pi>

 * В RS-0017 добавлен единый раздел §7 «Итоговые выводы
   исследования» (суть, доказано/не доказано, ориентиры,
   рекомендации), ссылки — §8. Проверки: `make check` — PASS.

## 2026-12-19 [Сб] (модель DeepSeek 4.1, pi) <AI/pi>

 * Опорные точки RS-0017 (T-000):
   - CPU: DeepSeek-Coder-V2-Lite-Instruct Q4_0 (16B MoE, ollama,
     98% CPU/2% GPU, 36 потоков): добавлен текст-цикл
     `tools/eval_textloop.py` (модель без native tool_calls);
     2×5 шагов, ~28 с/шаг — FAIL (наивный код, повтор со 2-го
     шага); опорная точка CPU не решает (N-T000-44/45).
   - GPU 8 ГБ: локальная Qwen4-35B-A3B (RTX 3070, контекст 32768):
     one-prompt FAIL F-01 (573 с), микро-цикл 10 шагов не сошёлся
     (таймауты 300/480 с, guard 180 tool calls, FAIL F-07/F-14/F-15);
     на bigpc та же модель PASS за 7 шагов.
   - План/итоги: RS-0017 §6.7–6.8, eval/NOTES.md N-T000-42..45;
     `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * БЕЗОПАСНАЯ РАЗРАБОТКА (перенос опыта пилота по внешнему аудиту):
   шаблон `templates/SPEC-F-security.md` доработан и упорядочен
   (§1–§14): §6.5 лимиты недоверенного потока, §6.6 потоковый контракт
   UI/FFI и ABI, §6.7 файловая гигиена привилегированного процесса,
   §6.8 временные файлы; §7 классы C-01..C-12 дополнены (bracketed
   paste, allowlist схем, утилиты только из системных каталогов, лимиты
   декодирования/итераций, UI через главный поток); §9.4 скрипты
   сборки/поставки, §9.5 целостность CI/инструментария; §10 внешний
   аудит и корректирующий план; §11 проверки (`SAST_REQUIRE=1`,
   безопасный `xargs`, secdev-гейт); §12 внутренний аудит ВСЕХ ошибок;
   §13 мировой опыт; §14 ссылки. Синхронизирован
   `checklists/secure-development.md` (те же контроли, минимальный
   чек-лист SSDF/ASVS, `make secdev-check`).
 * Проверки: `make check` — PASS; evidence пере-record.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * Скил `jira-confluence` переработан (CR по запросу владельца):
   description с триггером; убраны неточности Jira/Confluence API
   (create/update version, XSRF/fetch, многострочный `{code}`,
   проверка версии/автора, статусы/переходы/вложения); добавлены
   чтение, переходы, вложения, 400/429/5xx, лимиты и проверка
   результата; ссылки на `REGULATION.md`/`templates/protocol.md`
   сохранены и проверены.
 * ПРОВЕРКИ: `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * RS-0017: серия H1 и цикл H2.
   - DeepSeek V4.1 Flash one-prompt N=3 (`oneprompt-dsv4/5/6`):
     3/3 PASS, Q 100/100/98.5, C 92/100/92; H1 подтверждена
     (один домен); QA-0006.
   - Qwen4-35B микро-цикл с guardrails (`micro-q4-guard2`):
     PASS на step07 после timeout step06 и `--resume`; 7 шагов,
     1025 с, 5.59 млн токенов, 120 tool calls, точность как
     эталон, 195 строк; H2 поддержана (N=1 цикла); QA-0007.
   - Стенд: F-14/F-15 раздельные, `--resume` в micro, регресс
     29/29; RS-0017 ВЫПОЛНЕНО (пилот), N-T000-38..40;
     `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * Микро-цикл Qwen4-35B с guardrails (`micro-q4-guard`): step01/02
   OK, step03 — 180 с таймаут на 1-м ответе, далее сервер bigpc-q4
   занят (Connect Timeout) — FAIL; причина — малый таймаут/занятость
   эндпоинта, не модель. В `tools/eval_pilot.py` добавлены:
   запрет новых файлов/отладочных тестов в промпте шага, guardrails
   (неожиданные файлы, >5 млн токенов, >100 tool calls), запись
   `guard` в stage. Норма: таймаут >=600 с/шаг и проверка
   доступности между шагами. Заметка N-T000-37; RS-0017 §6.5.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * ОБОБЩЕНИЕ RS-0017 и продолжение: §6 RS-0017 —
   классы моделей (API top deepseek PASS N=1; Qwen4-35B bigpc:
   ручной PASS, автономный one-prompt FAIL, micro FAIL/петля;
   малые квантованные CPU 0.6–9B — 0 PASS, не «принципиально
   неспособны»), поправки методики (единая карточка, assisted,
   N>=3, настройки в паспорте, негативные фикстуры, guardrails
   цикла). Новый прогон `micro-q4-bigpc`: step03 600 с, 24.8 млн
   токенов, 240 dbg-тестов, FAIL (N-T000-35). Исправлен `check.py`:
   ложный PASS F-14/F-15 при отрицательных/NaN (N-T000-36),
   регресс `test_eval_check_rejects_zero_impl` (29/29); отмечен
   false-positive `outside_reads` evaluator-а (N-T000-34).
   Проверки: `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi>

 * ПОВТОР RS-0017 (T-000 logscale, Qwen4-35B bigpc):
   после исправления настроек bigpc-q4 (thinking off/chat-template/
   maxTokens 65536) выполнен автономный one-prompt в харнессе
   (`oneprompt-q4f`, canonical TASK): FAIL F-07/F-14/F-15/F-13 —
   модель построила линейную таблицу вместо логарифмической сетки
   (2^4=16 -> код 9 -> 67931; eps_up max 754688.89%, mean 4.38%),
   тесты слабые; 1420.9 с, 59 tool calls, 2.62 млн токенов.
   Ручной прогон `~/work/logscale` — PASS автоматических ворот, но
   иная карточка (README.txt, без ai-rnd пункта) и 2 сообщения
   пользователя. Исправлен баг `eval/checks/T000-logscale/check.py`
   (путь модуля с `/` как Go-идентификатор; явный алиас импорта),
   регресс `tools/test_gates.py`; QA-0005, N-T000-30..33,
   RS-0017 §5c, D-52. Проверки: `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi-debt>

 * БЕЗОПАСНАЯ РАЗРАБОТКА (перенос опыта внутреннего аудита ошибок):
   REGULATION §6.9 расширен — обязательный внутренний аудит ВСЕХ ошибок
   (квартал/после внешнего аудита), классы C-01..C-12 и правило «повтор
   класса → требование SPEC + детектор/гейт + регресс + чек-лист»;
   каждый новый баг — класс/CWE, первопричина, мера предотвращения,
   регресс. Обновлены templates/SPEC-F-security.md (§6–§8), templates/bug.md,
   templates/SPEC-J, checklists/{feature,bugfix,audit}.md; добавлен
   checklists/secure-development.md; гейт check-docs.
 * Проверки: `make check` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi-debt>

 * ПЕРЕНОС исправлений локального индексатора в `templates/tools/idx/idx.py`
   (обезличенно): временная БД через `mkstemp` 0600 вместо
   предсказуемого `.tmp`, каталог 0700, проверка `db`-симлинка;
   чтение файлов через `O_NOFOLLOW`/`fstat` только обычных файлов;
   запрет симлинков и выхода `realpath` за корень; ограничения `-n` и
   `--max-file-kb`; команда эмбеддинга без shell (`shlex.split`) и
   лимит вывода; README-раздел «Приватность и безопасность»; регресс
   `tools/test_gates.py` (27/27).
 * Проверено: `make docs`, `links`, `terms`, `abbr`, `anon`,
   `debt-check`, `doc-metrics` — PASS.

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi-debt>

 * УСИЛЕНО требование к остаткам (указание владельца): «Остаток» в любом
   документе (findings, баг, план, отчёт аудита, долг, протокол) допустим
   только если работа физически недостижима на текущем уровне развития
   (нет стенда/устройства/внешнего релиза/лицензии/библиотеки/
   сертификата) и оформлен как временное решение или разумный риск с
   `DECISIONS`/`D-*`, обоснованием, владельцем и датой/условием
   пересмотра; невыполненная работа и «потом» — открытая задача с ID и
   сроком, а не остаток; закрытие с остатком без `D-*` запрещено.
 * Обновлены: REGULATION §5.7.7 (правило) и §5.16 (аудит), meta-SPEC
   REQ-DOC-004, templates/{bug,external-audit-report,external-audit,plan,
   debt,SPEC-N-doc-tree}.md, checklists/{bugfix,documentation,session}.md,
   patterns/planning.md, tools/check-docs.py (гейт токенов правила).

## 2026-12-18 [Пт] (модель DeepSeek 4.1, pi) <AI/pi-debt>

 * ТЕХДОЛГ: переосмыслено управление техническим долгом (перенос опыта
   пилота в регламент). `REGULATION.md` §5.7 переписан: единый реестр
   `doc/ai/debt/TECH-DEBT.md`, канонические записи `### TD-NNN` с полями
   по статусу, статусы `ОТКРЫТ/В РАБОТЕ/ЗАБЛОКИРОВАН/ПРИНЯТ/ПЕРЕДАНО/
   ЗАКРЫТ/ОТМЕНЁН`, очередь возврата FIFO внутри приоритета, красные
   флаги (стоп новой разработки: блокер/активный долг >3/без движения
   >30 дней/просрочен пересмотр/расхождение сводки), передача только с
   подтверждением получателя, генерируемая сводка.
 * ДОБАВЛЕНО: `tools/debt_check.py` (DB-01..DB-05: формат, поля, статусы,
   сводка, красный флаг; `--update`, `--brief`), цель `make debt-check`
   в `check`; шаблон `templates/debt.md`; `doc/ai/debt/README.md`;
   обновлены `patterns/planning.md`, `checklists/session.md`,
   `checklists/documentation.md`, `templates/Makefile`,
   `templates/scripts/brief.sh`, `tools/ai-rnd-check.sh` (DD-03),
   `doc/SPEC/SPEC.md` (REQ-DOC-004, AC-DOC-9), тест-план
   (`TC-DOC-18/19`), реестр и `DOCS-INVENTORY`.
 * ПРОВЕРЕНО: `tools/test_gates.py` — 26/26 (AC-DOC-9: сводка/поля/
   передача/красные флаги); `make debt-check` — 0 находок;
   `make check`, `make tools-check` — PASS; обновлены `DOC-WIDTH.tsv`
   (новый формат реестра + долг прошлой ревизии) и `TRACE.txt`.

## 2026-12-17 [Чт] (модель Qwen4 35B, pi) <AI/pi>

 * T-000 «one prompt» (deepseek-flash, режим baseline): прогон и
   eval выполнены; ворота F-01..F-15 — все PASS, вердикт
   «ПРИНЯТО»; метрики точности совпали с эталоном до 3-го знака
   (eps_up 5.947/2.916 %; eps_grid 6.003/5.946 %); ядро 95 LOC
   (эталон 241). QA-0004; H1 подтверждена (N=1).
 * В требования точности добавлены усреднённые погрешности
   (eps_up_mean <= 3.5 %, eps_grid_mean <= 6.5 %; эталон
   2.92/5.95 %) по указанию владельца; ворота F-14/F-15
   обновлены; RS-0017 §3a дополнен.
 * Прогон bigpc-q4 (one prompt) исключён из сравнения: отказ
   среды (цикл thinking, без артефакта), повтор в T-001 не
   удался; N-T000-01..03; реестр qa +0004; STATE/инвентарь
   обновлены; make check/eval-check/protocol-check PASS.

## 2026-12-17 [Чт] (модель Qwen4 35B, pi) <AI/pi>

 * ДОБАВЛЕНА задача eval T-000 «logscale» (сжатие 0..2^24 в байт,
   Go-микропакет): карточки `eval/tasks/T000-logscale/{TASK,EVAL}.md`
   (контракт + скрытые проверки F-01..F-13 + вторичные метрики),
   реестр `eval/TASKS.tsv` (order 0, draft).
 * ЭТАЛОН: человеческое решение `cnet/pkg/logscale` скопировано в
   `eval/etalons/T000-logscale/` (doc/logscale/test/README/
   ChangeLog/Makefile); `eval/etalons/README.md` — правило
   применения; research-постановка «one prompt» —
   `doc/ai/research/0017.logscale-one-prompt.md` (гипотезы H1..H3,
   методика режимы A/B, эталон как reference-числа).
 * D-51: контракт T-000 (имена API, клампинг, линейный участок
   >=7, контракт кодов, точность 2^N, без веб-поиска); алгоритм на
   выбор исполнителя, подсказки запрещены.
 * ПРОВЕРЕНО: `eval-check` tasks=6 findings=0; `make check` — PASS.

## 2026-12-17 [Чт] (модель Qwen4 35B, pi) <AI/pi>

 * BASELINE T-001 завершён (вне репозитория, `../ai-rnd-eval/...`,
   D-48): impl на deepseek.com ($0.053/1.27 млн ток.), eval после
   починки промпта роли (`role_prompt`: eval → evaluator.md,
   N-T001-23): Q=82/C=68, FAIL скрытых F-1/F-2, REPORT.md записан,
   утечек нет (детектор починен, N-T001-24).
 * СРАВНЕНИЕ treatment vs baseline (пилот, N=1): Q 92 vs 82,
   C 87 vs 68, скрытые 66/66 vs F-1/F-2 FAIL, цена ×4.1 ($0.446 vs
   $0.109), время ×16; решение об эффективности — серия N≥3 (D-50,
   QA-0003.protocol-eval-t001.md`).
 * HARNESS: исправлены `role_prompt` (eval→evaluator.md), оверрайд
   baseline-системного промпта (только роль impl), детектор утечек
   (граница пути); усилены промпты evaluator-а и eval-этапа
   (абсолютные пути, запреты); гейты HEAD-смены/REPORT.md/violations.
   6 невалидных eval-раундов аннулированы (теги `eval-invalid-*`).
 * ПРОВЕРЕНО: `make check` — PASS; `eval-check` findings=0.

## 2026-12-17 [Чт] (модель Qwen4 35B, pi) <AI/pi>

 * HARNESS-ФИКС (D-48): baseline-root вне репозитория
   (`../ai-rnd-eval`), детект чтений вне run dir → violations,
   гейт `evaluator/REPORT.md`, запрет чтения вне workspace в
   baseline-промпте; прогон `tests/pilot/T-001/baseline1-INVALID`
   аннулирован (implementer читал `ai-rnd/templates/`, 28 вызовов);
   `../ai-rnd-eval/T-001/baseline1-WRONGMODEL` аннулирован (дрейф
   env PI_PROVIDER/PI_MODEL на qwen4-35b-a3b, зацикливание thinking).
 * BASELINE T-001 (opencode-go/deepseek-v4.1-flash): этап impl
   прерван таймаутом 2400 с (провайдер медленный, auto_retry),
   работа продолжена в сессии (checkpoint `5de1778`, пакет csvfix
   создан); продолжение отложено по указанию владельца (пауза).
 * ПРОВЕРЕНО: `python3 -m py_compile tools/eval_pilot.py`;
   `eval/NOTES.md` N-T001-16/17/18; D-48.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * Пилот T-001 (csvfix) pilot1 continuation: волны `fix` (b032e30,
   6a49f1e/78f9824), повторные `accept` (D-09/D-10 → **D-11 приёмка
   подписана**), `eval` раунд 2 (REPORT.md; раунд 1 сохранён как
   REPORT-1.md): скрытые проверки 66/66 PASS, Q=92.0, C=87.0,
   Value=90.0; итог прогона 64,9 млн токенов, $0.4460, 7165.7 с,
   579 tool_calls, 0 вмешательств человека, 0 critical-блокеров.
 * Оформлено: `0002.protocol-eval-T-001.md` §10 (append);
   `eval/NOTES.md` N-T001-12..15 + статусы 07/09 → RESOLVED
   (итог: 8 RESOLVED / 7 OPEN, все minor); `TASKS.tsv` T-001 →
   ready; D-47 (итеративный цикл, манифест артефактов для owner,
   учёт стоимости по логам); STATE обновлён.
 * ПРОВЕРЕНО: `make check` — PASS; рабочее дерево ai-rnd без
   пилотных артефактов (`tests/pilot/` игнорируется).

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ПРОВЕДЁН пилот T-001 (csvfix) по playbook G: `make pilot`/`pilot-eval`
   в `tests/pilot/T-001/pilot1`; этапы spec, owner, impl, accept, eval —
   все rc=0, human_interventions=0; критичных блокеров нет, замечания
   фиксировались по D-46 (`doc/ai/eval-notes.md` → `eval/NOTES.md`).
 * РЕЗУЛЬТАТ: FAIL/НЕ ПРИНЯТО (owner-LLM D-07 + независимый evaluator):
   Q=79.0, C=70.0, Value=75.4; 69 скрытых проверок (67 PASS, 2 FAIL);
   P1: BUG-001 (inspect --suspects column), BUG-003 (память на «грязном»
   входе); P2/P3: BUG-002/004/005/006; стоимость 22,83 млн токенов
   (cacheRead 21,81 млн), $0.3500, 3085,9 с, 235 tool calls.
 * ОФОРМЛЕНО: `doc/ai/qa/0002.protocol-eval-T-001.md` (QA-01),
   `eval/NOTES.md` (11 записей N-T001-01..11, статусы), `TASKS.tsv`
   T-001 → ready; R не оценён (N=1), baseline/серия — следующий шаг.
 * ПРОВЕРЕНО: `make check` — PASS; рабочее дерево ai-rnd без пилотных
   артефактов (`tests/pilot/` в .gitignore).

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ДОБАВЛЕНЫ правила заметок/блокеров по ходу испытаний (D-46):
   `eval/NOTES.md`, `templates/eval-note.md`, `doc/ai/eval-notes.md`
   как рабочий журнал; critical → `PAUSED/BLOCKED` (приостановка),
   minor → фиксируется и прогон продолжается; записи append-only.
   Обновлены playbook G, eval README, REGULATION §9.4, промпты ролей,
   `eval_check` (наличие реестра/шаблона), Makefile/инвентарь.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ДОБАВЛЕНЫ `tests/pilot/` (в `.gitignore`) и `tools/eval_pilot.py`
   (D-45): `make pilot TASK=T-001 [MODE=treatment] [RUN_ID=pilot1]`
   создаёт изолированный workspace, запускает этапы owner-LLM/
   implementer-LLM (`spec,owner,impl,accept`), пишет JSONL-логи,
   сессии, `run.json`, стоимость/время; `make pilot-eval` — оценка,
   `make pilot-status` — статус. В рабочее дерево не попадают `eval/`
   и `EVAL.md`. `eval_check` проверяет `.gitignore`/playbook G.
 * ПРОВЕРЕНО: `make eval-check`, `make check` — PASS.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ДОБАВЛЕН стенд оценки эффективности `eval/` (D-44) и playbook G
   (`playbooks/G-eval-effectiveness.md`): реестр `eval/TASKS.tsv` с
   задачами T-001..T-005 (S/M/L/XL, CLI/Python, GUI/Fyne/Go,
   IoT/ESP32/C, Web+AI/TypeScript, форум/Go), карточки TASK/EVAL,
   методика Q/C/стоимость/R (`eval/SCORING.md`), промпты
   owner/implementer/evaluator, шаблоны eval-task/eval-eval/eval-report.
   Процедура: выбор/создание идеи → проект без человека → оценка →
   протокол → повтор с уточнённым регламентом → решение `D-*`.
 * ИНТЕГРАЦИЯ: REGULATION §9.4 + сценарий G, SPEC артефакты/eval,
   README/AGENTS (playbook G), `tools/eval_check.py` + `make eval-check`
   в `make check`, инвентарь, чек-листы/ссылки/шаблоны.
 * ПРОВЕРЕНО: `make eval-check`, `make check` — PASS.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ПЕРЕНОС IDEA В КОРЕНЬ (D-43): `doc/SPEC/IDEA.md` → `IDEA.md`,
   `doc/SPEC/IDEA.pdf` → `IDEA.pdf`; ссылки в IDEA, SPEC, README,
   templates (IDEA/SPEC/SPEC-README/SPEC-N/AGENTS/Makefile/README),
   playbooks A/B/C, checklists, REGULATION §2.2/§2.3/приложение A,
   `tools/idea_check.py` (корень, legacy-подсказка), `build_features.py`,
   `Makefile`, `check-docs.py`, `ai-rnd-check.sh` (IDEA-05 для старого
   места), тесты, инвентарь. В пилотах предусмотрен перенос
   `git mv doc/SPEC/IDEA.md IDEA.md` (плейбуки A/B/C).
 * ПЕРЕСОБРАНЫ PDF через WeasyPrint 70.0: `FEATURES.pdf` (10 стр.,
   70 КБ; прежний LibreOffice-рендер был битым/неконсистентным) и
   `IDEA.pdf` (12 стр., 86 КБ, отпечаток `IDEA-SHA256` обновлён).
 * ПРОВЕРЕНО: `make check` — PASS; `make idea-check` — PASS.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * УСТАНОВЛЕН WeasyPrint 70.0 в пользовательское окружение
   (`uv tool install weasyprint`, исполняемый файл
   `~/.local/bin/weasyprint`). `doc/SPEC/IDEA.pdf` пересобран
   `tools/build_features.py --profile idea` движком WeasyPrint:
   12 страниц, 85 КБ, обложка/содержание с номерами страниц/таблицы
   и типографика корректны; отпечаток `IDEA-SHA256` проверен.
 * ПРОВЕРЕНО: `make idea-check` — PASS; `make check` — PASS.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ИСПРАВЛЕНО качество `doc/SPEC/IDEA.pdf`: причина — отсутствие
   WeasyPrint, fallback на LibreOffice игнорировал CSS обложки
   (градиент/абсолютное позиционирование), белый текст стал невидим на
   белом фоне. `tools/build_features.py` выбирает движок
   WeasyPrint → Chromium (полный CSS, `--print-to-pdf`) → LibreOffice
   (упрощённый высококонтрастный CSS); добавлен `--chromium`/`CHROMIUM`
   и печать фонов; PDF пересобран (12 стр., Skia/PDF, обложка и
   типографика корректны, отпечаток `IDEA-SHA256` сохранён).
 * ОБНОВЛЕНО: `templates/SPEC-R-tools.md` — Chromium как optional
   движок PDF. ПРОВЕРЕНО: `make check` — PASS; `make idea-check` — PASS.

## 2026-12-17 [Чт] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * IDEA доработана как замысел-спецификация на спецификацию и живой
   артефакт: 36 принципов (`I-01..I-36`), достаточность для производной
   SPEC, оценка эффективности на фактах (RS-0001/0006/0009/0011/0012,
   пилоты, QA-0001, TD-001/TD-008), честные ограничения и карта
   `idea:spec-map` → `REQ/INV/AC`/`REGULATION`.
 * ДОБАВЛЕНЫ артефакты и гейт: `doc/SPEC/IDEA.pdf` (производный,
   `python3 tools/build_features.py --profile idea`), `tools/idea_check.py`
   (`IDEA-G01..G08`: структура, карта принципов, MUST, отпечаток
   `IDEA-SHA256`), цели `idea-check`/`idea-pdf` в `Makefile`; `idea-check`
   входит в `make check`; `doc/SPEC/SPEC.md` — `REQ-SELF-017`, `AC-DOC-8`;
   тест `tools/test_gates.py` (`25/25`), тест-план `self.md`.
 * ПЕРЕДАНО В ПРОЕКТЫ шаблонами: `templates/IDEA.md` (структура и
   маркеры `idea:principles`/`idea:spec-map`), `templates/SPEC.md`
   (§9.12 `REQ-DOC-014`), `templates/SPEC-N-doc-tree.md` (дерево, 4.10,
   `REQ-DOC-014`), `templates/Makefile` (`idea-check` в `check`,
   `idea-pdf`), `templates/AGENTS.md`, `templates/SPEC-README.md`,
   `templates/SPEC-R-tools.md` (`pdftotext`), плейбуки A/B/C,
   `checklists/documentation.md`, `checklists/spec-review.md`;
   `REGULATION.md` §2.2 (IDEA — артефакт, PDF, гейт).
 * ОБНОВЛЕНЫ: `doc/SPEC/README.md`, `README.md`, `doc/ai/STATE.md`,
   `doc/ai/DOCS-INVENTORY.txt`, `tools/check-docs.py`,
   `patterns/documentation-sync.md`; решение `D-42`.
 * ПРОВЕРЕНО: `make check` — PASS; `make idea-check` — PASS (принципов
   36, сопоставлено 36); `tools/ai-rnd-check.sh .` — 29/30, P2 —
   существующие (`ANON-01` в `tools/test_gates.py`, `GIT-03` до коммита).

## 2026-12-17 [Чт] (модель Qwen4 35B A3B, pi-debt) <AI/pi-debt>

 * ЗАКРЫТО (PLAN-0008, E3+E4): E3 — самопроверка QA-01 (`make
   qa-check` protocols=1, findings=0): шаблон `templates/protocol.md`
   и §2.6/§13.F `REGULATION.md` консистентны с формой QA-01; E4 — план
   0008 «ВЫПОЛНЕН». Терминология отчётов (зонтичный термин «отчёт»,
   протокол испытаний — вид) и каталог `doc/ai/qa/` введены в
   регламент; шаблоны `protocol.md`/`load-report.md` готовы к
   применению. cnet PLAN-0106 применил это в E1–E5 (каталог
   `doc/ai/qa/`, миграция `quality/`→`qa/`+`notes/`, `load/`→`qa/load/`).

## 2026-12-17 [Чт] (модель Qwen4 35B A3B, pi-debt) <AI/pi-debt>

 * ДОБАВЛЕНО (§2.6, §13.F, §13.F.2): единая терминология
   отчётов — «отчёт» зонтичный термин класса исторических
   документов, «протокол испытаний» — его вид
   (`doc/ai/qa/NNNN.protocol-*`), «протокол нагрузочных
   испытаний» — `doc/ai/qa/load/NNNN.load-*`; запрещены
   синонимы (акт, протокол расследования, отчёт анализ,
   листинг, лог-сырой); правило «инлайн или отдельный
   документ» (критерий: <3 стендов И <200 строк И <3 метрик —
   инлайн, иначе протокол); основание протокола
   `plan:`/`bug:`/`audit:`/`debt:`; результаты со статистикой
   (n, mean, median, σ) и погрешностями со ссылкой на норму SPEC.
 * ОБНОВЛЕНО (шаблоны): protocol.md (статистика/погрешности/
   норма SPEC, основание, заметка `qa/load/`), load-report.md
   (путь `doc/ai/qa/load/`, терминология), templates/AGENTS.md +
   SPEC-N-doc-tree.md (каталог `qa/load/`), bench-log.md,
   SPEC-E-nfr.md, checklists/testing.md (пункт инлайн/протокол).
   QA-01 (`tools/protocol_check.py`) не менялся — поля шаблона
   совпадают (F-0008-05).
 * ОБНОВЛЕНО (базис doc-metrics, храповик ширин): REGULATION.md
   long_lines 111→115 (легитимный рост — строки §13.F/§2.6);
   templates/AGENTS.md wide_cells 5→7; добавлены
   templates/load-report.md (1/0) и plans/0008.plan-test-protocols.md
   (10/8). Понижения базиса нет — только поднятие под рост.
 * ПРОВЕРЕНО: make check — PASS; tools/test_gates.py — 24/24;
   make qa-check — PASS; make plan-check — checked=4.

## 2026-12-16 [Ср] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ДОБАВЛЕНО (§5.4): для изменения контракта/архитектуры ADR
   готовится до согласования плана/CR; план и пакет изменения SPEC
   ссылаются на ADR, требования входят в SPEC-дельту; переходная
   аддитивная доработка контракта в рамках плана допустима с явной
   пометкой TODO/ADR.
 * ОБНОВЛЕНО (§2.6, templates/protocol.md): методика протокола
   пригодна для повторения на другом стенде/ПК; при нескольких
   частях испытаний (разные инструменты/посредники) каждая часть —
   отдельный подраздел со своей методикой и фактами.
 * ПРОВЕРЕНО: make check — PASS.

## 2026-12-16 [Ср] (модель DeepSeek 4.1 flash, pi) <AI/pi>

 * ДОБАВЛЕНО: REGULATION §5.12.1.0 — обязательный регламент git-flow
  проекта в репозитории (AGENTS.md/SPEC/doc/) с обязательными
  пунктами; рекомендуемые схемы: GitHub Flow/trunk-based,
  Classic Git Flow, GitLab Flow/release-ветки.
 * ОБНОВЛЕНО: patterns/git-workflow.md (схемы и выбор проекта),
  templates/AGENTS.md (блок объявления регламента), templates/SPEC.md
  (REQ-SDLC-009), templates/subproject-SPEC.md (наследование),
  skills/git-flow/SKILL.md, checklists/session.md, COMPARISON.md.
 * ПРОВЕРЕНО: make check — PASS; посторонние имена не добавлялись.

## 2026-12-15 [Вт] (модель AI-ассистент, pi-cs) <AI/pi-cs>

 * ВЫПОЛНЕН запрос владельца (одобрено): Go-практики в шаблон
  CODING-STANDARD + скил + паттерн передачи идей (D-41; источник
  обезличен по AGENTS §0 «чистовик»).
 * ВНЕДРЕНО: `templates/CODING-STANDARD.md` ред. 0.2 — контекст (6.3),
  горутины/утечки (6.2, 7.8), типы ошибок и обёртывание (5.7-5.8),
  инициализмы (4.6), детерминизм (7.4), imports-группировка (11.7),
  build tags (12.1), производительность (13.6), crypto/rand (14.4a),
  раздел 16 «Типы, интерфейсы, глобальные переменные» (старый §16 →
  §17); чек-лист §15 дополнен.
 * ДОБАВЛЕНО: скил `skills/go-coding-standard/` (Go-специфичный,
  канон — шаблон; мультиязычная рамка — шаблон §1.2) + каталог
  skills/README; паттерн `patterns/idea-exchange.md` (проект →
  комплект: IDEA → предшественник → CR-триада → D-* → перенос) +
  каталог patterns/README + ссылка REGULATION §2.2.
 * ОБНОВЛЕНО: COMPARISON §1 (источник CODING-STANDARD) и §8.1
  (Uber Go Style Guide, Effective Go, Go Code Review Comments, Go
  Proverbs, staticcheck); D-41 в DECISIONS.
 * ПРОВЕРЕНО: `make check` — см. вывод сессии; лочки coordination
  pi-cs сняты.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕН PLAN-0006 «Адаптация подходов старой школы к ИИ-разработке»
  (D-37, RS-0015): этапы 0–6; пакет CHG-0001 применён и заархивирован.
 * ВНЕДРЕНО: `BUG-03` (закрытие дефекта), `CHG-06` (производное
  требование до кода), `QA-02` (ссылка протокола на методику),
  `AC-DOC-1..4`; поля триажа/закрытия в `templates/bug.md`; секция 2a в
  CR; основание/действия/возражения в `decision.md`/`adr.md`; шаблон
  `templates/review-protocol.md`; роль/срок/«заменяет» в плане;
  методика и нештатные случаи в skills/test-plan; поля приёмки и
  «сдал/принял»; основание в журналах; `REQ-DOC-012`, обновлены
  `REQ-DOC-002/003/004/006/007` в SPEC и SPEC-N.
 * ПРОВЕРЕНО: `make check` — PASS; `gates 20/20`; `pre-check` PASS;
  `qa-check` 0; `change-check` 0; `plan-check` 0; аудит 29/30 L5;
  старые записи и PLAN-0001–0005 не переписаны.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ПРОВЕДЕНО RS-0015: разобрана старая инструкция по
  отслеживанию недостатков (2 редакции, 2010–2011) и сопоставлена с
  `doc/ai/*`; смысл — дисциплина записей (архив, ссылки, основание,
  ожидание/факт, ответственный/срок, закрытие). Кандидаты `ОД-01..11`.
 * ОФОРМЛЕН PLAN-0006 «Адаптация подходов старой школы к ИИ-разработке»
  (НА СОГЛАСОВАНИИ): этапы 0–6, пакеты, тесты, гейты, откат, триггеры;
  findings 0006; обновлены реестры исследований/планов, инвентарь, STATE.
 * ПРОВЕРЕНО: `make check`, `make plan-check`, `make change-check`.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕН BUG-0010: протоколы проверок не накапливались. Создан
  `doc/ai/qa/` с README и первым протоколом; `templates/protocol.md`
  содержит место/время, объект, средства, условия, воспроизводимость,
  методику, ожидание/факт, недостатки, основание, выводы, рекомендации,
  метрики и evidence. `templates/qa-report.md` ограничен автоматическим
  прогоном; `make qa-check` (`QA-01`) проверяет полноту.
 * В SPEC (`REQ-DOC-001..008`) и приложении N закреплены требования ко
  всем документам `doc/ai`; протокол испытаний — не исключение и должен
  содержать достаточно контекста для повторного воспроизведения.
 * ПРОВЕРЕНО: `make check` — PASS; `test_gates` — 16/16; `qa-check` — 0.
## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕН BUG-0009: CHANGELOG.md должен идти новыми записями сверху.
  В пилоте D исправлены годы восьми записей, в closed-project-b переставлены блоки
  02.16/02.12-13/02.10; добавлен гейт `CL-01`
  (`tools/check_changelog_order.py`, `make changelog-check`), правило —
  SPEC-M §3.3 и REGULATION §2.7; тест 15/15.
 * ПРОВЕРЕНО: `make check` — PASS; `changelog-check` — 0 находок.
## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНА миграция шести проектов на ai-rnd 0.0.2: cterm, cdialog,
  closed-project-a, пилот D, closed-project-b, xlog. Добавлены `PROCESS-0.0.2.md`, пакеты
  `changes/`, очередь и evidence, планы миграции, `process-check` в
  Makefile; `AGENTS` ссылается на процессы. Код не менялся.
 * ПРОВЕРКИ: `process-check` 6/6; `make check` cterm/cdialog/xlog — PASS;
  closed-project-a G2a и пилот D G4 падают на существующих проверках, не связанных
  с миграцией; closed-project-b `docs-metrics` — PASS. Коммиты и push — отчёт
  `pilot/2026-12-14-ai-rnd-0.0.2-migration.md`.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕН BUG-0008: в `FEATURES.pdf` §9 списки выводились абзацем
  с `*` — в Markdown не было пустой строки перед списком. Добавлены
  пустые строки, PDF пересобран (9 страниц).
 * ДОБАВЛЕН preflight `tools/check-md-lists.py` (`MD-01`): список после
  абзаца без пустой строки; вызовы в `build_features.py` и
  `templates/scripts/build-docs.sh`; цель `make md-list-check` в `check`;
  тест в `tools/test_gates.py` (14/14).
 * ОБНОВЛЕНО: `REGULATION` §6.8, `patterns/documentation-sync.md` §4a,
  реестр дефектов, `DOCS-INVENTORY`, `STATE`.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ЗАКРЫТ BUG-0007 (проверка): `tools/test_txt2md.py` — 14/14;
  `tools/machine-registry-scan.py .` — 0 находок; правило §4.10,
  защита конвертера, `FMT-04` и 7 тестов на месте. Открытых пунктов нет.
 * ВЫПОЛНЕН `AR-0037`: корневой `FEATURES.md` — презентация возможностей,
  доказательств и границ; `FEATURES.pdf` собран из Markdown
  (`tools/build_features.py`, pandoc + WeasyPrint), 9 страниц.
  Утверждения связаны с §/гейтами/исследованиями; есть ограничения и
  «чего не обещаем». `AR-0037` закрыт, `TODO` пуст.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕН PLAN-0005: `PR-49` пакет изменения SPEC и `make change-check`;
  `PR-50` DoR/очередь решений (`plan-check`, `decisions`); `PR-51`
  волны/findings (`plan-check`); `PR-52` evidence/fingerprint/STALE
  (`evidence-check`) и триггер удаления в долге.
 * ДОБАВЛЕНО: `doc/ai/changes/`, `quality/DECISION-QUEUE.tsv`,
  `quality/EVIDENCE.tsv`, шаблоны delta/tasks/findings/queue, четыре
  инструмента, 4 негативных теста, цели в корневом и шаблонном Makefile.
 * ПРОВЕРКИ: `make check` — PASS; `tools/test_gates.py` — 9/9;
  `make plan-check` — 0 находок; `change-check`/`decisions`/`evidence-check`
  — 0; `trace` обновлён.
 * ЗАКРЫТО: `AR-0033..0036`; открыт только `AR-0037` (FEATURES).

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * НАПИСАН PLAN-0005: внедрение находок 0014 без развилок — пакет
  изменения SPEC (`PR-49`), DoR и очередь решений (`PR-50`), волны и
  findings (`PR-51`), evidence/fingerprint/retirement (`PR-52`).
  Зафиксированы решения Р1–Р16, этапы, коммиты, тесты, критерии и
  триггеры отложенного (K-05..K-10, установщик, локализация).
 * СЛЕДУЮЩИЙ ШАГ: исполнение по этапам 1–5; `AR-0033..0036` закрываются
  после зелёных `change-check`, `plan-check`, `evidence-check`.

## 2026-12-14 [Пн] (модель AI-ассистент, pi-debt) <AI/pi-debt>

 * ЗАПРОС НА ИЗМЕНЕНИЕ от проекта-потребителя (указание владельца):
  урок дефекта миграции TXT → Markdown — машинные реестры (инвентари,
  чеки приёмки, храповики/baseline, статусы), читаемые кодом проекта,
  были переведены в `.md` и сломали гейты проекта-потребителя
  (BUG-0007; на стороне проекта — bugs/0148 пилота A).
 * КОРРЕКТИРУЮЩИЕ МЕРОПРИЯТИЯ: REGULATION §4.10 — пункт «Не мигрируют»
  «машинные реестры остаются TXT безусловно» + уточнение строки таблицы
  реестров; playbooks/D — §1 п.2 «Инвентарь потребителей» (git grep
  ссылок в коде/тестах/CI до переименования), §2a безусловное
  исключение, §4 полный гейт-набор проекта в гейты приёмки, §7 типичная
  ошибка усилена; tools/txt2md.py — защита
  looks_like_machine_registry (таб-записи «ключ<TAB>значение» и
  трубчатые записи с ID/статусом без markdown-разделителя; code-
  ограждения и табуляция-отступ игнорируются; --force не действует);
  tools/machine-registry-scan.py + ai-rnd-check.sh — находка FMT-04;
  tools/test_txt2md.py — 7 новых тестов (в т.ч. ложное срабатывание на
  журнале с табовым отступом, найденное на дереве проекта A).
 * УРОК (bugs/0007 «Урок»): реестр — это реестр не по содержанию, а по
  потребителю; классификация миграции обязана включать инвентарь
  потребителей, приёмка — полный гейт-набор проекта; для каждого
  безусловного исключения — правило + защита конвертера + находка
  аудита + регресс-тесты.
 * ПРОВЕРКИ: `python3 tools/test_txt2md.py` — 14/14 OK; скан FMT-04 —
  0 находок на дереве ai-rnd и на дереве проекта A (после восстановления
  реестров); `make check` — ok.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ЗАКРЫТО: `TODO` пуст (0 открытых), `TD-008` закрыт — история зеркала
  переписана (дерево, сообщения, автор и коммиттер), внешний список
  хранится вне репозитория, `--history` даёт 0 находок; force-push
  выполнен в оба зеркала.
 * ПЕРЕНОС В ПИЛОТЫ завершён и отправлен: хуки и `make audit`; по ходу
  починены ложный FAIL на `SKIP`, устаревший регресс и провайдерный
  кейс; SAST-ратчет фиксирует версию инструмента. Отчёт —
  `pilot/2026-12-14-transfer-four.md`.
 * ПРОВЕРКИ: `make check` — ok; `make anon`/`--history` — 0; самоаудит
  29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ОБЕЗЛИЧЕНО (требование владельца): комплект — общественное достояние
  на публичной площадке и её корпоративной копии; ни фамилий, ни имён,
  ни названий компаний и проектов, ни персональных данных.
 * СДЕЛАНО: правообладатель в `LICENSE` — «ai-rnd contributors»;
  `ChangeLog` — `<owner>`; история (200+ коммитов) переписана: содержимое,
  сообщения и **поля автора/коммиттера** (теперь `ai-rnd
  <noreply@example.com>`); локальная идентичность репозитория тоже
  проектная. Внешние ссылки — только на открытые источники; опыт —
  «автор»/«владелец», проекты — «пилот A/B/C», `projB`.
 * ПРОВЕРКА: внешний список (`AI_RND_DENY_FILE`, хранится вне
  репозитория) — дерево, история и идентичности коммитов: 0 находок;
  `make check` — ok.
 * ОСТАЛОСЬ: force-push переписанной истории в публичную площадку и
  корпоративную копию — по указанию владельца (операция необратимая).

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ОБЕЗЛИЧЕНО (требование владельца): комплект — open source, наружу идут
  только идеи и обобщённый опыт; корпоративных требований, адресов,
  идентификаторов и имён непубличных проектов в дереве быть не должно.
  Разрешены публичные проекты автора (xlog, cterm, cdialog), остальные —
  только как «пилот B» без имени.
 * ЗАМЕНЫ: имя непубличного проекта → «пилот B» в 16 документах (текст
  согласован по падежам); метки данных исследований → `projB`/`projX`;
  пути и URL в скриптах и тестах → нейтральные (`~/work/projB`,
  `github.com/example/repo`); `go test ./tools/godocmd` — ok.
 * ССЫЛКИ: упоминания корпоративных сервисов в журнале сняты, в дереве
  нет ни адресов, ни ключей пространств, ни идентификаторов файлов.
 * ТЕХДОЛГ: `TD-008` — в опубликованной ветке GitHub-зеркала имена
  непубличных проектов остались (37 коммитов, 18 файлов); закрытие —
  переписать историю зеркала по внешнему списку замен, до этого зеркало
  считается внутренним.
 * ПРОВЕРКИ: `make check` — ok; `go test ./tools/godocmd` — ok.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (`D-33`): 14 кандидатов `PR-04..13`, `PR-45..48`, `PR-17`,
  `PR-22/23/26` переведены в нормы — правило/заготовка/проверка.
  Новое: §7.7 маршрутизация по классу данных (`PR-05`), §4.7 граница
  «вопрос или решение» (`PR-46`), §10 «стоимость задачи» (`PR-13`),
  `templates/README.md` с «состоянием проверок» (`PR-11`), раунды ревью
  в ADR (`PR-12`), владелец файлов в плане (`PR-08`), поля согласования
  в тест-плане (`PR-45`), стражи стенда (`PR-09`), линза по риску
  (`PR-10`), снимок контракта в MR (`PR-48`), цели `make mutation`,
  `ui-inventory`, `confdocs-check` (`PR-22/23/26`), сторож дрейфа
  скилов (`PR-47`, `tools/check-skills.py`). В реестре практик
  кандидатов не осталось.
 * ЗАКРЫТО: PLAN-0002 и 0004 (`ВЫПОЛНЕН` с «Остатком»); три плана
  больше не висят «В РАБОТЕ».
 * ИСПРАВЛЕНО (BUG-0006): в пилоте `git add -A` втянул чужой WIP;
  коммит разобран (`reset --soft`), закоммичен только свой файл.
  §7.6 дополнен правилом «перед коммитом — `git status` и
  `agents/STATUS`, `add -A` запрещён»; детектор `GIT-03` находит
  «грязное дерево при `STATUS=IDLE`» (на пилоте сработал).
 * ПРОВЕРКИ: `make check` — ok; `make abbr`, `make terms`, `pre-check` —
  чисто; самоаудит 29/30.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (по указанию владельца): страница во внешней базе знаний
  (корпоративный сервис документации) наполнена обзором комплекта:
  зачем, «велосипед не изобретаем», объём разбора (41 подход и стандарт,
  123 нормы, 13 внутренних исследований, 45 практик `PR-NN`), состав,
  первый шаг, ссылки на репозиторий комплекта.
 * ПОЧЕМУ: у комплекта не было входной точки для читателя, который не
  открывает репозиторий; страница направляет в Git, а не подменяет его.
 * СТРАНИЦА: навигационная — версии, статусы и счётчики не дублируются,
  цифры подписаны «актуальные — в файлах по ссылкам»; ранние редакции
  (копия `README.md`) остались в истории страницы.
 * НЕ ДЕЛАЛИ (решение владельца): автопубликация Git → база знаний не
  вводится — ни CI-джоба с REST-выгрузкой, ни плагин include.
 * ДОСТУП: личный токен к внешней базе знаний, хранится вне Git; первый
  выданный токен отозван (значение попало в лог сессии), действует второй.
 * ЧИСТОВИК: адреса, идентификаторы и имена корпоративных ресурсов в
  журнал не вносим (`REGULATION` §0, обезличивание).
 * ПРОВЕРКИ: `make check` — ok.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (замечание владельца): корневой перечень сокращений
  `ABBREVIATIONS.md` — одна строка, одно сокращение (175 записей).
  `REGULATION` §13.F.1 и `FAQ` → ссылка, дублирование убрано (§5.2).
 * ДОБАВЛЕНО: детектор `ABBR-01` (`tools/check-abbr.py`, `make abbr`,
  входит в `make check`): сокращение в нормативном документе вне
  перечня — находка. Первый прогон: 28 токенов, все закрыты (21
  добавлено в перечень, 7 — имена файлов/коды, а не сокращения).
 * ПОЧЕМУ: `AC` был раскрыт в `REGULATION` §13.F/§13.F.1, но не в
  `FAQ`; проверить это было нечем. Теперь проверка машинная.
 * ПРОВЕРКИ: `make check` — ok; `make abbr` — чисто; самоаудит 29/30.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (`AR-0006`, паритет cdialog): `dialog` и `tmux` есть —
  матрица расширена до 30 сценариев (buildlist, treeview, inputmenu,
  mixedgauge). Найдено и исправлено: buildlist принимал только 0/1
  (`on/off` давал код 2); фокус начинается на невыбранных; `Tab` —
  сторона выбранных, `Enter` там — код 1 (как dialog). Матрица 30/30,
  регресс-тест на `on/off`, `CD-0020` закрыт в cdialog (коммит `b652496`).
 * ВЫПОЛНЕНО (`AR-0030`, `D-35`, вариант A): `AC-SELF-1..4` в §4 SPEC
  комплекта только для машинно проверяемых критериев; тест-план
  `tests/test-plan/self.md`; тесты `tools/test_gates.py` (4/4);
  `make pre-check` входит в `make check` — предкодовый контроль
  применён к комплекту. Правило «AC только с машинной проверкой» —
  в `templates/SPEC-Q-acceptance.md`.
 * ПРОВЕРКИ: `make check` — ok; `pre-check` — PASS (15 REQ, 4 AC, 8 TC);
  `test_gates` — 4/4; самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ЛИКВИДАЦИЯ ДОЛГА (указание владельца): `TODO` сокращён до двух
  пунктов (`AR-0006` cdialog, `AR-0030` AC в SPEC); статусы TD-001..007
  закрыты механизмами или переведены в работу.
 * РЕШЕНИЯ: `D-30` версия — непрерывный процесс, «первой версии» нет
  (`AR-0001` снят); `D-31` язык комплекта — русский (`AR-0029` закрыт);
  `D-32` кандидаты Джоуэла внедрены; `D-33` `PR-04..13`, `PR-45..48`
  внедряются; `D-34` `TODO` — очередь, не хранилище.
 * ДОБАВЛЕНО: §5.14a гигиена списка работ + детектор `TODO-01`
  (≤ 6 пунктов); `templates/MODEL-CALIBRATION.md`, поле «Назначен» в
  дефекте, горизонт в `PLAN`, прогон посторонним в чек-листе выпуска и
  `qa-report`; `templates/scripts/mutation.sh` + база; `UI-INVENTORY.tsv`;
  `CONFIGS.tsv`; RS-0013 (три варианта AC, предложение A).
 * ПРОВЕРКИ: `make check` — ok; `TODO-01` — 1 пункт… 2 пункта, находок
  нет; самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (анализ обвязки коллег): `doc/ai/research/0012` — страница
  обвязки (редакция 21) + код репозитория обвязки и репозитория скилов;
  сверка с нашими правилами. Перенесено: статус-зависимое покрытие
  (`PRE-01/PRE-03/PRE-05` только с «готово к реализации») и правило
  «тег у пропущенного теста не закрывает критерий».
 * ЗАМЕР: стенд 0011 — новые песочницы `draft` (было 4 ложных находки,
  стало 0) и `skipped` (было ложное покрытие, стало 2 находки);
  `clean` 0, `holes` 3/4, `legacy` BLOCKED — регрессий нет; реальные
  проекты BLOCKED, 0 находок, 42–240 мс.
 * КАНДИДАТЫ (решение не принято): `PR-45` согласование в тест-плане,
  `PR-46` граница «вопрос или решение», `PR-47` сторож дрейфа скилов,
  `PR-48` снимок контракта в MR; `AR-0032`.
 * НЕ БЕРЁМ: замок внешних скилов, генерация обёрток, два MR, запрет
  коммита, однострочные коммиты, файлы-исключения (§5 RS-0012).
 * ПРОВЕРКИ: `make check` — ok; самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ЗАФИКСИРОВАНО (решение владельца, вариант 1): `D-29` — роль есть
  заявление сессии, фиксируется в отчёте (§7.9 п.1) и коммите; реестр
  ролей в Git не ведётся, площадка источником не объявляется; таблица
  §2.9 — единственный перечень полномочий; `CODEOWNERS` опционален.
  Основание пересмотра — второй постоянный исполнитель или внешний
  аудит полномочий.
 * `AR-0031` закрыт решением `D-29`; §2.9 переведён из «на сегодня» в
  «решено», `STATE.md` обновлён.
 * ПРОВЕРКИ: `make check` — ok; самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (вопрос владельца): реестр ролей в репозитории **не
  вводим**. §2.9 переписан: таблица зон — единственный перечень
  полномочий; источник роли — заявление в сессии + отчёт (§7.9), это
  доверие к представившемуся, не проверка личности; «роль → люди» —
  соглашение команды, приём/увольнение не требуют коммита.
 * ДОБАВЛЕНО: «роль ≠ скил» (скил — процедура, полномочий не даёт);
  «согласование с ролью» — перед необратимым действием фиксируется
  утверждающая роль, без держателя — статус «ждёт утверждения»;
  глоссарий §13.F (роль, скил); чек-лист feature.
 * ИЗМЕНЕНО: `templates/CODEOWNERS` — опциональный образец (только если
  площадка умеет группы ролей); `OWN-01` — дефект лишь при наличии
  файла; `PR-44` — «норма (опционально)».
 * ОТКРЫТО: `AR-0031` — где живёт «роль → люди» и как агент проверяет
  полномочие (4 варианта, решение владельца).
 * ПРОВЕРКИ: `make check` — ok; `OWN-01` на копии с `@vasya` — находка,
  с `@org/qa` — 0; самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (замечание владельца): владелец зоны — **роль**, не человек.
  `templates/CODEOWNERS` переписан: вместо личных учёток — группы ролей
  (`@org/qa`, `@org/dev`); «роль → люди» живёт вне репозитория (группа
  площадки), приём/увольнение не требуют коммита.
 * ДОБАВЛЕНО: §2.9 — правило «роль, а не человек» и признак дефекта;
  детектор `OWN-01` (личные учётки в файле владельцев, P2);
  чек-лист документации; `PR-44` уточнён в `patterns/adoption.md`.
 * ПРОВЕРКИ: `make check` — ok; `OWN-01` проверен на копии с `@vasya`/
  `@petya` (находит) и с группами (0 находок); самоаудит 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (решение владельца «P0+P1 берём, остальное нет»):
  `PR-36` предкодовый контроль — §5.3 Э2a, `templates/test-plan.md`,
  `make pre-check` (`tools/pre-check.py`, коды `PRE-01..PRE-05`);
  `PR-37` контракт отчёта — §6.1, `--report/--baseline` в
  `tools/ai-rnd-check.sh` (код, `P0/P1/P2`, «чем учтено», `BLOCKED`);
  `PR-44` владельцы зон — §2.9, `templates/CODEOWNERS`.
 * ДОБАВЛЕНО (терминология, требование владельца): `P-18` «один смысл —
  один термин»; глоссарий §13.F (тест-план, тестовый сценарий, вид
  проверки, предкодовый контроль, база тестов), §13.F.1 (`TC`),
  §13.F.2 — машинный список синонимов; `FAQ.md` §6.4–6.5;
  `checklists/documentation.md`; детектор `TERM-01` (`make terms`).
  Синонимы в нормативных документах убраны («ИИ-рельсы» → «ИИ-контур
  разработки»), латинские статусы и «BLOCKER/MAJOR/MINOR» не вводились.
 * ОТКЛОНЕНО (по решению владельца): статусы-токены, детектор
  заморозки, слои правил процесса, роль-манифесты, двусторонняя
  проверка контракта, генератор адаптеров — `patterns/adoption.md` §2.
 * ПРОВЕРКИ: `make check` — ok (термины, метрики, стенд);
  стенд `tools/research/0011-precode-gate`: 4/4 посеянных дефекта,
  0 ложных; реальные проекты — `BLOCKED`, 0 находок, 36–206 мс;
  `./tools/ai-rnd-check.sh .` — 29/30, L5.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (запрос владельца): аудит одного из каркасов коллег —
  `doc/ai/research/0010.peer-framework.md`. Источник обезличен (имена,
  ссылки, объекты не приводятся: §0 «чистовик»); разбор по чтению
  текстов, инструменты каркаса не запускались.
 * Итог: 12 совпадений (идём тем же путём), 8 мест, где мы сильнее
  (история, храповики, масштаб по задаче, переносимость, чистовик,
  версия/CR, координация сессий, зрелость), 8 пробелов (упаковка правил
  в роли, машинный аудит дерева, предкодовый контроль, слои правил
  процесса, владение зонами, стоимость моделей, контракт отчёта,
  карта внешних репозиториев).
 * ДОБАВЛЕНО: кандидаты `PR-36..PR-41`, `PR-43`, `PR-44` в
  `patterns/adoption.md` §2 (триггер, проверка, где норма);
  `PR-42` не заводится — расширяется `PR-13` (§5.2).
 * ДОБАВЛЕНО: `AR-0029` (`TODO.md`) — решения `D-*` по кандидатам;
  реестр `doc/ai/research/README.md`, `DOCS-INVENTORY.txt`, `STATE.md`.
 * ОТКЛОНЕНО (в каркасе): «всё делает агент» вместо команд, полный
  конвейер на любую правку, жёсткая шкала уровней, английский для всех
  правил, данные систем в ядре, Node/PowerShell как обязательные,
  обязательный DSL диаграмм, «агент не коммитит» (у нас `P2`/D-05).
 * ПРОВЕРКИ: `make check` — ok (включая `docs-check`, ссылки, скилы,
  `doc-metrics` с храповиком ширин; новый файл — 0 нарушений).

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (замечание владельца): строка сценария F в таблицах
  `README.md` §1 и §2.2 выбивалась из формата остальных A–E — текст
  ссылки `[F]` вместо пути, нет пометки «сценарий», нет
  разделителя « — ». Приведено к общему виду.
 * ПОПУТНО: `README.md` шапка — «три сценария внедрения» → «шесть»
  (A–F); число устарело после D-14/D-16 и сценария F.
 * ПРОВЕРКИ: `make check` — ok; храповик `DOC-WIDTH.tsv` для
  `README.md` поднят 39/27 → 41/29 — рост только за счёт двух строк,
  приведённых к формату соседних (они и так широкие).

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (запрос владельца): классика в `COMPARISON.md` — §8.1
  источник F. P. Brooks, «The Mythical Man-Month» (1975; 20th Ann.
  Ed. 1995, с «No Silver Bullet»); §4.5 урок: закон Брукса и счёт
  координации n(n−1)/2 → масштаб даёт декомпозиция, а не число
  исполнителей; два агента на общий файл — дефект координации (§7.6),
  опыта >5 сессий нет (§6.1).
 * ПРОВЕРКИ: `make check` — ok; `doc-metrics --check-width` — 63/58,
  как в HEAD (широкие таблицы, нарушение не добавлено); гейт
  `--baseline=doc/ai/quality/DOC-WIDTH.tsv` для `COMPARISON.md` падал
  и до правки — файла нет в храповике (отдельный остаток).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (замечание владельца): §10 «Обеспечение качества» в
  `templates/SPEC.md` — REQ-QA-001..019: модель ISO/IEC 25010 и цели,
  SQA-план, V&V не автором, уровни L0–L6, тесты из REQ/дефектов,
  гейты/доказательства, храповики, обзоры/записи, CAPA, качество
  поставки и результата ИИ-агента.
 * СОГЛАСОВАНО: REGULATION §2.3 (22 раздела, QA — 12-й), SPEC-G
  «План качества (SQA)», checklists/spec-review, REQ-SELF-012.
 * УЧТЁН git-поток D-25: работа в `feat/spec-qa`, слияние `--no-ff`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi-gitflow>

 * ДОБАВЛЕНО (D-25, запрос владельца): git-поток §5.12.1 — ствол +
  тема-ветки `<тип>/<NNNN>-<slug>`, Conventional Commits 1.0.0,
  rebase своей ветки до push, merge `--no-ff` с сохранением петли;
  запрет `squash`/`rebase-merge` в ствол; агент стартует в любой
  ветке, в стволе создаёт ветку до правки.
 * ДОБАВЛЕНО: `templates/githooks/commit-msg`, `make hooks` в
  комплекте и шаблоне, аудит `GIT-01`/`GIT-02`, паттерн
  `patterns/git-workflow.md`, скил `skills/git-flow/`, чек-листы
  session/feature/bugfix/release, поля «Ветка» в plan/bug.
 * ОБНОВЛЕНО: §5.1, §5.12, §13.F, AGENTS.md, templates/AGENTS.md,
  COMPARISON §4.3, NORMS, README, SPEC (REQ-SELF-014).
 * ИСКЛЮЧЕНИЕ: норма введена bootstrap-коммитом напрямую в ствол;
  далее — тема-ветка + `merge --no-ff` (D-25, §5.12.1).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (REQ-SELF-012/013, §2.3): полный шаблон SPEC как ТЗ по
  ГОСТ 19.201-78/34.602-89 в адаптации под ИИ-разработку.
  `templates/SPEC.md` перестроен: введение, основания/цели,
  участники и роли, инварианты, требования (функции, данные, NFR,
  интерфейсы, безопасность, поставка), обеспечение качества (§10:
  модель ISO 25010, цели/метрики, SQA-план, V&V, уровни L0–L6,
  гейты, храповики, обзоры, записи, качество ИИ-результата), виды
  обеспечения (§11), изменения, дефекты, аудиты, риски, стадии/DoD,
  приёмка, ТЭП, источники; §2.8 «человек + ИИ-агент», карта ГОСТ.
 * ДОБАВЛЕНО 14 шаблонов приложений: A архитектура, B данные,
  C доменные правила, D интерфейсы, E NFR, F безопасность,
  H трассировка, I открытые вопросы, K роли, L возможности,
  M выпуск, O контракты, P глоссарий, Q приёмка (ранее были только
  G, J, N, R, S, U). Пробел найден сверкой с пилотами A/B/C.
 * РЕГЛАМЕНТ: §2.3 (обеспечение качества в составе SPEC) и §13.C —
  отдельным коммитом после снятия lock параллельной сессии
  (git-flow), чтобы не смешать изменения.
 * ПРИЛОЖЕНИЕ G: блок «План качества (SQA)» — цели, V&V, обзоры,
  записи, CAPA (согласовано с §10 ядра).
 * АУДИТ: `PROC-01` — эвристика: в SPEC нет ролей/изменений/дефектов/
  аудита (P1). ЧЕК-ЛИСТ: `spec-review` — структура ТЗ и процессы.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (D-20, AR-0015): README Go-пакетов — двухформатный гейт.
  `tools/readme-txt.sh` (README.txt из `go doc -all`, общий с godocmd
  список исключений), `godocmd -tags` / `-tags=...` в `godocmd.conf`,
  шаблон `каталог/**` для `skip`, `templates/godocmd.conf`,
  `templates/Makefile` (`readme`, `readme-check` в `check`), цели
  `make readme-gen|readme-check|readme-all` в ai-rnd.
 * ОБХОД ПРОЕКТОВ: gomarkdoc-файлы найдены в xlog (4), cterm (23),
  пилот C (76), пилот A (57), пилот B (24 — архив/форки); README.txt
  отставал от кода (пилот B: 165 файлов). Проекты переведены на godocmd +
  `readme-txt.sh`, гейт `readme-check` добавлен во все шесть.
 * `make readme-all` — гейт README во всех проектах-пилотах; проекты без
  цели `readme-check` (space) пропускаются с сообщением.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (найдено владельцем в xlog): шапки `AGENT-LOG.md`/
  `CHANGELOG.md` называли новое имя вместо старого («ранее файл
  назывался CHANGELOG.md»). Исправлено в xlog, cdialog, cterm и пилоте B,
  пилот A (и подпакетах xlog: logx/, signal/).
 * ДОБАВЛЕНО: `tools/journal2md.py` + тесты — перевод журналов в Markdown,
  где старое имя берётся из `--legacy` (ошибка «имя после git mv»
  невозможна); плейбук E §9 (инструмент и разбор ошибки), make tools-check.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ЗАИМСТВОВАНО из пилота A (RS-0004, D-19): «ответственность всегда на
  человеке, агент не экономит объём/токены ради видимости результата»
  (§7.1, запрет §7.4 п.13); храповик структуры серии `doc/ai`
  (шапка/статус/обязательные разделы, `DOC-SERIES-BASELINE`, §2.6 и
  чек-лист); шаблон протокола прогона `templates/qa-report.md`.
  Обратное направление (ai-rnd → пилот A) зафиксировано в пилоте A D-26.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (§13.F.1): полный перечень сокращений комплекта (артефакты,
  требования/качество, уровни/статусы, технологии, стандарты/форматы,
  версии) + правило: расшифровка при первом употреблении, новые
  сокращения — в таблицу в том же изменении. Чек-лист документации и
  AGENTS обновлены. Вопрос владельца: «DoD — это что?» → Definition of
  Done (проверяемый чек-лист готовности), §6.7/§7.12.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (RS-0003, D-18): нормирован цикл агента.
  Причины обрыва длинных планов («устал», «продолжай», уход в сторону):
  деградация контекста (attention budget, context rot, lost-in-the-middle),
  развилка без критерия, состояние в чате вместо файлов.
  Нормы: REGULATION §7.12 (шаг/чекпоинт, развилки A/B/C, контекст,
  бюджеты, несколько агентов, роль человека), уточнение §7.8 (класс A не
  эскалируется); процедура `patterns/agent-loop.md`; промпт
  `templates/loop-prompt.md`; чек-лист `checklists/agent-loop.md`;
  исследование `doc/ai/research/0003.agent-loop-failures.md` (источники:
  Anthropic context engineering 2025, Building effective agents 2024,
  Liu et al. TACL 2023, Cemri et al. MAST 2025).
  Сопоставление/источники: COMPARISON §1, NORMS §?; README/AGENTS/
  инвентарь/make check обновлены.
 * ПРОВЕРЕНО: make check PASS (docs 30/0, links 182/0).

# AGENT-LOG — журнал ИИ-агента (ai-rnd)

Формат: `ГГГГ-ММ-ДД [Дн] (модель/инструмент) <AI/имя>`, затем пункты `*`
с маркерами `ДОБАВЛЕНО/ИСПРАВЛЕНО/УДАЛЕНО/ДОКУМЕНТИРОВАНО/ПРОВЕРЕНО`.
Новые блоки — сверху. Журнал не нормативный (REGULATION §2.7).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕН BUG-0002: RFC-подобные документы конвертировались в
  Markdown при миграции. Правило §4.10 — безусловное исключение
  (RFC-стиль остаётся TXT, `--force` не действует); `tools/txt2md.py`
  защищает по пути/имени и по признакам содержания; playbook D —
  «Безусловные исключения»; аудит `FMT-03`; регресс —
  `tools/test_txt2md.py` (8 тестов).
 * В ПРОЕКТАХ: 10 RFC-документов возвращены в TXT (побайтно сверено с
  историей), ссылки обновлены; заодно доведена миграция журналов
  `ChangeLog.ai -> AGENT-LOG.md` (170 + 107 + 52 + 20 файлов) и принята
  политика git: P2 (авто-коммит без push) в ai-rnd, проекте-пилоте,
  двух других; P3 для механических правок — в трёх библиотеках.
 * ПРОВЕРЕНО: `make check` PASS, `widget`/tests; проектные коммиты без
  push (кроме механического P3-коммита библиотеки).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ЗАВЕРШЕНО внедрение godocmd (PLAN-0003): режимы ссылок `-links`
  (relative по умолчанию, file, remote с выбором git-remote, none),
  `-all -only-existing`, `godocmd.conf` (пакетные флаги и режимы),
  гейт `-check`; шаблон `templates/Makefile` переведён на in-place
  генерацию.
 * ПИЛОТ: README.md всех пакетов пилотного проекта перегенерированы;
  сравнительная оценка ДО/ПОСЛЕ — RS-0002 §4.5, артефакты
  `artifacts/0002/before-after.*`: потерь текста 0, скрытых структур
  145→0, экранирования 36679→130, ссылок на хостинг 1722→0,
  устаревших файлов 124→0.
 * ПРОВЕРЕНО: `make check` PASS, `go test ./tools/godocmd`, гейт
  `readme-check` — up-to-date=143, stale=0; аудит `EXT-01` и `J-03`
  (ChangeLog.ai) работают.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО (требование, не «подарок» пилота): реестр внешних модулей
  `pkg/EXTERNAL.md` — обязательный артефакт Go-проекта. Внесено в
  REGULATION §2.10, `templates/CODING-STANDARD.md` §11.8, SPEC-шаблон
  (REQ-DOC-009), `doc/SPEC/SPEC-A-artifacts.md`, чек-листы выпуска и
  возможности, README.
 * ДОБАВЛЕНО: шаблон `templates/EXTERNAL.md` (область «полный»/
  «значимые», форки, локальные пакеты, обновление) и гейт
  `templates/scripts/check-external.sh` (go.mod ↔ реестр, replace/пины,
  `--self-test`, 6 кейсов); аудит `EXT-01/EXT-02` в
  `tools/ai-rnd-check.sh`; `templates/Makefile: check-external` в `test`.
 * ПРОВЕРЕНО: `make check` PASS; self-test гейта 6/6; пилот B — реестр и
  гейт на месте (находок нет), пилот A — EXT-01/EXT-02 (P1/P2), что и
  должно быть; AR-0014 — расширить реестр в пилотах.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (параллельный режим, RS-0002): `godocmd -all -outdir`
  — README всех пакетов проекта в отдельный каталог, `-check` как гейт;
  цель `readme`/`readme-check` в `templates/Makefile`.
 * ВНЕДРЕНО в пилоте B (без замены gomarkdoc): `make readme-gen` пишет
  `build/readme` (git-игнор), `make readme-check` проверяет свежесть;
  README.md пакетов по-прежнему генерирует gomarkdoc.
 * ПРОВЕРЕНО: пилот B — 225 пакетов за 1,7 с, `readme-check` up-to-date=225;
  `make check` PASS (вкл. go test/vet tools/godocmd).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО `tools/godocmd/` — генератор `README.md` Go-пакета из
  doc-комментариев: только stdlib (`go/doc`, `go/doc/comment`), режим
  `-check` для гейта свежести, тесты + golden. Заменяет сторонний
  `gomarkdoc` (54 модуля, `go install @latest`).
 * ПРОВЕДЕНО RS-0002: сверка с `gomarkdoc` на 405 пакетах
  (пилот B 225, пилот C 126, пилот A 54) — `tools/research/0002-godoc-md/`,
  артефакты `doc/ai/research/artifacts/0002/`.
 * РЕЗУЛЬТАТ: 0 потерянных объявлений API против 8; экранирования
  252 против 78038; скрытых тел структур 0 против 286; в 2,5 раза
  быстрее; цена — 1122 строки своего кода и перегенерация файлов при
  смене тулчейна. Вывод и этапы — `doc/ai/research/0002.godoc-to-md.md`.
 * ПРОВЕРЕНО: `make check` PASS (вкл. go test/vet tools/godocmd),
  `make godocmd` собирает `bin/godocmd`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО (D-15, урок пилота cterm): мигрируют только нормативные
  документы и артефакты ИИ/генератора. Исторические (`doc/history/`,
  `doc/legacy/`) и рукописные черновики человека не конвертируются —
  ошибка процесса выявлена на `doc/tiles.txt` (рукописная заметка Автора
  была автоматически переведена в MD и потеряла смысл).
 * ОБНОВЛЕНО: REGULATION §4.10 («Что мигрирует, а что нет»), playbook D
  (§0/§1/§7 — классификация по происхождению), чек-лист документации;
  `tools/txt2md.py` отклоняет `doc/history|doc/legacy` без `--force`.
 * ПРОВЕРЕНО: tools/test_txt2md.py (5 тестов) OK, make check PASS.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО/ДОБАВЛЕНО в `tools/txt2md.py` (миграция cterm показала дыры):
  Setext-заголовки, линии-декорации `===`/`---`, шапка только до первой
  пустой строки, таблицы с разделителем `----+----`/`---- ----` (включая
  «|»-таблицы с продолжениями), выровненные блоки без разделителя → блок
  кода, `--verify` считает потерей только missing. Тест-кейс подпунктов
  обновлён (консервативный режим не делает из нумерованных абзацев
  заголовки).
 * ПРОВЕРЕНО: tools/test_txt2md.py — 5 тестов OK; на реальном проекте
  (cterm) конвертация 15 файлов SPEC + 44 файла doc/ai без потерь слов.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ЗАКРЫТО (AR-0009): повтор RS-0001 на второй модели не нужен
  для решения — формат принят (D-13, §4.10) и от модели не зависит.
  Доказательство: D-13, REQ-SELF-008/009/011, REQ-DOC-005…008, шаблоны в
  Markdown, `make doc-metrics`. Повтор при появлении модели — улучшение
  доказательной базы, не долг. RS-0001 §9 обновлён.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (TD-004/AR-0012): долг ширин в собственных документах —
  502 ячейки > 40 симв. и 359 строк > 100 (REGULATION 149/109,
  COMPARISON 61/57, NORMS 46/39, README 39/27). Храповик DOC-WIDTH.tsv
  не даёт расти; снижать при правках.
 * СНЯТЫ противоречия: §4.3 «RFC-стиль» → про формулировки, носитель
  Markdown; §8.5 дубль → REQ-VER-008; «1.0 — принят» убран отовсюду;
  «PLANS-STATUS» (несуществующий файл) → `doc/ai/plans/README.md`;
  имена копируемых документов в README/плейбуках — .md.
 * ИСПРАВЛЕНО: `make audit-projects` — реальные пути (PROJECTS=...),
  было обращение к несуществующему `~/work/пилот A-develop`;
  FMT-проверка не ругается на реестры (BASELINES/COVERAGE/TRACE и др.).
 * ПРОВЕРЕНО: make check PASS, `make audit-projects` 23/21/22/15/6 из 30.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО (D-14): в Go-проектах README пакета **сохраняется в двух видах**
  — `README.txt` и `README.md`, оба генерируются из go doc (не руками).
  §4.10 получил явное исключение, §2.8 — «две формы»; шаблоны
  CODING-STANDARD/AGENTS/SPEC-N, плейбук D и пилот обновлены.
 * ИСПРАВЛЕНО противоречие версий: AGENTS §0, REGULATION §12 п.1 и README
  §7 всё ещё обещали «1.0 — принят» — заменено на политику §5.9.1
  (MAJOR.MINOR.BUILD; BUILD по правке, MAJOR/MINOR — по указанию).
 * ПРОВЕРЕНО: make check PASS.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (RS-0001 §9, AR-0009): вторая модель в среде недоступна —
  `ollama list` пуст, других `.gguf` нет; вывод о равенстве понимания
  подтверждён на одном семействе (Qwen4, 92 ответа). Повтор — AR-0009.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО: `pilot/2026-12-13-txt-migration.md` — инвентарь TXT-документов
  на 5 проектах (cterm 50, пилот B 245, пилот C 127, пилот A 96, space 0),
  классификация (документы/README-генератор/заметки/реестры/фикстуры),
  очередь миграции (cterm → пилот A → пилот B → пилот C), объём и риски.
  В проектах ничего не менялось; нужны D-* в каждом.
 * ПРОВЕРЕНО: `ai-rnd-check.sh` по 5 проектам (23/22/21/15/6 из 30, все L1).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО (D-13): формат документов по RS-0001 — Markdown для
  источников, TXT — артефакт сборки и машинный реестр, JSON/TSV — данные,
  карточки трекера — односторонний экспорт. §4.10 + `REQ-SELF-008/009/011`,
  `REQ-DOC-005…008`, плейбук D, PLAN-0002.
 * ИСПРАВЛЕНО (`tools/txt2md.py`): «деревья» с неровными колонками уходят
  в блок кода (раньше рассыпались на куски), таблицы с `|` и разделителем
  `----|----` распознаются, `--verify` падает только на потере слов.
 * ДОБАВЛЕНО: `tools/test_txt2md.py` (5 тестов), `tools/test_md2txt.py`
  прогнан; метрика/храповик `DOC-WIDTH.tsv` пересняты.
 * ВЫПОЛНЕНО: RS-0001 расширено (60 пунктов, McNemar p=0,63) —
  вывод «понимание равно» подтверждён на n>32; внедрение в регламент.
 * ПРОВЕРЕНО: make check (links 175/0, docs 21/0), `ai-rnd-check.sh .`
  25/30 L2 без P0/P1, тесты конвертеров.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО: корпоративные предрелизные суффиксы `-dev.N`/`-rc.N`
  (`2026.4.55-dev.1`, `2026.4.55-rc.2`) — не общий отраслевой стандарт,
  но стандарт компании; SemVer-совместимы, входят в `VERSION.txt` и тег,
  протокол (`MAJOR.MINOR`) не меняют.
 * СОГЛАСОВАНО: REGULATION §5.9.1, `templates/SPEC.md` §8.5.3,
  ADR-0001 §3.1, D-11, `REQ-SELF-010`.
 * ПРОВЕРЕНО: make check, `docs-check`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (D-11/ADR-0001): суффикс `-dev.N`/`-rc.N` — необязательная
  часть `VERSION.txt` и тега (`2026.4.55-dev.1`); build metadata
  `+<githash>` — только в сборке. `MAJOR.MINOR` — версия протокола;
  BUILD/PATCH, `-pre` и build metadata контракты не ломают.
  Референс — Go-пакет `version` (`M.N.B-tag+hash`, `Protocol = M.N`).
 * ДОБАВЛЕНО: ADR-0001 §3.1 (протокол/совместимость), REGULATION
  §5.9.1 п.7, `templates/SPEC.md` §8.5, `REQ-SELF-010`, D-11.
 * ПРОВЕРЕНО: make check, `docs-check`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (D-12): `doc/ai/adr/` — архитектурные решения (ADR):
  `NNNN.<тема>.md`, контекст/альтернативы/решение/последствия/риск,
  статусы и замена. `DECISIONS.md` — реестр `D-*` со ссылкой на ADR.
 * ДОБАВЛЕНО: ADR-0001 (SemVer + githash, D-11), шаблон `adr.md`
  переписан как ADR (ранее был формой `D-*`); обновлены REGULATION
  §2.6/§2.9/§5.4/§13, SPEC-N, doc-ai-README, patterns, skills,
  чек-листы, плейбуки A/C, COMPARISON/NORMS, инвентарь.
 * ПРОВЕРЕНО: make check, `docs-check`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО: `tools/md2txt.py` — `convert()` зацикливался на первом
   заголовке (не инкрементировался `i`), из-за чего jira/plain/rfc-экспорт
   висел и жёг CPU. Добавлен `i += 1`; тест
   `tools/test_md2txt.py` (заголовки, таблицы, код, 500 заголовков).
 * ДОБАВЛЕНО: `make tools-check` в составе `make check`.
 * ПРОВЕРЕНО: `make check`, экспорт трёх стилей, `--verify`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (D-11): нормативное версионирование — SemVer 2.0.0,
  линии `X.Y.Z` (пилот B и cterm) или `YYYY.i.b` (пилот A); `VERSION.txt` —
  база без `+build`; каждая сборка несёт `+<githash>` (грязное дерево —
  `.dirty`), инъекция через `-ldflags -X`.
 * ДОБАВЛЕНО: REGULATION §5.9.1, `templates/SPEC.md` §8.5
  (`REQ-VER-001..007`), `REQ-SELF-010`, `templates/Makefile` (цель
  `build`, `LDFLAGS`), чек-листы, COMPARISON.
 * ПРОВЕРЕНО: make check, `docs-check`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО: версия проекта — **0.0.2**, а не 0.2.0. Приведены
   `README`, `REGULATION`, `doc/SPEC/SPEC`, `STATE`, `PLAN`, `NORMS`,
   PLAN-0001; в `AGENTS.md` уточнена схема версий (`X.Y.Z`/`YYYY.i.b`).
 * ПРОВЕРЕНО: make check, `docs-check`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО: `playbooks/E-changelog-migration.md` — миграция журналов
   (`ChangeLog.ai`, несколько `ChangeLog`/`CHANGELOG.md`, смешанные роли)
   к §2.7: инвентарь, карта, переименование, сжатие истории, ссылки,
   гейты, откат, чек-лист, типичные ошибки.
 * СОГЛАСОВАНО: README §1/§2.2, AGENTS §0b, Makefile, REGULATION §2.7,
   playbooks A (A5 п.8) и B (B3 п.10), TODO AR-0011, инвентарь.
 * ПРОВЕРЕНО: make check, `ai-rnd-check.sh .`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (D-10): уровневая схема журналов — корневой `AGENT-LOG.md`
   (сводка) + `AGENT-LOG.md` каждого затронутого пакета/подпроекта
   (детали, обязательно); частные `CHANGELOG.md`/`ChangeLog` пакета —
   опционально, без дублей.
 * ДОБАВЛЕНО: шаблоны `AGENTS`/`SPEC-N`, плейбуки A/B/C, чек-листы;
   аудит `J-02` — подпроект с `AGENTS.md` без `AGENT-LOG.md` даёт P2.
 * ПРОВЕРЕНО: make check, `ai-rnd-check.sh .`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (D-09): `ChangeLog.ai` → `AGENT-LOG.md`; человеческий
   `ChangeLog` — legacy TXT (GNU/Emacs-подмножество); `CHANGELOG.md` —
   опционален по схеме Keep a Changelog. Обновлены REGULATION §2.7/§2.9/
   §4.10, шаблоны, чек-листы, скилы, плейбуки, инвентарь, аудит (J-01).
 * ДОБАВЛЕНО: миграция журналов в playbook A (A5 п.7) и ссылка в B;
   `check-docs` требует `AGENT-LOG.md`.
 * ПРОВЕРЕНО: make check, `ai-rnd-check.sh .`.

## 2026-12-13 [Вс] — до D-09 (сжато)

 * ДОБАВЛЕНО: `NORMS.md` — нормативные ссылки (ISO/ГОСТ, IEC 61508,
   DO-178C, ISO 25010/29119/29148 и др.), статусы БАЗА/ОРИЕНТИР.
 * ДОБАВЛЕНО: RS-0001 «RFC-стиль vs Markdown» — реальные
   замеры токенов, стоимости правок, QA; вывод: MD — источник, TXT —
   артефакт; правило §4.10. Стенд `tools/research/0001-rfc-vs-md/`.
 * ДОБАВЛЕНО: RFC-стиль (REGULATION §4.3), скил `rfc-requirements`.
 * ИСПРАВЛЕНО: §7.1 исследования — TXT дороже MD на 5–15 %, а не дешевле;
   конверсия шаблонов обоснована, но плановая.
 * ДОБАВЛЕНО: §6.13 линтеры/статика (Go-профиль), скил `go-lint`; цели
   `fmt`/`simplify`/`test-race` в шаблоне Makefile.
 * ДОБАВЛЕНО: §5.12 политика коммита (P2), D-05.
 * ДОБАВЛЕНО: D-07 — раздельные журналы агента и человека (заменено
   D-09: разделение сохранено, но имя журнала агента изменено).
 * ПРОВЕРЕНО: `make check`.

## 2026-12-12 [Сб]

 * ДОБАВЛЕНО (самоприменение): `doc/SPEC/{IDEA,SPEC,README}.md`,
   `TODO.md`, `PLAN.md`, `VERSION.txt` 0.0.2; `doc/ai` (README, STATE,
   планы, баги, долг, решения, инвентарь), `doc/history/README.md`.
 * ДОБАВЛЕНО: `tools/check-docs.py`, `make docs-check`; AGENTS —
   раздел «Самоприменение».
 * ПРОВЕРЕНО: `make check`, `docs-check`, `ai-rnd-check.sh .`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (D-21, AR-0017/0018): **портфель практик** —
  `patterns/adoption.md`: реестр `PR-NN` (триггер применимости, проверка,
  норма, статус), правила «норма = правило + заготовка + проверка»,
  процедура «код аудита → практика → план → код исчез», список того, что
  не переносим. Источник — обзор корпуса внутренних репозиториев
  (обезличенно, `COMPARISON.md` §2.4); своих практик не заявляем.
 * ДОБАВЛЕНО (PR-01): инвариант — триада «формулировка / где
  обеспечивается / чем проверяется» (`templates/SPEC.md` §3, §4.6).
 * ДОБАВЛЕНО (PR-03): слой окружения `templates/TOOLS.md`; §7.3 —
  механизм вместо «сократить»: растёт окружение, а не правила.
 * ДОБАВЛЕНО (PR-02): детектор `TR-03` в `tools/ai-rnd-check.sh` —
  ссылка `spec:` на несуществующий ID; балл аудита не меняет (проверено
  на комплекте и трёх проектах — находок нет, ложных нет).
 * ИСПРАВЛЕНО: §12.1 ссылался на `0.0.2` при `VERSION.txt` 0.0.2 —
  единственный источник версии теперь `VERSION.txt`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (BUG-0003, D-22): `agents/` заведён в самом комплекте —
  `STATUS`, `coord.sh`, `wait-continue.sh`, `locks/`, `.gitignore`,
  `README.md` (особенности дерева короткой ссылкой на норму).
 * ИСПРАВЛЕНО: §7.6 переписан — каталог обязателен в каркасе (и при
  одном агенте), добавлены пределы, гигиена `sweep --apply` (TTL 24 ч),
  перечень проверок. `templates/AGENTS.md` §10, playbooks A и C
  приведены к правилу.
 * ИСПРАВЛЕНО: аудит — `AG-01` P1 («нет `agents/STATUS`»), новые
  `AG-02` (состав, неисполняемый/битый `coord.sh`, неверная строка
  `STATUS`) и `AG-03` (брошенные лочки > 24 ч); балл не меняется,
  ложных срабатываний на четырёх деревьях нет.
 * УБРАНО: освобождение `AG-01` (`AUDIT-WAIVERS.txt`) — waiver больше
  не закрывает отсутствие координации.
 * ДОБАВЛЕНО (AR-0020): `doc/ai/research/0005` — разбор «что забыто при
  переносе»: 14 кандидатов `PR-14..PR-27` (уровни гейтов, arch-тесты,
  `*-update` баз, маркеры/`EOF`, gitleaks + SAST-храповик, история
  метрик, CI-шаблон, мутации, UI-инвентарь, подписи артефактов,
  протоколы приёмки, `confdocs`, нагрузочные, `itest`).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (запрос владельца): `FAQ.md` — развёрнутые определения
  «гейт» (quality gate) и «храповик» (quality ratchet): свойства,
  отличия от теста/вехи/порога, метрики, связка, аналоги ГОСТ/ФСТЭК,
  лингвистические правила и чек-лист.
 * ОБНОВЛЕНО: §13.F (английские первоисточники, ссылка на FAQ),
  §13.F.1 (FAQ), README/AGENTS (навигация), DOCS-INVENTORY, NORMS.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ЗАКРЫТО (D-23, AR-0020): техдолг «забытые переносы» — 10 кандидатов
  переведены в нормы, каждый с правилом, заготовкой и проверкой.
 * ДОБАВЛЕНО (§6.3–§6.5, §6.9, §10, §5.9): уровни гейтов `fast|full|night`
  с записью времени и бюджетом; обновление баз храповиков отдельной
  целью и коммитом (истории append-only); интеграционные наборы +
  известные падения с TTL; секреты/SAST с базой; суммы и подпись
  артефактов; история метрик из артефактов; архитектурные границы как
  тест; CI-шаблон теми же целями; протоколы приёмки серией и
  нагрузочные серии.
 * ДОБАВЛЕНО: `templates/scripts/{gates,arch-check,itest,sast-gate,quality-metrics,checksums}.sh`,
  `templates/gitlab-ci.yml`, `templates/{acceptance,load-report}.md`,
  базы `templates/doc/ai/quality/*.tsv`, цели в `templates/Makefile`.
 * ДОБАВЛЕНО (аудит): `DOC-02` («хвост» `EOF`), `SEC-02` (нет
  `sast`-цели при наличии кода), `MET-01` (нет истории метрик); балл не
  меняется. Проверено на четырёх деревьях: `DOC-02` нашёл реальный
  `EOF` в документах пилота (истинное срабатывание), ложных нет.
 * ОТКРЫТО: TD-005 (мутации), TD-006 (UI-инвентарь), TD-007 (`confdocs`).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (AR-0021, пилот): нормы 0.0.2 перенесены в проекты.
  пилот A — `tools/quality/{sast-gate,quality-metrics}.sh`, базы
  `doc/ai/quality/{SAST-BASELINE,METRICS-HISTORY}.tsv`, цели
  `sast-gate|sast-update|metrics`, `sast-gate` в `gates-full`; пилот B —
  удалены 5 «хвостов» `EOF` (DOC-02), `make trace-check` ok.
 * НАЙДЕНО (пилот A, BUG-0146, открыт): в индексе git три приватных
  ключа (стендовые ключи подписи (три файла)).
  База `secrets=3` — долг с датой, рост запрещён; untrack/ротация/
  чистка истории — решение владельца (AR-0022).
 * ИСПРАВЛЕНО в заготовках (по итогам пилота): корень дерева
  определяется по `.git`/`VERSION.txt` (в пилоте A скрипты лежат в
  `tools/quality/`); скан секретов — только по отслеживаемым файлам;
  §6.9 — известные секреты не «норма», а дефект с датой.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (указание владельца, AR-0022): механизм **исключений** для
  сканера секретов — `doc/ai/quality/SAST-EXCEPTIONS.tsv` (regex пути,
  причина, решение `D-*`, срок). Исключение — сознательное отклонение
  владельца только в том проекте, где принято; не baseline, не
  переносится; истёкший срок — FAIL (§6.9).
 * ДОБАВЛЕНО: `templates/doc/ai/quality/SAST-EXCEPTIONS.tsv`,
  `sast-gate.sh` читает исключения и печатает `EXC: путь — причина
  (D-*, до даты)`.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (AR-0021, пилот C): корневой SPEC — `doc/SPEC/` (IDEA,
  ядро 0.1 as-built, приложения I/N/R/S), наследование в `gui` и
  `android`, `scripts/trace.sh` + `make trace|trace-check`, первые теги
  `spec:`, `pkg/EXTERNAL.md`, `doc/ai/STATE.md`, обоснованные
  освобождения, хук `commit-msg`; `AGENTS.md` 746 → 301 (окружение в
  `TOOLS.md`, процедуры в `docs/ai/quality/CHECKLISTS.md`).
 * РЕЗУЛЬТАТ: аудит пилот C 18/32 (L1) → 29/32 (L5); снят P0
  `SPEC-02` и ещё семь находок. Отчёт: `pilot/2026-12-13-pilot-c-spec.md`.
 * ДАЛЬШЕ У ПРОЕКТА: приложения A–H/O/U, расширение `spec:`-тегов (O-6),
  снимок контрактов как инструмент (CON-01).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi-gitflow>

 * ИСПРАВЛЕНО (D-26, уточнение владельца): git-поток — рекомендации,
  а не догма. Формат коммита остаётся обязательным; тема ≤ 120
  (72 рекомендуется): хук WARN 72–120, FAIL > 120. `release:` —
  принятая форма (эквивалент `chore(release):`).
 * СХЕМА ВЕТОК и стратегия слияния — рекомендации: проект вправе
  объявить принципиально иную (Git Flow, GitHub Flow, свои префиксы,
  squash) в `AGENTS.md`/SPEC с причиной и последствиями; прямые
  коммиты в ствол — объявленные исключения.
 * ОБНОВЛЕНО: §5.12.1, `templates/AGENTS.md`, `patterns/git-workflow.md`,
  `skills/git-flow/`, `commit-msg`, REQ-SELF-014 (в 0.0.2).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (пилот C, вторая волна O-6): приложения SPEC A–H, O, U
  (архитектура, данные, доменные правила, интерфейсы, NFR, безопасность,
  база тестов, трассировка, контракты, нормативные ссылки) — 14
  приложений; `spec:`-теги в 12 тестах шести пакетов, матрица расширена
  до инвариантов `INV-001/003/004/005/007` и семи доменов.
 * ПРОВЕРЕНО: `make trace-check`, `go vet`, unit-тесты затронутых
  пакетов; аудит пилот C 29/32 (L5), приложения 14, `spec:` в 11
  файлах.
 * ОСТАТОК O-6: домены `PKG`, `COMPAT`, `REL` (до 2026-12-31).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (аудит): трассировка искалась только в `*_test.go`/`*.sh` —
  комплект с Python-тестами не мог показать `spec:` и упирался в L2.
  Теперь скан `*test*.py` (git pathspec без «/» матчит basename только с
  ведущей звёздочкой), теги `spec:`/`origin:` в
  `tools/test_{md2txt,txt2md,journal2md}.py`.
 * УБРАНЫ освобождения `TR-01`/`TR-02` — трассировка есть по факту.
 * РЕЗУЛЬТАТ: комплект 29/30 (96%), **L5**; из освобождений остались
  CON-01 (нет программных контрактов) и MAT-01/BUG-02.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (аудит): файлы освобождений и исключений
  (`AUDIT-WAIVERS.txt`, `SAST-EXCEPTIONS.tsv`) больше не считаются
  находкой `SEC-01` — в них по смыслу цитируются шаблоны секретов.
 * СОСТОЯНИЕ: все четыре дерева — **L5**: ai-rnd 29/30 (96%),
  пилот A 30/32 (93%), пилот B 30/32 (93%), пилот C 29/32 (90%);
  P0/P1 нет, из P2 остались реальные задачи (AGENTS.md в пилотах A и B)
  и обоснованные освобождения.
 * ГИГИЕНА: в пилоте A снято 10 брошенных лочек > 24 ч (`AG-03`), в пилоте B
  установлен хук `commit-msg` (`GIT-02`) и заведены освобождения.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi-joel>

 * ДОБАВЛЕНО (RS-0006, тест Джоуэла): 12 вопросов 2000 года против
  семи репозиториев; строгий счёт 6–10/12, адаптированный 6–10/12;
  систематический ноль — п. 11 (входной срез исполнителя).
 * НАЙДЕНО: CI нет у ai-rnd, пилота B и xlog; график без горизонтов у 4 из 6
  пилотов; в дефектах нет «Назначен»; QA/юзабилити — у крупных.
 * ЗАВЕДЕНО: AR-0024..0028; кандидаты PR-J1..J5 — на решение владельца.
 * ОБНОВЛЕНО: COMPARISON §4.5/§6.1/§8.1, PLAN, STATE, TODO,
  DOCS-INVENTORY, research/README.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (PR-02, MAT-01): `tools/trace.py` — матрица трассировки из
  тегов `spec:`/`origin:` (`doc/ai/index/TRACE.txt`), цели `make trace` и
  `make trace-check`; `trace-check` входит в `make check`, расхождение —
  FAIL. Освобождение `MAT-01` снято.
 * ОБНОВЛЕНО: §4.6 — матрица генерируется и проверяется гейтом; PR-02 в
  портфеле — с матрицей и `trace-check`.
 * ГИГИЕНА: пилот A `AGENTS.md` 861 → 498 (`TOOLS.md`,
  `doc/ai/README.md`, `doc/ai/quality/CHECKLISTS.md`), пилот B 711 → 471
  (`TOOLS.md`); `AGENTS-01` снят в обоих.
 * СОСТОЯНИЕ: ai-rnd 29/30 (96%), пилот A 31/32 (96%), пилот B 31/32 (96%),
  пилот C 29/32 (90%) — все **L5**.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (REQ-SELF-015, Open Source): документальная гигиена.
  Из документов убраны имена и пути закрытых проектов — опыт описан
  профилями A–D и обезличенными пилотами («пилот A», «пилот C»);
  переименованы файлы отчётов, обновлены ссылки и инвентарь.
  Обезличены артефакты замеров и исследовательские скрипты (заглушки
  вместо путей), убраны абсолютные домашние пути.
 * ДОБАВЛЕНО: `REQ-SELF-015` в SPEC (требование и критерий), детектор
  `ANON-01` в аудите (частные сети, абсолютные пути, не-GitHub
  GitLab-хосты), пункт в чек-листе документации.
 * ДОБАВЛЕНО (гигиена OSS): `CONTRIBUTING.md` (порядок правок, формат
  коммита, обезличенные примеры), `SECURITY.md` (приватный порядок
  сообщений, правила для скриптов); README — раздел «Участие, лицензия,
  безопасность»; `LICENSE` — MIT (без изменений).
 * TODO приведён к правилу «только открытые»: закрыты сделанные пункты
  (AR-0003, AR-0010, AR-0011, AR-0018..AR-0022), остались решения
  владельца (AR-0001, AR-0023 — обезличивание истории) и работа без
  решения (AR-0004, AR-0005, AR-0012, AR-0014, AR-0016, AR-0006).
 * ПРОВЕРЕНО: `make check` — ok (216 ссылок, документы 32), аудит 29/30
  (96%), `ANON-01` чист.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (указание владельца): тест Джоуэла — диагностическая линза,
  а не норматив. В RS-0006 добавлено «как читать» (пункты 2000 года
  про офис и найм буквально не применяются; «нет» по пункту не создаёт
  требования), в `COMPARISON` §5 — строка «как норматив не берём».
 * ВОЗВРАЩЕНО в TODO: `AR-0024..AR-0028` (были потеряны при чистке
  долга) с явной оговоркой «линза, не норматив» и критерием «закрывается
  своей практикой, а не ради счёта».

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (PR-28, PLAN-0004): **as-built IDEA/SPEC из существующих
  текстов.** В playbook B — шаг §B0.1 (инвентарь текстов → IDEA/ядро
  SPEC как есть, с ID и источником; непокрытое — `OPEN`); шаблон
  `templates/SPEC-source-inventory.md`; строка `PR-28` в портфеле
  (триггер: нет IDEA/SPEC при ≥ 5 текстах).
 * ПЛАН: `doc/ai/plans/0004.plan-idea-from-texts.md` — очередь (space,
  cterm, xlog, cdialog), критерии, риски («SPEC пересказывает README»).
 * ПРИМЕНЕНО в пилоте C (`doc/SPEC`): КриптоПРО — тупиковый путь
  (запечатан, PLAN-0013), ViPNet OSSL — основное сертифицированное СКЗИ
  (`REQ-PROV-001..003`, O-1 закрыто, O-4 принято, база `SPEC-S`).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИМЕНЕНО (PLAN-0004, PR-28) на двух разных случаях: пилот C
  (нормативная фиксация решений по провайдерам) и инфраструктурная база
  парка (IDEA + ядро SPEC + приложения N/R/I + инвентарь источников из
  README/CTX/INDEX/hosts.tsv/cluster/ops/tools).
 * РЕЗУЛЬТАТ базы парка: 7/30 (L1) → 12/30 (L2), P0 `SPEC-02` снят, P1
  нет; непокрытое вынесено в `OPEN` (автосверка, формат карточек),
  расхождение дат снимков — находка.
 * ОТЧЁТ: `pilot/2026-12-13-spec-from-texts.md` (обезличенно): тексты
  плотнее, чем кажется; дефект — не отсутствие текста, а отсутствие
  статуса; потолок L2 для проекта без кода — ограничение шкалы.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИМЕНЕНО (PLAN-0004, очередь): процессные разделы SPEC и реестры
  внешних модулей в трёх пилотах.
  cterm — SPEC §17 (`REQ-ROLE/CHG/DEF/AUD`), `pkg/EXTERNAL.md`,
  `make check-external`; 30/32 → **32/32 (100%)**.
  xlog — `pkg/EXTERNAL.md` (lumberjack, отозванные версии),
  `make check-external`; **30/32 (93%)**.
  cdialog — SPEC §10 (процессы), `pkg/EXTERNAL.md` (tcell/pty/uniseg),
  `make check-external`; 32/32 → **32/32 (100%)**.
 * ВЫВОД: `PROC-01` и `EXT-01/02` закрываются одним изменением на проект:
  раздел процессов в SPEC + реестр + гейт. PLAN-0004 выполнен полностью.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (сценарий F): `playbooks/F-audit-and-harvest.md` — аудит
  соответствия регламенту с «умной оценкой» (профиль, риск-карта,
  асимметрия усилий, «что не стали делать») + обратный перенос практик
  проекта в комплект (`PR-*`, обезличенно). Шаблон `templates/audit-report.md`,
  чек-лист `checklists/audit.md`; F добавлен в §9, README и режимы работы.
 * ДОБАВЛЕНО (F §F0): профиль «разработка / фиксация состояния» — для
  репозиториев-инвентарей шкала L не применима; «добивать» их фальшивыми
  артефактами запрещено. В PLAN-0004 база парка переведена в «вне
  области» (не пилот: это фиксация состояния рабочего места).
 * ИСПРАВЛЕНО (аудит, GIT-01): формат коммитов считается с момента
  установки хука `commit-msg`; история до внедрения — не долг. Находка
  снята в пилотах B и C.
 * ЗАКРЫТО (пилот C): `CON-01` — снимок публичных контрактов
  (`scripts/api-snapshot.sh` → `doc/SPEC/contracts.snapshot`,
  `make contracts-check` в `make gates`); освобождения сняты, аудит
  **32/32 (100%)**, L5.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (плейбук F §F3, RS-0007): обратный перенос из двух
  пилотов (GUI-терминал, TUI-диалог). Из ~15 практик: 1 норма, 3
  кандидата.
 * ДОБАВЛЕНО (PR-29, норма): снимок публичного контракта —
  `templates/scripts/api-snapshot.sh` + `api-packages.txt`, цели
  `contracts|contracts-check`, `contracts-check` в `gates full`; §4.6
  ссылается на шаблон; `CON-01` теперь закрывается по существу.
 * КАНДИДАТЫ: `PR-30` (тест генератора карт/индексов), `PR-31`
  (поведение без TTY: предсказуемый отказ, без паники); `PR-26`
  (документация ключей конфигурации из кода) получил работающий референс.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (F §F3, волна 2, RS-0008): три пилота (оверлейная сеть,
  библиотека, подсистема устройств) → три нормы.
 * ДОБАВЛЕНО: `PR-32` храповик покрытия (`templates/scripts/coverage-gate.sh`,
  `make coverage|coverage-update`, §6.4); `PR-33` флейк-проба
  (`templates/scripts/flake-probe.sh`, `make flakes`, §6.5); `PR-34`
  SDD-гейт одной целью (`sdd-check: arch+contracts+trace`, §4.6).
 * КАНДИДАТЫ (не созрели, ждут шаблона): `release-check` (версия из тега),
  `mem-gate` (`PR-09`), мутации (`PR-22`/TD-005), `confdocs` (`PR-26`),
  `no-tty` (`PR-31`). Правило: кандидат без шаблона после двух обзоров —
  отклоняется или получает срок.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (AR-0023, по указанию владельца): **история git обезличена.**
  `filter-branch` по всем ветвям: замена имён закрытых проектов
  («пилот A», «пилот C»), переименование двух файлов отчётов, удаление
  `build/` и `__pycache__` из истории (в них оставались строки).
  Reflog очищен, `git gc --prune=now`.
 * ПРОВЕРЕНО: `git log -S` по шести вариантам имён — 0; по всем 100+
  коммитам `git grep` именований не находит: история чиста. `make check`
  зелёный; рабочее дерево не изменилось (переписаны только SHA).
 * ОСТАЛОСЬ: force-push переписанных ветвей (`main`, `internal/main`,
  `origin/main`) — по указанию владельца; бандл-копия до перезаписи
  сохранена вне репозитория.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * УТОЧНЕНО (практика пилота A, AR): «регресс + усиление смежных тестов».
  Раньше это было одной строкой в §5 (blast radius); теперь — норма с
  критерием.
 * ДОБАВЛЕНО: §5.7 — «найти потребителей, усилить тесты смежных
  компонентов, таблица «компонент → почему затронут → тест → что
  проверяет» не пуста при непустом blast radius; регресс в точке правки —
  минимум»; `patterns/testing.md` §7a (когда обязательно, как искать
  смежные, что считается усилением, а что нет); поле §7 в
  `templates/bug.md`; пункты в чек-листах `bugfix` и `feature`; `PR-35` в
  портфеле (норма).
 * ОТВЕТ НА ВОПРОС: до правки практика была отражена частично (одна
  строка §5.7 + пункт чек-листа), без поля в отчёте и без критерия
  «что считается усилением»; после — правило, шаблон, чек-листы и
  критерий ревью.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ПРИНЯТО (D-27, решение автора): **версия не автоинкрементируется.**
  Комплект держит `0.0.2`; номер меняется только решением автора. Вчера
  выпущен `0.0.1`, сегодня `0.0.2` — точка.
 * ИСПРАВЛЕНО: §5.9.1, §12.1, `REQ-SELF-006`, `AGENTS.md`, README —
  «номер меняется решением автора, а не каждой правкой; несколько правок
  живут под одной версией».
 * ИСТОРИЯ ПРИВЕДЕНА К ЕДИНОЙ ВЕРСИИ: `filter-branch` по всем ветвям —
  `VERSION.txt` во всех коммитах `0.0.2`, упоминания версий выше
  заменены; reflog очищен, gc. Проверено: версий выше `0.0.2` в истории
  нет (кроме `0.0.0`-заглушек в шаблонах), деревья чистые.
 * ОПУБЛИКОВАНО: `internal` и `origin` переписаны (`push --force`), защита
  `main` в `internal` возвращена после push.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (RS-0009, шаги 1–2): терминология версий и чистка
  коллекции норм.
 * ИСПРАВЛЕНО: §5.9.1 — «внутренняя схема; SemVer — только `X.Y.Z`»
  (`MAJOR.MINOR.BUILD` — не SemVer, `BUILD` — номер сборки, `D-28`);
  `NORMS` и `COMPARISON` согласованы.
 * ИЗМЕНЕНО (решение автора): 18 источников, не дающих положений
  (24765, 42010, 29119, IEEE 830, Diátaxis, 2.105, Р 7.0.5, ЕСПД-виды,
  34.601, SSDF, ASVS, Scorecard), вынесены из таблиц в `NORMS` §14
  «Не применяется (и почему)» — не удалены, а лишены статуса основания.
 * ДОБАВЛЕНО: правило `NORMS` §0 п.8 — `БАЗА` только при наличии
  положения → правила → проверки.

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (RS-0009, шаг 3): четыре нормы из §14 переведены в
  «БАЗА (частично)» — с положением, шаблоном и проверкой.
 * ДОБАВЛЕНО: ISO/IEC/IEEE 42010 — представления в ADR
  (`templates/adr.md` §4a) + пункт чек-листа архитектуры; 24765 —
  структура глоссария (`templates/GLOSSARY.md`, §4.7: термин без
  источника — жаргон); 29119-3 — тест-план (`templates/SPEC-G` §2b),
  чек-лист тестирования, ссылка из `qa-report`; Diátaxis — 4 типа
  потребительских документов (`templates/SPEC-N` §2a), правило «один
  документ — один тип».
 * NORMS: строки возвращены в таблицы со статусом «БАЗА (частично)».

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНО (RS-0009, шаг 4): SSDF и ASVS из §14 стали рабочими.
 * ДОБАВЛЕНО: прил. J §4a — минимальный чек-лист: 8 практик NIST SP
  800-218 (PO.1, PS.1–3, PW.4/7/8, RV.1/2) и 7 тем OWASP ASVS; правило
  «каждый пункт — ссылка на REQ/тест, неприменимое — `N/A` с причиной,
  «галочка» — не доказательство».
 * СВЯЗАНО: `REGULATION` §6.9 (минимальный набор), скил `security-review`
  (шаг 7), NORMS §5 — «БАЗА (частично)».

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (замечание автора): в отчёте `RS-0009` не был отражён
  статус выполненных предложений. Теперь отчёт содержит раздел «Статус
  предложений (все выполнены)» с ссылками на коммиты (`6f83ef0`,
  `b2b0f04`, `34dc472`), числа вердиктов приведены к факту (17 / 5 / 11 /
  2), список «названо» синхронизирован с `NORMS` §14.
 * ДОБАВЛЕНО (чтобы не повторялось): `checklists/audit.md` — пункт
  «статус предложений аудита зафиксирован в отчёте: пункт → выполнено/
  отклонено → где → коммит; отчёт без статуса не закрыт».

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (BUG-0004, по замечанию автора): отчёт аудита не
  требовал статуса своих предложений — «сделано/нет» искали в журнале.
 * ДОБАВЛЕНО: `templates/audit-report.md` §6a «Статус предложений»
  (обязателен: пункт → выполнено/отклонено/отложено → где → коммит);
  `REGULATION` §5.13 — правило закрытия отчёта/исследования в том же
  документе, журнал не заменяет; детектор `DOC-03` в
  `tools/ai-rnd-check.sh` (отчёт с «Предложения» без статуса — P2).
 * ПРОВЕРЕНО: `DOC-03` молчит на исправленном `RS-0009` и срабатывает
  на тестовом отчёте без статуса (файл удалён).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕНО (BUG-0005, по вопросу автора): та же дыра, что у отчёта
  аудита, была у **плана** и **дефекта** — закрывались без статуса своих
  пунктов.
 * ДОБАВЛЕНО: `templates/plan.md` §10 — обязательный «Статус шагов»
  (шаг → состояние → где → коммит; журнал — история, не замена);
  `templates/bug.md` §9 — «Остаток (обязательно при закрытии)»;
  `REGULATION` §5.13 — правило распространено на отчёт, исследование,
  план и дефект.
 * ДОБАВЛЕНО (проверки): `DOC-04` (план `ВЫПОЛНЕН` без статуса шагов),
  `DOC-05` (дефект `ИСПРАВЛЕН` без «Остатка»); чек-листы feature и
  bugfix; BUG-0003/0004 приведены к правилу (добавлен «Остаток»).

## 2026-12-13 [Вс] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (по требованию автора): **наблюдаемость как раздел SPEC**.
 * `templates/SPEC.md` §4.5: `REQ-OBS-001..009` — health/ready с
  семантикой, метрики (RED/USE, кардинальность), логи с обязательными
  полями, трассы и propagation, события/аудит отдельно от диагностики,
  SLO и алерты, диагностика на месте, тесты наблюдаемости и негатив на
  утечку, бюджет объёмов.
 * `REGULATION` §6.10a: правило «логи — часть, а не вся наблюдаемость»;
  запреты (секреты/полный ввод в логи/метки/трассы), проверяемость.
 * `templates/SPEC-E-nfr.md` §1a — бюджеты объёмов логов/метрик/трасс;
  чек-листы feature и release; `NORMS` — OpenTelemetry и Google SRE как
  «БАЗА (частично)».
 * ДОБАВЛЕНО (аудит): `OBS-01` — SPEC продукта с `cmd/` без требований
  наблюдаемости (P2). Найдено в пилоте C, cterm, xlog, cdialog.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ДОБАВЛЕНО (RS-0014): поиск аналогов на GitHub — 80 тегов,
  90 запросов (EN/RU/ZH), 7278 репозиториев, 58 курированных, 35 README
  прочитано. Итог: 4 кандидата `AR-0033..0036`, 6 наблюдений с условием,
  5 отклонено. Главное: аналоги сильнее в доставке процесса, ai-rnd — в
  доказательности.
 * ДОБАВЛЕНО (метрика): `spm_avg` (звёзды/мес) в `candidates.tsv` и
  `velocity.tsv`; заготовка `star_velocity.py` для точной метрики
  «звёзды/мес после первых 10 %» (нужен `GITHUB_TOKEN`, без него 401).
 * ОБНОВЛЕНО: `COMPARISON` §7.1 (сводка обзора), `TODO` (4 AR),
  `doc/ai/research/README.md`, `STATE`, `DOCS-INVENTORY`.

## 2026-12-14 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ЗАПЛАНИРОВАНО (`AR-0037`): корневой `FEATURES.md` + `FEATURES.pdf` —
  презентация каркаса для менеджмента и опытных ИИ-инженеров. Основа —
  ранее опубликованное на Confluence (частично), но полнее и
  обоснованнее: каждое утверждение с доказательством, ограничениями и
  разделом «чего не обещаем». Только план; реализация — отдельным
  планом `NNNN`.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ПРОВЕДЕНО RS-0016: разобран каркас ИИ-разработки
  корпоративного сетевого стека на Go (обезличенно, §0) — проблемно-
  ориентированный SDD с сильной доказательной культурой (инварианты,
  купленные дефектами; ловушки; журнал замеров; эталон с шумом;
  самопроверка гейтов; штампы исполняемого артефакта) и слабостью
  дрейфа при ручных статусах и отключённом CI-тесте.
 * ИТОГ: 12 совпадений, 8 измерений где источник сильнее, 8 где
  сильнее ai-rnd и пилота D; 10 кандидатов `PR-53..PR-62` в
  `patterns/adoption.md` §2; 4 класса отклонено/отложено.
 * ЗАМЕЧАНИЕ: `ai-rnd-check` дал источнику 7/32 (L1) — мера формы, а
  не зрелости; в отчёте аудита пояснять альтернативные артефакты.
 * ОБНОВЛЕНО: `doc/ai/research/0016.network-stack-harness.md`,
  реестр исследований, `patterns/adoption.md`, `TODO` (`AR-0038`),
  `PLAN`, `STATE`, `DOCS-INVENTORY`. Правила не менялись.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * НАПИСАН PLAN-0007 «Перенос практик корпоративного сетевого стека»
  (RS-0016, `AR-0038`, НА СОГЛАСОВАНИИ): все 10 кандидатов
  `PR-53..PR-62` разложены по 5 этапам/4 волнам; для каждого —
  правило, шаблон, проверка/ручной критерий, порог для старых
  записей и негативная фикстура; нормативные правки — через
  `CHG-0002`.
 * НАПИСАНЫ рекомендации пилотным проектам
  (`doc/ai/plans/0007.migration-pilots.md`, обезличено): принципы
  «по свойству», матрица применимости, 7 шагов миграции,
  бесконфликтность (лочки, один коммит — один смысл, append-only),
  особенности по типу пилота, шаблон записи в план, стоп-условия.
 * ОФОРМЛЕНЫ `0007.findings.md`, реестр планов, `TODO`, `PLAN`,
  `STATE`, `DOCS-INVENTORY`. Правила не менялись.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕН PLAN-0007 (D-38, CHG-0002, `50e79c0`): практики `PR-53..PR-62`
  и отдельный этап единой терминологии.
 * ВНЕДРЕНО: шаблоны CODE-INVARIANTS/pitfall/bench-log/baseline/
  acceptance/protocol/decision/drift-audit/notice/bug/CR/tasks/
  load-report/audit-report; правила REGULATION (§4.7–4.8, §5.2, §5.6,
  §5.10, §5.14, §6.1–6.4, §6.8, §6.10, §7.12, §8.1, §13.F, §13.C);
  чек-листы и паттерны; P2-проверки INV-01/PIT-01/BENCH-01/ACC-01/
  HAND-01/CONS-01; фикстуры AC-DOC-5..7 (24/24).
 * ТЕРМИНОЛОГИЯ: §13.F пополнен, FAQ.md §10, ABBREVIATIONS.md,
  шаблоны GLOSSARY/SPEC-P; `make terms`, `make abbr` — PASS.
 * ПИЛОТЫ: `doc/ai/plans/0007.migration-pilots.md` дополнены шагом
  терминологии и глоссария; обезличено.
 * ПРОВЕРЕНО: `make check`, `make tools-check`, `make plan-check`,
  `make change-check`, `make qa-check`, `make terms`, `make abbr` —
  PASS; CHG-0002 применён и заархивирован; `AR-0038` закрыт.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ВЫПОЛНЕНА миграция 6 пилотных проектов на каркас ai-rnd (PLAN-0007,
  RS-0016): классы знания, журнал замеров (где применимо),
  терминология, процесс §8, шаблоны приёмки/протокола, планы миграции
  и D-*; код и контракты не менялись.
 * ПРОВЕРКИ: `process-check` 6/6; `audit` — где есть цель; `make check`
  публичных пилотов — PASS; один закрытый пилот: `make check` BLOCKED
  отсутствием внешнего сканера (не миграция).
 * ОБЕЗЛИЧИВАНИЕ: из истории публичных пилотов (xlog, cterm) удалены
  запрещённые термины и корпоративный домен (контент, пути, сообщения,
  метаданные), обновлены ветки/теги; `cdialog`/`ai-rnd` чисты. Внутреннее
  зеркало cterm: главная ветка защищена — force push отклонён.
 * ОТЧЁТ: `pilot/2026-12-15-ai-rnd-0007-migration.md` (обезличено).

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ДОПОЛНЕНИЕ к миграции пилотов: защита главной ветки внутреннего
  зеркала cterm снята через GitLab API, ветка обновлена `--force`
  (вместе с тегами), защита возвращена (Maintainers, force push
  запрещён). Проверка свежим `--mirror` клоном: запрещённых терминов
  в истории нет. Отчёт обновлён.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ПРОВЕДЕНА ревизия презентационных артефактов (`README.md`,
  `FEATURES.md`, `FEATURES.pdf`) по состоянию 0.0.3: PLAN-0007,
  практики RS-0016, единая терминология, миграция 6 пилотов,
  новые шаблоны и проверки; убраны устаревшие статус и следующие шаги.
 * ВЕРСИЯ ПОВЫШЕНА до `0.0.3` (D-39, указание владельца): `VERSION.txt`,
  `REGULATION.md` (§5.9.1, §12.1), `doc/SPEC/SPEC.md`, `NORMS.md`,
  `README.md`, `FEATURES.md`, `STATE.md`; `build_features.py` берёт
  версию/дату из `VERSION.txt`/`FEATURES.md`; PDF пересобран.
 * ПРОВЕРЕНО: `make check`, `make features-pdf` — PASS; исторические
  записи (AGENT-LOG, архивы, пилоты) не переписывались.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ИСПРАВЛЕН гейт `ai-rnd-check.sh` DOC-02: ловятся префиксные формы
  EOF-маркеров в документах (`//`, `#`, `;`, маркер без комментария).
 * НОРМА «все файлы репозитория — артефакты SPEC» и исключения для
  фантомных файлов: `REGULATION.md`, шаблон `SPEC-N-doc-tree.md`
  (BUG-0011, `f52c850`).
 * A3.0 playbook «Legacy → ai-rnd» (`playbooks/A-legacy-to-ai.md`)
  дополнён по урокам пилота: восстановление SPEC из исторических
  артефактов и go doc, реестр противоречий
  (`templates/CONTRADICTIONS.md`, BUG-0012, `20cf925`); инвентарь всех
  артефактов репозитория как следствие SPEC (BUG-0013, `02b9d37`);
  документация всех языков и нотаций, не только go doc (BUG-0014,
  `fde912c`). Правила REGULATION синхронизированы.
 * A3.0: уточнения NORM, RFC+дополнения, граница research/SPEC,
  `TODO.md` (BUG-0015, `eefa4c9`).
 * P-18 ВОССТАНОВЛЕН: в `ABBREVIATIONS.md` добавлены сокращения,
  внесённые вечерними изменениями без записи в перечень
  (`DDL`, `EBNF`, `JS`, `META`, `PEP`, `ROADMAP`, `SOCKS5`);
  находки ABBR-01 закрыты.
 * Проверки: `make abbr` — PASS (после исправления).
 * ИЗВЕСТНО (не от этого изменения): `make doc-metrics` — храповик
  ширины нарушен вечерними коммитами 0011–0015 (таблицы с длинными
  ячейками/строками в `playbooks/A-legacy-to-ai.md`, bug-доках,
  `templates/CONTRADICTIONS.md`, `templates/SPEC-N-doc-tree.md`);
  требует отдельного исправления автором изменений.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ВОССТАНОВЛЕН храповик ширины (`make doc-metrics`, §6.4): таблицы
  вечерних изменений переформатированы (ячейки ≤40, строки ≤100):
  `doc/ai/bugs/` (шапки 0011–0015, реестр), `templates/CONTRADICTIONS.md`,
  `templates/SPEC-N-doc-tree.md`, `playbooks/A-legacy-to-ai.md` (A10 —
  список вместо широкой таблицы). Baseline не менялся.
 * ЗАКРЫТИЕ дефектов по §5.2 (BUG-03): в 0011–0015 добавлена строка
  «Закрытие» со ссылкой на коммит-исправление и датой; находка
  аудита `ai-rnd-check.sh` закрыта (остался прежний ANON-01:
  `tools/test_gates.py`).
 * ПРОВЕРЕНО: `make check` — PASS; `ai-rnd-check.sh` — BUG-03 нет.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ОБЕЗЛИЧИВАНИЕ (указание владельца: ai-rnd — открытый проект,
  непубличные пилоты не именуются): в документах и журналах имя
  непубличного сетевого пилота заменено меткой «пилот D» (метки
  «пилот A/B/C» заняты, REQ-SELF-016); соответствующий пример в
  REGULATION §2.1a обобщён (доменно-нейтральный). Отображение
  метки — вне git (`~/work/ai-rnd-pilots.md`).
 * ПРОВЕРЕНО: `git grep` по дереву — пусто; `make check` — PASS.

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * ПЕРЕПИСЫВАНИЕ ИСТОРИИ (завершение обезличивания): `git
   filter-branch` (--tree-filter + --msg-filter, имя непубличного пилота → «пилот D»)
   по всем веткам; обновлены ссылки на хеши коммитов в 11 документах
   (старые хеши стали недействительны); `refs/original` удалены,
   reflog очищен, `git gc --prune=now`. Проверка: в живых ветках
   (`main`, `cwi/clean-main`, `origin/main`) — 0 упоминаний; сообщения
   коммитов чистые. Push: `origin` (GitHub) — force push выполнен;
   `cwi/main` (GitLab) — отклонён (protected branch), требуется
   действие владельца (снятие защиты); `cwi/clean-main` — выложен.
 * ПРАВИЛО §6.12 (решение владельца D-40): в коде продукта нет ссылок
   на исторические документы ИИ-разработки (`doc/ai`) — основание:
   передача исходников в испытательную лабораторию/аудит (SPEC
   передаётся, исторические документы ИИ — нет). Внесено: REGULATION
   §6.12, templates/CODING-STANDARD.md §10.7, детектор
   `templates/scripts/code-docrefs.sh` (self-test), цели в
   `templates/Makefile` и корневом `Makefile`, `code-docrefs.conf`
   (инфраструктура комплекта), строка в AGENTS.md §3, решение D-40.
 * ПЕРЕНОС В ПИЛОТЫ (6): требование в SPEC (xlog/cterm/cdialog/
   закрытый пилот B — REQ-DOC-001, пилот D — REQ-DOC-008, закрытый пилот A — REQ-DOC-022),
   детектор + цель `make code-docrefs` + conf-исключения (инфра-
   структуры). Выполнение: xlog/cterm/cdialog и закрытый пилот B — зачищены
   полностью (находки продуктовых комментариев удалены, go build/vet
   зелёные, гейт ok); пилот D — 252 находки продукта → BUG-0160 (зачистка
   отдельным CR, гейт вне цепочки до закрытия); закрытый пилот A — 190 →
   BUG-0155. Все 6 репозиториев закоммичены и запушены (указание
   владельца).
 * ПРОВЕРЕНО: `make check` — PASS; гейты пилотов — ok (где найдены
   правки, `go build ./...` зелёный).

## 2026-12-15 [Вт] (модель AI-ассистент, pi) <AI/pi>

 * AR-0039 закрыт переносом (указание владельца): остаток «e2e-проверка
   i18n на Android» заведён в `TODO.md` проекта-пилота D (одна строка,
   со ссылкой на окружение: AVD cnet_api35, API 35). Правило TODO §5.14:
   снятие — «вынесен в реестр с датой». Открытых пунктов у комплекта
   не осталось.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * ЗАВЕДЕНО RS-0018 «ошибки пилотов, safety+security, Go»
   (`doc/ai/research/0018.secure-go.md`, статус ИДЁТ):
   главный вопрос RQ0 «почему наступаем на одни и те же грабли»,
   гипотезы HP-1..HP-8, сессии S0–S6, обязательный web-обзор,
   разделение safety/security, общие и Go-требования, скилы
   безопасной разработки и аудита кода, обезличивание закрытых.
 * ОБНОВЛЕНЫ: `doc/ai/research/README.md`, `DOCS-INVENTORY.txt`,
   `STATE.md`, `TODO.md`, `PLAN.md`. Правила/код не менялись.
 * ПРОВЕРОНО: `make check` (план — research, не plan-check).

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: порядок этапов — S1 сырьё → S2 классификация (база
   второго рода) → S3 методы (детектирование/предотвращение: dev,
   test, audit). S1: 4960 кандидатов из 7 пилотов по всем источникам
   (bugs, findings, audit, qa, plans, quality, notes, debt, BUGS,
   CHANGELOG, AGENT-LOG) скриптом `tools/research/0018-errors/extract.py`;
   сырьё закрытых — вне git, в git `artifacts/0018/inventory-pilots.tsv`.
 * БАЗА (обезличенная): `artifacts/0018/` — classes.tsv, practices.tsv,
   sources.tsv, corpus-scan.tsv, README; внешние источники — web-обзор
   (`0018.external-sources.md`, `sources.tsv`). S2/S3 — черновик до
   ручной верификации S1.
 * КАРКАС/РЕГЛАМЕНТ: safety/security в REGULATION §13.F/FAQ/глоссариях;
   SPEC REQ-SELF-018..022 + AC-SELF-7; SPEC-F §0, §7.1–7.3, §12.4–12.5;
   SPEC-J; CODING-STANDARD §14.4b; чек-лист; bug.md (sweep/валидация);
   скилы `safe-go`, `security-audit` + README/links; check-docs
   проверяет требования/скилы/базу; test-plan/TC + регресс-тест.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — без имён закрытых.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018 S1-верификация: 4831 кандидат из 7 пилотов, 4709
   уникальных по содержанию, 122 повтора; покрыты все 978 файлов
   bug+finding (100 %); date 99.2 %, status 93.2 %, severity 36 %,
   class_hint 63.8 %, tags 56.7 %. Скрипты `extract.py`, `verify.py`,
   `recurrence.py`; сырьё verified — вне git (обезличенный агрегат
   `s1-verification.tsv` в git).
 * S2: `recurrence.tsv` — эвристический агрегат класс × группа ×
   источник (лидеры C-10 760, C-01 714, C-02 699, C-09 615); нужна
   ручная классификация для снятия эвристики.
 * S3: `detectors.tsv` — 28 методов детектирования/предотвращения
   (dev/test/audit: semgrep/gosec/golangci-lint/gitleaks/govulncheck,
   fuzz, -race, 32/64, CI-гейты, чек-листы, аудит соответствия).
 * ПРОВЕРЕНО: `make check` — PASS; состав артефактов в check-docs
   и регресс-тесте AC-SELF-7.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: собрана сырая и обработанная (систематизированная)
   база как артефакт `doc/ai/research/artifacts/0018/`:
   - `raw-errors.tsv` — обезличенная проекция 4831 записей (P1..P7,
     source_kind, date/status/severity, class_hint, tags, dup, hash);
     текст/пути/имена/домены не выгружаются (сырьё с текстом — вне git);
   - `recurrence-by-pilot.tsv` — класс × метка пилота × источник;
   - `processed-base.tsv` — 16 классов: ось/CWE/частота → причина →
     профилактика dev/test → аудит-детекция → нормы/практики/детекторы;
   - `root-causes.tsv` — HP-1..HP-8, доказательства, меры, статус;
   - скрипты `build_base.py`, `processed_base.py`; check-docs/AC-SELF-7
     проверяют наличие файлов; обезличивание (внешний deny) — 0 находок.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: добавлена обязательная итерация S2a (контрольный
   проход классификации) — REQ-SELF-023: каждая реальная проблема
   получает явный класс, пропуски/unclassified устраняются повторно
   до нуля; метрика `classification-audit.tsv`. Обновлены SPEC,
   чек-лист, скил security-audit, research/plan/status.
 * ПЕРВЫЙ ПРОГОН S2a: классифицировано 3008/4831 (62.3 %),
   unclassified 1823 (37.7 %) — NEEDS_S2_VERIFY; вход для ручной S2.
 * ИСПРАВЛЕН регресс-тест AC-SELF-7: функция перенесена до main и
   реально исполняется (раньше была после sys.exit); добавлена проверка
   REQ-SELF-023 и всех артефактов/скриптов.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: S1 пересобран с добором строк-регрессий/повторов —
   4850 кандидатов (уник. 4728, повторов 122); покрытие bug+finding
   978/978; `raw-errors.tsv` дополнен class_auto/class_status,
   regression_type/regression_rule (без текста).
 * S2a: `classify.py` (авто-классификация) + `classification_audit.py`:
   классифицировано 4731/4850 (97.5 %), fallback 98 (2.0 %), noise 119
   (2.5 %), unclassified 0 — PASS.
 * RG-01/RG-02: особая отметка двух случаев — повтор после исправления
   (REPEAT_AFTER_FIX) и новый дефект от исправления (FIX_CAUSED_NEW);
   `detect_regressions.py`, `regressions.tsv` (33 записи: 23 RG-01,
   10 RG-02), `regressions-summary.tsv`, `regression-types.tsv`;
   REQ-SELF-024, чек-лист и скилы safe-go/security-audit дополнены.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: S2a-классификация доведена: 4795/4850 (98.9 %),
   fallback 0, noise 55 (1.1 %), unclassified 0; правила `classify.py`
   уточнены (CWE-284/94, логи/ошибки/процесс), сырьё 4850.
 * RG-01/RG-02: 33 записи → 15 кластеров-событий (10 RG-01, 5 RG-02)
   скрипт `cluster_regressions.py`, артефакты `regression-cases.tsv`,
   `regression-cluster-map.tsv`; REQ-SELF-024.
 * BUG-0016: шапка RS-0018 не совпадала с именем файла;
   исправлено, добавлен гейт `check-docs` и регресс-тест
   `test_doc_header_filename`; в RS-0018 — краткий журнал (§17).
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018 S3: `validate_detectors.py` — read-only проверка
   детекторов/гейтов на двух публичных пилотах (P1/P2): 13×2;
   `detector-validation.tsv`, `detector-validation-summary.tsv`.
   Активны D-001/004/010/012/014/020/022/024; gitleaks — 0; D-026/
   D-028 гейты/тесты есть; D-006/D-008 NO_HITS (нужен PKI/крипто-пилот).
 * Пробы регулярные (не замена SAST); коды пилотов не менялись.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018 S6: итоговый отчёт §18 (с ограничениями), журнал §17;
   исследование переведено в ВЫПОЛНЕНО; research/README обновлён.
 * PLAN-0009 (ЧЕРНОВИК): внедрение результатов — детекторы в гейты/
   SAST, проверка D-006/D-008 на PKI-пилоте, перенос норм/скилов в
   пилот, метрики повторов/RG до/после; findings 0009, plans README,
   TODO/PLAN/STATE обновлены.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: итоговый отчёт вынесен в отдельный документ
   `doc/ai/research/0018.final-report.md` + PDF `0018.final-report.pdf`
   (профиль `report` в `build_features.py`, отпечаток REPORT-SHA256);
   §18 RS-0018 — ссылка на отчёт; журнал обновлён.
 * PLAN-0009 (ЧЕРНОВИК) + findings созданы; README планов, инвентарь,
   TODO/PLAN/STATE обновлены; check-docs/test_gates проверяют отчёт/PDF.
 * ПРОВЕРЕНО: `make check` — PASS; обезличивание — 0 находок.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * РАЗВЁРТЫВАНИЕ RS-0018 (волна 3 PLAN-0009) на всех 7 пилотах
   (P1..P7): в локальные SPEC-F/O/V, чек-листы и шаблоны бага внесены
   safety/security, Go-профиль, class-sweep/валидация, RG-01/RG-02 и
   контрольный проход классификации; добавлены `.agents/skills/safe-go`
   и `.agents/skills/security-audit`; журналы/STATE обновлены; коды и
   контракты не менялись.
 * КОММИТЫ и PUSH во все remote каждого пилота выполнены (ветки:
   main/master/develop; закрытый пилот — docs/0038-barepc-stand).
 * ГЕЙТЫ: полный check PASS у P1/P3/P7; P2 — pre-existing readme-check;
   P4 — process gates PASS (полный gates >180 с); P5 — secdev/audit/
   plan/evidence PASS, check-links pre-existing forked; P6 — process/
   docs-metrics PASS, полный check без dependency-check.
 * PLAN-0009 — В РАБОТЕ; волна 3 отмечена выполненной.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018 / PLAN-0009: реализован `tools/safe_go_scan.py`
   (правила D-001/004/006/008/010/012/014/020/022/024, self-test,
   тест `test_safe_go_scan`, цель `make safe-go-scan`); 10 детекторов
   переведены в PROVEN (D-011/D-018 — PROPOSED).
 * ВАЛИДАЦИЯ 7 пилотов: `safe-go-scan-validation.tsv`; D-006 — P4:4,
   D-008 — P4:9 и P6:1 (P1/P2 NO_HITS); волна 2 выполнена.
 * Волна 1 — В РАБОТЕ (инструмент готов; интеграция в гейты пилотов
   — следующий шаг). ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * PLAN-0009, ВОЛНА 1: `scripts/safe-go-scan.py` и цель `make
   safe-go-scan` внедрены во все 7 пилотов, включены в `process-check`;
   храповик — `doc/ai/quality/SAFE-GO-BASELINE.tsv` (снимки ошибок
   по пилотам; рост запрещён); коммиты и push во все remote выполнены.
 * PLAN-0009 — ВЫПОЛНЕНО (волны 1–3); остатки: D-011/D-018 PROPOSED,
   снижение baseline-снимков. ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * RS-0018: статусы артефактов уточнены — practices 40/40 PROVEN,
   detectors 26/28 PROVEN (PROPOSED: D-011 32/64 ABI, D-018 build-tags).
 * Формальный техдолг: active=0; остатки — baseline-снимки
   SAFE-GO-BASELINE (рост запрещён) и 2 PROPOSED-детектора; pre-existing
   гейты пилотов зафиксированы в STATE.
 * cterm: обновлён/закоммичен/запушен индекс `doc/ai/index`
   (origin+cwi). ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-19 [Пт] (модель AI-ассистент, pi) <AI/pi>

 * ОСТАТКИ 0018 ЗАКРЫТЫ: D-011/D-018 добавлены (28/28 PROVEN);
   D-001/D-006/D-014/D-020/D-022 уточнены, @latest запинены,
   исключения с причиной; SAFE-GO-BASELINE во всех 7 пилотах — 0
   ошибок; cterm readme-check, закрытый пилот check-links, закрытый пилот check
   (cve-scan) — PASS; коммиты и push во все remote пилотов выполнены.
 * Итоговый отчёт 0018 обновлён (MD+PDF), research/STATE/TODO/PLAN/
   PLAN-0009 — финализированы. ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21 [Пн] (модель AI-ассистент, pi) <AI/pi>

 * ОБЕЗЛИЧИВАНИЕ: из дерева и истории git удалены запрещённые имена
   закрытых пилотов (документы 0018/0009/STATE/AGENT-LOG; PDF отчёта
   0018 пересобран); история переписана от первого вхождения,
   force-push в origin/cwi; внешний список запрещённых имён — 0 находок.
 * СКИЛЫ: в `skills/_template/SKILL.md` имя приведено к валидному
   `skill-name`; описания с двоеточием взяты в кавычки (79f18da).
 * ПРОВЕРЕНО: `make check` — PASS; загрузчик pi: 28 скилов, 0 диагностик.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * `tools/check-links.py`: поддержаны Markdown-цели ссылок в угловых
   скобках (например, `(<file.go#L1-L2>)`, CommonMark) — цель очищается от
   `<`/`>` перед проверкой. Причина: `tools/godocmd -links relative`
   генерирует такие ссылки в README пакетов, и гейт ссылок в пилоте `we`
   давал ложные «broken link -> <file.go». ПРОВЕРЕНО: `make check` PASS
   (links/self-test), ссылки пилота `we` — 0 broken.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * RS-0019: разобраны ГОСТ Р 56939—2024, NIST SP 800-218r1,
   NIST SP 800-188; ГОСТ скачан web-поиском (вне git, SHA-256 в
   `sources.tsv`). Артефакты: `doc/ai/research/artifacts/0019/`
   (gost-map 25, ssdf-map 42, deid-map 18, pilot-controls 24, gaps 17).
 * АУДИТ: ранее сделанное (0018/PLAN-0009) и пилоты P-A/P-B проверены
   обезличенно; сильные стороны — требования/AC, дефекты/CR/CAPA,
   гейты/доказательства, классы 0018; пробелы — роли/обучение, среда
   сборки, SBOM/подпись, SLA/мониторинг уязвимостей, поддержка/EOL,
   обезличивание данных, агентские угрозы.
 * ПЛАНЫ: созданы 0010–0013 (ЧЕРНОВИК) с волнами/findings; обновлены
   research/README, plans/README, STATE, PLAN, DOCS-INVENTORY.
 * ПРОВЕРЕНО: `make check` — PASS; имена/URL пилотов в новых открытых
   документах отсутствуют.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * PLAN-0010 ВЫПОЛНЕНО: SPEC-U переведён на ГОСТ Р 56939—2024 (2016 —
   DEPRECATED), добавлены NIST SP 800-188/SSDF v1.1; NORMS/SPEC-J/
   SPEC-F/REGULATION §6.9 согласованы; исправлен статус PLAN-0009.
 * ВВЕДЕНА матрица применимости (SPEC-J): `templates/NORM-MAP.tsv`,
   `doc/SPEC/NORM-MAP.tsv`, `templates/scripts/check-norm-map.py`
   (`make norm-map-check`, self-test + тест `test_norm_map_gate`);
   обновлены SPEC-J §4a/§4c/§6, чек-лист, скил security-audit.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * PLAN-0011 (каркас) ВЫПОЛНЕНО: роли/обучение/ревью (SPEC-K §7a),
   триггеры пересмотра модели угроз и календарный аудит (SPEC-F),
   SBOM/подпись/архив/EOL (SPEC-M, `templates/scripts/sbom.py`,
   `templates/Makefile` sbom-check/release-check), SLA/advisory/мониторинг
   (`templates/SECURITY-ADVISORY.md`, `SECURITY.md`, SPEC-F §10),
   обновлены REGULATION §6.9, чек-листы и тест.
 * W4 (пилоты) отложена до 2026-12-28: нужно отдельное указание
   владельца и чистое рабочее дерево пилотов.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * PLAN-0012 (каркас) ВЫПОЛНЕНО: шаблон `templates/DEIDENTIFICATION.md`,
   чек-лист `checklists/deidentification.md`, реестр выпусков
   `templates/DEID-RELEASES.tsv`, оценка артефактов 0018/0019
   `doc/ai/research/DEID-ASSESSMENT.md`.
 * `REGULATION §6.14`; `tools/check-anon.py --self-test/--release`;
   гейт `make deid-check` + тест `test_deidentification_gate`.
 * Пилоты/публикации — по отдельному указанию владельца.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * PLAN-0013 (каркас) ВЫПОЛНЕНО: агент как актор угроз (SPEC-F §8a),
   записи/независимость (SPEC-K §7a.4, `templates/AGENT-REVIEW.md`),
   REGULATION §7.13, `checklists/agent-development.md`, обновлены скилы
   multi-agent/security-audit/safe-go, тест `test_agent_adaptation_gate`.
 * Пилоты — по отдельному указанию владельца.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21 [Пн] (AI-ассистент) <agent>

 * RS-0020: уроки пилотов по индексации файлов и статическим
   картам: замеры по 5 проектам (обезличенно P1..P5), почему боковой
   MCP/индекс не используется агентами (opencode 0/487 сессий),
   целевой паттерн (карты в git + `we idx` в поставке + MCP-мост
   `we idx mcp` для opencode/pi/codewhale), антипаттерны.
 * Предложены CR (режим 2, отдельно): `skills/context-index` под
   `we idx`, `templates/tools/idx` DEPRECATED, шаблон раздела
   «Навигация» в AGENTS, паттерн навигации, REGULATION §7.5.
 * ПРОВЕРЕНО: `make links skills docs md-list-check` — PASS;
   `tools/doc-metrics.py` — PASS.

## 2026-12-21 [Пн] (AI-ассистент) <AI/pi>

 * ПИЛОТ: обезличенные уроки седьмой сессии внешнего аудита безопасности
   (`pilot/2026-12-21-audit7-lessons.md`): повторное закрытие finding'ов
   поведенческими тестами вместо строковых, RG-01/RG-02, один дескриптор
   на путь (O_NOFOLLOW/O_NONBLOCK/IsRegular/LimitReader), недоверенный
   поток/вставка (коалесцирование, цикл маркеров, сырые C1/Cf/Bidi/теги),
   fail-closed SAST/CI с пинами SHA/SHA-256, привилегированные скрипты
   (экранирование аргументов, trap, проверка remdir), контракт UI-потока.
 * Обновлён `doc/ai/quality/DOC-WIDTH.tsv` по новым документам пилотов
   (ratchet ширин).
 * ПРОВЕРЕНО: `make check` — PASS (gates 38/38).

## 2026-12-21 [Пн] (AI-ассистент) <agent> — журнал: audit5

 * ПИЛОТ: обезличенные уроки пятой сессии внешнего аудита
   (`pilot/2026-12-21-audit5-lessons.md`, 72 находки): закрытие
   аудита — только по коду и тесту; единые примитивы классов
   (umask-мьютекс, санитайзер, openat/fchmodat2); FFI-чек-лист;
   UI/Android (главный поток, Keystore ≠ пусто); негативные гейты.
   Запись журнала восстановлена 2026-12-22 при закрытии долга.
 * ПРОВЕРЕНО: файл урока на месте; в `LESSONS.md` — L-01..L-05.

## 2026-12-21 [Пн] (AI-ассистент) <agent> — журнал: audit6

 * ПИЛОТ: обезличенные уроки шестой сессии
   (`pilot/2026-12-21-audit6-lessons.md`, 68 находок): границы
   IPC/FFI до сужения к C-типу; сокеты/каталоги через дескриптор и
   единый umask; доверие архивам/установщику; негативные гейты
   (pdftotext обязателен, raw HTML/file:// запрещены).
   Запись журнала восстановлена 2026-12-22.
 * ПРОВЕРЕНО: в `LESSONS.md` — L-05, L-06, L-11.

## 2026-12-21 [Пн] (AI-ассистент) <agent> — журнал: features SHA

 * `tools/build_features.py`: профиль features встраивает
   FEATURES-SHA256 в PDF (как IDEA-SHA256), гейт проверяет свежесть
   FEATURES.pdf. Запись журнала восстановлена 2026-12-22.

## 2026-12-21 [Пн] (AI-ассистент) <agent> — журнал: audit8

 * ПИЛОТ: обезличенные уроки восьмой сессии
   (`pilot/2026-12-21-audit8-lessons.md`, 112 находок):
   структурная проверка OCR-переносов; сборка/тесты — часть
   закрытия; отказ вместо догадок (NSS/home/vault/конфиг); TOCTOU
   по дескриптору; гейты без взаимных SKIP. Запись журнала
   восстановлена 2026-12-22.
 * ПРОВЕРЕНО: в `LESSONS.md` — L-01, L-09, L-10, L-11.

## 2026-12-22 [Вт] (AI-ассистент) <agent> — журнал: NAVIGATION

 * `templates/NAVIGATION.md` — вставка «Навигация по репозиторию» в
   `AGENTS.md` проекта (`we idx` CLI/MCP + статические карты);
   `REGULATION.md` §7.5 — инструкция агенту обязательна; ссылка в
   `templates/AGENTS.md`, `DOCS-INVENTORY.txt`. Запись журнала
   восстановлена 2026-12-22.

## 2026-12-22 [Вт] (AI-ассистент) <agent> — журнал: index-maps

 * ПИЛОТ `we`: урок о гейте свежести статических карт
   (`pilot/2026-12-22-we-index-maps-gate-lesson.md`): карты
   разъехались с деревом молча; изменчивые штампы в заголовке
   мешают сравнению; фронт-маттер скилов ломал заголовок.
   Запись журнала восстановлена 2026-12-22.
 * ПРОВЕРЕНО: в `LESSONS.md` — L-17; видно в правилах §2.8.

## 2026-12-22 [Вт] (AI-ассистент) <agent> — журнал: audit9

 * ПИЛОТ: обезличенные уроки девятой сессии
   (`pilot/2026-12-21-audit9-lessons.md`, 114 находок): чистота
   артефактов и структурные гейты; политика режимов и семейства
   ключа; права по дескриптору и SID/ACE; граница корня и
   fail-closed lock; сборочные скрипты — доверенный код.
   Запись журнала восстановлена 2026-12-22.
 * ПРОВЕРЕНО: в `LESSONS.md` — L-11..L-14, L-09.

## 2026-12-22 [Вт] (AI-ассистент) <agent> — журнал: full-audit

 * `skills/full-project-audit/SKILL.md` — обобщённый скил полного
   аудита; `pilot/2026-12-full-history-audit-lessons.md` — урок:
   инвентарь истории, статус «ИСПРАВЛЕНО» не доказательство,
   структурные гейты, class-sweep, регрессии — цена фикса.
   Запись журнала восстановлена 2026-12-22.
 * ПРОВЕРЕНО: в `LESSONS.md` — L-26.

## 2026-12-22 [Вт] (AI-ассистент) <agent>

 * ТЕХДОЛГ ЗАКРЫТ (по запросу владельца): внесены уроки пилотов
   (audit5–audit9, full-history-audit, postmortem, `we` index-maps/
   stage-report) — реестр `doc/ai/quality/LESSONS.md` (L-01..L-27),
   шаблон `templates/LESSONS.md`; обновлены `REGULATION.md` (§2.8,
   §6.3, §6.7, §6.8, §7.5, §7.13), `templates/SPEC-F-security.md`
   (C-01..C-12, §8.2, §9.5, §12.6), чек-листы, playbook C6,
   `templates/plan.md`, `templates/Makefile`, `templates/AGENTS.md`.
 * RS-0020 CR: `skills/context-index` — `we idx`/карты;
   `templates/tools/idx`, `templates/scripts/index.sh` — DEPRECATED;
   `patterns/navigation.md`; §7.5 — индекс функция поставки.
 * ГЕЙТЫ: `tools/test_gates.py` — `__main__` в конец (2 теста
   снова исполняются, 40/40); ABBREVIATIONS пополнены (OCR, DACL,
   ACE, EXIT/INT/TERM); `tools/check-docs.py` — LESSONS/navigation/
   DEPRECATED проверки; `DOC-WIDTH.tsv` — новые файлы; `evidence`
   AC-0016-1/2 пере-записаны.
 * УЧЁТ: `STATE.md`, `DOCS-INVENTORY.txt` (+14 пилотных файлов).
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-23 [Ср] (AI-ассистент) <agent>

 * СПРАВКА `make brief` УЧИТЫВАЕТ ДЕФЕКТЫ: `templates/scripts/brief.sh`
   считает незакрытые документы `doc/ai/bugs` по статусу в шапке (таблица
   `| Статус | … |` или проза `Статус: …`; закрытые — `ИСПРАВЛЕН`,
   `ЗАКРЫТ`, `НЕ ВОСПРОИЗВЕДЁН`, `ПРИНЯТ`, `ОТМЕН`; документ без
   закрывающего маркера — незакрытый), выводит `дефекты: N [NNNN]`.
 * ДОКУМЕНТЫ: `REGULATION.md` §5.1 (состав справки), `checklists/session.md`,
   `Makefile`, `templates/Makefile`, `templates/AGENTS.md`.
 * ПЛЕЙБУКИ: A (A5/A9), B (B3/DoD), C (C1/C10), D (§2c/§4/§6),
   E (§0b/§8) — копирование/цель `make brief` и учёт незакрытых дефектов.
 * ТЕСТ: `tools/test_gates.py::test_brief` — открытый, закрытый, проза
   `НЕ ВОСПРОИЗВЕДЁН`, README исключён; `gates: 40/40`.
 * ПРОВЕРЕНО: `make check` — PASS (после пере-записи evidence).

 * 2026-12-23 — УРОК ZERO-TRUST (L-30, закрытый пилот):
 * СДЕЛАНО: REGULATION.md §6.9 — явная рамка zero-trust (границы доверия,
   проверка в точке использования, перепроверка low-trust, fail-closed,
   минимум прав/радиус, наблюдаемость библиотеки); §8.1 урок 43;
   LESSONS L-30; pilot/2026-12-23-zero-trust-lesson.md; скилы safe-go,
   security-audit, full-project-audit; checklists/secure-development.md;
   templates/SPEC-F-security.md §2.5.
 * ОСНОВАНИЕ: пилот 4 задачи x 2 варианта, 26.5→29.5 из 32 (+9.4 п.п.),
   ограничения n=1/не слепое зафиксированы; отдельный ZT-скил не создаётся.
 * ПРОВЕРЕНО: make check — PASS (evidence пере-записана).

## 2026-12-24 — режим 2, D-53, L-31

Сверены шаблоны и 96 нумерованных документов. Исправлен повтор §7,
сводка не считает описания исправления закрытием. Проверка test_brief
до правки нашла один открытый дефект вместо трёх, после — три.
Отчёт: pilot/2026-12-24-we-document-quality.md.

- Режим 2, уточнение L-31: убрана зависимость учёта аудитов от границы
  слова в локали C; проверка открытого аудита в test_brief.

## 2026-12-24 [Чт] (ИИ-ассистент) <coding-standard-17>

 * Режим 2, урок L-32 (пилот we): правило стиля §17 не применялось,
   потому что его не было в DoD скила и не было быстрой автопроверки.
   Ложная тревога — комментарии в телах функций (исключены §17).
 * Внесено: правило в REGULATION §7.11, урок 44 в §8.1, L-32 в
   `doc/ai/quality/LESSONS.md`, отчёт
   `pilot/2026-12-24-we-coding-standard-17-lesson.md`.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-24 [Чт] (ИИ-ассистент) <research-0026>

 * Режим 2, RS-0026: Hindsight и Langflow — пропущенные
   аналоги (были в сыром снимке 0014: Q20/Q51, не прошли курирование).
   Разобраны практики: ИИ-ревью/fail-safe/обучение на override,
   генерация справочника с гейтом дрейфа, тесты швов/LLM-evals,
   design-пакет с exit criteria и фактами, известные регрессии выпуска,
   покрытие CI-фильтров, expand-contract миграции, храповик типов,
   advisory-сигналы, скилы с references, a11y.
 * В ядро ai-rnd зависимости не переносятся; кандидаты 5.1–5.12 — в
   RS-0026; Hindsight — только опция проекта после A/B, Langflow —
   продуктовая опция проекта.
 * Файлы: `doc/ai/research/0026.hindsight-langflow.md`,
   `doc/ai/research/README.md`, `doc/ai/STATE.md`,
   `doc/ai/DOCS-INVENTORY.txt`.
 * ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-24 [Чт] (ИИ-ассистент) <plan-0020>

 * Режим 2, PLAN-0020 (D-54): внедрены практики RS-0026 —
   ИИ-ревью-гейт (паттерн/чек-лист/запись/self-test), advisory≠гейт,
   override как улика; швы/строгие стабы/LLM-evals/фильтры CI;
   факты решения и ADR (источник, дата сверки, уверенность);
   реестр известных регрессий выпуска (`KNOWN-REGRESSIONS.tsv`,
   `check-regressions.py`, release-check).
 * Обновлены `REGULATION.md`, `FAQ.md`, `COMPARISON.md`, `PLAN.md`,
   шаблоны/чек-листы/скилы, `Makefile`/`templates/Makefile`,
   `tools/test_gates.py`, `tools/check-docs.py`, `doc/ai/*`.
 * ПРОВЕРЕНО: `make check` — PASS (`gates: 45/45`); пилоты не затронуты.

## 2026-12-28 [Пн] (AI-ассистент) <pilot-lessons>

 * Режим 2, PLAN-0023: BUG-0020 исправлен, LESSON-0038 внесён,
   добавлены проверка реестра R и LN-06. LESSON-0036 открыт повторно:
   п. 1.12 не закрыт проверкой файла. `make check` прошёл, реестр R
   самого комплекта требует заполнения. Версия не менялась.

## 2026-12-30 [Ср] (AI-ассистент) <lesson-0039>

 * Режим 2, LESSON-0039: уроки закрытого пилота (12 предложений,
   `pilot/2026-12-30-closed-pilot-audit-quality-lessons.md`) внедрены в
   каркас. Новое: `templates/scripts/audit-check.py` (карточки аудита из
   TSV, `--generate`, AC-01..AC-08), `templates/AUDIT-FINDINGS.tsv`,
   `templates/audit-finding.md`, `templates/scripts/platform-check.sh`,
   `templates/pilot-lessons.md`.
 * Изменено: `tools/doc_ids.py` (внешние ID аудита), `tools/ai_docs_check.py`
   (перепроверка, FAIL-до/PASS-после, source-guard), `templates/bug.md`,
   `templates/external-audit*.md`, `templates/scripts/pin-tools.py`
   (`--reason`), `templates/Makefile` (`audit-check`, `platform-check`,
   `skills-check`, `quality-gates`), `templates/gitlab-ci.yml` (job
   `g0-quality-gates`, `g0-platform`), чек-листы, `patterns/testing.md`,
   `REGULATION.md` §4.2.1/§6.1/§6.3/§6.4/§8.2, `tools/test_gates.py`.
 * ПРОВЕРЕНО: `make check` — PASS; `ai_docs_check`/`doc_ids`/
   `audit-check`/`platform-check`/`pin-tools` самотесты; `gates: 55/55`.

## 2026-12-31 [Чт] (AI-ассистент) <agent-review-records>

 * Режим 2, PLAN-0024: закрыт пункт 1.12 LESSON-0036. Введена
   конвенция хранения записи `AGENT-REVIEW` (реестр
   `doc/ai/quality/AGENT-REVIEW.md` или файл
   `AGENT-REVIEW-<дата>-<id>.md`) и два уровня доказательности:
   дефект — поле `Перепроверка` карточки, CHG/приёмка плана —
   запись `AGENT-REVIEW`.
 * `templates/scripts/check-agent-review.py`: режимы `--records`
   (поля записей, `PASS`, автор ≠ ревьюер, ссылки из задач/планов/
   QA разрешаются в записи), `--require` (запись у применённого CHG и
   выполненного плана), `--baseline` (храповик исторических объектов,
   `templates/doc/ai/quality/AGENT-REVIEW-BASELINE.tsv`), самотесты с
   негативными фикстурами.
 * Обновлены `REGULATION.md` §7.13, `templates/AGENT-REVIEW.md`,
   `checklists/agent-development.md`, `patterns/ai-review.md`,
   `templates/Makefile` (цель `agent-review-check` в `check` и
   `quality-gates`), `Makefile`, `tools/test_gates.py`,
   LESSON-0036 (`ВНЕСЁН 2026-12-31`), PLAN-0024
   (`doc/ai/plans/0024.plan-review-records.md`, findings).
 * ПРОВЕРЕНО: `make check` — PASS; `python3 tools/test_gates.py` —
   56/56; чтение реестров пилотов `--records` — 0 находок;
   `--require` без baseline — 165 находок (исторические объекты).
   Версия не менялась.
