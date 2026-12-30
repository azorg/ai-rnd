# УРОКИ — РЕЕСТР

| Поле | Значение |
|---|---|
| Файл | `doc/ai/lessons/README.md` |
| Дата | 2026-12-27 |
| Владелец | владелец ai-rnd |
| Норматив | `REGULATION.md` §8.1–§8.2 |
| Статус | действует |

Карточки уроков — отдельные файлы `doc/ai/lessons/NNNN.<slug>.md`
(ID `LESSON-NNNN`, 4 цифры 0000..9999, затем 10001+; номер 10000 не
используется). Урок — не дефект, а запрос на изменение на основе
отмеченного факта (наблюдение → причина → правило → мера → проверка).
Документ живой: уточняется в том же файле, не удаляется. Сводка и
индекс ниже генерируются `tools/lessons_check.py --update` и руками не
правятся; гейт — `make lessons-check`. Форма карточки —
`templates/lesson.md`.

## Сводка (генерируется; не править вручную)

```
<!-- LESSONS-SUMMARY:BEGIN -->
Активные: 1 (ОТКРЫТ 0, В РАБОТЕ 1)
Закрытые: 38 (ВНЕСЁН 38, ОТКЛОНЁН 0, УСТАРЕЛ 0)
Открытые (номер): LESSON-0036
<!-- LESSONS-SUMMARY:END -->
```

## Реестр (генерируется; не править вручную)

```
<!-- LESSONS-INDEX:BEGIN -->
| ID | Файл | Класс | Статус |
|---|---|---|---|
| `LESSON-0001` | [0001](0001.audit-closure-test.md) | процесс | ВНЕСЁН |
| `LESSON-0002` | [0002](0002.class-primitives.md) | код | ВНЕСЁН |
| `LESSON-0003` | [0003](0003.ffi-abi.md) | код | ВНЕСЁН |
| `LESSON-0004` | [0004](0004.ui-android.md) | код | ВНЕСЁН |
| `LESSON-0005` | [0005](0005.gate-negatives.md) | гейт | ВНЕСЁН |
| `LESSON-0006` | [0006](0006.archives-installer.md) | код | ВНЕСЁН |
| `LESSON-0007` | [0007](0007.privileged-scripts.md) | код | ВНЕСЁН |
| `LESSON-0008` | [0008](0008.untrusted-terminal.md) | код | ВНЕСЁН |
| `LESSON-0009` | [0009](0009.report-structure.md) | процесс | ВНЕСЁН |
| `LESSON-0010` | [0010](0010.fail-closed-not-guess.md) | код | ВНЕСЁН |
| `LESSON-0011` | [0011](0011.rights-by-descriptor.md) | код | ВНЕСЁН |
| `LESSON-0012` | [0012](0012.root-boundary-lock.md) | код | ВНЕСЁН |
| `LESSON-0013` | [0013](0013.build-scripts-sandbox.md) | код | ВНЕСЁН |
| `LESSON-0014` | [0014](0014.mode-policy-key.md) | код | ВНЕСЁН |
| `LESSON-0015` | [0015](0015.navigation-index.md) | гейт | ВНЕСЁН |
| `LESSON-0016` | [0016](0016.own-index-antipattern.md) | гейт | ВНЕСЁН |
| `LESSON-0017` | [0017](0017.generated-artifact-freshness.md) | гейт | ВНЕСЁН |
| `LESSON-0018` | [0018](0018.dod-trace-line.md) | тест | ВНЕСЁН |
| `LESSON-0019` | [0019](0019.abs-paths-make.md) | тест | ВНЕСЁН |
| `LESSON-0020` | [0020](0020.tool-decision-digest.md) | документ | ВНЕСЁН |
| `LESSON-0021` | [0021](0021.ru-en-guides-gate.md) | гейт | ВНЕСЁН |
| `LESSON-0022` | [0022](0022.shell-guard-negatives.md) | гейт | ВНЕСЁН |
| `LESSON-0023` | [0023](0023.glossary-first.md) | гейт | ВНЕСЁН |
| `LESSON-0024` | [0024](0024.skill-req-drift.md) | гейт | ВНЕСЁН |
| `LESSON-0025` | [0025](0025.playbook-c-secdev.md) | процесс | ВНЕСЁН |
| `LESSON-0026` | [0026](0026.status-not-proof.md) | процесс | ВНЕСЁН |
| `LESSON-0027` | [0027](0027.postmortem-closure.md) | процесс | ВНЕСЁН |
| `LESSON-0028` | [0028](0028.debt-separate-files.md) | документ | ВНЕСЁН |
| `LESSON-0029` | [0029](0029.document-id-prefixes.md) | документ | ВНЕСЁН |
| `LESSON-0030` | [0030](0030.zero-trust-frame.md) | процесс | ВНЕСЁН |
| `LESSON-0031` | [0031](0031.closure-status-regress.md) | процесс | ВНЕСЁН |
| `LESSON-0032` | [0032](0032.style-rule-dod.md) | процесс | ВНЕСЁН |
| `LESSON-0033` | [0033](0033.init-fini-pair.md) | код | ВНЕСЁН |
| `LESSON-0034` | [0034](0034.gate-boundaries.md) | гейт | ВНЕСЁН |
| `LESSON-0035` | [0035](0035.pilot-0-0-3-migration.md) | процесс | ВНЕСЁН |
| `LESSON-0036` | [0036](0036.adoption-gates-completeness.md) | гейт | В РАБОТЕ |
| `LESSON-0037` | [0037](0037.bug-audit-evidence-pair.md) | процесс | ВНЕСЁН |
| `LESSON-0038` | [0038](0038.readme-migration.md) | документ | ВНЕСЁН |
| `LESSON-0039` | [0039](0039.audit-quality-gates.md) | гейт | ВНЕСЁН |
<!-- LESSONS-INDEX:END -->
```

## Журнал изменений состояний (append-only)

ГГГГ-ММ-ДД: LESSON-NNNN — <что изменено, основание/ссылка>.
