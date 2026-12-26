import os
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication
from editor import Editor
from store import Form, Record


class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.widget = Editor()
        self.addCleanup(self.widget.deleteLater)

    def test_fill_fields(self):
        editor = self.widget
        editor.open()
        self.assertFalse(editor.has_changes())
        editor.title.setText("Книга")
        editor.tags.setText("роман")
        editor.body.setPlainText("Текст")
        editor.category.setCurrentText("Учёба")
        editor.status.setCurrentText("В работе")
        editor.priority.setCurrentText("Высокий")
        editor.star.click()
        self.assertTrue(editor.has_changes())
        self.assertEqual(editor.values(), Form("Книга", "Текст", "роман", "Учёба",
                                               "В работе", "Высокий", True))

    def test_read_only_then_edit(self):
        record = Record(7, "2026-03-10T12:31:00", Form("Планы", "Купить билеты"))
        editor = self.widget
        editor.open(record, True)
        self.assertTrue(editor.body.isReadOnly())
        self.assertFalse(editor.status.isEnabled())
        self.assertTrue(editor.save_button.isHidden())
        editor.edit_button.click()
        self.assertTrue(editor.status.isEnabled())
        self.assertFalse(editor.title.isReadOnly())
        self.assertEqual(record.form, editor.values())
