"""Локальная база форм и однократное копирование записей из «Заметок»."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sqlite3

CATEGORIES = ("Личное", "Работа", "Учёба", "Дом", "Идеи", "Другое")
STATUSES = ("Новая", "В работе", "Готово")
PRIORITIES = ("Обычный", "Высокий", "Низкий")


@dataclass(frozen=True)
class Form:
    title: str = ""
    body: str = ""
    tags: str = ""
    category: str = CATEGORIES[0]
    status: str = STATUSES[0]
    priority: str = PRIORITIES[0]
    favorite: bool = False

    def validate(self):
        if not self.title.strip() and not self.body.strip():
            raise ValueError("Введите заголовок или текст заметки.")
        if (self.category not in CATEGORIES or self.status not in STATUSES
                or self.priority not in PRIORITIES):
            raise ValueError("Выберите значения из списка.")

    @property
    def caption(self):
        return self.title.strip() or self.body.strip().split("\n", 1)[0][:100] or "Без заголовка"

    def matches(self, query="", category="", status="", favorites=False):
        if (category and self.category != category) or (status and self.status != status):
            return False
        if favorites and not self.favorite:
            return False
        text = "\n".join((self.title, self.body, self.tags)).casefold()
        return all(word in text for word in query.casefold().split())


@dataclass(frozen=True)
class Record:
    id: int
    updated: str
    form: Form


class Store:
    def __init__(self, path: Path, legacy: Path | None = None):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        try:
            self._prepare(legacy)
        except Exception:
            self.close()
            raise

    def _prepare(self, legacy):
        # Метка импорта и записи сохраняются одной транзакцией.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS forms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    updated TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
                    tags TEXT NOT NULL, category TEXT NOT NULL, status TEXT NOT NULL,
                    priority TEXT NOT NULL, favorite INTEGER NOT NULL
                )
            """)
            if self.db.execute("PRAGMA user_version").fetchone()[0] != 0:
                return
            if legacy and legacy.is_file():
                old = sqlite3.connect(legacy.resolve().as_uri() + "?mode=ro", uri=True)
                try:
                    columns = {row[1] for row in old.execute("PRAGMA table_info(notes)")}
                    if columns:
                        star = "favorite" if "favorite" in columns else "0"
                        rows = old.execute(f"SELECT title,body,updated,{star} FROM notes ORDER BY id")
                        self.db.executemany("""
                            INSERT INTO forms (title,body,updated,favorite,tags,category,status,priority)
                            VALUES (?,?,?,?,'','Личное','Новая','Обычный')
                        """, rows)
                finally:
                    old.close()
            self.db.execute("PRAGMA user_version=1")

    def records(self):
        rows = self.db.execute("""
            SELECT id, updated, title, body, tags, category, status, priority, favorite
            FROM forms ORDER BY updated DESC, id DESC
        """)
        return [Record(row[0], row[1], Form(*row[2:-1], bool(row[-1]))) for row in rows]

    def save(self, data: Form, previous: Record | None = None):
        data.validate()
        values = (datetime.now().isoformat(), data.title.strip(), data.body, data.tags.strip(),
                  data.category, data.status, data.priority, data.favorite)
        with self.db:
            if previous is None:
                return self.db.execute("""
                    INSERT INTO forms (updated,title,body,tags,category,status,priority,favorite)
                    VALUES (?,?,?,?,?,?,?,?)
                """, values).lastrowid
            changed = self.db.execute("""
                UPDATE forms SET updated=?,title=?,body=?,tags=?,category=?,status=?,priority=?,favorite=?
                WHERE id=? AND updated=?
            """, values + (previous.id, previous.updated))
            self._check(changed)
            return previous.id

    def delete(self, record):
        with self.db:
            changed = self.db.execute("DELETE FROM forms WHERE id=? AND updated=?",
                                      (record.id, record.updated))
            self._check(changed)

    @staticmethod
    def _check(cursor):
        if not cursor.rowcount:
            raise ValueError("Запись изменилась в другом окне. Обновите список.")

    def close(self):
        self.db.close()
