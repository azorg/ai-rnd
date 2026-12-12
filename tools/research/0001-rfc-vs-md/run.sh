#!/usr/bin/env bash
# Воспроизведение исследования 0001: RFC-стиль vs Markdown.
# Требуется: python3, tiktoken (venv), локальный OpenAI-совместимый сервер
# с моделью (по умолчанию llama.cpp + Qwen4-35B-A3B на 127.0.0.1:8080).
set -euo pipefail
cd "$(dirname "$0")/../../.."          # корень ai-rnd

PY=${PY:-/tmp/tkenv/bin/python}
BASE=${BASE:-http://127.0.0.1:8080/v1}
MODEL=${MODEL:-/home/user/ai/qwen4/models/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf}
OUT=doc/ai/research/artifacts/0001
mkdir -p "$OUT"

echo "== 1. корпус (реальные документы -> пары txt/md)"
python3 tools/research/0001-rfc-vs-md/corpus.py

echo "== 2. токены: tiktoken (cl100k, o200k) и токенизатор модели"
"$PY" tools/research/0001-rfc-vs-md/measure_isolated.py /tmp/pairs-0001.json /tmp/isolated-0001.json
"$PY" tools/research/0001-rfc-vs-md/model_tokens.py "$BASE" "$MODEL" /tmp/pairs-0001.json

echo "== 3. микро-замер конструкций"
"$PY" tools/research/0001-rfc-vs-md/micro.py

echo "== 4. стоимость правок"
"$PY" tools/research/0001-rfc-vs-md/editcost.py /tmp/pairs-0001.json

echo "== 5. разбираемость (однозначность грамматики)"
"$PY" tools/research/0001-rfc-vs-md/parseability.py

echo "== 6. понимание (2 документа, 3 набора вопросов, temperature 0)"
"$PY" tools/research/0001-rfc-vs-md/comprehension_openai.py \
  "$BASE" "$MODEL" /tmp/corpus-0001/norms.md /tmp/corpus-0001/norms.txt md txt \
  --qa=tools/research/0001-rfc-vs-md/qa/norms.json
"$PY" tools/research/0001-rfc-vs-md/comprehension_openai.py \
  "$BASE" "$MODEL" /tmp/corpus-0001/norms.md /tmp/corpus-0001/norms.txt md txt \
  --qa=tools/research/0001-rfc-vs-md/qa/norms-aggregate.json
"$PY" tools/research/0001-rfc-vs-md/comprehension_openai.py \
  "$BASE" "$MODEL" /tmp/corpus-0001/tmpl-r-tools.md /tmp/corpus-0001/tmpl-r-tools.txt md txt \
  --qa=tools/research/0001-rfc-vs-md/qa/tools.json

echo "== готово; агрегаты — doc/ai/research/artifacts/0001/"
