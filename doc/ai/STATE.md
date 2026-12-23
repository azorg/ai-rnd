# STATE ai-rnd

| Поле | Значение |
|---|---|
| Версия | 0.0.3 DRAFT |
| Дата | 2026-12-23 |
| Статус | активная работа; пилоты; TODO ≤ 6 |
| Сделано | git-поток (§5.12.1, D-25), `agents/` (дефект 0003, D-22),
аудит `AG-01..AG-03`, разбор 0005 (14 кандидатов `PR-14..PR-27`); портфель практик `PR-NN` (`patterns/adoption.md`), триада
инварианта (`templates/SPEC.md` §3), слой окружения
(`templates/TOOLS.md`), детектор фантомных `spec:` (`TR-03`); REGULATION/COMPARISON/NORMS/playbooks/patterns/templates/checklists/skills/audit; doc/SPEC; TODO/PLAN; doc/ai; исследование 0001 (RFC vs Markdown); внедрение RSCH-0001: §4.10, REQ-SELF-008/009, REQ-DOC-005/006/007, шаблоны в Markdown, `make doc-metrics`, плейбук D; журналы: `AGENT-LOG.md`, `CHANGELOG.md` (D-09), уровни (D-10), playbook E; doc/ai/adr (D-12); миграция cterm/xlog/cdialog на Markdown + журналы (D-15/D-16); исследование 0002 и план 0003: `tools/godocmd` (README Go-пакетов) внедрён, пилот на всех пакетах, режимы ссылок relative/file/remote/none; D-20: README-гейт MD+TXT; исследование 0006 (тест Джоуэла): строго 6–10/12, адаптированно 6–10/12, 5 кандидатов `PR-J1..J5`; исследование 0010 (обзор каркаса коллег, обезличенно): 12 совпадений, 8 пробелов, кандидаты `PR-36..PR-44`; внедрено: `PR-36` (предкодовый контроль, `make pre-check`), `PR-37` (отчёт `--report/--baseline`), `PR-44` (`CODEOWNERS`), `P-18` + `TERM-01`; исследование 0011 (стенд 4/4, 0 ложных); исследование 0014 (90 запросов, 7278 репозиториев, 58 в ландшафте; 4 внедрены); план 0005 выполнен: `PR-49..PR-52`; `FEATURES.md` + `FEATURES.pdf`; дефекты 0008 (MD-01), 0009 (CL-01), 0010 (QA-01) закрыты; миграция 6 пилотов на 0.0.2 (process-check 6/6); дефект 0007 и корректирующие мероприятия (запрос проекта-потребителя): машинные реестры — TXT безусловно (§4.10), инвентарь потребителей и полный гейт-набор проекта (плейбук D), защита `txt2md.py`, сканер и находка `FMT-04`, 7 регресс-тестов; исследование 0015 и план 0006 выполнены: `ОД-01..11` в `doc/ai/*` (`BUG-03`, `CHG-06`, `QA-02`, `AC-DOC-1..4`, `CHG-0001`, `templates/review-protocol.md`); исследование 0016 (каркас корпоративного сетевого стека на Go, обезличенно): сверка с ai-rnd и пилотом D, 10 кандидатов `PR-53..PR-62`; план 0007 выполнен (`D-38`, `CHG-0002`): практики `PR-53..PR-62` и единая терминология (`§13.F`, FAQ, ABBREVIATIONS); миграция 6 пилотов на каркас плана 0007 (2026-12-15, 6/6); версия 0.0.3 и ревизия README/FEATURES (2026-12-15, D-39); регламент git-flow проекта (§5.12.1.0, 2026-12-16): обязательное объявление схемы в репозитории + 3 рекомендуемые схемы; IDEA — живой артефакт: принципы/достаточность/эффективность, PDF `IDEA.pdf`, карта `idea:spec-map`, гейт `make idea-check` в `make check` (D-42); IDEA.md/IDEA.pdf перенесены в корень (D-43); стенд оценки `eval/` + playbook G: реестр T-001..T-005, методика Q/C/R, промпты, гейт `eval-check` (D-44); рабочее место пилотов `tests/pilot/` + `tools/eval_pilot.py`, `make pilot`/`pilot-eval`/`pilot-status` (D-45); заметки/блокеры по ходу `eval/NOTES.md`, critical — пауза (D-46); пилот T-001 pilot1 завершён: FAIL приёмки (раунд 1, Q=79/C=70) → фиксы → приёмка подписана (D-11) → eval раунд 2 PASS (Q=92/C=87/Value=90, 66/66 скрытых проверок); протокол `0002.protocol-eval-T-001` §10, 15 замечаний в `eval/NOTES.md` (8 RESOLVED/7 OPEN), 0 вмешательств человека; baseline T-001 (baseline1, вне репозитория): Q=82/C=68, FAIL скрытых проверок F-1/F-2, $0.109; сравнение treatment vs baseline — протокол 0003, D-50 (серия N≥3 — следующий шаг) | T-000 «logscale» добавлен (карточки, эталон `eval/etalons/T000-logscale`, research 0017 «one prompt», D-51) | Прогон T-000 one prompt (deepseek-flash): ворота 15/15 PASS, протокол 0004; bigpc-q4 исключён (отказ среды) |
| Открыто | нет; план 0007 выполнен; техдолг — §5.7, `make debt-check` |
| Проверки | `make check`, `make hooks`, `make readme-all` |

