"""Interactive Anti-Aliased 2D Cut-Sheet CAD Editor (QPainter, 0% idle CPU).

- Semantic Laser Workshop colors: Cut = Laser Red, Score = Amber, Engrave/Selection = Precision Blue
- Collision-free smart labels (auto-rotated on narrow strips, elided, hidden below 18px)
- Floating top-right Sheet Toolbar (Sheet 1..N, Fit, Rotate 90°, Measure, Auto-Nest)
- Direct drag-to-reposition, R / double-click to rotate 90°, Shift+Drag mm caliper
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QWheelEvent,
)
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QWidget

from ..engine.geom import part_cut_length
from ..engine.nesting import Placement, Sheet
from .icons import svg_icon
from .theme import MONO_FONT_FAMILY


class Viewport2D(QWidget):
    """Interactive 2D laser cut-sheet editor with part drag/rotate and live mm caliper."""

    part_hovered = Signal(str)
    part_selected = Signal(str)
    sheet_selected = Signal(int)
    re_nest_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setMinimumSize(260, 220)

        self._sheet: Sheet | None = None
        self._total_sheets = 1
        self._sheet_idx = 0
        self._show_labels = True
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0

        # Interaction states
        self._hovered_id: str = ""
        self._selected_id: str = ""
        self._pan_start: QPointF | None = None
        self._drag_part: tuple[Placement, float, float, float, float] | None = None
        self._measure_mode: bool = False
        self._measure_pts: tuple[tuple[float, float], tuple[float, float]] | None = None
        self._measuring: bool = False

        self._cached: list[tuple[Placement, QPainterPath, list[tuple[QPainterPath, str]]]] = []

        self._sheet_btns: list[QPushButton] = []
        self._hud = self._build_hud()
        self._hud.raise_()

    def _build_hud(self) -> QFrame:
        hud = QFrame(self)
        hud.setObjectName("ViewportHud")
        lay = QHBoxLayout(hud)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(3)

        self._sheet_wrap = QHBoxLayout()
        self._sheet_wrap.setSpacing(2)
        lay.addLayout(self._sheet_wrap)

        self._sheet_sep = QFrame()
        self._sheet_sep.setFixedSize(1, 16)
        self._sheet_sep.setStyleSheet("background-color: #2f3542;")
        self._sheet_sep.setVisible(False)
        lay.addWidget(self._sheet_sep)

        btn_fit = QPushButton("Fit")
        btn_fit.setObjectName("HudBtn")
        btn_fit.setIcon(svg_icon("maximize_fit", "#c2c8d4", 13))
        btn_fit.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_fit.setToolTip("Fit cut sheet to view (F)")
        btn_fit.clicked.connect(self.fit_sheet)
        lay.addWidget(btn_fit)

        btn_rot = QPushButton("Rotate")
        btn_rot.setObjectName("HudBtn")
        btn_rot.setIcon(svg_icon("rotate_90", "#c2c8d4", 13))
        btn_rot.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_rot.setToolTip("Rotate selected part 90° (R)")
        btn_rot.clicked.connect(self.rotate_selected_part)
        lay.addWidget(btn_rot)

        self._btn_measure = QPushButton("Measure")
        self._btn_measure.setObjectName("HudBtn")
        self._btn_measure.setIcon(svg_icon("ruler_measure", "#c2c8d4", 13))
        self._btn_measure.setCheckable(True)
        self._btn_measure.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_measure.setToolTip("Measure mm distance (or hold Shift + Drag)")
        self._btn_measure.toggled.connect(self.set_measure_mode)
        lay.addWidget(self._btn_measure)

        btn_nest = QPushButton("Auto-Nest")
        btn_nest.setObjectName("HudBtn")
        btn_nest.setIcon(svg_icon("refresh", "#c2c8d4", 13))
        btn_nest.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_nest.setToolTip("Re-pack parts onto sheets")
        btn_nest.clicked.connect(self.re_nest_requested.emit)
        lay.addWidget(btn_nest)

        hud.adjustSize()
        return hud

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._reposition_hud()

    def _reposition_hud(self) -> None:
        self._hud.adjustSize()
        self._hud.move(max(12, self.width() - self._hud.width() - 14), 12)

    def set_sheets_meta(self, total_sheets: int, active_idx: int) -> None:
        self._total_sheets = max(1, total_sheets)
        self._sheet_idx = active_idx
        while self._sheet_wrap.count():
            item = self._sheet_wrap.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._sheet_btns.clear()

        show_tabs = self._total_sheets > 1
        self._sheet_sep.setVisible(show_tabs)
        if show_tabs:
            grp = QButtonGroup(self)
            grp.setExclusive(True)
            for idx in range(self._total_sheets):
                b = QPushButton(f"S{idx + 1}")
                b.setObjectName("HudBtn")
                b.setCheckable(True)
                b.setChecked(idx == active_idx)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda checked=False, i=idx: self.sheet_selected.emit(i))
                grp.addButton(b)
                self._sheet_wrap.addWidget(b)
                self._sheet_btns.append(b)
        self._reposition_hud()

    def set_sheet(self, sheet: Sheet | None, show_labels: bool = True, reset_view: bool = False) -> None:
        self._sheet = sheet
        self._show_labels = show_labels
        self._rebuild_cache()
        if reset_view:
            self.fit_sheet()
        else:
            self.update()

    def _rebuild_cache(self) -> None:
        self._cached.clear()
        if self._sheet is None:
            return
        H = self._sheet.h
        for pl in self._sheet.placements:
            outline, holes, cuts = pl.transformed()
            path = QPainterPath()
            path.setFillRule(Qt.FillRule.OddEvenFill)
            if outline:
                path.moveTo(outline[0][0], H - outline[0][1])
                for px, py in outline[1:]:
                    path.lineTo(px, H - py)
                path.closeSubpath()
            for h in holes:
                if not h:
                    continue
                path.moveTo(h[0][0], H - h[0][1])
                for px, py in h[1:]:
                    path.lineTo(px, H - py)
                path.closeSubpath()
            cut_paths: list[tuple[QPainterPath, str]] = []
            for seg in cuts:
                if len(seg.points) < 2:
                    continue
                cp = QPainterPath()
                cp.moveTo(seg.points[0][0], H - seg.points[0][1])
                for px, py in seg.points[1:]:
                    cp.lineTo(px, H - py)
                cut_paths.append((cp, seg.layer))
            self._cached.append((pl, path, cut_paths))

    def set_selected(self, part_id: str) -> None:
        if part_id != self._selected_id:
            self._selected_id = part_id
            self.update()

    def set_measure_mode(self, enabled: bool) -> None:
        self._measure_mode = enabled
        if self._btn_measure.isChecked() != enabled:
            self._btn_measure.blockSignals(True)
            self._btn_measure.setChecked(enabled)
            self._btn_measure.blockSignals(False)
        if not enabled:
            self._measure_pts = None
            self._measuring = False
        self.setCursor(Qt.CursorShape.CrossCursor if enabled else Qt.CursorShape.OpenHandCursor)
        self.update()

    def rotate_selected_part(self) -> bool:
        if not self._sheet or not self._selected_id:
            return False
        for pl in self._sheet.placements:
            if pl.part.id == self._selected_id:
                cx = pl.x + pl.w * 0.5
                cy = pl.y + pl.h * 0.5
                pl.rotated = not pl.rotated
                pl.w, pl.h = pl.h, pl.w
                pl.x = max(1.0, min(self._sheet.w - pl.w - 1.0, round(cx - pl.w * 0.5, 1)))
                pl.y = max(1.0, min(self._sheet.h - pl.h - 1.0, round(cy - pl.h * 0.5, 1)))
                self._rebuild_cache()
                self.update()
                return True
        return False

    def fit_sheet(self) -> None:
        self._zoom = 1.0
        self._pan_x = 0.0
        self._pan_y = 0.0
        self.update()

    def _sheet_transform(self) -> tuple[float, float, float]:
        if not self._sheet:
            return 1.0, 0.0, 0.0
        pad_x = 24.0
        pad_top = 56.0
        pad_bot = 42.0
        avail_w = max(40.0, self.width() - 2 * pad_x)
        avail_h = max(40.0, self.height() - pad_top - pad_bot)
        base_s = min(avail_w / max(1.0, self._sheet.w), avail_h / max(1.0, self._sheet.h))
        s = base_s * self._zoom
        ox = (self.width() - self._sheet.w * s) * 0.5 + self._pan_x
        oy = pad_top + (avail_h - self._sheet.h * s) * 0.5 + self._pan_y
        return s, ox, oy

    def _screen_to_mm(self, pos: QPointF) -> tuple[float, float]:
        s, ox, oy = self._sheet_transform()
        return (pos.x() - ox) / s, (pos.y() - oy) / s

    def _hit_part(self, mx: float, my: float) -> Placement | None:
        for pl, path, _ in reversed(self._cached):
            if path.contains(QPointF(mx, my)):
                return pl
        return None

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_R and self._selected_id:
            self.rotate_selected_part()
            return
        if event.key() == Qt.Key.Key_Escape:
            self._measure_pts = None
            self._selected_id = ""
            self.part_selected.emit("")
            self.update()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        if not self._sheet:
            return
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = 1.15 if delta > 0 else 1.0 / 1.15
        s_old, ox_old, oy_old = self._sheet_transform()
        pos = event.position()
        wx = (pos.x() - ox_old) / s_old
        wy = (pos.y() - oy_old) / s_old
        self._zoom = max(0.35, min(28.0, self._zoom * factor))
        s_new, ox_new, oy_new = self._sheet_transform()
        self._pan_x += pos.x() - (ox_new + wx * s_new)
        self._pan_y += pos.y() - (oy_new + wy * s_new)
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._sheet:
            return
        pos = event.position()
        mx, my = self._screen_to_mm(pos)

        if event.button() == Qt.MouseButton.LeftButton and (
            self._measure_mode or (event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        ):
            self._measuring = True
            self._measure_pts = ((mx, my), (mx, my))
            self.setCursor(Qt.CursorShape.CrossCursor)
            self.update()
            return

        if event.button() == Qt.MouseButton.MiddleButton or event.button() == Qt.MouseButton.RightButton:
            self._pan_start = pos
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        if event.button() == Qt.MouseButton.LeftButton:
            hit = self._hit_part(mx, my)
            if hit is not None:
                self._selected_id = hit.part.id
                self.part_selected.emit(hit.part.id)
                self._drag_part = (hit, mx, my, hit.x, hit.y)
                self.setCursor(Qt.CursorShape.SizeAllCursor)
                self.update()
            else:
                if self._selected_id:
                    self._selected_id = ""
                    self.part_selected.emit("")
                self._pan_start = pos
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                self.update()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if not self._sheet:
            return
        mx, my = self._screen_to_mm(event.position())
        hit = self._hit_part(mx, my)
        if hit is not None:
            self._selected_id = hit.part.id
            self.rotate_selected_part()
        else:
            self.fit_sheet()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if not self._sheet:
            return

        if self._measuring and self._measure_pts is not None:
            mx, my = self._screen_to_mm(pos)
            self._measure_pts = (self._measure_pts[0], (mx, my))
            self.update()
            return

        if self._drag_part is not None:
            pl, mx0, my0, ox, oy = self._drag_part
            mx, my = self._screen_to_mm(pos)
            nx = round(ox + (mx - mx0), 1)
            ny = round(oy - (my - my0), 1)
            pl.x = max(0.5, min(self._sheet.w - pl.w - 0.5, nx))
            pl.y = max(0.5, min(self._sheet.h - pl.h - 0.5, ny))
            self._rebuild_cache()
            self.update()
            return

        if self._pan_start is not None:
            d = pos - self._pan_start
            self._pan_x += d.x()
            self._pan_y += d.y()
            self._pan_start = pos
            self.update()
            return

        mx, my = self._screen_to_mm(pos)
        hit = self._hit_part(mx, my)
        hid = hit.part.id if hit is not None else ""
        if hid != self._hovered_id:
            self._hovered_id = hid
            self.part_hovered.emit(hid)
            if not self._measure_mode:
                self.setCursor(Qt.CursorShape.SizeAllCursor if hid else Qt.CursorShape.OpenHandCursor)
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._pan_start = None
        self._drag_part = None
        self._measuring = False
        self.setCursor(Qt.CursorShape.CrossCursor if self._measure_mode else Qt.CursorShape.OpenHandCursor)

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.fillRect(self.rect(), QColor("#121418"))

        if not self._sheet:
            p.setPen(QColor("#88909e"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No parts fit this sheet size — increase Sheet W / H.")
            p.end()
            return

        s, ox, oy = self._sheet_transform()
        sh = self._sheet
        H = sh.h

        p.save()
        p.translate(ox, oy)
        p.scale(s, s)

        sheet_rect = QRectF(0.0, 0.0, sh.w, sh.h)
        p.fillRect(sheet_rect, QColor("#191d24"))

        # Adaptive mm grid
        grid_step = 5.0 if s > 6.0 else (10.0 if s > 2.5 else (25.0 if s > 1.1 else 50.0))
        p.setPen(QPen(QColor("#222732"), 1.0 / s))
        x = grid_step
        while x < sh.w:
            p.drawLine(QPointF(x, 0.0), QPointF(x, sh.h))
            x += grid_step
        y = grid_step
        while y < sh.h:
            p.drawLine(QPointF(0.0, y), QPointF(sh.w, y))
            y += grid_step

        p.setPen(QPen(QColor("#384050"), 1.4 / s))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(sheet_rect)

        # Semantic Laser Workshop Colors
        cut_pen = QPen(QColor("#e5484d"), max(0.14, 1.35 / s))
        cut_pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        sel_pen = QPen(QColor("#3b82f6"), max(0.24, 2.2 / s))
        hov_pen = QPen(QColor("#f59e0b"), max(0.22, 2.0 / s))
        score_pen = QPen(QColor("#d97706"), max(0.14, 1.15 / s))
        engrave_pen = QPen(QColor("#60a5fa"), max(0.14, 1.1 / s))

        selected_pl: Placement | None = None
        hovered_pl: Placement | None = None
        for pl, path, cut_paths in self._cached:
            is_sel = pl.part.id == self._selected_id
            is_hov = pl.part.id == self._hovered_id
            if is_sel:
                selected_pl = pl
            if is_hov:
                hovered_pl = pl

            fill_col = QColor("#3b82f6" if is_sel else ("#e8c496" if is_hov else "#d4b386"))
            fill_col.setAlpha(68 if is_sel else (92 if is_hov else 52))
            p.setBrush(QBrush(fill_col))
            p.setPen(sel_pen if is_sel else (hov_pen if is_hov else cut_pen))
            p.drawPath(path)

            p.setBrush(Qt.BrushStyle.NoBrush)
            for cp, layer in cut_paths:
                p.setPen(score_pen if layer == "score" else (engrave_pen if layer == "engrave" else cut_pen))
                p.drawPath(cp)

        if selected_pl is not None:
            bx, by, bw, bh = selected_pl.x, H - (selected_pl.y + selected_pl.h), selected_pl.w, selected_pl.h
            dpen = QPen(QColor("#60a5fa"), 1.0 / s)
            dpen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(dpen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(QRectF(bx, by, bw, bh))

        if self._measure_pts is not None:
            (x0, y0), (x1, y1) = self._measure_pts
            mpen = QPen(QColor("#60a5fa"), 1.8 / s)
            p.setPen(mpen)
            p.drawLine(QPointF(x0, y0), QPointF(x1, y1))
            p.setBrush(QBrush(QColor("#60a5fa")))
            p.drawEllipse(QPointF(x0, y0), 3.0 / s, 3.0 / s)
            p.drawEllipse(QPointF(x1, y1), 3.0 / s, 3.0 / s)

        p.restore()

        # Collision-free Smart Screen-Space Part Labels
        if self._show_labels:
            font_name = QFont("Segoe UI", 8)
            font_name.setBold(True)
            font_dim = QFont(MONO_FONT_FAMILY, 7)
            fm_name = QFontMetrics(font_name)

            for pl, _, _ in self._cached:
                pw_px = pl.w * s
                ph_px = pl.h * s
                minor_px = min(pw_px, ph_px)
                major_px = max(pw_px, ph_px)
                if minor_px < 18.0 or major_px < 40.0:
                    continue

                cx = ox + (pl.x + pl.w * 0.5) * s
                cy = oy + (H - (pl.y + pl.h * 0.5)) * s
                vertical = ph_px > pw_px * 1.45 and pw_px >= 18.0
                avail_len = (ph_px if vertical else pw_px) - 8.0

                p.save()
                p.translate(cx, cy)
                if vertical:
                    p.rotate(-90.0)

                p.setFont(font_name)
                p.setPen(QColor("#ffffff") if pl.part.id in (self._hovered_id, self._selected_id) else QColor("#dfe3ec"))
                label_txt = fm_name.elidedText(pl.part.name, Qt.TextElideMode.ElideRight, int(avail_len))
                if minor_px >= 36.0:
                    p.drawText(QRectF(-avail_len * 0.5, -13.0, avail_len, 14.0), Qt.AlignmentFlag.AlignCenter, label_txt)
                    p.setFont(font_dim)
                    p.setPen(QColor("#8c95a6"))
                    rot_tag = " ↻" if pl.rotated else ""
                    p.drawText(
                        QRectF(-avail_len * 0.5, 2.0, avail_len, 13.0),
                        Qt.AlignmentFlag.AlignCenter,
                        f"{pl.w:.1f}×{pl.h:.1f}{rot_tag}",
                    )
                else:
                    p.drawText(QRectF(-avail_len * 0.5, -7.0, avail_len, 14.0), Qt.AlignmentFlag.AlignCenter, label_txt)
                p.restore()

        # Caliper readout pill
        if self._measure_pts is not None:
            (x0, y0), (x1, y1) = self._measure_pts
            dx, dy = abs(x1 - x0), abs(y1 - y0)
            dist = math.hypot(dx, dy)
            mx_px = ox + ((x0 + x1) * 0.5) * s
            my_px = oy + ((y0 + y1) * 0.5) * s - 22.0
            txt = f"{dist:.2f} mm  (Δx {dx:.2f}, Δy {dy:.2f})"
            f = QFont(MONO_FONT_FAMILY, 8)
            f.setBold(True)
            p.setFont(f)
            pill = QRectF(mx_px - 104, max(12.0, my_px - 10), 208, 22)
            p.setBrush(QBrush(QColor(20, 22, 27, 238)))
            p.setPen(QPen(QColor("#3b82f6"), 1.3))
            p.drawRoundedRect(pill, 6.0, 6.0)
            p.setPen(QColor("#93c5fd"))
            p.drawText(pill, Qt.AlignmentFlag.AlignCenter, txt)

        # Top-left Hovered / Selected part badge (great for ultra-thin lid strips)
        active_pl = selected_pl or hovered_pl
        if active_pl is not None:
            cl = part_cut_length(active_pl.part)
            info_txt = f"{active_pl.part.name}  ·  {active_pl.w:.1f} × {active_pl.h:.1f} mm  ·  Cut {cl:.0f} mm"
            f = QFont(MONO_FONT_FAMILY, 8)
            p.setFont(f)
            tw = QFontMetrics(f).horizontalAdvance(info_txt) + 22
            badge = QRectF(14, 14, min(self.width() - 360, tw), 26)
            if badge.width() > 90:
                p.setBrush(QBrush(QColor(20, 22, 27, 232)))
                p.setPen(QPen(QColor("#3b82f6" if selected_pl else "#353b48"), 1.0))
                p.drawRoundedRect(badge, 6.0, 6.0)
                p.setPen(QColor("#dbeafe" if selected_pl else "#d7dce6"))
                p.drawText(badge.adjusted(9, 0, -9, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, info_txt)

        # Bottom-left quiet sheet caption
        p.setFont(QFont(MONO_FONT_FAMILY, 8))
        p.setPen(QColor("#88909e"))
        p.drawText(
            QPointF(14.0, self.height() - 14.0),
            f"Sheet {sh.index + 1}/{self._total_sheets}  ·  {sh.w:.0f} × {sh.h:.0f} mm  ·  {len(sh.placements)} parts  ·  {self._zoom * 100:.0f}%",
        )
        p.end()
