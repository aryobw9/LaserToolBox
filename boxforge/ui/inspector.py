"""BoxForge V4 — Scrubbable Studio Inspector (Design · Material & Fit · Export)."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..app_storage import AppStorage, MaterialProfile
from ..engine.types import BoxParams, GeneratorMeta, ParamSpec, Part
from .icons import svg_icon
from .joinery_picker import JoineryPicker, JointCrossSectionWidget
from .theme import MONO_FONT_FAMILY
from .widgets import CollapsibleSection, ScrubSpinBox, SegmentedControl

SHEET_PRESETS: list[tuple[str, float, float]] = [
    ("600 × 400 mm (CO2 Standard)", 600.0, 400.0),
    ("300 × 200 mm (K40 Compact)", 300.0, 200.0),
    ("400 × 400 mm (Diode Bed)", 400.0, 400.0),
    ("900 × 600 mm (Large CO2)", 900.0, 600.0),
    ("1200 × 900 mm (Pro Bed)", 1200.0, 900.0),
]


def _sec_title(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setObjectName("SectionTitle")
    return lbl


def _wrap_scroll(widget: QWidget) -> QScrollArea:
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    sc.setWidget(widget)
    return sc


class ParameterInspector(QFrame):
    """Right-hand 3-Tab Studio Inspector (Design · Material & Fit · Export)."""

    params_changed = Signal()
    part_selected = Signal(str)
    export_requested = Signal(str)       # "dxf" | "svg" | "lbrn2" | "csv"
    export_part_requested = Signal(str)  # part_id

    def __init__(self, params: BoxParams, storage: AppStorage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("RightDock")
        self.setFixedWidth(322)
        self.params = params
        self.storage = storage
        self._materials: list[MaterialProfile] = []
        self._meta: GeneratorMeta | None = None

        self._emit_timer = QTimer(self)
        self._emit_timer.setSingleShot(True)
        self._emit_timer.setInterval(18)
        self._emit_timer.timeout.connect(self._fire_changed)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._tabs = QTabWidget()
        outer.addWidget(self._tabs)

        self._tabs.addTab(_wrap_scroll(self._build_design_tab()), "Design")
        self._tabs.addTab(_wrap_scroll(self._build_material_tab()), "Material && Fit")
        self._tabs.addTab(_wrap_scroll(self._build_sheet_tab()), "Export")

        self.refresh_materials()

    # ---------------- Tab 1: Design ----------------
    def _build_design_tab(self) -> QWidget:
        self._design_w = QWidget()
        self._design_w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self._design_w)
        lay.setContentsMargins(16, 14, 16, 22)
        lay.setSpacing(10)

        # Dimensions header + Outside/Inside segmented toggle
        dim_hdr = QHBoxLayout()
        dim_hdr.setContentsMargins(0, 0, 0, 0)
        dim_hdr.addWidget(_sec_title("Dimensions (mm)"))
        dim_hdr.addStretch(1)
        self._dim_mode_seg = SegmentedControl(
            [("outer", "Outside", None), ("inner", "Inside", None)],
            initial="inner" if self.params.inside_dims else "outer",
            height=26,
        )
        self._dim_mode_seg.changed.connect(lambda k: self._set_inside_dims(k == "inner"))
        dim_hdr.addWidget(self._dim_mode_seg)
        lay.addLayout(dim_hdr)

        # 3-Column Scrubbable W / D / H Row
        wdh_row = QHBoxLayout()
        wdh_row.setContentsMargins(0, 0, 0, 0)
        wdh_row.setSpacing(6)
        self._w_ctrl = ScrubSpinBox("W", self.params.W, 40, 1000, 1.0, 1, "mm", compact=True, tooltip="Width (X) — drag W to scrub")
        self._d_ctrl = ScrubSpinBox("D", self.params.D, 40, 1000, 1.0, 1, "mm", compact=True, tooltip="Depth (Y) — drag D to scrub")
        self._h_ctrl = ScrubSpinBox("H", self.params.H, 20, 600, 1.0, 1, "mm", compact=True, tooltip="Height (Z) — drag H to scrub")
        self._w_ctrl.value_changed.connect(lambda v: self._set_attr("W", v))
        self._d_ctrl.value_changed.connect(lambda v: self._set_attr("D", v))
        self._h_ctrl.value_changed.connect(lambda v: self._set_attr("H", v))
        wdh_row.addWidget(self._w_ctrl, 1)
        wdh_row.addWidget(self._d_ctrl, 1)
        wdh_row.addWidget(self._h_ctrl, 1)
        lay.addLayout(wdh_row)

        lay.addSpacing(8)
        lay.addWidget(_sec_title("Joinery style"))
        self.joinery_picker = JoineryPicker(self.params)
        self.joinery_picker.changed.connect(self._emit_timer.start)
        lay.addWidget(self.joinery_picker)
        self._f_ctrl_design = ScrubSpinBox("Finger / tab width", self.params.finger, 5.0, 45.0, 1.0, 1, "mm", tooltip="Nominal width of interlocking fingers and tabs")
        self._f_ctrl_design.value_changed.connect(lambda v: self._sync_finger(v))
        lay.addWidget(self._f_ctrl_design)

        lay.addSpacing(8)
        self._extra_header = _sec_title("Box options")
        lay.addWidget(self._extra_header)
        self._extra_box = QWidget()
        self._extra_lay = QVBoxLayout(self._extra_box)
        self._extra_lay.setContentsMargins(0, 0, 0, 0)
        self._extra_lay.setSpacing(8)
        lay.addWidget(self._extra_box)

        # Dividers
        self._div_wrap = QWidget()
        dl = QVBoxLayout(self._div_wrap)
        dl.setContentsMargins(0, 8, 0, 0)
        dl.setSpacing(8)
        dl.addWidget(_sec_title("Internal dividers"))
        grid_row = QHBoxLayout()
        grid_row.setSpacing(8)
        self._cols_spin = QSpinBox()
        self._cols_spin.setRange(1, 12)
        self._cols_spin.setPrefix("Cols  ")
        self._cols_spin.setFont(QFont(MONO_FONT_FAMILY, 10))
        self._cols_spin.valueChanged.connect(lambda v: self._set_attr("cols", v))
        self._rows_spin = QSpinBox()
        self._rows_spin.setRange(1, 12)
        self._rows_spin.setPrefix("Rows  ")
        self._rows_spin.setFont(QFont(MONO_FONT_FAMILY, 10))
        self._rows_spin.valueChanged.connect(lambda v: self._set_attr("rows", v))
        grid_row.addWidget(self._cols_spin, 1)
        grid_row.addWidget(self._rows_spin, 1)
        dl.addLayout(grid_row)
        self._div_ratio = ScrubSpinBox("Divider height", self.params.divider_ratio * 100.0, 20, 100, 5.0, 0, "%")
        self._div_ratio.value_changed.connect(lambda v: self._set_attr("divider_ratio", v / 100.0))
        dl.addWidget(self._div_ratio)
        lay.addWidget(self._div_wrap)

        lay.addStretch(1)
        return self._design_w

    # ---------------- Tab 2: Material & Fit ----------------
    def _build_material_tab(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 22)
        lay.setSpacing(10)

        lay.addWidget(_sec_title("Material profile"))
        mat_row = QHBoxLayout()
        mat_row.setSpacing(6)
        self._mat_combo = QComboBox()
        self._mat_combo.currentIndexChanged.connect(self._on_mat_selected)
        mat_row.addWidget(self._mat_combo, 1)
        btn_save_mat = QPushButton()
        btn_save_mat.setIcon(svg_icon("plus", "#d7dce6", 15))
        btn_save_mat.setFixedSize(32, 30)
        btn_save_mat.setToolTip("Save current thickness & kerf as a reusable material")
        btn_save_mat.clicked.connect(self._save_current_material)
        mat_row.addWidget(btn_save_mat)
        lay.addLayout(mat_row)

        self._t_ctrl = ScrubSpinBox("Material thickness", self.params.t, 0.8, 12.0, 0.2, 2, "mm")
        self._t_ctrl.value_changed.connect(lambda v: self._set_attr("t", v))
        lay.addWidget(self._t_ctrl)

        lay.addSpacing(4)
        lay.addWidget(_sec_title("Joint fit preview"))
        self._fit_diagram = JointCrossSectionWidget()
        lay.addWidget(self._fit_diagram)

        # Laser & fit calibration (open by default so all precision controls are immediately accessible)
        adv = CollapsibleSection("Laser & fit calibration", expanded=True)
        adv_lay = adv.body_layout()
        self._k_ctrl = ScrubSpinBox("Laser beam kerf", self.params.kerf, 0.0, 0.5, 0.01, 2, "mm")
        self._c_ctrl = ScrubSpinBox("Joint clearance", self.params.clearance, 0.0, 0.5, 0.01, 2, "mm")
        self._f_ctrl = ScrubSpinBox("Finger / tab width", self.params.finger, 5.0, 45.0, 1.0, 1, "mm")
        self._sp_ctrl = ScrubSpinBox("Laser cut speed", self.params.cut_speed_mm_s, 3.0, 60.0, 1.0, 0, "mm/s")

        self._k_ctrl.value_changed.connect(lambda v: self._set_attr("kerf", v))
        self._c_ctrl.value_changed.connect(lambda v: self._set_attr("clearance", v))
        self._f_ctrl.value_changed.connect(self._sync_finger)
        self._sp_ctrl.value_changed.connect(lambda v: self._set_attr("cut_speed_mm_s", v))
        for ctrl in (self._k_ctrl, self._c_ctrl, self._f_ctrl, self._sp_ctrl):
            adv_lay.addWidget(ctrl)
        lay.addWidget(adv)

        lay.addStretch(1)
        return w

    # ---------------- Tab 3: Export ----------------
    def _build_sheet_tab(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 22)
        lay.setSpacing(10)

        # Job Summary Card
        stat_card = QFrame()
        stat_card.setObjectName("StatCard")
        sg = QGridLayout(stat_card)
        sg.setContentsMargins(12, 10, 12, 10)
        sg.setHorizontalSpacing(12)
        sg.setVerticalSpacing(6)

        def make_stat(row: int, col: int, title: str) -> QLabel:
            t_lbl = QLabel(title)
            t_lbl.setObjectName("Muted")
            v_lbl = QLabel("—")
            v_lbl.setFont(QFont(MONO_FONT_FAMILY, 11, QFont.Weight.DemiBold))
            v_lbl.setStyleSheet("color: #f1f3f7; background: transparent;")
            box = QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(1)
            box.addWidget(t_lbl)
            box.addWidget(v_lbl)
            sg.addLayout(box, row, col)
            return v_lbl

        self._st_parts = make_stat(0, 0, "Parts")
        self._st_sheets = make_stat(0, 1, "Sheets")
        self._st_usage = make_stat(1, 0, "Material used")
        self._st_time = make_stat(1, 1, "Est. cut time")
        lay.addWidget(stat_card)

        lay.addSpacing(4)
        lay.addWidget(_sec_title("Laser bed & nesting"))
        self._sheet_combo = QComboBox()
        for label, _, _ in SHEET_PRESETS:
            self._sheet_combo.addItem(label)
        self._sheet_combo.currentIndexChanged.connect(self._on_sheet_preset)
        lay.addWidget(self._sheet_combo)

        bed_row = QHBoxLayout()
        bed_row.setSpacing(6)
        self._sw_ctrl = ScrubSpinBox("W", self.params.sheet_w, 150, 2500, 10.0, 0, "mm", compact=True)
        self._sh_ctrl = ScrubSpinBox("H", self.params.sheet_h, 150, 2500, 10.0, 0, "mm", compact=True)
        self._sw_ctrl.value_changed.connect(lambda v: self._set_attr("sheet_w", v))
        self._sh_ctrl.value_changed.connect(lambda v: self._set_attr("sheet_h", v))
        bed_row.addWidget(self._sw_ctrl, 1)
        bed_row.addWidget(self._sh_ctrl, 1)
        lay.addLayout(bed_row)

        self._gap_ctrl = ScrubSpinBox("Part spacing", self.params.part_gap, 1.0, 25.0, 0.5, 1, "mm")
        self._gap_ctrl.value_changed.connect(lambda v: self._set_attr("part_gap", v))
        lay.addWidget(self._gap_ctrl)

        self._rot_chk = QCheckBox("Auto-rotate parts 90° for tighter nesting")
        self._rot_chk.setChecked(self.params.allow_rotate)
        self._rot_chk.toggled.connect(lambda v: self._set_attr("allow_rotate", v))
        self._lbl_chk = QCheckBox("Include part name engraving layer")
        self._lbl_chk.setChecked(self.params.engrave_labels)
        self._lbl_chk.toggled.connect(lambda v: self._set_attr("engrave_labels", v))
        lay.addWidget(self._rot_chk)
        lay.addWidget(self._lbl_chk)

        lay.addSpacing(4)
        lay.addWidget(_sec_title("Parts & cut list"))
        self._parts_list = QListWidget()
        self._parts_list.setFixedHeight(156)
        self._parts_list.itemClicked.connect(self._on_part_clicked)
        lay.addWidget(self._parts_list)

        self._btn_exp_part = QPushButton("Export selected part…")
        self._btn_exp_part.setObjectName("GhostBtn")
        self._btn_exp_part.setEnabled(False)
        self._btn_exp_part.clicked.connect(self._on_export_selected_part)
        lay.addWidget(self._btn_exp_part)

        lay.addSpacing(4)
        b_dxf = QPushButton("Export R12 DXF (All Sheets)")
        b_dxf.setObjectName("PrimaryBtn")
        b_dxf.setIcon(svg_icon("download_export", "#ffffff", 15))
        b_dxf.clicked.connect(lambda: self.export_requested.emit("dxf"))
        lay.addWidget(b_dxf)

        sec_row = QHBoxLayout()
        sec_row.setSpacing(6)
        for fmt, lbl in (("svg", "SVG"), ("lbrn2", "LightBurn"), ("csv", "BOM CSV")):
            b = QPushButton(lbl)
            b.setObjectName("GhostBtn")
            b.clicked.connect(lambda checked=False, f=fmt: self.export_requested.emit(f))
            sec_row.addWidget(b, 1)
        lay.addLayout(sec_row)

        lay.addStretch(1)
        return w

    # ---------------- Public Sync API ----------------
    def refresh_materials(self) -> None:
        self._materials = self.storage.load_materials()
        self._mat_combo.blockSignals(True)
        self._mat_combo.clear()
        for m in self._materials:
            self._mat_combo.addItem(f"{m.name} ({m.thickness:g}mm)")
        self._mat_combo.addItem("Custom")
        self._mat_combo.blockSignals(False)

    def update_job_stats(self, n_parts: int, n_sheets: int, usage_pct: float, est_seconds: float, cut_m: float) -> None:
        mins, secs = divmod(int(est_seconds), 60)
        self._st_parts.setText(str(n_parts))
        self._st_sheets.setText(str(n_sheets))
        self._st_usage.setText(f"{usage_pct:.0f}%")
        self._st_time.setText(f"{mins}m {secs:02d}s · {cut_m:.1f}m")

    def load_generator(self, meta: GeneratorMeta, apply_defaults: bool = True, preferred_joinery: str | None = None) -> None:
        self._meta = meta
        self.params.generator = meta.id
        if apply_defaults:
            self.params.extra.clear()
            self.params.cols = 1
            self.params.rows = 1
            for k, v in meta.defaults.items():
                if hasattr(self.params, k):
                    setattr(self.params, k, v)
                else:
                    self.params.extra[k] = v
            if preferred_joinery and preferred_joinery in meta.supported_joinery:
                self.params.joinery = preferred_joinery  # type: ignore[assignment]
            elif self.params.joinery not in meta.supported_joinery:
                self.params.joinery = meta.supported_joinery[0]

        self.sync_from_params()

        while self._extra_lay.count():
            item = self._extra_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

        has_extra = len(meta.params) > 0
        self._extra_header.setVisible(has_extra)
        self._extra_box.setVisible(has_extra)
        self._div_wrap.setVisible(meta.supports_dividers)

        for spec in meta.params:
            val = self.params.extra.get(spec.key, spec.default)
            self.params.extra[spec.key] = val
            w = self._build_spec_widget(spec, val)
            self._extra_lay.addWidget(w)

        self._extra_lay.invalidate()
        self._extra_box.adjustSize()
        self._design_w.adjustSize()

    def sync_from_params(self) -> None:
        self._dim_mode_seg.set_current("inner" if self.params.inside_dims else "outer")
        self._w_ctrl.set_value(self.params.W)
        self._d_ctrl.set_value(self.params.D)
        self._h_ctrl.set_value(self.params.H)
        self._t_ctrl.set_value(self.params.t)
        self._k_ctrl.set_value(self.params.kerf)
        self._c_ctrl.set_value(self.params.clearance)
        self._f_ctrl.set_value(self.params.finger)
        self._f_ctrl_design.set_value(self.params.finger)
        self._sp_ctrl.set_value(self.params.cut_speed_mm_s)
        self._sw_ctrl.set_value(self.params.sheet_w)
        self._sh_ctrl.set_value(self.params.sheet_h)
        self._gap_ctrl.set_value(self.params.part_gap)
        self._cols_spin.blockSignals(True)
        self._rows_spin.blockSignals(True)
        self._cols_spin.setValue(self.params.cols)
        self._rows_spin.setValue(self.params.rows)
        self._cols_spin.blockSignals(False)
        self._rows_spin.blockSignals(False)
        self._div_ratio.set_value(self.params.divider_ratio * 100.0)
        self._rot_chk.setChecked(self.params.allow_rotate)
        self._lbl_chk.setChecked(self.params.engrave_labels)
        if self._meta is not None:
            self.joinery_picker.sync(self._meta.supported_joinery)
        self._fit_diagram.set_fit(self.params.t, self.params.kerf, self.params.clearance, self.params.finger)

    def update_parts_list(self, parts: list[Part], selected_id: str = "") -> None:
        self._parts_list.blockSignals(True)
        self._parts_list.clear()
        for pt in parts:
            it = QListWidgetItem(f"{pt.name}   ({pt.bbox.w:.1f} × {pt.bbox.h:.1f} mm)")
            it.setData(Qt.ItemDataRole.UserRole, pt.id)
            self._parts_list.addItem(it)
            if pt.id == selected_id:
                it.setSelected(True)
        self._parts_list.blockSignals(False)
        self._btn_exp_part.setEnabled(bool(selected_id))

    def set_selected_part(self, part_id: str) -> None:
        self._parts_list.blockSignals(True)
        for i in range(self._parts_list.count()):
            it = self._parts_list.item(i)
            it.setSelected(it.data(Qt.ItemDataRole.UserRole) == part_id)
        self._parts_list.blockSignals(False)
        self._btn_exp_part.setEnabled(bool(part_id))

    # ---------------- Internals ----------------
    def _fire_changed(self) -> None:
        self._fit_diagram.set_fit(self.params.t, self.params.kerf, self.params.clearance, self.params.finger)
        self.params_changed.emit()

    def _build_spec_widget(self, spec: ParamSpec, val: Any) -> QWidget:
        if spec.kind == "bool":
            chk = QCheckBox(spec.label)
            chk.setChecked(bool(val))
            if spec.tooltip:
                chk.setToolTip(spec.tooltip)
            chk.toggled.connect(lambda v, k=spec.key: self._set_extra(k, v))
            return chk
        if spec.kind == "choice":
            wrap = QWidget()
            lay = QHBoxLayout(wrap)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(8)
            lbl = QLabel(spec.label)
            lbl.setObjectName("ScrubRowLabel")
            lay.addWidget(lbl)
            cb = QComboBox()
            sel = 0
            for idx, (cv, cl) in enumerate(spec.choices):
                cb.addItem(cl, cv)
                if cv == val:
                    sel = idx
            cb.setCurrentIndex(sel)
            cb.currentIndexChanged.connect(lambda idx, box=cb, k=spec.key: self._set_extra(k, box.itemData(idx)))
            lay.addWidget(cb, 1)
            return wrap
        if spec.kind == "int":
            ctrl = ScrubSpinBox(spec.label, float(val), spec.min_val, spec.max_val, max(1.0, spec.step), 0, spec.unit, tooltip=spec.tooltip)
            ctrl.value_changed.connect(lambda v, k=spec.key: self._set_extra(k, int(round(v))))
            return ctrl
        dec = 2 if spec.step < 0.1 else (1 if spec.step < 1.0 else 0)
        ctrl = ScrubSpinBox(spec.label, float(val), spec.min_val, spec.max_val, spec.step, dec, spec.unit, tooltip=spec.tooltip)
        ctrl.value_changed.connect(lambda v, k=spec.key: self._set_extra(k, float(v)))
        return ctrl

    def _set_inside_dims(self, inside: bool) -> None:
        self._dim_mode_seg.set_current("inner" if inside else "outer")
        self._set_attr("inside_dims", inside)

    def _on_mat_selected(self, idx: int) -> None:
        if 0 <= idx < len(self._materials):
            m = self._materials[idx]
            self.params.t = m.thickness
            self.params.kerf = m.kerf
            self.params.clearance = m.clearance
            self.params.cut_speed_mm_s = m.cut_speed
            self._t_ctrl.set_value(m.thickness)
            self._k_ctrl.set_value(m.kerf)
            self._c_ctrl.set_value(m.clearance)
            self._sp_ctrl.set_value(m.cut_speed)
            self._emit_timer.start()

    def _save_current_material(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Material Profile", "Material name:", text=f"{self.params.t:g} mm Custom Material")
        if ok and name.strip():
            self.storage.save_material(MaterialProfile("", name.strip(), self.params.t, self.params.kerf, self.params.clearance, self.params.cut_speed_mm_s, False))
            self.refresh_materials()

    def _on_sheet_preset(self, idx: int) -> None:
        if 0 <= idx < len(SHEET_PRESETS):
            _, sw, sh = SHEET_PRESETS[idx]
            self.params.sheet_w = sw
            self.params.sheet_h = sh
            self._sw_ctrl.set_value(sw)
            self._sh_ctrl.set_value(sh)
            self._emit_timer.start()

    def _on_part_clicked(self, item: QListWidgetItem) -> None:
        pid = str(item.data(Qt.ItemDataRole.UserRole) or "")
        self._btn_exp_part.setEnabled(bool(pid))
        self.part_selected.emit(pid)

    def _on_export_selected_part(self) -> None:
        items = self._parts_list.selectedItems()
        if items:
            pid = str(items[0].data(Qt.ItemDataRole.UserRole) or "")
            if pid:
                self.export_part_requested.emit(pid)

    def _sync_finger(self, v: float) -> None:
        self._f_ctrl.set_value(v)
        self._f_ctrl_design.set_value(v)
        self._set_attr("finger", v)

    def _set_attr(self, key: str, value: Any) -> None:
        setattr(self.params, key, value)
        self._emit_timer.start()

    def _set_extra(self, key: str, value: Any) -> None:
        self.params.extra[key] = value
        self._emit_timer.start()