## 2026-12-18: T-000 повтор (Qwen4-35B, bigpc)

- Настройки `bigpc-q4` исправлены (thinking off, chat-template,
  maxTokens 65536); прежние отказы q4 были из-за настроек.
- Харнесс one-prompt `oneprompt-q4f`: FAIL F-07/F-14/F-15/F-13
  (линейная сетка, слабые тесты), 1420.9 с, 59 tool calls; ручной
  прогон — PASS автоматических ворот, но с иной карточкой и
  вмешательством. H1 для qwen4 на N=1 не подтверждена.
- `micro-q4-bigpc`: step01/02 OK, step03 — 600 с таймаут, 276
  tool calls, 24.8 млн токенов, петля 240 `dbg*`-тестов, FAIL;
  цикл Qwen4 требует лимитов/останова петель (N-T000-35).
- Чекер T-000: исправлены путь модуля с `/` и ложный PASS F-14/F-15
  при отрицательных/NaN (N-T000-30/36), регресс 29/29; протокол
  0005; обобщение — research 0017 §6; N-T000-30..36.

## 2026-12-18: T-000 итоги исследования 0017

- H1: DeepSeek V4.1 Flash one-prompt — серия N=3 (dsv4/5/6)
  3/3 PASS, Q 100/100/98.5, C 92/100/92; протокол 0006.
- H2: Qwen4-35B (bigpc, thinking off) — one prompt FAIL (0005),
  ручной assisted PASS, микро-цикл с guardrails PASS на step07
  (7 шагов, 1025 с, 5.59 млн токенов, один timeout/resume);
  протокол 0007.
- H3: малые квантованные CPU 0.6–9B — 0 PASS в текущем
  регламенте/бюджете; это класс/бюджет, не «принципиальная
  неспособность».
- Стенд: check.py исправлен (путь модуля; F-14/F-15 раздельные),
  --resume в micro; регресс 29/29; research 0017 ВЫПОЛНЕНО
  (пилот), N-T000-30..40.

## 2026-12-18: шаблон SPEC-F — контроли безопасной разработки

- `templates/SPEC-F-security.md` упорядочен (§1–§14), перенесены
  требования по итогам внешнего аудита: лимиты недоверенного потока,
  контракт UI/FFI и ABI, файловая гигиена под root, временные файлы,
  скрипты сборки/поставки, целостность CI (`SAST_REQUIRE=1`), внешний
  аудит и внутренний аудит всех ошибок, классы C-01..C-12.
- `checklists/secure-development.md` синхронизирован (контроли, SSDF/
  ASVS, `make secdev-check`).

## 2026-12-19: опорные точки CPU и GPU 8 ГБ (T-000)

- CPU: DeepSeek-Coder-V2-Lite-Instruct Q4_0 (16B MoE) — текст-цикл
  `tools/eval_textloop.py`, 2×5 шагов ~28 с/шаг: FAIL (наивный код,
  повтор со 2-го шага); опорная точка CPU — не решает.
