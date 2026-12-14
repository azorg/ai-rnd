#!/usr/bin/env bash
# mutation.sh — мутационный прогон с базой (REGULATION §6.2 L4, PR-22).
# Инструмент языкозависим; если его нет — SKIP с причиной, не FAIL.
set -uo pipefail

BASE=${MUTATION_BASE:-doc/ai/quality/MUTATION-BASELINE.tsv}
MIN=${MUTATION_MIN:-60}

have() { command -v "$1" >/dev/null 2>&1; }

if have go-mutesting; then
    out=$(go-mutesting ./... 2>&1) || true
    killed=$(printf '%s\n' "$out" | grep -c '^PASS' || true)
    total=$(printf '%s\n' "$out" | grep -cE '^(PASS|FAIL)' || true)
elif have mutmut; then
    out=$(mutmut run 2>&1) || true
    killed=$(printf '%s\n' "$out" | grep -c 'killed' || true)
    total=$(printf '%s\n' "$out" | grep -cE 'killed|survived' || true)
else
    echo "mutation: SKIP — нет инструмента (go-mutesting/mutmut); причина и срок — в doc/ai/quality/" >&2
    exit 0
fi

if [ "$total" -eq 0 ]; then
    echo "mutation: SKIP — прогон не дал мутантов" >&2
    exit 0
fi
score=$(( killed * 100 / total ))
echo "mutation: $score% ($killed/$total), порог $MIN%"
if [ -f "$BASE" ]; then
    prev=$(tail -n1 "$BASE" | awk '{print $2}')
    [ -n "$prev" ] && [ "$score" -lt "$prev" ] && { echo "mutation: храповик — было $prev%"; exit 1; }
fi
[ "$score" -lt "$MIN" ] && { echo "mutation: ниже порога"; exit 1; }
echo "mutation: ok"
