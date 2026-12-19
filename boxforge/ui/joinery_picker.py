"""Visual Joinery Style Picker (Finger / VBox Wavy Ears / VBox Clean Ears / T-Slot)
and Live Magnified 2D Joint Fit Cross-Section Diagram."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..engine.types import BoxParams, JoineryStyle
from .icons import joinery_pixmap
from .theme import MONO_FONT_FAMILY
from .widgets import ScrubSpinBox


class JoineryPicker(QWidget):
    """2x2 illustrated vector Joinery selector + contextual VBox / T-Slot options."""

    changed = Signal()

    def __init__(self, params: BoxParams, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.params = params
        self._blocking = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        grid = QGridLayout()
        grid.setSpacing(6)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._btns: dict[JoineryStyle, QPushButton] = {}
        self._icon_lbls: dict[JoineryStyle, QLabel] = {}

        cards: list[tuple[JoineryStyle, str, str]] = [
            ("finger", "Finger Joint", "Flush teeth"),
            ("vbox_scallop", "VBox Wavy", "Stepped + wave"),
            ("vbox_ledge", "VBox Clean", "Stepped + flat"),
            ("tslot", "T-Slot Bolt", "Screw + nut"),
        ]
        for idx, (style, title, sub) in enumerate(cards):
            btn = QPushButton()
            btn.setObjectName("JoinCard")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            bl = QHBoxLayout(btn)
            bl.setContentsMargins(6, 6, 6, 6)
            bl.setSpacing(6)

            ic = QLabel()
            ic.setPixmap(joinery_pixmap(style, style == params.joinery))
            ic.setFixedSize(40, 27)
            ic.setScaledContents(True)
            ic.setStyleSheet("background: transparent;")
            bl.addWidget(ic)
            self._icon_lbls[style] = ic

            col = QVBoxLayout()
            col.setSpacing(1)
            col.setContentsMargins(0, 0, 0, 0)
            t1 = QLabel(title)
            t1.setStyleSheet("font-weight: 600; font-size: 11.5px; background: transparent;")
            t2 = QLabel(sub)
            t2.setStyleSheet("font-size: 10.5px; color: #88909e; background: transparent;")
            col.addWidget(t1)
            col.addWidget(t2)
            bl.addLayout(col, 1)

            btn.setMinimumHeight(52)
            btn.clicked.connect(lambda checked=False, s=style: self._on_pick(s))
            self._group.addButton(btn)
            grid.addWidget(btn, idx // 2, idx % 2)
            self._btns[style] = btn

        lay.addLayout(grid)

        # Contextual VBox Outer-Connector Controls
        self._vbox_opts = QWidget()
        vl = QVBoxLayout(self._vbox_opts)
        vl.setContentsMargins(0, 2, 0, 0)
        vl.setSpacing(6)
        self._lip_spin = ScrubSpinBox("Outer ear / ledge width", self.params.vbox_lip, 3.0, 20.0, 0.5, 1, "mm")
        self._lip_spin.value_changed.connect(self._on_lip)
        vl.addWidget(self._lip_spin)

        self._crush_chk = QCheckBox("Press-fit crush ribs on tabs (glue-free)")
        self._crush_chk.toggled.connect(self._on_crush)
        vl.addWidget(self._crush_chk)
        lay.addWidget(self._vbox_opts)

        # Contextual T-Slot Bolt Controls
        self._tslot_opts = QWidget()
        tl = QHBoxLayout(self._tslot_opts)
        tl.setContentsMargins(0, 2, 0, 0)
        tl.setSpacing(6)
        self._sd_spin = ScrubSpinBox("Bolt", self.params.tslot_screw_d, 2.0, 5.0, 0.5, 1, "mm", compact=True)
        self._sd_spin.value_changed.connect(self._on_sd)
        tl.addWidget(self._sd_spin, 1)
        self._nw_spin = ScrubSpinBox("Nut", self.params.tslot_nut_w, 3.5, 9.0, 0.5, 1, "mm", compact=True)
        self._nw_spin.value_changed.connect(self._on_nw)
        tl.addWidget(self._nw_spin, 1)
        lay.addWidget(self._tslot_opts)

    def _refresh_icons(self) -> None:
        for style, lbl in self._icon_lbls.items():
            lbl.setPixmap(joinery_pixmap(style, style == self.params.joinery))

    def sync(self, supported: tuple[JoineryStyle, ...]) -> None:
        self._blocking = True
        if self.params.joinery not in supported:
            self.params.joinery = supported[0]
        for style, btn in self._btns.items():
            ok = style in supported
            btn.setEnabled(ok)
            btn.setChecked(style == self.params.joinery)
        self._refresh_icons()
        self._lip_spin.set_value(self.params.vbox_lip)
        self._crush_chk.setChecked(self.params.vbox_crush_ribs)
        self._sd_spin.set_value(self.params.tslot_screw_d)
        self._nw_spin.set_value(self.params.tslot_nut_w)
        self._vbox_opts.setVisible(self.params.joinery in ("vbox_scallop", "vbox_ledge"))
        self._tslot_opts.setVisible(self.params.joinery == "tslot")
        self._blocking = False

    def _on_pick(self, style: JoineryStyle) -> None:
        if self._blocking:
            return
        self.params.joinery = style
        self._refresh_icons()
        self._vbox_opts.setVisible(style in ("vbox_scallop", "vbox_ledge"))
        self._tslot_opts.setVisible(style == "tslot")
        self.changed.emit()

    def _on_lip(self, v: float) -> None:
        if not self._blocking:
            self.params.vbox_lip = v
            self.params.extra["lip"] = v
            self.changed.emit()

    def _on_crush(self, v: bool) -> None:
        if not self._blocking:
            self.params.vbox_crush_ribs = v
            self.params.extra["crush_ribs"] = v
            self.changed.emit()

    def _on_sd(self, v: float) -> None:
        if not self._blocking:
            self.params.tslot_screw_d = v
            self.changed.emit()

    def _on_nw(self, v: float) -> None:
        if not self._blocking:
            self.params.tslot_nut_w = v
            self.changed.emit()


class JointCrossSectionWidget(QWidget):
    """Live magnified diagram showing actual cut tooth vs slot clearance in mm."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(94)
        self._t = 3.0
        self._kerf = 0.14
        self._clear = 0.05
        self._tab = 12.0

    def set_fit(self, t: float, kerf: float, clearance: float, tab: float) -> None:
        self._t = t
        self._kerf = kerf
        self._clear = clearance
        self._tab = tab
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = self.rect().adjusted(1, 1, -1, -1)
        p.setBrush(QBrush(QColor("#14161a")))
        p.setPen(QPen(QColor("#2b303a"), 1.0))
        p.drawRoundedRect(r, 8.0, 8.0)

        w = r.width()
        cx = w * 0.5
        slot_px = 86.0
        gap_px = max(0.0, min(10.0, self._clear * 34.0))
        tab_px = slot_px - 2.0 * gap_px

        # Plate with slot opening
        p.setBrush(QBrush(QColor(186, 150, 102, 140)))
        p.setPen(QPen(QColor("#c29b68"), 1.2))
        p.drawRect(QRectF(14, 42, cx - slot_px * 0.5 - 14, 17))
        p.drawRect(QRectF(cx + slot_px * 0.5, 42, w - 14 - (cx + slot_px * 0.5), 17))

        # Wall tab dropping into slot
        p.setBrush(QBrush(QColor(228, 198, 152, 195)))
        p.setPen(QPen(QColor("#3b82f6"), 1.3))
        p.drawRect(QRectF(cx - tab_px * 0.5, 18, tab_px, 41))

        slot_drawn = max(0.4, self._t - self._kerf + self._clear)
        if self._clear <= 0.03:
            verdict, vcol = "Tight press-fit (glue-free)", QColor("#34d399")
        elif self._clear <= 0.12:
            verdict, vcol = "Snug hand-press fit", QColor("#60a5fa")
        else:
            verdict, vcol = "Loose slip-fit", QColor("#fbbf24")

        f = QFont(MONO_FONT_FAMILY, 8)
        f.setBold(True)
        p.setFont(f)
        p.setPen(vcol)
        p.drawText(QRectF(10, 66, w - 20, 20), Qt.AlignmentFlag.AlignCenter, f"{verdict} · Slot {slot_drawn:.2f} mm")
        p.end()