- GPU 8 ГБ: Qwen4-35B-A3B (локальная RTX 3070, контекст 32768) —
  one-prompt FAIL (573 с), микро-цикл 10 шагов не сошёлся; на bigpc
  эта же модель PASS за 7 шагов. Нужны таймаут >=600 с/шаг и guard.
- План и результаты: research 0017 §6.7–6.8; N-T000-42..45.

## 2026-12-19: итоговый раздел исследования 0017

- В `doc/ai/research/0017.logscale-one-prompt.md` добавлен §7
  «Итоговые выводы исследования»: суть, что доказано/не доказано
  (H1 DeepSeek N=3; H2 Qwen4 цикл bigpc PASS/8GB не сошёлся;
  CPU 16B MoE FAIL; малые CPU 0 PASS), ориентиры и рекомендации;
  ссылки перенумерованы в §8.


## 2026-12-19: research 0018 — ошибки, safety+security, Go

- Заведено исследование 0018 (ИДЁТ): полный разбор всех ошибок
  пилотов (закрытые — обезличенно), главный вопрос RQ0 «почему
  повторяем», safety+security, общее vs Go, два скила.
- План сессий S0–S6 (S1-web — web-обзор источников); артефакты —
  агрегаты в `doc/ai/research/artifacts/0018/`, сырьё закрытых —
  только в их репозиториях. Правила и код пока не менялись.


## 2026-12-19: research 0018 — S1 сырьё, S2/S3 черновик, S4/S5 внесены

- S1 (сырьё): извлечено 4960 кандидатов из 7 пилотов по всем источникам
  (bug, audit/finding, qa, plan, quality, notes, debt, BUGS,
  CHANGELOG, AGENT-LOG); сырьё закрытых — вне git, агрегат
  `artifacts/0018/inventory-pilots.tsv`; порядок этапов зафиксирован.
- S2/S3 черновик: `classes.tsv`/`practices.tsv` (посев по внутренним
  аудитам; пересборка после полной ручной верификации S1).
- S4/S5 внесены: safety/security в REGULATION §13.F/FAQ/глоссариях;
  REQ-SELF-018..022, AC-SELF-7, SPEC-F §0/§7.1–7.3/§12, SPEC-J,
  CODING-STANDARD §14, чек-лист, шаблон бага; скилы `safe-go`,
  `security-audit`; внешние источники (web) и валидация в check-docs.
- S6: не начато (ревью/пилотная валидация).


## 2026-12-19: research 0018 — S1 верификация, S2/S3 обновлены

- S1: 4831 кандидат, 4709 уникальных по содержанию, 122 повтора;
  978/978 структурированных bug+finding файлов покрыты; сырьё
  verified — вне git; в git `s1-verification.tsv` и `inventory-pilots.tsv`.
- S2: `recurrence.tsv` (эвристика по тегам/подсказкам классов;
  лидеры C-10, C-01, C-02, C-09, C-04, C-11, C-07, C-08); нужна
  ручная классификация для снятия эвристики.
- S3: `detectors.tsv` — 28 методов детектирования/предотвращения
  (dev/test/audit: semgrep/gosec/golangci-lint/gitleaks/govulncheck,
  fuzz, -race, 32/64, CI-гейты, чек-листы, аудит соответствия).
- Дальше: ручная верификация S2, проверка детекторов на пилоте, S6.


## 2026-12-19: research 0018 — сырая и систематизированная база

- В артефакт `doc/ai/research/artifacts/0018/` собраны: `raw-errors.tsv`
  (обезличенная проекция 4831 записей: метка P1..P7, вид, дата,
  статус, критичность, class_hint, теги, дубль, content_hash; без
  текста/путей/имён), `recurrence-by-pilot.tsv`, `processed-base.tsv`
  (16 классов → ось/CWE/частота → первопричина → dev/test/audit-меры
  → нормы/практики/детекторы), `root-causes.tsv` (HP-1..HP-8).
- Скрипты сборки: `build_base.py`, `processed_base.py`; проверка
  обезличивания — вне git deny-список, 0 находок.


## 2026-12-19: research 0018 — итерация S2a (контрольный проход)

- Добавлена обязательная итерация S2a: после классификации повторно
  проверить каждую реальную проблему на явный класс и пропуски;
  `unclassified` → переклассификация/новый класс/«на анализ»;
  повторять до нуля; метрика `classification-audit.tsv` (REQ-SELF-023).
