import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QPushButton

from main import Window
from store import Store


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "notes.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(self.store.close)
        self.window = Window(self.store)
        self.addCleanup(self.window.deleteLater)
        self.window.show()
        self.app.processEvents()
        self.page = self.window.overview
        self.editor = self.window.editor

    def tearDown(self):
        self.window.hide()

    def action(self, name):
        self.page.table.cellWidget(0, 4).findChild(QPushButton, name).click()

    def test_create_view_edit_restart_delete(self):
        self.page.start.click()
        self.editor.title.setText("План поездки")
        self.editor.tags.setText("отпуск, море")
        self.editor.category.setCurrentText("Личное")
        self.editor.status.setCurrentText("В работе")
        self.editor.priority.setCurrentText("Высокий")
        self.editor.body.setPlainText("Купить билеты")
        self.editor.star.click()
        self.editor.save_button.click()
        self.assertTrue(self.window.on_list())
        self.action("eye")
        self.assertTrue(self.editor.viewing)
        self.assertEqual(self.editor.values(), self.store.records()[0].form)
        self.editor.edit_button.click()
        self.editor.status.setCurrentText("Готово")
        self.editor.save_button.click()
        second = Store(self.path)
        self.addCleanup(second.close)
        saved, = second.records()
        self.assertEqual(saved.form.status, "Готово")
        self.assertTrue(saved.form.favorite)
        with patch.object(self.window, "confirm", return_value=False):
            self.action("trash")
        self.assertEqual(self.page.table.rowCount(), 1)
        with patch.object(self.window, "confirm", return_value=True):
            self.action("trash")
        self.assertEqual(second.records(), [])
        self.assertEqual(self.page.table.rowCount(), 0)

    def test_empty_and_cancel(self):
        self.page.new.click()
        self.editor.save_button.click()
        self.assertTrue(self.editor.error.text())
        self.assertFalse(self.window.on_list())
        self.editor.title.setText("Черновик")
        with patch.object(self.window, "confirm", return_value=False):
            self.editor.cancel_button.click()
            self.assertFalse(self.window.close())
        self.assertEqual(self.editor.title.text(), "Черновик")
        with patch.object(self.window, "confirm", return_value=True):
            self.editor.cancel_button.click()
        self.assertTrue(self.window.on_list())
        self.assertEqual(self.store.records(), [])

    def test_shortcuts_and_status_filter(self):
        QTest.keyClick(self.window, Qt.Key_N, Qt.ControlModifier)
        self.editor.body.insertPlainText("Первый текст")
        QTest.keyClick(self.editor.body, Qt.Key_S, Qt.ControlModifier)
        self.assertTrue(self.window.on_list())
        self.page.status.setCurrentText("Новая")
        self.action("edit")
        self.editor.status.setCurrentText("Готово")
        self.editor.save_button.click()
        self.assertEqual(self.page.visible[0].form.status, "Готово")
        self.assertEqual(self.page.status.currentIndex(), 0)

    def test_double_click_and_delete_in_view(self):
        self.window.create()
        self.editor.title.setText("Пример")
        self.window.save()
        self.app.processEvents()
        table = self.page.table
        pos = table.visualRect(table.model().index(0, 0)).center()
        QTest.mouseClick(table.viewport(), Qt.LeftButton, pos=pos)
        QTest.mouseDClick(table.viewport(), Qt.LeftButton, pos=pos)
        self.assertTrue(self.editor.viewing)
        with patch.object(self.window, "confirm", return_value=True):
            self.editor.delete_button.click()
        self.assertTrue(self.window.on_list())
        self.assertFalse(self.store.records())
