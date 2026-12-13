#!/usr/bin/env bash
# api-snapshot.sh — снимок контрактов проекта (REGULATION §4.6).
#   api-snapshot.sh --write   обновить снимок
#   api-snapshot.sh           проверить (exit 1 при расхождении)
#
# Что снимаем: задаётся в `scripts/api-packages.txt` (по строке на пакет,
# `#` — комментарий). Для Go — `go doc -all` по пакетам (публичный API);
# для CLI/схемы — свой генератор, подставьте в gen().
# Заголовок (дата, ревизия) в сравнение не входит: он отделён строкой-маркером.
# Изменение API — отдельное решение (CR/`D-*`), а не случайная правка: гейт
# покажет дифф, принять или откатить — человек.
set -uo pipefail
SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$SELF
while [ "$ROOT" != "/" ] && [ ! -d "$ROOT/.git" ] && [ ! -f "$ROOT/VERSION.txt" ]; do
    ROOT=$(dirname "$ROOT")
done
cd "$ROOT" || exit 2
SNAP=${SNAP:-doc/SPEC/contracts.snapshot}
LIST=${API_LIST:-scripts/api-packages.txt}
HEADER_LINES=${API_HEADER_LINES:-6}

gen() {
    local p
    [ -f "$LIST" ] || { echo "api-snapshot: нет $LIST" >&2; return 1; }
    while IFS= read -r p; do
        case "$p" in ''|'#'*) continue ;; esac
        echo "================================================================"
        echo "PACKAGE $p"
        echo "================================================================"
        go doc -all "$p" 2>/dev/null || return 1
        echo
    done < "$LIST"
}

if [ "${1:-}" = "--write" ]; then
    mkdir -p "$(dirname "$SNAP")"
    tmp=$(mktemp) || exit 2
    trap 'rm -f "$tmp"' EXIT
    gen > "$tmp" || { echo "api-snapshot: генерация не удалась" >&2; exit 2; }
    {
        echo "<проект>                          СНИМОК КОНТРАКТОВ (СГЕНЕРИРОВАНО)"
        echo "${SNAP}       Дата: $(date -u +%Y-%m-%d)"
        echo "Ревизия: $(git rev-parse --short HEAD 2>/dev/null || echo no-git)"
        echo "DO NOT EDIT: обновлять api-snapshot.sh --write; принятие — CR/D-*."
        echo "Пакеты: $LIST; инструмент: go doc -all."
        echo
        cat "$tmp"
    } > "$SNAP"
    echo "api-snapshot: written $SNAP"
    exit 0
fi

[ -f "$SNAP" ] || { echo "api-snapshot: нет $SNAP (run --write)" >&2; exit 2; }
tmp=$(mktemp) || exit 2
old=$(mktemp) || exit 2
trap 'rm -f "$tmp" "$old"' EXIT
gen > "$tmp" || { echo "api-snapshot: генерация не удалась" >&2; exit 2; }
tail -n +"$((HEADER_LINES + 1))" "$SNAP" > "$old"
if ! diff -u "$old" "$tmp" >/tmp/api-snapshot.diff; then
    echo "api-snapshot: контракты изменились — ревью диффа, затем --write" >&2
    sed -n '1,60p' /tmp/api-snapshot.diff >&2
    exit 1
fi
echo "api-check: ok"
