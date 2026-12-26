"""Просмотр и редактирование заметки на отдельной странице."""

from datetime import datetime

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLineEdit, QTextEdit, QVBoxLayout, QWidget,
)

from store import CATEGORIES, PRIORITIES, STATUSES, Form
from theme import PURPLE, button, combo, icon, label


class Editor(QWidget):
    back = pyqtSignal()
    save = pyqtSignal()
    remove = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.record = None
        self.viewing = False
        self.original = Form()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        top = QHBoxLayout()
        self.go_back = button(" Все заметки", "back", "Вернуться к списку")
        self.go_back.clicked.connect(lambda: self.back.emit())
        top.addWidget(self.go_back)
        top.addStretch()
        self.stamp = label("", "muted")
        top.addWidget(self.stamp)
        layout.addLayout(top)

        sheet = QFrame(objectName="sheet")
        layout.addWidget(sheet, 1)
        grid = QGridLayout(sheet)
        grid.setContentsMargins(28, 20, 28, 21)
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(9)
        for col in range(3):
            grid.setColumnStretch(col, 1)
        self.heading = label("", "heading")
        grid.addWidget(self.heading, 0, 0, 1, 2)
        self.star = button(" Избранное", "star", "Избранное", "ghost")
        self.star.setCheckable(True)
        self.star.toggled.connect(self.star_style)
        grid.addWidget(self.star, 0, 2, Qt.AlignRight)

        self.title = QLineEdit(objectName="title", placeholderText="Например, планы на неделю")
        self.title.setMinimumHeight(44)
        self.title.setMaxLength(250)
        self.tags = QLineEdit(placeholderText="Поездки, идеи, лето")
        self.tags.setMinimumHeight(44)
        self.tags.setMaxLength(500)
        self.category = combo(CATEGORIES, "Категория")
        self.status = combo(STATUSES, "Статус")
        self.priority = combo(PRIORITIES, "Приоритет")
        self.body = QTextEdit(placeholderText="Текст заметки…")
        self.body.setAcceptRichText(False)
        self.body.setTabChangesFocus(True)
        option = self.body.document().defaultTextOption()
        option.setAlignment(Qt.AlignJustify)
        self.body.document().setDefaultTextOption(option)
        self.body.setMinimumHeight(115)
        self.title.returnPressed.connect(lambda: self.body.setFocus())
        self.tags.returnPressed.connect(lambda: self.body.setFocus())
        for text, widget, line, col, span in (
            ("Заголовок", self.title, 1, 0, 2), ("Метки", self.tags, 1, 2, 1),
            ("Категория", self.category, 3, 0, 1), ("Статус", self.status, 3, 1, 1),
            ("Приоритет", self.priority, 3, 2, 1), ("Текст", self.body, 5, 0, 3),
        ):
            caption = label(text, "field")
            caption.setBuddy(widget)
            widget.setAccessibleName(text)
            grid.addWidget(caption, line, col, 1, span)
            grid.addWidget(widget, line + 1, col, 1, span)
        grid.setRowStretch(6, 1)
        bottom = QHBoxLayout()
        self.delete_button = button(" Удалить", "trash", "Удалить заметку", "trash", "#b63850")
        self.delete_button.clicked.connect(lambda: self.remove.emit())
        bottom.addWidget(self.delete_button)
        self.error = label("", "error")
        self.error.setWordWrap(True)
        bottom.addWidget(self.error, 1)
        self.edit_button = button(" Редактировать", "edit", "Редактировать", "primary", "white")
        self.edit_button.clicked.connect(lambda: self.open(self.record, False))
        self.cancel_button = button(" Отмена", "back", "Отменить правки")
        self.cancel_button.clicked.connect(lambda: self.back.emit())
        self.save_button = button(" Сохранить", "check", "Сохранить заметку", "primary", "white")
        self.save_button.clicked.connect(lambda: self.save.emit())
        for widget in (self.edit_button, self.cancel_button, self.save_button):
            bottom.addWidget(widget)
        grid.addLayout(bottom, 7, 0, 1, 3)

    def star_style(self, checked):
        self.star.setIcon(icon("gold" if checked else "star", PURPLE))
        self.star.setText(" В избранном" if checked else " В избранное")

    def open(self, record=None, viewing=False):
        self.record = record
        self.viewing = viewing
        data = record.form if record else Form()
        self.heading.setText("Просмотр заметки" if viewing else
                             "Редактирование" if record else "Новая заметка")
        self.stamp.setText("Изменено  " + datetime.fromisoformat(record.updated).strftime("%d.%m.%Y, %H:%M") if record else "")
        self.error.clear()
        for widget, value in ((self.title, data.title), (self.tags, data.tags)):
            widget.setReadOnly(viewing)
            widget.setText(value)
            widget.setCursorPosition(0)
            widget.setPlaceholderText(("Название заметки" if widget is self.title else "Метки через запятую") if not viewing else "Нет")
        self.body.setReadOnly(viewing)
        self.body.setPlaceholderText("Нет текста" if viewing else "Текст заметки…")
        self.body.setPlainText(data.body)
        for field, value in ((self.category, data.category), (self.status, data.status),
                             (self.priority, data.priority)):
            field.setCurrentText(value)
            field.setEnabled(not viewing)
        self.star.setChecked(data.favorite)
        self.star_style(data.favorite)
        self.star.setVisible(not viewing or data.favorite)
        self.star.setEnabled(not viewing)
        self.edit_button.setVisible(viewing)
        self.delete_button.setVisible(viewing)
        self.save_button.setVisible(not viewing)
        self.cancel_button.setVisible(not viewing)
        self.original = self.values()
        if not viewing:
            self.title.setFocus()

    def values(self):
        return Form(self.title.text(), self.body.toPlainText(), self.tags.text(),
                    self.category.currentText(), self.status.currentText(),
                    self.priority.currentText(), self.star.isChecked())

    def has_changes(self):
        return not self.viewing and self.values() != self.original
