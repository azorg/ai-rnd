# Дефекты ai-rnd

| NNNN | Тема | Статус |
|---|---|---|
| [0001](0001.readme-spec-link.md) | README ссылался на SPEC.txt в корне | ИСПРАВЛЕН |
| [0002](0002.rfc-notes-md-migration.md) | RFC-стиль конвертирован в Markdown | ИСПРАВЛЕН |
| [0003](0003.no-agent-coordination.md) | в ai-rnd не было `agents/` | ИСПРАВЛЕН |
| [0004](0004.audit-report-no-status.md) | отчёт аудита без статуса | ИСПРАВЛЕН |
| [0005](0005.plan-bug-no-status.md) | план/дефект без статуса пунктов | ИСПРАВЛЕН |
| [0006](0006.foreign-wip-commit.md) | чужая незавершённая правка в коммите | ИСПРАВЛЕН |
| [0007](0007.machine-registries-md.md) | машинные реестры в Markdown | ИСПРАВЛЕН |
| [0008](0008.features-pdf-lists.md) | списки FEATURES.md сломаны в PDF | ИСПРАВЛЕН |
| [0009](0009.changelog-order.md) | нарушен порядок CHANGELOG.md | ИСПРАВЛЕН |
| [0010](0010.qa-protocols-missing.md) | протоколы проверок не копились | ИСПРАВЛЕН |
| [0011](0011.all-files-artifacts-norm-missing.md) | все файлы — артефакты SPEC | ИСПРАВЛЕН |
| [0012](0012.spec-recovery-from-legacy-artifacts.md) | восстановление SPEC без A3.0 | ИСПРАВЛЕН |
| [0013](0013.legacy-artifacts-not-considered.md) | нет инвентаря всех артефактов | ИСПРАВЛЕН |
| [0014](0014.doc-notation-languages-missing.md) | только go doc, без других нотаций | ИСПРАВЛЕН |
| [0015](0015.spec-refinements-rfcplus-research.md) | нет норм NORM/RFC+/границы/TODO | ИСПРАВЛЕН |
| [0016](0016.doc-header-filename-mismatch.md) | имя файла в шапке не совпадало | ИСПРАВЛЕН |
| [0017](0017.skeleton-secdev.md) | плейбук C: secdev и индекс | ИСПРАВЛЕН |
| [0018](0018.index-playbook-gap.md) | индекс не перенесён в playbook'и | ИСПРАВЛЕН |
| [0019](0019.spec-readme-paths.md) | SPEC-README: пути `templates/SPEC-*` | ИСПРАВЛЕН |
| [BUG-0020](0020.skill-appendix.md) | REQ приложений в скилах | ИСПРАВЛЕН |

Дефект оформляется `NNNN.<тема>.md`: симптом, основание, ожидание/факт,
объект/окружение, причина, происхождение, триаж владельца, исправление,
регресс-проверка (docs/скрипт), влияние, закрытие (ссылка и дата).
Один дефект — одна проблема; без регресс-теста не закрывается.
