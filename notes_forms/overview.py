"""Список заметок с поиском, фильтрами и действиями над записью."""

from datetime import datetime
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QAbstractItemView, QFrame, QHBoxLayout, QHeaderView, QLineEdit, QTableWidget,
    QVBoxLayout, QWidget,
)

from store import CATEGORIES, STATUSES
from theme import COVER, PURPLE, button, combo, icon, label, picture

COLORS = {"Новая": ("#f0ebff", "#6040c2"), "В работе": ("#fff1d8", "#955409"),
          "Готово": ("#def5ed", "#176d54")}


class Overview(QWidget):
    create = pyqtSignal()
    view = pyqtSignal(object)
    edit = pyqtSignal(object)
    remove = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.records = []
        self.visible = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)
        bar = QHBoxLayout()
        bar.setSpacing(12)
        logo = label()
        logo.setPixmap(icon("logo").pixmap(38, 38))
        bar.addWidget(logo)
        bar.addWidget(label("Заметки", "brand"))
        self.count = label("0", "count")
        bar.addWidget(self.count)
        bar.addStretch()
        self.new = button(" Новая заметка", "add", "Создать заметку", "primary", "white")
        self.new.clicked.connect(lambda: self.create.emit())
        bar.addWidget(self.new)
        layout.addLayout(bar)

        filters = QHBoxLayout()
        filters.setSpacing(10)
        self.search = QLineEdit(placeholderText="Поиск по тексту и меткам")
        self.search.addAction(icon("search", "#817b97"), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(42)
        self.category = combo(("Все категории",) + CATEGORIES, "Категория")
        self.status = combo(("Все статусы",) + STATUSES, "Статус")
        self.favorites = button(" Избранное", "star", "Только избранные", "ghost", PURPLE)
        self.favorites.setCheckable(True)
        self.reset = button("", "reset", "Сбросить фильтры", "ghost")
        self.reset.setFixedWidth(43)
        self.reset.clicked.connect(self.clear)
        filters.addWidget(self.search, 1)
        for widget in (self.category, self.status, self.favorites, self.reset):
            filters.addWidget(widget)
        layout.addLayout(filters)

        sheet = QFrame(objectName="sheet")
        layout.addWidget(sheet, 1)
        inside = QVBoxLayout(sheet)
        inside.setContentsMargins(12, 12, 12, 12)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Заметка", "Категория", "Статус", "Приоритет", "Действия"])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table.horizontalHeader().setFixedHeight(42)
        self.table.horizontalHeader().setHighlightSections(False)
        for col, width in enumerate((0, 122, 128, 132, 150)):
            if col:
                self.table.setColumnWidth(col, width)
        self.table.verticalHeader().setDefaultSectionSize(82)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table.cellDoubleClicked.connect(self.open_row)
        inside.addWidget(self.table)

        self.empty = QWidget(objectName="empty")
        box = QVBoxLayout(self.empty)
        box.setSpacing(13)
        art = label()
        art.setPixmap(picture(COVER, 180, 131))
        self.heading = label("", "heading")
        self.tip = label("", "muted")
        self.start = button(" Создать заметку", "add", "Создать заметку", "primary", "white")
        self.start.clicked.connect(self.empty_action)
        box.addStretch()
        for widget in (art, self.heading, self.tip, self.start):
            box.addWidget(widget, alignment=Qt.AlignCenter)
        box.addStretch()
        inside.addWidget(self.empty)
        self.search.textChanged.connect(self.render)
        self.category.currentIndexChanged.connect(self.render)
        self.status.currentIndexChanged.connect(self.render)
        self.favorites.toggled.connect(self.render)

    def empty_action(self):
        if self.records:
            self.clear()
        else:
            self.create.emit()

    def clear(self):
        self.search.clear()
        self.category.setCurrentIndex(0)
        self.status.setCurrentIndex(0)
        self.favorites.setChecked(False)

    def open_row(self, row, column):
        if column != 4 and 0 <= row < len(self.visible):
            self.view.emit(self.visible[row])

    def populate(self, records):
        self.records = records
        self.render()

    def render(self, *_):
        category = self.category.currentText() if self.category.currentIndex() else ""
        status = self.status.currentText() if self.status.currentIndex() else ""
        query, stars = self.search.text(), self.favorites.isChecked()
        self.favorites.setIcon(icon("gold" if stars else "star", PURPLE))
        self.visible = [r for r in self.records if r.form.matches(query, category, status, stars)]
        num = len(self.visible)
        self.count.setText(f"{num} из {len(self.records)}" if num != len(self.records) else str(num))
        self.table.setVisible(bool(num))
        self.empty.setVisible(not num)
        self.table.setRowCount(0)
        if not num:
            filtered = bool(self.records)
            self.heading.setText("Ничего не найдено" if filtered else "Здесь будут ваши заметки")
            self.tip.setText("Попробуйте другие условия поиска." if filtered else
                             "Сохраните идею, планы на день или список покупок.")
            self.start.setText(" Сбросить фильтры" if filtered else " Создать заметку")
            self.start.setIcon(icon("reset" if filtered else "add", "white"))
            self.start.setToolTip(self.start.text().strip())
            self.start.setAccessibleName(self.start.toolTip())
            return
        self.table.setRowCount(num)
        for i, record in enumerate(self.visible):
            self.fill_row(i, record)

    def fill_row(self, row, record):
        data = record.form
        title_cell = QWidget()
        block = QVBoxLayout(title_cell)
        block.setContentsMargins(12, 9, 3, 9)
        block.setSpacing(2)
        line = QHBoxLayout()
        if data.favorite:
            star = label()
            star.setPixmap(icon("gold").pixmap(17, 17))
            line.addWidget(star)
        title = label(data.caption)
        title.setStyleSheet("font-weight: bold; font-size: 16px;")
        title.setMinimumWidth(0)
        line.addWidget(title, 1)
        block.addLayout(line)
        date = datetime.fromisoformat(record.updated).strftime("%d.%m.%Y")
        info = label(date + (f"   ·   {data.tags}" if data.tags else ""), "muted")
        info.setMinimumWidth(0)
        block.addWidget(info)
        title_cell.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.table.setCellWidget(row, 0, title_cell)
        for index, value in ((1, data.category), (2, data.status), (3, data.priority)):
            cell = QWidget()
            cell.setAttribute(Qt.WA_TransparentForMouseEvents)
            inner = QHBoxLayout(cell)
            inner.setContentsMargins(3, 0, 3, 0)
            inner.setSpacing(5)
            inner.setAlignment(Qt.AlignCenter)
            text = label(value)
            if index == 2:
                bg, fg = COLORS[value]
                text.setStyleSheet(f"background:{bg}; color:{fg}; font-size:14px; font-weight:600;"
                                   "border-radius:13px; padding:5px 12px;")
            if index == 3:
                flag = label()
                color = {"Высокий": "#c43a59", "Обычный": "#968eae", "Низкий": "#34827e"}[value]
                flag.setPixmap(icon("flag", color).pixmap(16, 16))
                inner.addWidget(flag)
            inner.addWidget(text)
            self.table.setCellWidget(row, index, cell)

        actions = QWidget()
        line = QHBoxLayout(actions)
        line.setContentsMargins(2, 0, 2, 0)
        line.setSpacing(2)
        for key, hint, signal in (("eye", "Просмотреть", self.view),
                                  ("edit", "Редактировать", self.edit),
                                  ("trash", "Удалить", self.remove)):
            item = button("", key, hint, key, "#b63850" if key == "trash" else "#5f5482")
            item.setFixedWidth(40)
            item.setStyleSheet("padding:0;")
            item.clicked.connect(lambda checked=False, s=signal, r=record: s.emit(r))
            line.addWidget(item)
        self.table.setCellWidget(row, 4, actions)
