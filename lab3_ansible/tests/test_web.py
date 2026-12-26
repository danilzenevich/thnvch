"""Проверка формы, сохранения и фильтров на временной базе."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from web import create_app


class NotesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "notes.sqlite3"
        self.client = create_app(self.path).test_client()
        self.fields = dict(
            title="План", tags="путешествие", body="Вокзал\nпоезд", favorite="1",
            category="Личное", priority="Высокий", status="В работе",
            csrf=self.hidden("/new", "csrf")
        )

    def hidden(self, url, field):
        page = self.client.get(url).get_data(as_text=True)
        return re.search(f'name="{field}" value="([^"]+)"', page).group(1)

    def test_roundtrip(self):
        self.assertEqual(self.client.post("/new", data=self.fields).status_code, 303)
        self.assertIn("Вокзал\nпоезд", self.client.get("/notes/1").get_data(as_text=True))
        self.fields.update(title="Итог", version=self.hidden("/notes/1/edit", "version"))
        self.assertEqual(self.client.post("/notes/1/edit", data=self.fields).status_code, 303)
        self.assertEqual(self.client.post("/notes/1/edit", data=self.fields).status_code, 409)
        other = create_app(self.path).test_client()
        self.assertIn("Итог", other.get("/").get_data(as_text=True))
        self.fields["version"] = self.hidden("/notes/1/delete", "version")
        self.assertEqual(self.client.post("/notes/1/delete", data=self.fields).status_code, 303)
        self.assertEqual(self.client.get("/notes/1").status_code, 404)

    def test_filters(self):
        self.client.post("/new", data=self.fields)
        for args in ({"q": "ПУТЕШЕСТВИЕ вокзал"}, {"status": "В работе", "star": 1}):
            self.assertIn("План", self.client.get("/", query_string=args).get_data(as_text=True))
        self.assertNotIn("План", self.client.get("/", query_string={"category":"Дом"}).get_data(as_text=True))

    def test_validation(self):
        for invalid in (dict(title=" ", body=""), dict(priority="?"), dict(status="!")):
            self.assertEqual(self.client.post("/new", data=self.fields | invalid).status_code, 400)
        self.assertEqual(self.client.post("/new", data={}).status_code, 403)

    def test_delete_requires_confirmation(self):
        self.client.post("/new", data=self.fields)
        self.assertEqual(self.client.get("/notes/1/delete").status_code, 200)
        self.assertEqual(self.client.post("/notes/1/delete", data={}).status_code, 403)
        self.assertEqual(self.client.get("/notes/1").status_code, 200)

    def test_escaped_text_and_health(self):
        self.client.post("/new", data=self.fields | {"body": "<b>текст</b>"})
        self.assertIn("&lt;b&gt;текст&lt;/b&gt;", self.client.get("/notes/1").get_data(as_text=True))
        self.assertEqual(self.client.get("/health").json["status"], "ok")