- Первый прогон S2a: классифицировано 3008/4831 (62.3 %),
  unclassified 1823 (37.7 %) — `NEEDS_S2_VERIFY`; это вход S2a.
- Исправлен регресс-тест AC-SELF-7 (перенесён до main, теперь
  реально исполняется); чек-лист и скил security-audit дополнены.


## 2026-12-19: research 0018 — RG-01/RG-02 и S2a-контроль

- S1: 4850 кандидатов (уник. 4728, повторов 122); покрытие
  bug+finding 978/978; сырьё verified — вне git.
- S2a: авто-классификация + контрольный проход: 4731/4850
  классифицировано (97.5 %), fallback 98 (2.0 %), noise 119 (2.5 %),
  unclassified 0 — PASS; `classification-audit.tsv`.
- RG-01/RG-02: в сырой базе размечены `regression_type` 33 записи
  (23 REPEAT_AFTER_FIX, 10 FIX_CAUSED_NEW); отдельная классификация —
  `regressions.tsv`, `regressions-summary.tsv`, `regression-types.tsv`;
  REQ-SELF-024, чек-лист и скилы дополнены.
- Осталось: ручное подтверждение fallback 98 и дедупликация кейсов
  RG, проверка детекторов на пилоте, S6.


## 2026-12-19: research 0018 — S2a PASS, RG-кластеры, дефект 0016

- Сырьё: 4850 кандидатов (уник. 4728, повторов 122); 978/978
  bug+finding; сырьё verified вне git.
- S2a: классифицировано 4795/4850 (98.9 %), fallback 0, noise 55,
  unclassified 0 — PASS; технические записи разобраны.
- RG-01/RG-02: 33 записи (23/10) → 15 кластеров-событий (10/5);
  `regression-cases.tsv`, `regression-cluster-map.tsv`.
- Дефект 0016: шапка research 0018 не совпадала с файлом; исправлено,
  гейт `check-docs` + регресс-тест `test_doc_header_filename`.
- В research 0018 ведётся краткий журнал исследований (§17).


## 2026-12-19: research 0018 — S3 проверка детекторов на пилотах

- `validate_detectors.py` прогнан на двух публичных пилотах (P1, P2),
  read-only: 13 детекторов/гейтов × 2; `detector-validation.tsv`,
  `detector-validation-summary.tsv`.
- Активны D-001/004/010/012/014/020/022/024; gitleaks — 0; гейты и
  тесты присутствуют; D-006/D-008 — NO_HITS (нужен пилот с PKI/крипто).
- Пробы регулярные, не замена SAST; PROVEN — после внедрения в гейт.


## 2026-12-19: research 0018 завершён; план внедрения 0009

- Research 0018 — ВЫПОЛНЕНО (с ограничениями): итоговый отчёт §18,
  журнал §17; сырьё 4850, классификация 4795/4850, unclassified 0,
  RG 33→15, 28 детекторов, проверка 13×2 на P1/P2, скилы/нормы внесены.
- Создан план 0009 (ЧЕРНОВИК) — внедрение: детекторы в гейты/SAST,
  D-006/D-008 на PKI-пилоте, перенос норм/скилов, метрики до/после.


## 2026-12-19: research 0018 — отдельный итоговый отчёт MD+PDF

- Итоговый отчёт вынесен из research 0018 в отдельный документ
  `doc/ai/research/0018.final-report.md` и PDF
  `doc/ai/research/0018.final-report.pdf` (отпечаток REPORT-SHA256).
- Гейт `check-docs` проверяет PDF/отпечаток; регресс-тест
  `test_research_final_report`; research 0018 §18 — ссылка на отчёт.
- План 0009 (ЧЕРНОВИК) — внедрение; PDF-профиль `report` в
  `tools/build_features.py`.


## 2026-12-19: research 0018 — внедрение на всех пилотах (волна 3)

- Во все 7 пилотов (P1..P7) внесены: safety/security, Go-профиль,
  class-sweep/валидация, RG-01/RG-02, контрольный проход
  классификации; обновлены локальные SPEC-F/O/V, чек-листы,
  шаблоны бага; добавлены `.agents/skills/safe-go` и
  `.agents/skills/security-audit`; журналы/STATE пилотов обновлены.
