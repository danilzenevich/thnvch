"""Оформление окна и векторные значки."""

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QPushButton

PURPLE = "#6746d9"
INK = "#544f69"
STAR = 'd="M12 2.8l2.9 6 6.6.9-4.8 4.7 1.2 6.6-5.9-3.1L6.1 21l1.2-6.6-4.8-4.7 6.6-.9z"'
SHAPES = {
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

STYLE = """
QWidget { color: #242135; }
QWidget#main, QWidget#empty, QWidget#editor { background: white; }
QFrame#sidebar { background: #f7f7fc; border-right: 1px solid #e8e7f2; }
QLabel { background: transparent; }
QLabel#brand { font-size: 23px; font-weight: bold; }
QLabel#muted { color: #716f84; font-size: 13px; }
QLabel#heading { font-size: 24px; font-weight: bold; }
QPushButton { border: none; background: transparent; padding: 0 10px;
              font-size: 14px; font-weight: 600; border-radius: 10px; color: #544f69; }
QPushButton:hover { background: #ebe9f6; }
QPushButton:focus { border: 1px solid #ab99f4; }
QPushButton#primary { background: #6746d9; color: white; padding: 0 16px; }
QPushButton#primary:hover { background: #5334c1; }
QPushButton#primary:disabled { background: #d7d1ed; }
QPushButton#trash:hover { background: #ffecec; }
QListWidget { background: transparent; border: 0; outline: 0; }
QListWidget::item { border-radius: 12px; margin-bottom: 6px; border: 1px solid transparent; }
QListWidget::item:hover { background: #efedf8; }
QListWidget::item:selected { background: #ece7ff; border: 1px solid #d6cbff; }
QLineEdit, QTextEdit { background: white; border: none; selection-background-color: #dcd3ff;
                       selection-color: #242135; padding: 0; }
QLineEdit#search { font-size: 15px; padding: 5px 7px; border: 1px solid #dfdeeb;
                   border-radius: 10px; }
QLineEdit#search:focus { border-color: #9c83f6; }
QPushButton#filter:checked { background: #e7e1ff; color: #5736c6; }
QPushButton#filter { padding: 0 7px; }
QPushButton#favorite { border: 1px solid #e8e7f2; }
QLineEdit#title { font-size: 30px; font-weight: bold; }
QScrollBar:vertical { width: 7px; background: transparent; }
QScrollBar::handle:vertical { background: #d2cfdf; min-height: 28px; border-radius: 3px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
