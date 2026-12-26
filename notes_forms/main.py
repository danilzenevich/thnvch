"""Заметки с категориями, статусами и приоритетом."""

from pathlib import Path
import sqlite3
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import QApplication, QMessageBox, QShortcut, QStackedWidget, QVBoxLayout, QWidget

from editor import Editor
from overview import Overview
from store import Store
from theme import STYLE, icon


class Window(QWidget):
    def __init__(self, store):
        super().__init__(objectName="root")
        self.store = store
        self.setWindowIcon(icon("logo"))
        self.setWindowTitle("Заметки")
        self.setMinimumSize(900, 590)
        self.resize(1060, 680)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 23)
        self.pages = QStackedWidget()
        layout.addWidget(self.pages)
        self.overview = Overview()
        self.editor = Editor()
        self.pages.addWidget(self.overview)
        self.pages.addWidget(self.editor)
        self.overview.create.connect(self.create)
        self.overview.view.connect(lambda item: self.open(item, True))
        self.overview.edit.connect(self.open)
        self.overview.remove.connect(self.remove)
        self.editor.back.connect(self.back)
        self.editor.save.connect(self.save)
        self.editor.remove.connect(lambda: self.remove(self.editor.record))
        for key, action in (("Ctrl+N", self.create), ("Ctrl+S", self.save),
                            ("Ctrl+F", self.find), ("Esc", self.back),
                            ("Ctrl+R", self.reload_list)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(action)
        self.show_list()

    def on_list(self):
        return self.pages.currentWidget() is self.overview

    def show_list(self):
        self.overview.populate(self.store.records())
        self.pages.setCurrentWidget(self.overview)

    def reload_list(self):
        if self.on_list():
            try:
                self.show_list()
            except sqlite3.Error as error:
                QMessageBox.warning(self, "Не удалось обновить список", str(error))

    def find(self):
        if self.on_list():
            self.overview.search.setFocus()
            self.overview.search.selectAll()

    def open(self, record, viewing=False):
        self.pages.setCurrentWidget(self.editor)
        self.editor.open(record, viewing)

    def create(self):
        if self.may_leave():
            self.open(None)

    def save(self):
        if self.on_list() or self.editor.viewing:
            return
        try:
            key = self.store.save(self.editor.values(), self.editor.record)
        except (sqlite3.Error, ValueError) as error:
            self.editor.error.setText(str(error))
            return
        self.editor.original = self.editor.values()
        try:
            self.show_list()
            if not any(r.id == key for r in self.overview.visible):
                self.overview.clear()
            self.overview.table.scrollToTop()
        except sqlite3.Error as error:
            self.pages.setCurrentWidget(self.overview)
            QMessageBox.warning(self, "Сохранено, но список не обновлён", str(error))

    def confirm(self, title, prompt, action):
        dialog = QMessageBox(QMessageBox.Question, title, prompt, parent=self)
        dialog.setTextFormat(Qt.PlainText)
        yes = dialog.addButton(action, QMessageBox.AcceptRole)
        cancel = dialog.addButton("Отмена", QMessageBox.RejectRole)
        dialog.setDefaultButton(cancel)
        dialog.exec_()
        return dialog.clickedButton() is yes

    def may_leave(self):
        return (self.on_list() or not self.editor.has_changes()
                or self.confirm("Несохранённые изменения", "Выйти без сохранения изменений?",
                                "Не сохранять"))

    def back(self):
        if not self.on_list() and self.may_leave():
            try:
                self.show_list()
            except sqlite3.Error as error:
                QMessageBox.warning(self, "Не удалось открыть список", str(error))

    def remove(self, record):
        if not self.confirm("Удаление заметки", f"Удалить «{record.form.caption[:70]}»?",
                            "Удалить"):
            return
        try:
            self.store.delete(record)
            self.show_list()
        except (sqlite3.Error, ValueError) as error:
            QMessageBox.warning(self, "Не удалось удалить заметку", str(error))
            self.reload_list()

    def closeEvent(self, event):
        if self.may_leave():
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    font = app.font()
    font.setPointSize(14)
    app.setFont(font)
    home = Path.home()
    try:
        db = Store(home / ".notes-forms" / "forms.sqlite3",
                   home / ".student-notes" / "notes.sqlite3")
        window = Window(db)
    except (OSError, sqlite3.Error) as error:
        QMessageBox.critical(None, "Не удалось открыть заметки", str(error))
        return 1
    window.show()
    try:
        return app.exec_()
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
