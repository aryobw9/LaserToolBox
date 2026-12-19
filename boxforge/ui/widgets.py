"""BoxForge V4 — Custom Tactile CAD Widgets (ScrubSpinBox, CollapsibleSection, SegmentedControl)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QButtonGroup,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .icons import svg_icon
from .theme import MONO_FONT_FAMILY


class ScrubSpinBox(QFrame):
    """Figma / Blender-style scrubbable numeric input.

    Drag horizontally on the prefix label/badge to scrub values smoothly
    (Shift = 0.1x fine, Ctrl = 5x coarse). Click the value to type exact mm.
    """

    value_changed = Signal(float)

    def __init__(
        self,
        label: str,
        value: float,
        min_v: float,
        max_v: float,
        step: float = 1.0,
        decimals: int = 1,
        unit: str = "mm",
        compact: bool = False,
        tooltip: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._min_v = min_v
        self._max_v = max_v
        self._step = step
        self._blocking = False
        self._drag_start_x: float | None = None
        self._drag_start_val: float = value

        if tooltip:
            self.setToolTip(tooltip)

        if compact:
            self.setObjectName("ScrubBox")
            self.setFixedHeight(32)
            lay = QHBoxLayout(self)
            lay.setContentsMargins(7, 0, 5, 0)
            lay.setSpacing(4)

            self._lbl = QLabel(label)
            self._lbl.setObjectName("ScrubPrefix")
            self._lbl.setCursor(Qt.CursorShape.SizeHorCursor)
            self._lbl.setToolTip("Drag horizontally to scrub")
            lay.addWidget(self._lbl)

            self.spin = QDoubleSpinBox()
            self.spin.setObjectName("ScrubInnerSpin")
            self.spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            self.spin.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.spin.setFont(QFont(MONO_FONT_FAMILY, 10))
            self.spin.setDecimals(decimals)
            self.spin.setRange(min_v, max_v)
            self.spin.setSingleStep(step)
            self.spin.setValue(value)
            if unit:
                self.spin.setSuffix(f" {unit}" if decimals == 0 else "")
            self.spin.valueChanged.connect(self._on_spin)
            lay.addWidget(self.spin, 1)
        else:
            self.setObjectName("ScrubRow")
            self.setFixedHeight(32)
            lay = QHBoxLayout(self)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(8)

            self._lbl = QLabel(label)
            self._lbl.setObjectName("ScrubRowLabel")
            self._lbl.setCursor(Qt.CursorShape.SizeHorCursor)
            self._lbl.setToolTip("Drag horizontally to scrub value")
            lay.addWidget(self._lbl, 1)

            box = QFrame()
            box.setObjectName("ScrubBox")
            box.setFixedSize(104, 30)
            bl = QHBoxLayout(box)
            bl.setContentsMargins(6, 0, 6, 0)
            bl.setSpacing(2)

            self.spin = QDoubleSpinBox()
            self.spin.setObjectName("ScrubInnerSpin")
            self.spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            self.spin.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.spin.setFont(QFont(MONO_FONT_FAMILY, 10))
            self.spin.setDecimals(decimals)
            self.spin.setRange(min_v, max_v)
            self.spin.setSingleStep(step)
            self.spin.setValue(value)
            if unit:
                self.spin.setSuffix(f" {unit}")
            self.spin.valueChanged.connect(self._on_spin)
            bl.addWidget(self.spin, 1)
            lay.addWidget(box)

        self._lbl.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:
        if obj is self._lbl:
            et = event.type()
            if et == event.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                self._drag_start_x = event.globalPosition().x()
                self._drag_start_val = self.spin.value()
                return True
            if et == event.Type.MouseMove and self._drag_start_x is not None:
                dx = event.globalPosition().x() - self._drag_start_x
                mods = event.modifiers()
                mult = 1.0
                if mods & Qt.KeyboardModifier.ShiftModifier:
                    mult = 0.1
                elif mods & Qt.KeyboardModifier.ControlModifier:
                    mult = 5.0
                px_per_step = 4.0 if self._step >= 0.5 else 6.0
                new_val = self._drag_start_val + (dx / px_per_step) * self._step * mult
                new_val = max(self._min_v, min(self._max_v, new_val))
                self.spin.setValue(round(new_val, self.spin.decimals()))
                return True
            if et == event.Type.MouseButtonRelease and self._drag_start_x is not None:
                self._drag_start_x = None
                return True
        return super().eventFilter(obj, event)

    def set_value(self, val: float) -> None:
        self._blocking = True
        self.spin.setValue(val)
        self._blocking = False

    def value(self) -> float:
        return float(self.spin.value())

    def _on_spin(self, v: float) -> None:
        if not self._blocking:
            self.value_changed.emit(float(v))


class CollapsibleSection(QWidget):
    """Clean disclosure header that hides secondary calibration controls until opened."""

    def __init__(self, title: str, expanded: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._expanded = expanded

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 6, 0, 0)
        root.setSpacing(8)

        self._hdr = QPushButton(title)
        self._hdr.setObjectName("DisclosureBtn")
        self._hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hdr.clicked.connect(self.toggle)
        root.addWidget(self._hdr)

        self._body = QWidget()
        self._body_lay = QVBoxLayout(self._body)
        self._body_lay.setContentsMargins(0, 0, 0, 0)
        self._body_lay.setSpacing(8)
        root.addWidget(self._body)

        self._sync_ui()

    def body_layout(self) -> QVBoxLayout:
        return self._body_lay

    def toggle(self) -> None:
        self._expanded = not self._expanded
        self._sync_ui()

    def _sync_ui(self) -> None:
        self._body.setVisible(self._expanded)
        icon_name = "chevron_down" if self._expanded else "chevron_right"
        self._hdr.setIcon(svg_icon(icon_name, "#949ba8", 14))


class SegmentedControl(QFrame):
    """Compact pill-style segmented switcher (e.g., 3D | Cut Sheet | Split)."""

    changed = Signal(str)

    def __init__(
        self,
        items: list[tuple[str, str, str | None]],
        initial: str = "",
        height: int = 32,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("SegmentedTrack")
        self.setFixedHeight(height)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._btns: dict[str, QPushButton] = {}

        for key, label, icon_name in items:
            btn = QPushButton(label)
            btn.setObjectName("SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if icon_name:
                btn.setIcon(svg_icon(icon_name, "#a2a9b6", 14))
            btn.clicked.connect(lambda checked=False, k=key: self.changed.emit(k))
            self._group.addButton(btn)
            lay.addWidget(btn)
            self._btns[key] = btn

        if initial and initial in self._btns:
            self.set_current(initial)

    def set_current(self, key: str) -> None:
        for k, b in self._btns.items():
            b.setChecked(k == key)
