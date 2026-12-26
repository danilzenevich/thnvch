"""Оформление окна и векторные значки."""

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QPushButton, QLabel, QComboBox

PURPLE = "#6746d9"
INK = "#544f69"
STAR = 'd="M12 2.8l2.9 6 6.6.9-4.8 4.7 1.2 6.6-5.9-3.1L6.1 21l1.2-6.6-4.8-4.7 6.6-.9z"'
SHAPES = {
    "arrow": '<path d="M5 9l7 7 7-7"/>',
    "back": '<path d="M20 12H4M11 5l-7 7 7 7"/>',
    "edit": '<path d="M4 15L16 3l5 5L9 20l-6 1zM14 5l5 5"/>',
    "eye": '<path d="M2 12Q12 -4 22 12Q12 28 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    "reset": '<path d="M5 9a8 8 0 1 1 0 7M5 3v6h6"/>',
    "flag": '<path d="M5 21V4h14l-3 5 3 5H5"/>',
    "star": f'<path {STAR}/>',
    "gold": f'<path {STAR} fill="#ffbf3e" stroke="#e59a18"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.8"/><path d="M16 16l5 5"/>',
    "all": '<path d="M4 5h16M4 12h16M4 19h11"/>',
    "logo": '<rect width="24" height="24" rx="7" stroke="none" fill="#6746d9"/>'
            '<path stroke="white" d="M7 7.5h10M7 12h10M7 16.5h6"/>',
    "add": '<path d="M12 5v14M5 12h14"/>',
    "save": '<path d="M4 3h12l5 5v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4z"/>'
            '<path d="M8 3v6h7V3M7 21v-7h10v7"/>',
    "trash": '<path d="M3 6h18M9 6V3h6v3M5 6l1 14a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1l1-14M10 10v7M14 10v7"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "date": '<rect x="3" y="5" width="18" height="16" rx="3"/>'
            '<path d="M7 3v4M17 3v4M3 10h18M8 15h2"/>',
}


def icon(name, color=INK):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
           f'stroke-linejoin="round">{SHAPES[name]}</svg>')
    return QIcon(picture(svg, 48, 48))


def picture(svg, width, height):
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(svg.encode("utf-8")).render(painter)
    painter.end()
    return pixmap


def button(text, symbol, hint, style="plain", color=INK):
    widget = QPushButton(icon(symbol, color), text)
    widget.setIconSize(QSize(19, 19))
    widget.setObjectName(style)
    widget.setToolTip(hint)
    widget.setAccessibleName(hint)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setFixedHeight(40)
    return widget


COVER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 146">
<ellipse cx="100" cy="74" rx="82" ry="64" fill="#f3f0ff"/>
<g transform="rotate(-10 94 74)">
<rect x="55" y="21" width="81" height="108" rx="10" fill="#7655de"/>
<rect x="60" y="20" width="76" height="104" rx="9" fill="#cabaff"/>
<rect x="63" y="20" width="72" height="100" rx="8" fill="#fff" stroke="#987cf2" stroke-width="2"/>
<path d="M54 38h14M54 58h14M54 78h14M54 98h14" stroke="#47348f" stroke-width="5" stroke-linecap="round"/>
<path d="M81 43h32M81 58h38M81 73h26" stroke="#b09af8" stroke-width="5" stroke-linecap="round"/>
</g>
<g transform="rotate(39 138 80)">
<rect x="129" y="36" width="18" height="77" rx="5" fill="#f6a049"/>
<path d="M129 107h18l-9 20z" fill="#ffdaac"/><path d="M134 118h8l-4 9z" fill="#49405f"/>
<path d="M135 55v50" stroke="#ffce73" stroke-width="6"/><path d="M129 50h18" stroke="#fff" stroke-width="5"/>
</g>
<path d="M26 35h13M32 29v12M165 102h10M170 97v10" stroke="#a98bf9" stroke-width="3" stroke-linecap="round"/>
<circle cx="30" cy="93" r="4" fill="#ffbc60"/><circle cx="148" cy="20" r="3" fill="#987cf2"/>
</svg>"""

def label(text="", name=""):
    widget = QLabel(text, objectName=name)
    widget.setTextFormat(Qt.PlainText)
    return widget


class Choice(QComboBox):
    def __init__(self):
        super().__init__()
        self.arrow = icon("arrow").pixmap(16, 16)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isEnabled():
            painter = QPainter(self)
            painter.drawPixmap(self.width() - 26, (self.height() - 16) // 2, self.arrow)
            painter.end()


def combo(options, hint):
    field = Choice()
    field.addItems(options)
    field.setAccessibleName(hint)
    field.setToolTip(hint)
    field.setCursor(Qt.PointingHandCursor)
    field.setFixedHeight(42)
    return field


STYLE = """
QWidget { color: #242135; }
QWidget#root { background: #f6f6fb; }
QFrame#sheet, QWidget#empty { background: white; border-radius: 16px; }
QLabel { background: transparent; font-size: 15px; }
QLabel#brand { font-size: 25px; font-weight: bold; }
QLabel#heading { font-size: 22px; font-weight: bold; }
QLabel#field { font-size: 14px; font-weight: 600; color: #4a465d; }
QLabel#muted { font-size: 14px; color: #716f84; }
QLabel#error { font-size: 14px; color: #ac2547; }
QLabel#count { font-size: 14px; font-weight: bold; color:#6244c0; background:#ebe5ff;
               border-radius: 12px; padding: 4px 10px; }
QPushButton { border: 1px solid transparent; background: transparent; padding: 0 11px;
              font-size: 14px; font-weight: 600; border-radius: 9px; color: #544f69; }
QPushButton:hover, QPushButton:checked { background: #ebe6ff; color: #5334bf; }
QPushButton:focus { border-color: #ab99f4; }
QPushButton#primary { background: #6746d9; color: white; padding: 0 16px; }
QPushButton#primary:hover { background: #5232c0; }
QPushButton#trash { color:#b63850; }
QPushButton#trash:hover { background: #ffeaef; }
QPushButton#ghost { border:1px solid #dcd9eb; background:white; }
QPushButton#ghost:hover, QPushButton#ghost:checked { background:#eee9ff; border-color:#cfc0fb; }
QLineEdit, QComboBox, QTextEdit { background: white; border: 1px solid #dcd9e9; border-radius: 9px;
                       selection-background-color: #dcd3ff; selection-color: #242135; padding: 6px 11px; }
QLineEdit, QComboBox { font-size: 15px; }
QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border-color: #876cef; }
QLineEdit#title { font-size: 19px; font-weight: 600; }
QComboBox:disabled { color: #242135; background: #f7f7fb; }
QComboBox::drop-down { subcontrol-origin: padding; border: 0; width: 26px; }
QComboBox QAbstractItemView { font-size: 15px; background:white; border:1px solid #dbdaed;
                            selection-background-color:#e7e1ff; selection-color:#4526b1; }
QScrollArea, QTableWidget { background: white; border: none; outline: 0; }
QTableWidget { color: #242135; alternate-background-color:#fafafd; }
QHeaderView::section { border:0; background:#f0eef9; color:#68627d; font-weight:600;
                       font-size:13px; padding:11px 6px; }
QScrollBar:vertical { width: 8px; background: transparent; }
QScrollBar::handle:vertical { background: #d2cfdf; min-height: 28px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
