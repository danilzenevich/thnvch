"""Локальное хранилище заметок."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Note:
    id: int
    title: str
    body: str
    updated: str
    favorite: bool

    def matches(self, query, favorites_only):
        if favorites_only and not self.favorite:
            return False
        key = query.strip().casefold()
        return key in self.title.casefold() or key in self.body.casefold()

    @property
    def caption(self):
        return self.title or self.body.strip().split("\n", 1)[0][:80]


class Storage:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        with self.db:
            self.db.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    updated TEXT NOT NULL,
                    favorite INTEGER NOT NULL DEFAULT 0
                )
            """)

            columns = {row[1] for row in self.db.execute("PRAGMA table_info(notes)")}
            if "favorite" not in columns:
                self.db.execute("ALTER TABLE notes ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0")

    def set_favorite(self, note_id: int, value: bool):
        with self.db:
            self.db.execute("UPDATE notes SET favorite=? WHERE id=?", (value, note_id))

    def close(self):
        self.db.close()

    def notes(self):
        rows = self.db.execute(
            "SELECT id, title, body, updated, favorite FROM notes ORDER BY updated DESC, id DESC"
        )
        return [Note(*row) for row in rows]

    def save(self, note_id: Optional[int], title: str, body: str) -> int:
        title = title.strip()
        if not title and not body.strip():
            raise ValueError("Введите заголовок или текст заметки.")
        stamp = datetime.now().isoformat()
        with self.db:
            if note_id is None:
                cursor = self.db.execute(
                    "INSERT INTO notes (title, body, updated) VALUES (?, ?, ?)",
                    (title, body, stamp),
                )
                return cursor.lastrowid
            cursor = self.db.execute(
                "UPDATE notes SET title=?, body=?, updated=? WHERE id=?",
                (title, body, stamp, note_id),
            )
            if not cursor.rowcount:
                raise ValueError("Заметка уже удалена.")
            return note_id

    def delete(self, note_id: int):
        with self.db:
            self.db.execute("DELETE FROM notes WHERE id=?", (note_id,))
