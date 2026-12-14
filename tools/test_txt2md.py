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


class TestProtection(unittest.TestCase):
    """RFC-стиль и заметки к RFC не мигрируют (дефект 0002)."""

    # spec: REQ-SELF-008
    # origin: bugs/0002
    def test_rfc_notes_protected(self):
        self.assertTrue(txt2md.migration_protected(
            "doc/ai/rfc-notes/rfc-notes-4250.txt"))
        self.assertTrue(txt2md.migration_protected(
            "pkg/x/doc/rfc-1928-addons.txt"))
        self.assertTrue(txt2md.migration_protected("rfc_notes.txt"))

    def test_rfc_content_detected(self):
        rfc = ("ClearNET                      RFC 1928 ADDONS\n"
               "doc/rfc-1928-addons.txt          2026.12.05\n"
               "Категория: дополнение (НЕ RFC)\n")
        self.assertTrue(txt2md.looks_like_rfc(rfc))
        self.assertTrue(txt2md.migration_protected("x/notes.txt", rfc))
        plain = "1.  Раздел\n\n    Текст без ссылок на нормативы.\n"
        self.assertFalse(txt2md.looks_like_rfc(plain))

    def test_regular_docs_not_protected(self):
        self.assertFalse(txt2md.migration_protected("doc/SPEC/SPEC.txt"))
        self.assertFalse(txt2md.migration_protected("doc/ai/plans/0001.plan.txt"))

    # spec: REQ-SELF-008
    # origin: bugs/0007
    def test_machine_registry_tab_protected(self):
        # храповик/baseline: табулированные записи «ключ<TAB>значение»
        baseline = ("# baseline - храповик (только сокращается)\n"
                    "literal\tAdd package and file:line (src-pkg)\n"
                    "literal\tAdd source file:line (src)\n"
                    "literal\tNetwork secret\n"
                    "literal\tProfile name\n"
                    "literal\tRetry later\n"
                    "key\tapp_name\n")
        self.assertTrue(txt2md.looks_like_machine_registry(baseline))
        self.assertTrue(txt2md.migration_protected("doc/i18n-baseline.txt",
                                                   baseline))

    def test_machine_registry_pipe_protected(self):
        # инвентарь/чеки: «ID | ... | статус | ...» без markdown-
        # разделителя, статусный словарь
        controls = (
            "0. ПРАВИЛА\n\n"
            "    0.1. ID неизменяемы.\n"
            "    C-01 | screen    | §9.1  | app/MainActivity.kt:44 | ok    | экран\n"
            "    C-02 | list      | §9.13 | app/MainActivity.kt:55 | ok    | строки\n"
            "    C-03 | button    | §9.1  | app/MainActivity.kt:87 | drift | кнопка\n"
            "    C-04 | dialog    | §9.13 | app/MainActivity.kt:300 | removed | диалог\n"
            "    C-05 | toggle    | §9.1  | app/MainActivity.kt:238 | pending | переключатель\n")
        self.assertTrue(txt2md.looks_like_machine_registry(controls))
        self.assertTrue(txt2md.migration_protected("doc/CONTROLS.txt",
                                                   controls))

    def test_markdown_table_not_protected(self):
        # markdown-таблица имеет разделитель и заголовок - не реестр
        md = ("# Отчёт\n\n| Имя | Версия | Статус |\n"
              "| --- | --- | --- |\n"
              "| bash | 4.4 | ok |\n"
              "| curl | 8.0 | ok |\n"
              "| git | 2.39 | drift |\n"
              "| make | 4.3 | ok |\n"
              "| sed | 4.9 | ok |\n")
        self.assertFalse(txt2md.looks_like_machine_registry(md))

    def test_tab_indented_journal_not_protected(self):
        # журнал с табовым отступом списков (AGENT-LOG): табуляция —
        # отступ, а не разделитель полей (ложное срабатывание 0007)
        journal = "# Журнал\n\n"
        journal += "2026.12.06 - pi (AI)\n"
        for i in range(6):
            journal += ("\t* файл.go: функция - описание изменения "
                        f"строки {i}\n\t\tпродолжение описания.\n")
        self.assertFalse(txt2md.looks_like_machine_registry(journal))

    def test_document_quoting_registry_not_protected(self):
        # документ, цитирующий реестр внутри code-ограждения, - не реестр
        doc = ("# Отчёт\n\n    Формат строки реестра:\n\n"
               "```\n"
               "    C-01 | screen | §9.1 | app/X.kt:44 | ok | экран\n"
               "    C-02 | list | §9.13 | app/X.kt:55 | ok | строки\n"
               "    C-03 | button | §9.1 | app/X.kt:87 | ok | кнопка\n"
               "    C-04 | dialog | §9.13 | app/X.kt:300 | ok | диалог\n"
               "    C-05 | toggle | §9.1 | app/X.kt:238 | ok | ключ\n"
               "```\n\n    Текст после ограждения.\n")
        self.assertFalse(txt2md.looks_like_machine_registry(doc))

    def test_prose_not_protected(self):
        prose = ("1.  Раздел\n\n    Текст абзаца без табов и ID-записей.\n\n"
                 "2.  Раздел\n\n    Ещё текст, Pipe | символы не считаются.\n"
                 "    C-01 | здесь одна запись - ниже порога в 5.\n")
        self.assertFalse(txt2md.looks_like_machine_registry(prose))
        self.assertFalse(txt2md.migration_protected("doc/ai/plans/x.txt",
                                                    prose))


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
