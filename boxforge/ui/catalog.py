"""Left Box Catalog Gallery (37 Generators, Search, Category Chips, Favorites & Vector Icons)."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..engine.types import GeneratorMeta
from ..generators import CATEGORIES, GENERATORS


def _make_box_icon(kind: str, accent: bool = False) -> QIcon:
    """Draw a crisp 28×28 schematic vector icon for any of the 37 box types."""
    pm = QPixmap(28, 28)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    col = QColor("#fbbf24" if accent else "#9aa4b8")
    col2 = QColor("#f59e0b" if accent else "#586278")
    pen = QPen(col, 1.55)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)

    if kind == "vbox":
        p.drawRoundedRect(QRectF(4, 10, 20, 13), 2, 2)
        p.setPen(QPen(col2, 1.5))
        p.drawLine(QPointF(2, 23), QPointF(26, 23))
        p.drawRoundedRect(QRectF(3, 5, 22, 6), 1.5, 1.5)
    elif kind == "heart":
        pts = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            x = 14 + 0.56 * (16 * math.sin(a) ** 3)
            y = 13.5 - 0.56 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
            pts.append(QPointF(x, y))
        p.drawPolygon(pts)
    elif kind == "star":
        pts = []
        for i in range(10):
            a = -math.pi * 0.5 + 2 * math.pi * i / 10
            r = 9.5 if i % 2 == 0 else 4.6
            pts.append(QPointF(14 + r * math.cos(a), 14.5 + r * math.sin(a)))
        p.drawPolygon(pts)
    elif kind == "coffin":
        p.drawPolygon([QPointF(10, 4), QPointF(18, 4), QPointF(22, 11), QPointF(17, 24), QPointF(11, 24), QPointF(6, 11)])
    elif kind == "planter":
        p.drawPolygon([QPointF(4, 7), QPointF(24, 7), QPointF(20, 22), QPointF(8, 22)])
    elif kind == "poly":
        pts = [QPointF(14 + 9.5 * math.cos(math.pi / 6 + i * math.pi / 3), 14 + 9.5 * math.sin(math.pi / 6 + i * math.pi / 3)) for i in range(6)]
        p.drawPolygon(pts)
        p.setPen(QPen(col2, 1.2))
        p.drawLine(pts[0], QPointF(14, 14))
        p.drawLine(pts[2], QPointF(14, 14))
        p.drawLine(pts[4], QPointF(14, 14))
    elif kind in ("flex", "book", "rounded"):
        p.drawRoundedRect(QRectF(4, 5, 20, 18), 5, 5)
        p.setPen(QPen(col2, 1.2))
        for x in (11, 14, 17):
            p.drawLine(QPointF(x, 7), QPointF(x, 21))
    elif kind == "grid":
        p.drawRect(QRectF(4, 5, 20, 18))
        p.setPen(QPen(col2, 1.3))
        p.drawLine(QPointF(11, 5), QPointF(11, 23))
        p.drawLine(QPointF(17, 5), QPointF(17, 23))
        p.drawLine(QPointF(4, 14), QPointF(24, 14))
    elif kind == "paint":
        p.drawRect(QRectF(4, 6, 20, 16))
        p.setPen(QPen(col2, 1.2))
        for cx in (9, 14, 19):
            p.drawEllipse(QPointF(cx, 11), 2.0, 2.0)
            p.drawEllipse(QPointF(cx, 17), 2.0, 2.0)
    elif kind == "drawer":
        p.drawRect(QRectF(5, 4, 18, 20))
        p.drawLine(QPointF(5, 14), QPointF(23, 14))
        p.setPen(QPen(col2, 1.8))
        p.drawLine(QPointF(11, 9), QPointF(17, 9))
        p.drawLine(QPointF(11, 19), QPointF(17, 19))
    elif kind == "barn":
        p.drawRect(QRectF(4, 5, 20, 18))
        p.drawLine(QPointF(14, 5), QPointF(14, 23))
        p.setPen(QPen(col2, 1.5))
        p.drawEllipse(QPointF(11, 14), 1.2, 1.2)
        p.drawEllipse(QPointF(17, 14), 1.2, 1.2)
    elif kind == "stand":
        p.drawPolyline([QPointF(4, 22), QPointF(4, 16), QPointF(10, 16), QPointF(10, 11), QPointF(17, 11), QPointF(17, 6), QPointF(24, 6), QPointF(24, 22), QPointF(4, 22)])
    elif kind == "device":
        p.drawPolyline([QPointF(5, 21), QPointF(23, 21), QPointF(23, 7), QPointF(7, 17), QPointF(5, 14)])
    elif kind == "dice":
        p.drawPolygon([QPointF(15, 4), QPointF(23, 4), QPointF(23, 23), QPointF(5, 23), QPointF(5, 17), QPointF(15, 17)])
        p.setPen(QPen(col2, 1.3))
        p.drawLine(QPointF(15, 9), QPointF(21, 12))
        p.drawLine(QPointF(23, 14), QPointF(16, 17))
    elif kind == "battery":
        p.drawRect(QRectF(7, 4, 14, 20))
        p.setPen(QPen(col2, 1.4))
        for y in (9, 13, 17):
            p.drawLine(QPointF(10, y), QPointF(18, y))
    elif kind == "crate":
        p.drawRect(QRectF(4, 6, 20, 16))
        p.setPen(QPen(col2, 1.4))
        p.drawLine(QPointF(4, 11), QPointF(24, 11))
        p.drawLine(QPointF(4, 17), QPointF(24, 17))
    elif kind == "tissue":
        p.drawRect(QRectF(4, 8, 20, 14))
        p.setPen(QPen(col2, 1.4))
        p.drawRoundedRect(QRectF(8, 12, 12, 4), 2, 2)
    elif kind == "shadow":
        p.drawRect(QRectF(4, 4, 20, 20))
        p.setPen(QPen(col2, 1.3))
        p.drawRect(QRectF(8, 8, 12, 12))
    elif kind in ("elec", "cable"):
        p.drawRect(QRectF(6, 7, 16, 14))
        p.setPen(QPen(col2, 1.4))
        p.drawLine(QPointF(3, 14), QPointF(6, 14))
        p.drawLine(QPointF(22, 14), QPointF(25, 14))
        p.drawLine(QPointF(10, 11), QPointF(18, 11))
        p.drawLine(QPointF(10, 17), QPointF(18, 17))
    elif kind in ("bin", "slanted", "console", "file", "wall"):
        p.drawPolygon([QPointF(4, 22), QPointF(24, 22), QPointF(24, 6), QPointF(14, 6), QPointF(4, 14)])
    elif kind == "tote":
        p.drawRect(QRectF(4, 12, 20, 11))
        p.drawPolyline([QPointF(8, 12), QPointF(10, 5), QPointF(18, 5), QPointF(20, 12)])
    elif kind == "sliding":
        p.drawRect(QRectF(4, 10, 20, 13))
        p.setPen(QPen(col2, 1.6))
        p.drawLine(QPointF(7, 7), QPointF(25, 7))
    elif kind in ("cap", "chest", "hinged", "card"):
        p.drawRect(QRectF(5, 11, 18, 12))
        p.drawRect(QRectF(4, 6, 20, 5))
    else:
        p.drawPolygon([QPointF(14, 4), QPointF(24, 9), QPointF(24, 19), QPointF(14, 24), QPointF(4, 19), QPointF(4, 9)])
        p.setPen(QPen(col2, 1.3))
        p.drawLine(QPointF(14, 14), QPointF(14, 24))
        p.drawLine(QPointF(14, 14), QPointF(4, 9))
        p.drawLine(QPointF(14, 14), QPointF(24, 9))

    p.end()
    return QIcon(pm)


class BoxCatalog(QFrame):
    """Left sidebar listing all 37 box types with search and category filters."""

    generator_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("LeftDock")
        self.setFixedWidth(280)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(7)

        self._search = QLineEdit()
        self._search.setPlaceholderText(f"Search {len(GENERATORS)} box types...")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._apply_filter)
        root.addWidget(self._search)

        # Category filter chips (2 crisp rows: 4 + 3)
        self._cat = "All"
        self._cat_group = QButtonGroup(self)
        self._cat_group.setExclusive(True)
        chip_wrap = QVBoxLayout()
        chip_wrap.setSpacing(4)
        row1 = QHBoxLayout()
        row1.setSpacing(4)
        row2 = QHBoxLayout()
        row2.setSpacing(4)
        chip_labels = {
            "All": "All",
            "Everyday": "Everyday",
            "Lids & Hinges": "Lids",
            "Organizers": "Organizers",
            "Living Hinge": "Flex",
            "Shaped": "Shaped",
            "Workshop": "Tech/Shop",
        }
        for idx, cat in enumerate(CATEGORIES):
            btn = QPushButton(chip_labels.get(cat, cat))
            btn.setObjectName("ChipBtn")
            btn.setCheckable(True)
            if cat == "All":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked, c=cat: self._set_category(c))
            self._cat_group.addButton(btn)
            (row1 if idx < 4 else row2).addWidget(btn)
        row1.addStretch(1)
        row2.addStretch(1)
        chip_wrap.addLayout(row1)
        chip_wrap.addLayout(row2)
        root.addLayout(chip_wrap)

        self._count_lbl = QLabel(f"Showing {len(GENERATORS)} of {len(GENERATORS)} generators")
        self._count_lbl.setObjectName("Muted")
        root.addWidget(self._count_lbl)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        container = QWidget()
        container.setStyleSheet("background: transparent;")
        self._list_layout = QVBoxLayout(container)
        self._list_layout.setContentsMargins(0, 2, 2, 8)
        self._list_layout.setSpacing(5)

        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)
        self._cards: list[tuple[GeneratorMeta, QPushButton]] = []

        for gen in GENERATORS:
            btn = QPushButton()
            btn.setObjectName("CatalogCard")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolTip(gen.description)

            lay = QHBoxLayout(btn)
            lay.setContentsMargins(8, 6, 8, 6)
            lay.setSpacing(9)

            ic_lbl = QLabel()
            ic_lbl.setPixmap(_make_box_icon(gen.icon, accent=(gen.id == "vbox")).pixmap(QSize(26, 26)))
            ic_lbl.setFixedSize(26, 26)
            ic_lbl.setStyleSheet("background: transparent;")
            lay.addWidget(ic_lbl)

            txt = QVBoxLayout()
            txt.setSpacing(1)
            txt.setContentsMargins(0, 0, 0, 0)
            name_lbl = QLabel(gen.name)
            name_lbl.setStyleSheet("font-weight: 600; font-size: 12px; color: #eef1f6; background: transparent;")
            sub_lbl = QLabel(gen.tagline)
            sub_lbl.setStyleSheet("font-size: 10.5px; color: #8c96aa; background: transparent;")
            txt.addWidget(name_lbl)
            txt.addWidget(sub_lbl)
            lay.addLayout(txt, 1)

            btn.setMinimumHeight(46)
            btn.clicked.connect(lambda checked, gid=gen.id: self.generator_selected.emit(gid))
            self._btn_group.addButton(btn)
            self._list_layout.addWidget(btn)
            self._cards.append((gen, btn))

        self._list_layout.addStretch(1)
        scroll.setWidget(container)
        root.addWidget(scroll, 1)

    def select_generator(self, gen_id: str) -> None:
        for gen, btn in self._cards:
            if gen.id == gen_id:
                btn.setChecked(True)
                break

    def _set_category(self, cat: str) -> None:
        self._cat = cat
        self._apply_filter()

    def _apply_filter(self) -> None:
        q = self._search.text().strip().lower()
        shown = 0
        for gen, btn in self._cards:
            cat_ok = self._cat == "All" or gen.category == self._cat
            txt_ok = not q or (q in gen.name.lower() or q in gen.tagline.lower() or q in gen.description.lower() or q in gen.category.lower())
            vis = cat_ok and txt_ok
            btn.setVisible(vis)
            if vis:
                shown += 1
        self._count_lbl.setText(f"Showing {shown} of {len(GENERATORS)} generators")
