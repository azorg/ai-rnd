#!/usr/bin/env bash
# flake-probe.sh [N] — охота на флейки (REGULATION §6.5).
# Повторяет прогоны N раз (по умолчанию 3) под -race и собирает ЛЮБОЕ
# падение: «прогон прошёл» ничего не доказывает. Флейк — дефект: один
# повтор, затем карантин с отчётом и запись в KNOWN-FAILURES с TTL.
#   flake-probe.sh            # ./... под -race
#   flake-probe.sh 5 ./pkg/x  # 5 раз только пакет
set -uo pipefail
SELF=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=$SELF
while [ "$ROOT" != "/" ] && [ ! -d "$ROOT/.git" ] && [ ! -f "$ROOT/VERSION.txt" ]; do
    ROOT=$(dirname "$ROOT")
done
cd "$ROOT" || exit 2
N=${1:-3}; shift || true
PKGS=${*:-./...}
[ "$N" -ge 2 ] || { echo "usage: flake-probe.sh [N>=2] [packages...]" >&2; exit 2; }
echo "flake-probe: $N прогонов под -race: $PKGS"
fails=0
for i in $(seq 1 "$N"); do
    if ! go test -race -count=1 $PKGS 2>/tmp/flake-probe.log; then
        fails=$((fails + 1))
        echo "FAIL: прогон $i/$N упал:" >&2
        sed -n '1,20p' /tmp/flake-probe.log >&2
    fi
done
if [ "$fails" -gt 0 ]; then
    echo "flake-probe: нестабильно ($fails из $N) — флейк = дефект (§6.5)" >&2
    exit 1
fi
echo "flake-probe: ok ($N/$N)"
