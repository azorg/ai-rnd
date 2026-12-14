#!/usr/bin/env bash
# Стенд 0011: доказательство эффекта предкодового контроля (§5.3 Э3).
#
# Три песочницы с известным составом дефектов:
#   clean  — AC покрыты, сирот нет        → ожидается PASS, 0 находок
#   holes  — посеяно 4 дефекта            → ожидается 4 находки (P0=1, P1=3)
#   legacy — только REQ, без AC           → ожидается BLOCKED, 0 находок
#
# Запуск:  bash tools/research/0011-precode-gate/run.sh [--quiet]
# Выход:   0 — все ожидания совпали, 1 — расхождение, 2 — ошибка.
set -uo pipefail

SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd "$SELF/../../.." && pwd)
TOOL="$ROOT/tools/pre-check.py"
QUIET=0
[ "${1:-}" = "--quiet" ] && QUIET=1

fail=0
expect() { # имя режим ожидаемый_статус ожидаемых_находок
    local name=$1 mode=$2 want=$3 wantn=$4 out status n
    out=$(python3 "$TOOL" "$mode" "$SELF/$name")
    status=$(printf '%s\n' "$out" | sed -n '1s/.* — \([A-Z]*\)$/\1/p')
    n=$(printf '%s\n' "$out" | grep -cE '^  P[012] ')
    local ok="ok"
    [ "$status" != "$want" ] && { ok="FAIL(status=$status want=$want)"; fail=1; }
    [ "$n" != "$wantn" ] && { ok="$ok FAIL(findings=$n want=$wantn)"; fail=1; }
    [ "$QUIET" -eq 0 ] && printf '%-6s %-12s %-8s findings=%s  %s\n' \
        "$name" "$mode" "$status" "$n" "$ok"
    return 0
}

expect clean   --before-code PASS 0
expect clean   --check       PASS 0
expect holes   --before-code FAIL 3
expect holes   --check       FAIL 4
expect draft   --check       BLOCKED 0
expect skipped --check       FAIL 2
expect legacy  --before-code BLOCKED 0
expect legacy  --check       BLOCKED 0

if [ "$QUIET" -eq 0 ]; then
    echo
    echo "Ожидания: clean 0, holes 3/4, draft BLOCKED (покрытие не требуется),"
    echo "skipped 2 (тег у пропущенного теста не считается), legacy BLOCKED."
fi
exit "$fail"
