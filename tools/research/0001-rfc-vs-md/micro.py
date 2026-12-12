#!/usr/bin/env python3
"""Микро-замер: цена отдельной конструкции в двух стилях (реальный текст)."""
import sys
import textwrap

sys.path.insert(0, "tools/research/0001-rfc-vs-md")
import tiktoken

ENC = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}

PROSE = (
    "Правило, которое можно проверить линтером, проверяется линтером, а не "
    "вниманием ревьюера. Новый код не добавляет находок; число находок — "
    "храповик: рост блокирует, снижение фиксируется. Подавление допускается "
    "только с причиной, идентификатором задачи и сроком, а массовое подавление "
    "считается дефектом процесса."
)

TITLE = "Линтеры и статический анализ"

ROWS = [
    ("Утилита", "Уровень", "Что проверяет"),
    ("gofmt / go fmt -s", "L0", "формат, упрощения"),
    ("go vet", "L0", "типичные ошибки"),
    ("go build ./...", "L0", "сборка"),
    ("golangci-lint run ./...", "L0", "агрегатор (staticcheck, errcheck, gosec)"),
    ("go test -race", "L1/L3", "гонки для конкурентных пакетов"),
    ("goimports", "L0 (опция)", "порядок/группировка импортов"),
]

BULLETS = [
    "Коммит — атомарное законченное изменение, прошедшее проверки, и один коммит — одна причина.",
    "Push в основную ветку и перезапись тегов запрещены всегда, включая политику авто-пуша.",
    "Чужую работу и чужие незакоммиченные изменения агент не коммитит и не пушит.",
]


def wrap_para(text, width=72, indent=""):
    return "\n".join(textwrap.wrap(text, width=width,
                                   initial_indent=indent,
                                   subsequent_indent=indent,
                                   break_long_words=False,
                                   break_on_hyphens=False))


def padded_table(rows):
    cells = [[c for c in r] for r in rows]
    cols = max(len(r) for r in cells)
    width = [max(len(r[i]) if i < len(r) else 0 for r in cells) for i in range(cols)]
    return "\n".join("  ".join((r[i] if i < len(r) else "").ljust(width[i])
                               for i in range(cols)).rstrip() for r in cells)


def md_table(rows):
    head = "| " + " | ".join(rows[0]) + " |"
    sep = "|" + "|".join("---" for _ in rows[0]) + "|"
    body = ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join([head, sep] + body)


def variants():
    """Пары (вариант, текст в стиле txt, текст в стиле md)."""
    yield "заголовок", f"### 6.13. {TITLE}", f"    6.13.  {TITLE}"
    yield "абзац-перенос", wrap_para(PROSE), PROSE
    yield "абзац-цитата", wrap_para(PROSE, 68, "    "), "> " + PROSE
    yield "таблица", padded_table(ROWS), md_table(ROWS)
    yield ("список", "\n".join(
        "* " + w[0] + "\n" + "\n".join("    " + x for x in textwrap.wrap(
            w[1:], width=68, break_long_words=False)[0:]) for w in BULLETS),
        "\n".join("- " + w for w in BULLETS))
    yield ("ссылка", "Скил: skills/go-lint (../../skills/go-lint/SKILL.md).",
           "Скил: [`go-lint`](../../skills/go-lint/SKILL.md).")
    yield ("инлайн-код", "Команда go vet ./... — статика.", "Команда `go vet ./...` — статика.")


def main():
    print(f'{"конструкция":16s} {"txt100k":>8s} {"md100k":>7s} {"Δ%":>7s} '
          f'{"txt2k":>7s} {"md2k":>6s} {"Δ2k%":>7s}')
    for name, txt, md in variants():
        out = [name]
        for enc in ("cl100k_base", "o200k_base"):
            tt = len(ENC[enc].encode(txt))
            tm = len(ENC[enc].encode(md))
            out += [tt, tm, round(100 * (tt - tm) / tm, 1)]
        print(f'{out[0]:16s} {out[1]:8d} {out[2]:7d} {out[3]:+7.1f} '
              f'{out[4]:7d} {out[5]:6d} {out[6]:+7.1f}')


if __name__ == "__main__":
    main()
