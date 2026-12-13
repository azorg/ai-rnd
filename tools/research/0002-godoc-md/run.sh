#!/usr/bin/env bash
# File: "run.sh"
#
# Стенд исследования 0002: сверка README.md «gomarkdoc против godocmd»
# по проектам. Рабочие копии не меняются: вывод идёт в build/research.
#
# Запуск: tools/research/0002-godoc-md/run.sh [проект ...]
# Проекты: аргументы или переменная PROJECTS (пути через пробел).

set -euo pipefail

root=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$root"

projects=("$@")
if [ ${#projects[@]} -eq 0 ]; then
    if [ -z "${PROJECTS:-}" ]; then
        echo "usage: $0 <проект> [<проект> ...]  (или PROJECTS=\"...\")" >&2
        exit 2
    fi
    read -r -a projects <<<"$PROJECTS"
fi

out="$root/build/research/0002"
mkdir -p "$out/bin"
( cd tools/godocmd && go build -o "$out/bin/godocmd" . && go test ./... >/dev/null )

export GODOCMD_BIN="$out/bin/godocmd"
python3 tools/research/0002-godoc-md/compare.py \
    --godocmd "$out/godocmd" \
    --gomarkdoc "$out/gomarkdoc" \
    --projects "${projects[*]}" \
    ${LABELS:+--labels "$LABELS"} \
    --clean \
    --out "$root/doc/ai/research/artifacts/0002"

# EOF: "run.sh"
