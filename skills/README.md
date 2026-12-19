# Библиотека скилов ai-rnd

Скилы — короткие процедуры для повторяющихся задач. Они **не являются
источником истины**: требования — в SPEC, правила — в AGENTS/регламенте.
Скил описывает порядок действий, артефакты и запреты, ссылаясь на
документы.

## Каталог

| Скил | Когда обязателен | Роль |
|---|---|---|
| [`spec-first`](spec-first/SKILL.md) | новое поведение/требование, правка SPEC | аналитик, архитектор |
| [`rfc-requirements`](rfc-requirements/SKILL.md) | формулировки REQ/INV (RFC 2119+EARS), парсинг требований | аналитик, архитектор |
| [`test-automation`](test-automation/SKILL.md) | любая правка кода/тестов | разработчик, QA |
| [`go-lint`](go-lint/SKILL.md) | любая правка Go-кода, гейты L0/L1 | Go-разработчик |
| [`go-coding-standard`](go-coding-standard/SKILL.md) | создание/аудит стандарта Go | Go-разработчик, техлид |
| [`bugfix-regression`](bugfix-regression/SKILL.md) | дефект, флак, регресс | разработчик |
| [`architecture-change`](architecture-change/SKILL.md) | смена способа/границы/контракта | архитектор |
| [`release`](release/SKILL.md) | выпуск/тег/пакеты/документы | DevOps, владелец |
| [`git-flow`](git-flow/SKILL.md) | ветка, коммит, push, merge | любой агент |
| [`android-quality`](android-quality/SKILL.md) | Android/mobile/UI | Android-разработчик |
| [`security-review`](security-review/SKILL.md) | доверенные границы, PKI, секреты, СЗИ | безопасность, архитектор |
| [safe-go](safe-go/SKILL.md) | Go: границы, ресурсы, ФС, FFI, крипто | Go-разработчик |
| [security-audit](security-audit/) | аудит кода и требований | аудитор, техлид |
| [`cli-help`](cli-help/SKILL.md) | новый/изменённый CLI, выпуск | разработчик |
| [`context-index`](context-index/SKILL.md) | навигация/поиск по репозиторию | любой агент |
| [`multi-agent`](multi-agent/SKILL.md) | >1 агента в дереве | координатор |
| [`legacy-adoption`](legacy-adoption/SKILL.md) | перевод старого проекта | техлид |
| [`jira-confluence`](jira-confluence/SKILL.md) | Jira/Confluence: задачи, страницы | любой агент |
| [`lang-go`](lang-go/SKILL.md) | правка Go (практики, fuzz) | разработчик |
| [`lang-python`](lang-python/SKILL.md) | правка .py (Ruff, типы, pytest) | разработчик |
| [`lang-c`](lang-c/SKILL.md) | правка .c (память, UB, sanitizers) | разработчик |
| [`lang-cpp`](lang-cpp/SKILL.md) | правка .cpp (RAII, Core Guidelines) | разработчик |
| [`lang-typescript`](lang-typescript/SKILL.md) | правка .ts (strict, ESLint) | разработчик |
| [`lang-rust`](lang-rust/SKILL.md) | правка .rs (clippy, audit, miri) | разработчик |
| [`lang-lua`](lang-lua/SKILL.md) | правка .lua (luacheck, busted) | разработчик |
| [`lang-bash`](lang-bash/SKILL.md) | правка .sh (ShellCheck, bats) | разработчик |
| [`lang-make`](lang-make/SKILL.md) | правка Makefile (checkmake, -j) | разработчик |

## Правила

1. Скил — процедура, а не норматив. При расхождении прав SPEC/AGENTS.
2. Скил не дублирует регламент: ссылки, а не копии.
3. Скил ≤ 200 строк; если больше — это документ, а не скил.
4. У скила есть `name`, `description` (когда применять), порядок,
   запреты, DoD. Формат — Agent Skills (`SKILL.md`).
5. Обязательные скилы: `test-automation` — для любой правки;
   `go-lint` — для правки Go-кода; `bugfix-regression` — для дефекта;
   `android-quality` — для Android/UI; `release` — для выпуска;
   `git-flow` — для любой ветки/коммита/push/merge; `security-review` —
   при изменении границ; `safe-go` — разработка/ревью Go; `security-audit`
   — аудит кода и требований безопасности.
6. Проект может добавить свои скилы в `.agents/skills/`; правила
   проекта не должны существовать только в скиле.
7. Изменение общего скила — через CR; проектная адаптация — с датой.
8. Скил не отменяет гейты: если правило можно проверить автоматически,
   оно должно быть в тесте/гейте, а не только в тексте скила.
9. Скил самодостаточен для нового исполнителя/свежей сессии: предусловия,
   инструменты/доступы, роли; шаги нумеруются для ссылок.
10. Нештатные случаи (FAIL/SKIP/BLOCKED) описаны: куда записать и что
    не делать; процедура выполнима без устного контекста.
11. Языковые скилы `lang-*` — лучшие практики и инструменты языка;
    при расхождении приоритет у SPEC/AGENTS и `CODING-STANDARD` проекта.
12. Ссылки на `REQ-<домен>-NNN` и диапазоны в скиле проверяются
    `make skills` против `doc/SPEC/`: ID должны существовать, а верхняя
    граница диапазона — совпадать с текущим максимумом домена (скил
    отстал от SPEC — FAIL).

## Как подключить

```bash
mkdir -p .agents/skills
cp -r <ai-rnd>/skills/* .agents/skills/
# или только нужные:
cp -r <ai-rnd>/skills/{test-automation,bugfix-regression} .agents/skills/
```

Pi/Agent Skills discovers `.agents/skills/*/SKILL.md`. Проверка:
запустить агента и `/skill:test-automation` (или убедиться, что
описание видно в системном промпте).

## Новый скил

`_template/SKILL.md` — заготовка. Добавить в каталог, проверить ссылки,
DoD и что правило не дублирует SPEC/AGENTS.
