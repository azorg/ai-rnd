#!/usr/bin/env bash
# quality-metrics.sh [--dry-run] — метрики из артефактов (REGULATION §10).
# Считает числа только из файлов дерева (отчёты, реестры, репозиторий) и
# дописывает строку в doc/ai/quality/METRICS-HISTORY.tsv. История не
# перезаписывается: тренд важнее отдельного значения.
set -uo pipefail
SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$SELF; [ "$(basename "$SELF")" = scripts ] && ROOT=$(dirname "$SELF")
cd "$ROOT" || exit 2
HIST=${METRICS_HISTORY:-doc/ai/quality/METRICS-HISTORY.tsv}
mkdir -p "$(dirname "$HIST")"
[ -f "$HIST" ] || printf '# date\tbugs\topen\tdebt\tdocs\ttests\n' > "$HIST"

count_files() { find "$1" -maxdepth 1 -type f \( -name '*.md' -o -name '*.txt' \) \
    ! -name 'README.*' 2>/dev/null | wc -l | tr -d ' '; }
bugs=$(count_files doc/ai/bugs)
open=$(grep -rIl -E 'Статус \| (ОТКРЫТ|В РАБОТЕ)' doc/ai/bugs 2>/dev/null | wc -l | tr -d ' ')
debt=$(grep -cE '^\| TD-[0-9]+' doc/ai/debt/TECH-DEBT.md 2>/dev/null || echo 0)
docs=$(find doc -type f \( -name '*.md' -o -name '*.txt' \) 2>/dev/null | wc -l | tr -d ' ')
tests=$(grep -rIl -E '^func Test|^test_' --include='*_test.go' --include='test_*.py' . 2>/dev/null | wc -l | tr -d ' ')

row=$(printf '%s\t%s\t%s\t%s\t%s\t%s' "$(date -u +%F)" "$bugs" "$open" "$debt" "$docs" "$tests")
echo "metrics: $row"
if [ "${1:-}" = "--dry-run" ]; then exit 0; fi
printf '%s\n' "$row" >> "$HIST"
echo "metrics: записано в $HIST (история append-only)"
