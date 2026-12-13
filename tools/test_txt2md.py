#!/usr/bin/env python3
"""Регрессионные тесты tools/txt2md.py (миграция TXT → Markdown).

Проверяем то, что ломается при механической конвертации (playbook D):
заголовки, простые таблицы, «деревья» с неровными колонками, списки,
эквивалентность слов.

Запуск: python3 tools/test_txt2md.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import txt2md  # noqa: E402


class TestConvert(unittest.TestCase):
    def test_heading_levels(self):
        src = "1.  Раздел\n\n    1.1. Подраздел\n\n    Текст.\n"
        md = txt2md.convert(src)
        self.assertIn("## 1. Раздел", md)
        # подпункты в консервативном режиме не становятся заголовками
        self.assertNotIn("### 1.1.", md)
        md2 = txt2md.convert(src, conservative=False)
        self.assertIn("### 1.1. Подраздел", md2)
        self.assertIn("Текст.", md)

    def test_table_from_padded_columns(self):
        src = "1.  Каталог\n\n    Имя | Версия\n    ----|-------\n    bash | 4.4\n"
        md = txt2md.convert(src)
        self.assertIn("| Имя | Версия |", md)
        self.assertIn("| bash | 4.4 |", md)

    def test_tree_becomes_code_block(self):
        src = (
            "3.  Дерево\n\n"
            "    doc/SPEC/SPEC.txt     NORM  ядро\n"
            "    ChangeLog             HIST  дневник (человек/по указанию)\n"
            "    tests/                WORK\n"
        )
        md = txt2md.convert(src)
        self.assertIn("```", md)
        self.assertIn("doc/SPEC/SPEC.txt", md)
        # строки дерева не должны превратиться в таблицу с | в начале
        self.assertNotIn("| doc/SPEC/SPEC.txt |", md)

    def test_words_are_preserved(self):
        src = "1.  Правило\n\n    Всё, что можно проверить, проверяется.\n"
        md = txt2md.convert(src)
        ok, missing, _ = txt2md.verify(src, md)
        self.assertTrue(ok)
        self.assertEqual(missing, 0)

    def test_header_block(self):
        src = "ПРОЕКТ              СПЕЦИФИКАЦИЯ\nДата: ГГГГ-ММ-ДД     Статус: DRAFT\n\n1.  Раздел\n"
        md = txt2md.convert(src)
        self.assertIn("| Поле | Значение |", md)
        self.assertIn("СПЕЦИФИКАЦИЯ", md)


if __name__ == "__main__":
    unittest.main(verbosity=2)
