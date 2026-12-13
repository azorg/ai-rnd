# R. Инструменты ai-rnd

| Утилита | Назначение | Обяз. | Проверка |
|---|---|---|---|
| bash/git/make | база | да | `make check` |
| python3 | проверки ссылок/скилов/документов | да | `make check` |
| tools/check-links.py | ссылки Markdown | да | `make check` |
| tools/check-skills.py | frontmatter/размер скилов | да | `make skills` |
| tools/check-docs.py | документы/инвентарь/версия | да | `make docs` |
| tools/ai-rnd-check.sh | аудит проектов | да | `make audit-projects` |
| go (≥1.21) | сборка/тесты tools/godocmd | для Go-проектов | `make godocmd` |
| tools/godocmd/ | README.md пакета из doc | Go | `make readme-check` |
| tools/readme-txt.sh | README.txt (`go doc -all`) | Go | `make readme-check` |
| templates/godocmd.conf | флаги/исключения README | Go | `make readme-check` |
| pandoc/soffice | опционально: демо документов | нет | SKIP |
