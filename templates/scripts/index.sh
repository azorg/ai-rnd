#!/usr/bin/env bash
# File: "index.sh"
#
# DEPRECATED 2026-12-22: замена — статические карты doc/ai/index/*
# и индекс поставки `we idx` (REGULATION §7.5, patterns/navigation.md).
# Обёртка оставлена как fallback для проектов без `we`.
#
# Обёртка над tools/idx/idx.py: единая точка для агента и человека.
# Индекс — вне git (.cache/idx/index.db), права 0600, секреты вырезаются.
#
#   ./scripts/index.sh index
#   ./scripts/index.sh search "единая очередь"
#   ./scripts/index.sh sym NewLogger
#   ./scripts/index.sh refs putBuf
#   ./scripts/index.sh map route
#   ./scripts/index.sh stats
#   ./scripts/index.sh check      # exit 1, если индекс устарел
#
# env: ROOT (корень проекта), IDX_DB (путь к БД), IDX_PY (путь к idx.py)

set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ROOT=${ROOT:-$(cd "$HERE/.." && pwd)}
DB=${IDX_DB:-$ROOT/.cache/idx/index.db}
PY=${IDX_PY:-$HERE/../tools/idx/idx.py}
[ -f "$PY" ] || { echo "index: not found: $PY" >&2; exit 2; }
exec python3 "$PY" --root "$ROOT" --db "$DB" "$@"
