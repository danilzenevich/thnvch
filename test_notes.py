"""Проверки на временной базе, без доступа к личным заметкам."""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QMessageBox

from main import Window
from storage import Storage


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "notes.sqlite3"
        self.store = Storage(self.path)
        self.addCleanup(self.store.close)

    def test_persistence(self):
        key = self.store.save(None, "Заголовок", "Текст")
        self.store.set_favorite(key, True)
        self.store.save(key, "Планы", "Строка 1\nСтрока 2")
        self.store.close()
        reopened = Storage(self.path)
        self.addCleanup(reopened.close)
        note, = reopened.notes()
        self.assertEqual((note.title, note.body), ("Планы", "Строка 1\nСтрока 2"))
        self.assertTrue(note.favorite)

    def test_empty_note(self):
        with self.assertRaises(ValueError):
            self.store.save(None, " ", " \n")
        self.assertFalse(self.store.notes())

    def test_text_without_title(self):
        self.store.save(None, "", "Первая строка\nВторая строка")
        self.assertEqual(self.store.notes()[0].caption, "Первая строка")

    def test_search_is_literal(self):
        self.store.save(None, "Встреча", "План на 100%: 'май'")
        note, = self.store.notes()
        self.assertTrue(note.matches("ВСТРЕЧА", False))
        self.assertTrue(note.matches("100%: 'МАЙ'", False))
        self.assertFalse(note.matches("_", False))
        self.assertFalse(note.matches("план", True))

    def test_delete_by_id(self):
        first = self.store.save(None, "Дела", "Понедельник")
        second = self.store.save(None, "Дела", "Вторник")
        self.store.delete(first)
        self.assertEqual([n.id for n in self.store.notes()], [second])


class WindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Storage(Path(folder.name) / "test.sqlite3")
        self.addCleanup(self.store.close)
        self.w = Window(self.store)
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.deleteLater)

    def tearDown(self):
        self.w.autosave.stop()
        self.w.hide()

    def test_autosave(self):
        QTest.keyClick(self.w, Qt.Key_N, Qt.ControlModifier)
        QTest.keyClicks(self.w.title, "Test")
        QTest.qWait(1100)
        self.assertEqual(self.store.notes()[0].title, "Test")
        self.assertFalse(self.w.dirty)

    def test_save_shortcut_and_close(self):
        self.w.new()
        self.w.body.insertPlainText("Текст")
        QTest.keyClick(self.w.body, Qt.Key_S, Qt.ControlModifier)
        self.assertEqual(len(self.store.notes()), 1)
        self.w.body.insertPlainText(" после правки")
        self.assertTrue(self.w.close())
        self.assertEqual(self.store.notes()[0].body, "Текст после правки")

    def test_switch_while_typing(self):
        self.w.new()
        self.w.body.insertPlainText("Один")
        self.w.new()
        self.w.body.insertPlainText("Два")
        pos = self.w.list.visualItemRect(self.w.list.item(0)).center()
        QTest.mouseClick(self.w.list.viewport(), Qt.LeftButton, pos=pos)
        self.app.processEvents()
        self.assertEqual(self.w.body.toPlainText(), "Один")
        self.assertEqual([n.body for n in self.store.notes()], ["Два", "Один"])

    def test_search_and_favorites(self):
        self.w.new()
        self.w.body.insertPlainText("Москва")
        self.w.favorite.click()
        self.w.new()
        self.w.body.insertPlainText("Казань")
        self.w.search.setText("кАзАнь")
        self.assertEqual(self.w.body.toPlainText(), "Казань")
        self.w.favorites.click()
        self.assertEqual(self.w.list.count(), 0)
        self.w.search.clear()
        self.assertEqual(self.w.body.toPlainText(), "Москва")
        self.w.favorite.click()
        self.assertEqual(self.w.list.count(), 0)
        self.w.all_notes.click()
        self.assertEqual(self.w.list.count(), 2)

    def test_deletion_requires_confirmation(self):
        self.w.new()
        self.w.body.insertPlainText("Покупки")
        self.w.save_button.click()
        with patch.object(self.w, "confirm", return_value=False):
            self.w.trash.click()
        self.assertEqual(len(self.store.notes()), 1)
        with patch.object(self.w, "confirm", return_value=True):
            self.w.trash.click()
        self.assertEqual(self.w.pages.currentIndex(), 0)
        self.assertFalse(self.store.notes())

    def test_empty_edit_keeps_saved_version(self):
        self.w.new()
        self.w.body.insertPlainText("Черновик")
        self.w.save()
        self.w.body.clear()
        with patch.object(self.w, "confirm", return_value=False):
            self.assertFalse(self.w.close())
        self.assertEqual(self.store.notes()[0].body, "Черновик")

    def test_write_error_keeps_draft(self):
        self.w.new()
        self.w.body.insertPlainText("Новый текст")
        with patch.object(self.store, "save", side_effect=sqlite3.OperationalError()), \
                patch.object(QMessageBox, "warning"):
            self.assertFalse(self.w.close())
        self.assertEqual(self.w.body.toPlainText(), "Новый текст")
        self.assertTrue(self.w.dirty)


if __name__ == "__main__":
    unittest.main()
