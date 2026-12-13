# Координация агентов в ai-rnd

Это дерево ведут несколько агентов одновременно (пилоты, правки правил,
аудит). Договариваются **файлами**, а не «в лоб». Нормативный текст —
`REGULATION.md` §7.6; полный набор команд и правила — в
[`templates/agents/README.md`](../templates/agents/README.md).

| Файл | Чем является | В git |
|---|---|---|
| `STATUS` | светофор `IDLE\|WORKING\|DONE\|WAIT`, одна строка | да |
| `chat.log` | append-only хроника (кто, когда, что) | нет |
| `locks/<путь>.lock` | кто правит файл | нет |
| `coord.sh` | status/done/claim/release/lock/locks/say/sweep | да |
| `wait-continue.sh` | watcher авто-продолжения | да |
| `HANDOFF-<тема>.md` | передача смены | по решению |

## Минимум для сессии

```bash
bash agents/coord.sh status                       # кто в дереве
tail -n 20 agents/chat.log 2>/dev/null            # что происходит
bash agents/coord.sh status WORKING pi "что делаю"
bash agents/coord.sh claim pi REGULATION.md       # перед правкой
bash agents/coord.sh done pi "итог"               # DONE + все мои локи
```

## Особенности этого дерева

* Правки нормативных документов (`REGULATION`, `COMPARISON`, шаблоны)
  мелкие и частые: `claim` на конкретный файл, `release` сразу после
  коммита — иначе лочки копятся.
* `make check` — общий гейт: запускать после своих правок, не во время
  чужих (см. `STATUS`).
* `chat.log` — не отчёт: отчёты в `doc/ai/*`, `AGENT-LOG.md`.
