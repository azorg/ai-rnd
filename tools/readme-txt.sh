#!/usr/bin/env bash
# readme-txt.sh — README.txt Go-пакетов из `go doc -all` (REGULATION §2.8,
# CODING-STANDARD 10.6). README.md делает tools/godocmd, README.txt — этот
# скрипт: вместе они дают полный набор документации пакета и один гейт
# свежести.
#
# Использование:
#   readme-txt.sh [--check] [--config FILE] [ROOT]
#
#   ROOT    каталог модуля (по умолчанию — текущий); пакеты берутся из
#           `go list ./...`.
#   --check только проверить свежесть (код 1 при расхождении/отсутствии).
#   --config файл исключений (по умолчанию ROOT/godocmd.conf): строки
#           «путь: skip» — тот же список, что у генератора README.md.
#
# Пакеты, не собираемые go doc (только build-теги, нет исходников под
# платформу), не считаются ошибкой: они печатаются как skip. Это
# согласовано с godocmd, который для них требует `-tags=...` в конфиге.
#
# Примеры:
#   bash tools/readme-txt.sh .                  # перегенерировать
#   bash tools/readme-txt.sh --check .          # гейт
set -u

check=0
config=""
root="."
usage() {
    sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --check) check=1; shift ;;
        --config) config="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        -*) echo "readme-txt: unknown option $1" >&2; usage >&2; exit 2 ;;
        *) root="$1"; shift ;;
    esac
done

if [ ! -d "$root" ]; then
    echo "readme-txt: no such directory: $root" >&2
    exit 2
fi
if ! root=$(cd "$root" && pwd); then
    echo "readme-txt: cannot enter $root" >&2
    exit 2
fi
[ -n "$config" ] || config="$root/godocmd.conf"
if ! command -v go >/dev/null 2>&1; then
    echo "readme-txt: go not found" >&2
    exit 2
fi

# Список исключений из godocmd.conf: строки «<путь>: skip»; шаблон
# «<каталог>/**» охватывает подкаталоги (форки, архив, примеры).
skip=""
if [ -f "$config" ]; then
    while IFS= read -r line || [ -n "$line" ]; do
        line=${line%%#*}
        case "$line" in
            *:*) ;;
            *) continue ;;
        esac
        rel=$(printf '%s' "${line%%:*}" | tr -d '\r' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
        flags=${line#*:}
        case " $flags " in
            *" skip "*) skip="$skip $rel" ;;
        esac
    done < "$config"
fi

list=$(cd "$root" && go list -e -f '{{.Dir}}' ./... 2>/dev/null) || {
    echo "readme-txt: go list failed in $root" >&2
    exit 2
}

# is_skipped <путь> — исключён ли пакет (точный путь или «каталог/**»).
is_skipped() {
    for pat in $skip; do
        case "$pat" in
            */\*\*) case "$1" in "${pat%\*\*}"*) return 0 ;; esac ;;
            *) [ "$pat" = "$1" ] && return 0 ;;
        esac
    done
    return 1
}

tmp=$(mktemp -d 2>/dev/null || mktemp -d -t readmetxt) || exit 2
trap 'rm -rf "$tmp"' EXIT

start=$(date +%s)
packages=0 written=0 fresh=0 stale=0 skipped=0 failed=0
for dir in $list; do
    [ -n "$dir" ] || continue
    case "$dir" in
        "$root") rel="." ;;
        "$root"/*) rel=${dir#"$root"/} ;;
        *) continue ;;
    esac
    if is_skipped "$rel"; then
        skipped=$((skipped + 1))
        continue
    fi
    packages=$((packages + 1))

    if ! ( cd "$dir" && go doc -all . >"$tmp/README.txt" 2>"$tmp/err" ); then
        skipped=$((skipped + 1))
        reason=$(head -1 "$tmp/err" 2>/dev/null)
        echo "readme-txt: skip $rel ($reason)"
        continue
    fi
    file="$dir/README.txt"
    if [ -f "$file" ] && cmp -s "$tmp/README.txt" "$file"; then
        fresh=$((fresh + 1))
        continue
    fi
    if [ "$check" = "1" ]; then
        if [ -f "$file" ]; then
            echo "readme-txt: out of date: $rel/README.txt"
        else
            echo "readme-txt: missing: $rel/README.txt"
        fi
        stale=$((stale + 1))
        continue
    fi
    if cp "$tmp/README.txt" "$file"; then
        written=$((written + 1))
    else
        echo "readme-txt: cannot write $file" >&2
        failed=$((failed + 1))
    fi
done
elapsed=$(( $(date +%s) - start ))

echo "readme-txt: packages=$packages written=$written up-to-date=$fresh stale=$stale skipped=$skipped errors=$failed in ${elapsed}s"
if [ "$failed" -gt 0 ] || { [ "$check" = "1" ] && [ "$stale" -gt 0 ]; }; then
    exit 1
fi
exit 0
