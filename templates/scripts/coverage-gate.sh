#!/usr/bin/env bash
# coverage-gate.sh [--update] — храповик покрытия (REGULATION §6.4).
#   база: doc/ai/quality/COVERAGE-BASELINE.tsv  (<пакет>\t<процент>)
#   ухудшение по пакету — FAIL; улучшение — PASS, база обновляется
#   человеком (--update) отдельным коммитом с причиной.
# Ограничения: тест-пакеты без кода и `main` пропускаются; покрытие —
# показатель формы, не качества (см. §6.4).
set -uo pipefail
SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$SELF
while [ "$ROOT" != "/" ] && [ ! -d "$ROOT/.git" ] && [ ! -f "$ROOT/VERSION.txt" ]; do
    ROOT=$(dirname "$ROOT")
done
cd "$ROOT" || exit 2
BASE=${COVERAGE_BASELINE:-doc/ai/quality/COVERAGE-BASELINE.tsv}
mkdir -p "$(dirname "$BASE")"
[ -f "$BASE" ] || printf '# пакет\tпроцент покрытия (REGULATION §6.4)\n' > "$BASE"

out=$(go test -cover ./... 2>/dev/null | sed -n 's/.*\t\([^ \t]*\)\t.*coverage: \([0-9.]*\)%.*/\1 \2/p')
[ -n "$out" ] || { echo "coverage: skip (нет пакетов с тестами)"; exit 0; }

fail=0; improved=0
tmp=$(mktemp)
printf '%s\n' "$out" | while read -r pkg pct; do
    printf '%s\t%s\n' "$pkg" "$pct"
done > "$tmp"

while read -r pkg pct; do
    [ -n "$pkg" ] || continue
    base=$(awk -F'\t' -v p="$pkg" '$1==p{print $2}' "$BASE" | tail -n1)
    if [ -z "$base" ]; then
        echo "new: $pkg ${pct}%"
        continue
    fi
    if awk -v a="$pct" -v b="$base" 'BEGIN{exit !(a+0 < b+0)}'; then
        echo "FAIL: $pkg покрытие упало: ${base}% -> ${pct}%" >&2
        fail=1
    elif awk -v a="$pct" -v b="$base" 'BEGIN{exit !(a+0 > b+0)}'; then
        echo "up:  $pkg ${base}% -> ${pct}% (обновить базой --update)"
        improved=1
    fi
done < "$tmp"

if [ "${1:-}" = "--update" ]; then
    {
        echo "# пакет	процент покрытия (REGULATION §6.4)"
        sort "$tmp"
    } > "$BASE.tmp" && mv "$BASE.tmp" "$BASE"
    echo "coverage: база обновлена ($(wc -l < "$tmp") пакетов)"
    rm -f "$tmp"
    exit 0
fi
rm -f "$tmp"
[ "$improved" -eq 1 ] && echo "hint: покрытие выросло — обновить базой (--update) отдельным коммитом"
[ "$fail" -eq 0 ] && echo "coverage: ok"
exit "$fail"
