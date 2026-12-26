"""Заметки. Запуск приложения и обработка действий пользователя."""

import sqlite3
import sys
from pathlib import Path

from PyQt5.QtCore import QDateTime, QLocale, QSize, Qt, QSignalBlocker, QTimer
from PyQt5.QtGui import QFont, QFontDatabase, QKeySequence
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QShortcut, QStackedWidget, QTextEdit,
    QVBoxLayout, QWidget,
)

from design import COVER, PURPLE, STYLE, button, icon, picture
from storage import Storage


def label(text="", name="muted"):
    result = QLabel(text)
    result.setTextFormat(Qt.PlainText)
    result.setObjectName(name)
    return result


def timestamp(note):
    dt = QDateTime.fromString(note.updated[:19], Qt.ISODate)
    return QLocale(QLocale.Russian).toString(dt, "d MMMM yyyy, HH:mm")


class Window(QWidget):
    def __init__(self, storage):
        super().__init__()
        self.storage = storage
        self.current_id = None
        self.dirty = False
        self.autosave = QTimer(self)
        self.autosave.setSingleShot(True)
        self.autosave.setInterval(900)
        self.autosave.timeout.connect(self.save)
        self.setObjectName("main")
        self.setWindowTitle("Заметки")
        self.setWindowIcon(icon("logo"))
        self.setMinimumSize(820, 520)
        self.resize(1060, 680)
        self.setStyleSheet(STYLE)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.sidebar())
        self.pages = QStackedWidget()
        self.pages.addWidget(self.empty_page())
        self.pages.addWidget(self.editor_page())
        row.addWidget(self.pages, 1)
        for key, action in [("Ctrl+N", self.new), ("Ctrl+S", self.save),
                            ("Ctrl+Shift+D", self.remove), ("Ctrl+F", self.find)]:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.open_first()

    def sidebar(self):
        panel = QFrame(objectName="sidebar")
        panel.setFixedWidth(318)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 22, 18, 16)
        layout.setSpacing(18)
        bar = QHBoxLayout()
        logo = label()
        logo.setPixmap(icon("logo").pixmap(32, 32))
        bar.addWidget(logo)
        bar.addWidget(label("Заметки", "brand"), 1)
        add = button("", "add", "Новая заметка (Ctrl+N)", "primary", "white")
        add.setFixedWidth(40)
        add.setStyleSheet("padding: 0;")
        add.clicked.connect(self.new)
        bar.addWidget(add)
        layout.addLayout(bar)
        self.search = QLineEdit(objectName="search", placeholderText="Поиск по заметкам")
        self.search.setFixedHeight(42)
        self.search.addAction(icon("search", "#817b97"), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_changed)
        layout.addWidget(self.search)
        filters = QHBoxLayout()
        self.all_notes = button(" Все", "all", "Все заметки", "filter", PURPLE)
        self.favorites = button(" Избранное", "star", "Избранные заметки", "filter", PURPLE)
        group = QButtonGroup(panel)
        for tab in (self.all_notes, self.favorites):
            tab.setCheckable(True)
            tab.clicked.connect(self.filter_changed)
            group.addButton(tab)
            filters.addWidget(tab)
        self.all_notes.setChecked(True)
        layout.addLayout(filters)
        self.list = QListWidget()
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.list.setCursor(Qt.PointingHandCursor)
        self.list.currentItemChanged.connect(self.choose)
        layout.addWidget(self.list)
        return panel

    def empty_page(self):
        page = QWidget(objectName="empty")
        layout = QVBoxLayout(page)
        layout.setSpacing(14)
        art = label()
        art.setPixmap(picture(COVER, 200, 146))
        self.heading = label("Здесь будут ваши заметки", "heading")
        self.hint = label("Запишите идею, планы на день или список дел.")
        start = button(" Создать заметку", "add", "Новая заметка (Ctrl+N)", "primary", "white")
        start.clicked.connect(self.new)
        layout.addStretch()
        for widget in (art, self.heading, self.hint, start):
            layout.addWidget(widget, alignment=Qt.AlignCenter)
        layout.addStretch()
        return page

    def editor_page(self):
        page = QWidget(objectName="editor")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(34, 22, 34, 23)
        layout.setSpacing(12)
        top = QHBoxLayout()
        self.date_icon = label()
        self.date_icon.setPixmap(icon("date", "#79748d").pixmap(17, 17))
        top.addWidget(self.date_icon)
        self.date = label()
        top.addWidget(self.date, 1)
        self.favorite = button(" В избранное", "star", "Добавить в избранное", "favorite")
        self.favorite.clicked.connect(self.toggle_favorite)
        top.addWidget(self.favorite)
        self.trash = button("", "trash", "Удалить заметку (Ctrl+Shift+D)", "trash")
        self.trash.clicked.connect(self.remove)
        top.addWidget(self.trash)
        layout.addLayout(top)
        layout.addSpacing(8)
        self.title = QLineEdit(objectName="title", placeholderText="Заголовок")
        self.title.setMinimumHeight(52)
        self.title.setMaxLength(250)
        self.title.textEdited.connect(self.changed)
        layout.addWidget(self.title)
        self.body = QTextEdit(placeholderText="Введите текст заметки…")
        self.body.setAcceptRichText(False)
        self.body.setTabChangesFocus(True)
        self.body.document().setDocumentMargin(2)
        option = self.body.document().defaultTextOption()
        option.setAlignment(Qt.AlignJustify)
        self.body.document().setDefaultTextOption(option)
        self.body.textChanged.connect(self.changed)
        self.title.returnPressed.connect(self.body.setFocus)
        layout.addWidget(self.body, 1)
        bottom = QHBoxLayout()
        self.status = label()
        self.saved_mark = label()
        self.saved_mark.setPixmap(icon("check", "#33836c").pixmap(17, 17))
        bottom.addWidget(self.saved_mark)
        bottom.addWidget(self.status)
        bottom.addStretch()
        self.save_button = button(" Сохранить", "save", "Сохранить (Ctrl+S)", "primary", "white")
        self.save_button.clicked.connect(lambda: self.save())
        bottom.addWidget(self.save_button)
        layout.addLayout(bottom)
        return page

    def find(self):
        self.search.setFocus()
        self.search.selectAll()

    def reset_filters(self):
        with QSignalBlocker(self.search):
            self.search.clear()
        self.all_notes.setChecked(True)

    def filter_changed(self):
        if not self.leave():
            with QSignalBlocker(self.search):
                self.search.setText(self.query)
            (self.favorites if self.only_stars else self.all_notes).setChecked(True)
            return
        self.open_first()

    def show_star(self, active):
        self.favorite.setIcon(icon("gold" if active else "star"))
        self.favorite.setText(" В избранном" if active else " В избранное")
        self.favorite.setToolTip("Убрать из избранного" if active else "Добавить в избранное")

    def toggle_favorite(self):
        if not self.save() or not self.current_id:
            return
        note = next(n for n in self.items if n.id == self.current_id)
        try:
            self.storage.set_favorite(note.id, not note.favorite)
        except sqlite3.Error as error:
            QMessageBox.warning(self, "Не удалось изменить избранное", str(error))
            return
        if self.only_stars:
            self.open_first()
        else:
            self.show_star(not note.favorite)
            self.refresh()

    def refresh(self, keep_current=False):
        notes = self.storage.notes()
        if keep_current and not any(
                n.id == self.current_id and n.matches(self.search.text(), self.favorites.isChecked())
                for n in notes):
            self.reset_filters()
        self.query = self.search.text()
        self.only_stars = self.favorites.isChecked()
        self.all_notes.setText(f" Все  {len(notes)}")
        self.items = [n for n in notes if n.matches(self.query, self.only_stars)]
        with QSignalBlocker(self.list):
            self.list.clear()
            for note in self.items:
                row = QListWidgetItem(self.list)
                row.setData(Qt.UserRole, note.id)
                row.setSizeHint(QSize(0, 106))
                card = QWidget()
                box = QVBoxLayout(card)
                box.setContentsMargins(14, 11, 14, 14)
                title = label(note.caption, "caption")
                title.setStyleSheet("font-weight: bold; font-size: 16px;")
                preview = label(" ".join(note.body.split()) or "Без текста")
                line = QHBoxLayout()
                line.addWidget(title, 1)
                if note.favorite:
                    star = label()
                    star.setPixmap(icon("gold").pixmap(17, 17))
                    line.addWidget(star)
                box.addLayout(line)
                box.addWidget(preview)
                for widget, width in ((title, 214 if note.favorite else 238), (preview, 238)):
                    widget.ensurePolished()
                    widget.setText(widget.fontMetrics().elidedText(widget.text(), Qt.ElideRight, width))
                box.addWidget(label(timestamp(note)))
                self.list.setItemWidget(row, card)
                if note.id == self.current_id:
                    self.list.setCurrentItem(row)

    def open_first(self):
        self.current_id = None
        self.refresh()
        if self.items:
            self.list.setCurrentRow(0)
        else:
            if self.query.strip():
                self.heading.setText("Ничего не найдено")
                self.hint.setText("Измените запрос или выберите все заметки.")
            elif self.only_stars:
                self.heading.setText("В избранном пока пусто")
                self.hint.setText("Нажмите на звёздочку в открытой заметке.")
            else:
                self.heading.setText("Здесь будут ваши заметки")
                self.hint.setText("Запишите идею, планы на день или список дел.")
            self.pages.setCurrentIndex(0)

    def load(self, note=None):
        self.current_id = note.id if note else None
        self.pages.setCurrentIndex(1)
        with QSignalBlocker(self.body):
            self.body.setPlainText(note.body if note else "")
        self.title.setText(note.title if note else "")
        self.date.setText(timestamp(note) if note else "Новая заметка")
        self.show_star(note and note.favorite)
        self.favorite.setEnabled(note is not None)
        self.trash.setEnabled(note is not None)
        self.set_dirty(False)

    def set_dirty(self, value):
        self.autosave.stop()
        self.dirty = value
        self.saved_mark.setVisible(not value and self.current_id is not None)
        self.save_button.setEnabled(value)
        self.status.setText("Есть изменения" if value else
                            "Сохранено" if self.current_id else "")

    def changed(self):
        self.set_dirty(True)
        if self.title.text().strip() or self.body.toPlainText().strip():
            self.favorite.setEnabled(True)
            self.autosave.start()

    def save(self, *, update_list=True):
        self.autosave.stop()
        if not self.dirty:
            return True
        try:
            self.current_id = self.storage.save(
                self.current_id, self.title.text(), self.body.toPlainText()
            )
            if update_list:
                self.refresh(keep_current=True)
        except (sqlite3.Error, ValueError) as error:
            QMessageBox.warning(self, "Не удалось сохранить заметку", str(error))
            return False
        if update_list:
            note = next((n for n in self.items if n.id == self.current_id), None)
            if note is None:
                self.open_first()
                return True
            self.date.setText(timestamp(note))
        self.trash.setEnabled(True)
        self.set_dirty(False)
        return True

    def leave(self):
        if not self.dirty:
            return True
        if not self.title.text().strip() and not self.body.toPlainText().strip():
            if self.current_id and not self.confirm(
                    "Отменить очистку?", "Вернуть последнюю сохранённую версию заметки?"):
                return False
            self.set_dirty(False)
            return True
        return self.save(update_list=False)

    def choose(self, row, previous):
        if row is None:
            return
        was_dirty = self.dirty
        note_id = row.data(Qt.UserRole)
        if not self.leave():
            with QSignalBlocker(self.list):
                self.list.setCurrentItem(previous)
            return
        self.load(next(n for n in self.items if n.id == note_id))
        if was_dirty:
            # Дождаться окончания обработки щелчка перед перестроением списка.
            QTimer.singleShot(0, self.refresh)

    def new(self):
        if self.leave():
            self.reset_filters()
            self.current_id = None
            self.refresh()
            self.load()
            self.title.setFocus()

    def confirm(self, title, prompt):
        box = QMessageBox(QMessageBox.Question, title, prompt, parent=self)
        box.setTextFormat(Qt.PlainText)
        yes = box.addButton("Да", QMessageBox.AcceptRole)
        cancel = box.addButton("Отмена", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.exec_()
        return box.clickedButton() is yes

    def remove(self):
        if self.current_id is None:
            return
        title = self.title.text().strip() or self.body.toPlainText().strip().split("\n")[0]
        self.autosave.stop()
        if self.confirm("Удаление", f"Удалить заметку «{title[:60]}» без возможности восстановления?"):
            try:
                self.storage.delete(self.current_id)
            except sqlite3.Error as error:
                if self.dirty:
                    self.changed()
                QMessageBox.warning(self, "Не удалось удалить заметку", str(error))
                return
            self.set_dirty(False)
            self.open_first()
        elif self.dirty:
            self.changed()

    def closeEvent(self, event):
        if self.leave():
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    families = QFontDatabase().families()
    family = next((f for f in ("Segoe UI", "Inter", "Noto Sans") if f in families),
                  app.font().family())
    app.setFont(QFont(family, 14))
    try:
        storage = Storage(Path.home() / ".student-notes" / "notes.sqlite3")
        window = Window(storage)
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(None, "Не удалось открыть базу заметок", str(error))
        return 1
    window.show()
    result = app.exec_()
    storage.close()
    return result


if __name__ == "__main__":
    sys.exit(main())