- Коммиты и push во все remote каждого пилота выполнены; коды и
  контракты пилотов не менялись.
- Гейты: полный `make check` PASS у P1/P3/P7; у P2 pre-existing
  readme-check; P4 process gates PASS; P5 secdev/audit/plan/evidence
  PASS (check-links pre-existing forked); P6 process/docs-metrics PASS
  (полный check — нет dependency-check). План 0009 — В РАБОТЕ.


## 2026-12-19: research 0018 — волны 1–2 плана 0009

- Реализован `tools/safe_go_scan.py`: правила для D-001/004/006/008/
  010/012/014/020/022/024, self-test, тест `test_safe_go_scan`,
  цель `make safe-go-scan`; 10 детекторов → PROVEN (D-011/D-018 —
  PROPOSED).
- Валидация на 7 пилотах: `safe-go-scan-validation.tsv`; D-006
  (error) — P4: 4; D-008 (error) — P4: 9, P6: 1; P1/P2 — NO_HITS.
- План 0009: волна 1 — В РАБОТЕ (инструмент готов, в гейты пилотов
  — следующий шаг), волна 2 — ВЫПОЛНЕНО.


## 2026-12-19: план 0009 — волна 1 завершена на 7 пилотах

- `scripts/safe-go-scan.py` и цель `make safe-go-scan` добавлены во
  все 7 пилотов и включены в `process-check`; храповик ошибок —
  `doc/ai/quality/SAFE-GO-BASELINE.tsv` (снимки зафиксированы, рост
  запрещён). 10 детекторов PROVEN; D-011/D-018 остаются PROPOSED.
- Коммиты и push во все remote пилотов выполнены; план 0009 —
  ВЫПОЛНЕНО (остатки: D-011/D-018 и снижение baseline-снимков).

## 2026-12-19: пилот `we`, дрейф ссылок в скиле

- Дефект 0008 пилота `we`: проектный `SKILL` ссылался на устаревший
  диапазон `REQ-TUI-004..010` при актуальном `REQ-TUI-001..018`.
- Возвращено в комплекс: `tools/check-skills.py` проверяет `REQ-*` и
  диапазоны против `doc/SPEC/` (корни `skills/` и `.agents/skills/`),
  добавлен `--self-test`; правило 12 в `skills/README.md` и `REGULATION`
  §7.11; отчёт `pilot/2026-12-19-we-skill-drift.md`.
- Проверки: `make check` PASS; `check-skills.py --self-test` PASS.

## 2026-12-20: глоссарий RU/EN как обязательный этап проектирования и playbook

- Урок пилота `we`: глоссарий RU/EN оформляется до первого вертикального
  среза и до утверждения поведения в SPEC; жаргонизмы чата запрещены в
  нормативной/пользовательской документации, но допустимы в заметках.
- В комплект добавлены `P-19`, этап `Э1a`, `REQ-SELF-025`,
  `templates/SPEC-P-glossary.md` (пары RU/EN, определения, синонимы,
  жаргонизм чата, машинный блок), `templates/scripts/check-glossary.py`
  (скан вне кода/команд, негативный `--self-test`, `--validate`) и цель
  `glossary-check` в `templates/Makefile`; обновлены
  `playbooks/C-greenfield.md` (C3a), чек-листы, шаблоны SPEC/GLOSSARY,
  `FAQ.md` §10.15, `README.md`; отчёт
  `pilot/2026-12-20-we-glossary-lesson.md`.
- Требования перенесены на playbook: `REQ-SELF-026` + `REGULATION` §9 —
  любой playbook, изменяющий подконтрольный проект (A/B/C/D/E, G),
  создаёт/обновляет глоссарий и гейт в самом проекте; read-only F
  фиксирует `GLOSS-01` и план. Обновлены playbooks A/B/C/D/E/F/G и
  чек-листы; `ai-rnd-check.sh` проверяет глоссарий/блок/скрипт/цель/
  прохождение гейта (`GLOSS-01..05`) с весом 2 балла, тест
  `test_glossary_playbook_gate`.
- Проверки: `make check` PASS; `make glossary-check` PASS;
  `ai-rnd-check --strict` — 31/32 L5.


## 2026-12-19: остатки research 0018 / план 0009

