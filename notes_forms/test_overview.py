import os
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5.QtWidgets import QApplication, QPushButton
from overview import Overview
from store import Form, Record


class OverviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.page = Overview()
        self.addCleanup(self.page.deleteLater)
        self.rows = [
            Record(1, "2026-03-10T12:31:00", Form("Дом", tags="покупки", favorite=True)),
            Record(2, "2026-03-11T12:31:00", Form("Дом", category="Идеи", status="Готово")),
        ]
        self.page.populate(self.rows)

    def test_action_identifies_filtered_note(self):
        page = self.page
        page.status.setCurrentText("Готово")
        self.assertEqual(len(page.visible), 1)
        for key, signal in [("eye", page.view), ("edit", page.edit), ("trash", page.remove)]:
            selected = []
            signal.connect(selected.append)
            page.table.cellWidget(0, 4).findChild(QPushButton, key).click()
            self.assertEqual(selected, [self.rows[1]])

    def test_search_tags_clear_and_favorites(self):
        page = self.page
        page.search.setText("ПОКУПКИ")
        self.assertEqual(page.visible, self.rows[:1])
        page.category.setCurrentText("Идеи")
        self.assertEqual(page.visible, [])
        page.start.click()
        self.assertEqual(page.visible, self.rows)
        page.favorites.click()
        self.assertEqual(page.visible, self.rows[:1])
        page.reset.click()
        self.assertEqual(page.visible, self.rows)
