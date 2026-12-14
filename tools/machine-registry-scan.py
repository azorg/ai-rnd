#!/usr/bin/env python3
"""machine-registry-scan — находки FMT-04 (дефект 0007).

Сканирует .md-файлы (пути — аргументы командной строки) и печатает те,
которые по содержанию похожи на машинный реестр, читаемый кодом:
инвентари, чеки приёмки, храповики/baseline, статусы, машинные индексы.
Машинные реестры остаются TXT безусловно (REGULATION §4.10).

Признаки — в tools/txt2md.py (looks_like_machine_registry): табулированные
записи либо трубчатые записи с ID и статусным словарём без
markdown-разделителя; code-ограждения и комментарии игнорируются.
Использование: find ... -name '*.md' -print0 | xargs -0 machine-registry-scan.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import txt2md  # noqa: E402


def scan(paths):
    """Печать путей файлов, похожих на машинный реестр."""
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        if txt2md.looks_like_machine_registry(text):
            print(path)


if __name__ == "__main__":
    scan(sys.argv[1:])