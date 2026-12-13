#!/usr/bin/env python3
"""Тесты tools/journal2md.py: шапка называет СТАРОЕ имя, даты → ##."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journal2md  # noqa: E402

SRC = """2026.12.12 [Сб] (модель AI) <AI>
 * ЗАКРЫТО: сделано
 * ДОБАВЛЕНО: ещё
   продолжение строки

2026.11.01 (ВТ) 1.5.0
 * выпуск
"""


class TestJournal(unittest.TestCase):
    # spec: REQ-SELF-008
    # origin: bugs/0003
    def test_header_names_legacy(self):
        md = journal2md.convert(SRC, "AGENT-LOG (x)", "ChangeLog.ai")
        self.assertIn("назывался `ChangeLog.ai`", md)
        self.assertNotIn("назывался `AGENT-LOG", md)

    def test_dates_become_headings(self):
        md = journal2md.convert(SRC, "t", "ChangeLog.ai")
        self.assertIn("## 2026.12.12 [Сб] (модель AI) <AI>", md)
        self.assertIn("## 2026.11.01 (ВТ) 1.5.0", md)

    def test_bullets_and_words(self):
        md = journal2md.convert(SRC, "t", "ChangeLog.ai")
        self.assertIn("- ЗАКРЫТО: сделано", md)
        got = {w.lower() for w in journal2md.words(md)}
        lost = [w for w in journal2md.words(SRC) if w.lower() not in got]
        self.assertEqual(lost, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
