from pathlib import Path
import sqlite3
import tempfile
import unittest

from store import Form, Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "база с пробелами" / "forms.sqlite3"
        self.store = Store(self.path)
        self.addCleanup(self.store.close)

    def test_roundtrip(self):
        form = Form("Книга", "Глава 1\nГлава 2", "роман", "Идеи", "В работе", "Высокий", True)
        key = self.store.save(form)
        self.store.close()
        db = Store(self.path)
        self.addCleanup(db.close)
        note, = db.records()
        self.assertEqual((note.id, note.form), (key, form))

    def test_literal_search_and_filters(self):
        form = Form("Встреча", "План 100%", "смета", "Работа", "Готово")
        self.assertTrue(form.matches("СМЕТА встреча 100%", "Работа", "Готово"))
        self.assertFalse(form.matches("_"))
        self.assertFalse(form.matches(status="Новая"))
        self.assertFalse(form.matches(favorites=True))

    def test_validation(self):
        for form in (Form(" ", "\n"), Form("X", priority="!"), Form("X", category="?"),
                     Form("X", status="X")):
            with self.assertRaises(ValueError):
                self.store.save(form)
        self.assertEqual(self.store.records(), [])

    def test_concurrent_change(self):
        self.store.save(Form("Тема"))
        old, = self.store.records()
        self.store.save(Form("Новый текст"), old)
        with self.assertRaises(ValueError):
            self.store.delete(old)
        with self.assertRaises(ValueError):
            self.store.save(Form("Другое"), old)
        self.assertEqual(self.store.records()[0].form.title, "Новый текст")

    def test_import_only_once(self):
        old = self.path.with_name("notes.sqlite3")
        conn = sqlite3.connect(old)
        conn.execute("CREATE TABLE notes(id, title, body, updated, favorite)")
        conn.execute("INSERT INTO notes VALUES(1,'','Купить чай','2026-01-02T09:00:00',1)")
        conn.commit()
        conn.close()
        initial = old.read_bytes()
        new = self.path.with_name("import.sqlite3")
        store = Store(new, old)
        note, = store.records()
        self.assertTrue(note.form.favorite)
        self.assertEqual(note.form.caption, "Купить чай")
        store.delete(note)
        store.close()
        reopened = Store(new, old)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.records(), [])
        self.assertEqual(old.read_bytes(), initial)