- Практики `practices.tsv` — 40/40 PROVEN; детекторы `detectors.tsv`
  — 26/28 PROVEN; PROPOSED остаются D-011 (32/64 ABI-тесты) и D-018
  (платформенные build-tags).
- `SAFE-GO-BASELINE.tsv` в 7 пилотах фиксирует известные ошибки
  (1..141 по пилотам); рост запрещён, снижение — отдельными
  задачами/дефектами.
- Формальный техдолг в реестрах: 0 активных (ai-rnd и 7 пилотов);
  pre-existing гейты: cterm readme-check, закрытый пилот forked links,
  закрытый пилот dependency-check в среде.


## 2026-12-19: остатки 0018 закрыты

- Детекторы 28/28 PROVEN (D-011/D-018 добавлены); правила уточнены
  (warn/контекст/исключения с причиной); `SAFE-GO-BASELINE.tsv` во всех
  7 пилотах снижен до 0 ошибок; практики 40/40 PROVEN.
- Pre-existing гейты закрыты: cterm readme-check, закрытый пилот
  check-links, закрытый пилот check (cve-scan); коммиты/push во все remote
  пилотов выполнены.
- Итоговый отчёт 0018 обновлён (MD+PDF); план 0009 — ВЫПОЛНЕНО;
  формальный техдолг active=0.

## 2026-12-21: research 0019 — нормативные методики

- Прочитаны и разобраны ГОСТ Р 56939—2024, NIST SP 800-218r1 (SSDF
  v1.1), NIST SP 800-188; ГОСТ скачан web-поиском и сверен по SHA-256
  (файл вне git).
- Построены матрицы: `gost-map.tsv` (25 процессов), `ssdf-map.tsv`
  (42 задачи), `deid-map.tsv` (18 положений), `pilot-controls.tsv`
  (24 контроля × ai-rnd / P-A / P-B), `gaps.tsv` (G-01..G-17).
- Аудит ранее сделанного: сильны требования/AC/трассировка, дефекты/
  CR/CAPA, гейты/доказательства, классы 0018; пробелы — обучение/роли,
  среда сборки/CI, SBOM/подпись, SLA/мониторинг уязвимостей, поддержка/
  EOL, governance обезличивания, агентские угрозы.
- Созданы планы 0010–0013 (ЧЕРНОВИК) с волнами и findings; статусы
  пилотов обезличены (P-A, P-B).
- ПРОВЕРЕНО: `make check` — PASS.

## 2026-12-21: планы 0010–0013 выполнены (каркас)

- 0010: нормативная база (ГОСТ Р 56939—2024, NIST SSDF/800-188),
  матрица применимости `NORM-MAP.tsv`, гейт `norm-map-check`.
- 0011: роли/обучение/ревью, SBOM/подпись/EOL, SLA/advisory.
- 0012: обезличивание данных — `DEIDENTIFICATION.md`, реестр выпусков,
  `deid-check`; 0013: агент как актор угроз, `AGENT-REVIEW.md`,
  `checklists/agent-development.md`.
- Пилоты W4 — по отдельному указанию владельца.

## 2026-12-21: research 0020 и шаблон NAVIGATION

- `doc/ai/research/0020.static-maps-and-we-index.md`: замеры 5 проектов
  (P1..P5), целевой паттерн — статические карты в git + `we idx`
  (CLI/MCP) + инструкция агенту; антипаттерны (свой индекс, кэш в git).
- `templates/NAVIGATION.md` и пункт §7.5 про обязательную инструкцию.

## 2026-12-22: уроки пилотов и техдолг закрыты

- Внесены уроки audit5–audit9, full-history-audit, postmortem, `we`
  (index-maps, stage-report, glossary, skill-drift, secdev-index) —
  реестр `doc/ai/quality/LESSONS.md` (L-01..L-27), шаблон
  `templates/LESSONS.md`; правила в `REGULATION.md`, `SPEC-F`,
  чек-листах, шаблонах и `playbooks/C-greenfield.md`.
- research 0020 CR: `skills/context-index` переписан под `we idx` и
  статические карты; `templates/tools/idx`/`index.sh` — `DEPRECATED`;
  `patterns/navigation.md`; §7.5 обновлён (индекс — функция поставки).
