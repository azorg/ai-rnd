#!/usr/bin/env bash
# sast-gate.sh [--update] — секреты и SAST с базой (REGULATION §6.4, §6.9).
# 1) секреты: gitleaks (если установлен) и встроенный скан по шаблонам;
#    любая находка — FAIL (секрет в дереве не бывает «допустимым»);
# 2) SAST: команда из SAST_CMD (по умолчанию golangci-lint) считает
#    находки; рост относительно базы doc/ai/quality/SAST-BASELINE.tsv —
#    FAIL; снижение — обновить базу отдельным коммитом (--update).
set -uo pipefail
SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$SELF; [ "$(basename "$SELF")" = scripts ] && ROOT=$(dirname "$SELF")
cd "$ROOT" || exit 2
BASE=${SAST_BASELINE:-doc/ai/quality/SAST-BASELINE.tsv}
TOOL=sast
mkdir -p "$(dirname "$BASE")"

fail=0
if command -v gitleaks >/dev/null 2>&1; then
    gitleaks detect --no-git --redact --exit-code 1 -q || fail=1
else
    echo "sast: gitleaks не установлен — встроенный скан"
    hits=$(grep -rInE 'BEGIN [A-Z ]*PRIVATE KEY|ghp_[A-Za-z0-9]{20,}|glpat-[A-Za-z0-9_-]{15,}|AKIA[0-9A-Z]{16}' \
        --exclude-dir=.git --exclude-dir=vendor --exclude-dir=node_modules \
        --exclude-dir=build --exclude='*.example' . 2>/dev/null | head -n5)
    if [ -n "$hits" ]; then echo "FAIL секреты: $(echo "$hits" | tr '\n' ' ')" >&2; fail=1; fi
fi

count=0
if [ -n "${SAST_CMD:-}" ]; then
    out=$(eval "$SAST_CMD" 2>/dev/null || true)
    count=$(printf '%s\n' "$out" | grep -cE '^\S+\.go:[0-9]+' || true)
elif command -v golangci-lint >/dev/null 2>&1; then
    out=$(golangci-lint run --out-format=line-number ./... 2>/dev/null || true)
    count=$(printf '%s\n' "$out" | grep -cE '^[^:]+\.go:[0-9]+' || true)
fi
base=$(awk -F'\t' -v t="$TOOL" '$1==t{print $2}' "$BASE" 2>/dev/null | tail -n1)
base=${base:-0}
if [ "${1:-}" = "--update" ]; then
    printf '%s\t%s\t%s\n' "$TOOL" "$count" "$(date -u +%F)" >> "$BASE"
    echo "sast: база обновлена ($TOOL=$count)"
    exit "$fail"
fi
echo "sast: находок $count, база $base"
if [ "$count" -gt "$base" ]; then
    echo "FAIL: рост находок ($count > $base) — правится код, не база" >&2
    fail=1
fi
[ "$fail" -eq 0 ] && echo "sast: ok"
exit "$fail"
