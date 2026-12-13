# TODO — только открытые/текущие задачи. История — git, планы, ChangeLog.
[ ] AR-0001  Принять версию 0.1.0 после пилотов (cdialog/cterm/xlog).
[ ] AR-0010  Миграция проектов на Markdown: cterm, xlog, cdialog, пилот B, пилот C — ВЫПОЛНЕНО и запушено 2026-12-13 (pilot/2026-12-13-txt-migration.md §2a); остаток — пилот A (нужен D-* в проекте).
[ ] AR-0011  Журналы в проектах: cterm/xlog/cdialog/projB/пилот C переведены на AGENT-LOG.md/CHANGELOG.md 2026-12-13; остаток — пилот A.
[ ] AR-0003  Проверить/подстроить tools/ai-rnd-check.sh на реальных проектах; waivers.
[ ] AR-0004  Отдельный репозиторий вынесен (LICENSE, README); осталось — CI и релизные теги.
[ ] AR-0005  Квартальный обзор COMPARISON (Spec Kit/Kiro/Tessl/AGENTS.md).
[ ] AR-0012  Снижать TD-004 (ширины в своих документах): при каждой правке файла — дробить ячейки > 40 и строки > 100; baseline `doc/ai/quality/DOC-WIDTH.tsv` только уменьшается.
[ ] AR-0006  Пилот P2 в cdialog: полировка паритета (CD-0020) и уроки в регламент.
[x] AR-0013  godocmd внедрён: инструмент, режимы ссылок, пилот на всех пакетах, гейт (plan 0003).
[ ] AR-0014  Реестр внешних модулей (§2.10): расширить в пилот B, завести в пилот A/пилот C.
[x] AR-0015  README пакетов MD+TXT: godocmd, `readme-txt.sh`, общий
    `godocmd.conf`, гейт `readme-check` (D-20).
[ ] AR-0016  `make readme-check` в CI проектов (пока локально и
    `make readme-all` в ai-rnd).