- Гейт свежести генерируемых артефактов: §2.8/§6.3, playbook C6,
  чек-лист документации; DoD — строка трассировки/паритета (§6.7);
  абсолютные пути `$(CURDIR)` в `templates/Makefile`; digest-only
  журнал решений (§7.13, SPEC-F §8.2); парный RU/EN гейт (§6.8).
- `tools/test_gates.py`: `__main__` перенесён в конец — два теста
  (`test_index_playbooks`, `test_spec_readme_template_clean`) снова
  исполняются; устранены их расхождения (ABBREVIATIONS: OCR, DACL,
  ACE, EXIT/INT/TERM).
- Красные гейты закрыты: `evidence-check` (пере-запись AC-0016-1/2),
  `doc-metrics` (новые файлы в `DOC-WIDTH.tsv`).
- Учёт: `AGENT-LOG.md`, `DOCS-INVENTORY.txt` (14 пилотных файлов и
  новые шаблоны); `make check` — PASS.

## 2026-12-23: справка учитывает дефекты

- `templates/scripts/brief.sh` (`make brief`) выводит `дефекты: N [NNNN]`
  по незакрытым `doc/ai/bugs`; статусы в шапке (таблица/проза), закрытые
  маркеры — `ИСПРАВЛЕН/ЗАКРЫТ/НЕ ВОСПРОИЗВЕДЁН/ПРИНЯТ/ОТМЕН`.
- Обновлены `REGULATION.md` §5.1, `checklists/session.md`, `templates/AGENTS.md`,
  `Makefile`/`templates/Makefile`, playbooks A/B/C/D/E и регресс-тест
  `test_brief` (`tools/test_gates.py`, 40/40).

## 2026-12-23: техдолг — отдельные файлы и генерируемый реестр

- Урок пилота `we` `L-28` (`pilot/2026-12-23-we-debt-separate-files-lesson.md`):
  записи техдолга — отдельные файлы `doc/ai/debt/NNNN.<тема>.md`
  (4-значная нумерация каталога; `TD-NNN` ↔ номер файла), реестр
  `TECH-DEBT.md` — генерируемые сводка и индекс.
- `tools/debt_check.py` сканирует файлы записей, генерирует сводку и
  индекс, проверяет имя/заголовок/номер-ID/дубли/legacy, негативные
  тесты `test_debt_gate`/`test_brief` (`tools/test_gates.py` — 40/40).
- Обновлены `REGULATION.md` §5.7, `doc/SPEC/SPEC.md` (`REQ-DOC-004`/
  `AC-DOC-9`), `templates/debt.md`, `templates/TECH-DEBT.md`,
  `checklists/`, `patterns/planning.md`, `playbooks/A`, `playbooks/B`,
  `templates/scripts/brief.sh`; собственный долг переведён на файлы;
  `IDEA.md` §4.3 дополнена фактом пилота, `IDEA.pdf` пересобран.
- Проверки: `make debt-check` PASS; `make check` PASS.

## 2026-12-23: исследования 0021–0024 (ГОСТ/STE/AECMA/ИИ)

- 0021: ГОСТ Р 58049—2017 — стандарт перевода авиационной ЭД, не
  формат документов разработки; УТР §8.2 — только ориентир
  (метрики: 4,1% предложений >20 слов; 65,9% абзацев одно-предлож.).
- 0022: ASD-STE100 Issue 9 — 53 правила, 875/1274 слов; промпты 35/35
  русские; переносимы 19 правил напрямую + 21 с адаптацией; Хабр-
  статья (2026-03-18) — вторичный обзор без методики.
- 0023: AECMA → ASD/ASD-STAN: 12 семейств, 11 доменов; S1000D-принципы
  уже есть (5 DONE / 2 PARTIAL / 1 N/A); XML/CSDB не внедрять.
- 0024: ГОСТ Р 56939—2024 ИИ-терминов не содержит; 20 ИИ-контролов:
  5 DONE / 15 PARTIAL; соответствие = процессы + доказательства,
  не формат; заявления «соответствует» не добавлять.
- Артефакты — `doc/ai/research/artifacts/0021..0024/`; стенды —
  `tools/research/0021..0024/`; внешние PDF вне git.
- ПРОВЕРЕНО: `make check` — PASS.
