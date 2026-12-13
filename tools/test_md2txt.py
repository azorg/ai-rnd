#!/usr/bin/env python3
"""Регрессионные тесты tools/md2txt.py (заголовки, таблицы, код).

Запуск: python3 tools/test_md2txt.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md2txt  # noqa: E402


class TestConvert(unittest.TestCase):
    # spec: REQ-SELF-011
    # origin: bugs/0002
    def test_heading_advances(self):
        """Заголовок не должен зацикливать convert (дефект 2026-12-13)."""
        self.assertEqual(md2txt.convert("# T\n\nbody\n", "plain"),
                         "T\n\nbody\n")

    def test_jira_heading_and_table(self):
        out = md2txt.convert(
            "# H\n\n| a | b |\n|---|---|\n| 1 | 2 |\n", "jira")
        self.assertIn("h1. H", out)
        self.assertIn("||a||b||", out)
        self.assertIn("|1|2|", out)

    def test_list_and_code(self):
        out = md2txt.convert("- a\n- b\n\n```\nx\n```\n", "plain")
        self.assertIn("- a", out)
        self.assertIn("    x", out)

    def test_many_headings(self):
        src = "\n".join(f"# H{i}\ntext" for i in range(500))
        out = md2txt.convert(src, "plain")
        self.assertIn("H0", out)
        self.assertIn("H499", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
