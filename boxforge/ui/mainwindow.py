"""BoxForge V4 — Desktop Application Shell (Native MenuBar + Editorial Hub + Hero 3D Studio Editor)."""
from __future__ import annotations

import copy
import os
from dataclasses import asdict
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..app_storage import AppStorage
from ..engine import BoxParams, BoxResult, LayoutResult, export_layout, layout_parts
from ..engine.export import export_cut_list_csv, export_single_part
from ..generators import GENERATORS, GENERATOR_MAP
from .hub_view import HomeHubView
from .icons import svg_icon
from .inspector import ParameterInspector
from .viewport2d import Viewport2D
from .viewport3d import Viewport3D
from .widgets import SegmentedControl


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.storage = AppStorage()
        self.params = BoxParams(generator="vbox", joinery="vbox_scallop")
        self.result: BoxResult | None = None
        self.layout_res: LayoutResult | None = None
        self._sheet_idx = 0
        self._selected_part_id = ""
        self._project_path: str | None = None
        self._is_dirty = False
        self._view_mode = "3d"

        # Undo / Redo
        self._undo_stack: list[dict] = []
        self._redo_stack: list[dict] = []
        self._restoring_history = False

        self.resize(1440, 880)
        self._build_menubar()

        # Root stack: Screen 0 = Editorial 3D Home Hub, Screen 1 = Studio Editor
        self._stack = QStackedWidget()
        self._stack.setObjectName("Root")
        self.setCentralWidget(self._stack)

        # ---- Screen 0: Editorial 3D Home Hub ----
        self.hub = HomeHubView(self.storage)
        self.hub.open_generator.connect(self._open_from_hub)
        self.hub.open_project_file.connect(self._open_project_path)
        self.hub.open_preset.connect(self._open_preset_dict)
        self.hub.open_file_dialog.connect(self._open_project_dialog)
        self._stack.addWidget(self.hub)

        # ---- Screen 1: Studio Editor ----
        self._editor = self._build_editor_screen()
        self._stack.addWidget(self._editor)

        # Transient corner toast notification
        self._toast = QLabel(self)
        self._toast.setObjectName("ToastPill")
        self._toast.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.setInterval(2600)
        self._toast_timer.timeout.connect(self._toast.hide)

        self.hub.materials_changed.connect(self.inspector.refresh_materials)

        # Initialize editor with VBox ready in background, launch into Home Hub
        self._load_box("vbox", preferred_joinery="vbox_scallop", reset_camera=True, switch_to_editor=False)
        self._set_view_mode("3d")
        self._stack.setCurrentIndex(0)
        self._update_window_title()

    def _show_toast(self, text: str) -> None:
        self._toast.setText(text)
        self._toast.adjustSize()
        self._toast.move(max(16, (self.width() - self._toast.width()) // 2), 84)
        self._toast.show()
        self._toast.raise_()
        self._toast_timer.start()

    # ------------------------------------------------------------------
    # Native Desktop Menu Bar
    # ------------------------------------------------------------------
    def _build_menubar(self) -> None:
        mb = self.menuBar()

        m_file = mb.addMenu("&File")
        self._add_action(m_file, "Box Library", "Ctrl+H", self.go_home)
        m_file.addSeparator()
        self._add_action(m_file, "Open Project…", "Ctrl+O", self._open_project_dialog)
        self._recent_menu = QMenu("Open Recent", self)
        m_file.addMenu(self._recent_menu)
        self._rebuild_recent_menu()
        m_file.addSeparator()
        self._add_action(m_file, "Save Project", "Ctrl+S", self._save_project)
        self._add_action(m_file, "Save Project As…", "Ctrl+Shift+S", self._save_project_as)
        self._add_action(m_file, "Save as User Preset…", "", self._save_user_preset)
        m_file.addSeparator()
        self._add_action(m_file, "Exit", "Alt+F4", self.close)

        m_edit = mb.addMenu("&Edit")
        self._act_undo = self._add_action(m_edit, "Undo", "Ctrl+Z", self._undo)
        self._act_redo = self._add_action(m_edit, "Redo", "Ctrl+Y", self._redo)
        m_edit.addSeparator()
        self._add_action(m_edit, "Reset Box to Defaults", "", self._reset_defaults)
        self._add_action(m_edit, "Auto-Nest Parts on Sheet", "", lambda: self._rebuild(record_history=False))

        m_view = mb.addMenu("&View")
        self._add_action(m_view, "3D Studio View", "1", lambda: self._set_view_mode("3d"))
        self._add_action(m_view, "2D Cut Sheet", "2", lambda: self._set_view_mode("2d"))
        self._add_action(m_view, "Split View (3D + Sheet)", "3", lambda: self._set_view_mode("split"))
        m_view.addSeparator()
        self._add_action(m_view, "Fit 2D Sheet", "F", lambda: self.view2d.fit_sheet())
        self._add_action(m_view, "Isometric 3D Camera", "", lambda: self.view3d.set_camera("iso", animate=True))
        self._add_action(m_view, "Front 3D Camera", "", lambda: self.view3d.set_camera("front", animate=True))
        self._add_action(m_view, "Top 3D Camera", "", lambda: self.view3d.set_camera("top", animate=True))

        m_join = mb.addMenu("&Joinery")
        self._add_action(m_join, "Classic Finger Joints", "", lambda: self._set_joinery("finger"))
        self._add_action(m_join, "VBox Wavy Outer Ears", "", lambda: self._set_joinery("vbox_scallop"))
        self._add_action(m_join, "VBox Clean Straight Ears", "", lambda: self._set_joinery("vbox_ledge"))
        self._add_action(m_join, "T-Slot Captive-Nut Bolts", "", lambda: self._set_joinery("tslot"))

        m_exp = mb.addMenu("E&xport")
        self._add_action(m_exp, "Export R12 DXF…", "Ctrl+E", lambda: self._export("dxf"))
        self._add_action(m_exp, "Export SVG (mm)…", "", lambda: self._export("svg"))
        self._add_action(m_exp, "Export LightBurn (.lbrn2)…", "", lambda: self._export("lbrn2"))
        m_exp.addSeparator()
        self._add_action(m_exp, "Export Cut List / BOM (.csv)…", "", lambda: self._export("csv"))

        m_help = mb.addMenu("&Help")
        self._add_action(m_help, "About BoxForge Studio", "", self._show_about)

    def _add_action(self, menu: QMenu, text: str, shortcut: str, slot) -> QAction:
        act = QAction(text, self)
        if shortcut:
            act.setShortcut(QKeySequence(shortcut))
        act.triggered.connect(slot)
        menu.addAction(act)
        return act

    def _rebuild_recent_menu(self) -> None:
        self._recent_menu.clear()
        recents = self.storage.load_recent()
        if not recents:
            a = QAction("(No recent projects)", self)
            a.setEnabled(False)
            self._recent_menu.addAction(a)
            return
        for rp in recents:
            act = QAction(f"{rp.name}  ({rp.generator})", self)
            act.triggered.connect(lambda checked=False, pth=rp.path: self._open_project_path(pth))
            self._recent_menu.addAction(act)

    # ------------------------------------------------------------------
    # Studio Editor Screen
    # ------------------------------------------------------------------
    def _build_editor_screen(self) -> QWidget:
        screen = QWidget()
        main_v = QVBoxLayout(screen)
        main_v.setContentsMargins(0, 0, 0, 0)
        main_v.setSpacing(0)

        # Clean 48px Hierarchical Top Bar
        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(48)
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(12, 6, 12, 6)
        tb.setSpacing(8)

        btn_home = QPushButton("Library")
        btn_home.setObjectName("GhostBtn")
        btn_home.setIcon(svg_icon("arrow_left", "#c7cdd8", 15))
        btn_home.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_home.setToolTip("Return to Box Library (Ctrl+H)")
        btn_home.clicked.connect(self.go_home)
        tb.addWidget(btn_home)

        self._box_combo = QComboBox()
        self._box_combo.setFixedWidth(205)
        for gen in GENERATORS:
            self._box_combo.addItem(gen.name, gen.id)
        self._box_combo.currentIndexChanged.connect(self._on_box_combo_changed)
        tb.addWidget(self._box_combo)

        self._dim_badge = QLabel("—")
        self._dim_badge.setObjectName("DimBadge")
        self._dim_badge.setToolTip("Outer assembled box dimensions")
        tb.addWidget(self._dim_badge)

        tb.addStretch(1)

        # Centered View Mode Segmented Switcher
        self._view_seg = SegmentedControl(
            [
                ("3d", "3D", "cube_3d"),
                ("2d", "Cut Sheet", "sheet_2d"),
                ("split", "Split", "split_columns"),
            ],
            initial="3d",
            height=32,
        )
        self._view_seg.changed.connect(self._set_view_mode)
        tb.addWidget(self._view_seg)

        tb.addStretch(1)

        # Undo / Redo Vector Icon Buttons
        self._btn_undo = QPushButton()
        self._btn_undo.setObjectName("GhostBtn")
        self._btn_undo.setFixedSize(32, 30)
        self._btn_undo.setIcon(svg_icon("undo", "#d7dce6", 15))
        self._btn_undo.setToolTip("Undo (Ctrl+Z)")
        self._btn_undo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_undo.clicked.connect(self._undo)
        tb.addWidget(self._btn_undo)

        self._btn_redo = QPushButton()
        self._btn_redo.setObjectName("GhostBtn")
        self._btn_redo.setFixedSize(32, 30)
        self._btn_redo.setIcon(svg_icon("redo", "#d7dce6", 15))
        self._btn_redo.setToolTip("Redo (Ctrl+Y)")
        self._btn_redo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_redo.clicked.connect(self._redo)
        tb.addWidget(self._btn_redo)

        btn_save = QPushButton("Save")
        btn_save.setObjectName("GhostBtn")
        btn_save.setIcon(svg_icon("save", "#d7dce6", 14))
        btn_save.setToolTip("Save project (Ctrl+S)")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.clicked.connect(self._save_project)
        tb.addWidget(btn_save)

        btn_export = QPushButton("Export")
        btn_export.setObjectName("PrimaryBtn")
        btn_export.setIcon(svg_icon("download_export", "#ffffff", 14))
        btn_export.setCursor(Qt.CursorShape.PointingHandCursor)
        exp_menu = QMenu(btn_export)
        exp_menu.addAction("R12 DXF (All Sheets)…", lambda: self._export("dxf"))
        exp_menu.addAction("SVG (mm)…", lambda: self._export("svg"))
        exp_menu.addAction("LightBurn (.lbrn2)…", lambda: self._export("lbrn2"))
        exp_menu.addSeparator()
        exp_menu.addAction("Cut List / BOM (.csv)…", lambda: self._export("csv"))
        btn_export.setMenu(exp_menu)
        tb.addWidget(btn_export)

        main_v.addWidget(topbar)

        # Center Stage + Right Scrubbable Inspector
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self.view3d = Viewport3D()
        self.view2d = Viewport2D()
        self._splitter.addWidget(self.view3d)
        self._splitter.addWidget(self.view2d)
        self._splitter.setSizes([620, 480])
        body.addWidget(self._splitter, 1)

        self.inspector = ParameterInspector(self.params, self.storage)
        self.inspector.params_changed.connect(lambda: self._rebuild(record_history=True, mark_dirty=True))
        self.inspector.part_selected.connect(self._on_part_selected)
        self.inspector.export_requested.connect(self._export)
        self.inspector.export_part_requested.connect(self._export_single_part)
        body.addWidget(self.inspector)

        main_v.addLayout(body, 1)

        # Wire 2D <-> 3D selection & live 3D drag-resize
        self.view2d.part_hovered.connect(self.view3d.set_highlight)
        self.view2d.part_selected.connect(self._on_part_selected)
        self.view2d.sheet_selected.connect(self._select_sheet)
        self.view2d.re_nest_requested.connect(lambda: self._rebuild(reset_view=True, record_history=False))
        self.view3d.part_selected.connect(self._on_part_selected)
        self.view3d.dim_changed.connect(self._on_3d_dim_drag)
        self.view3d.dim_drag_finished.connect(self._push_history)

        return screen

    # ------------------------------------------------------------------
    # Navigation & Box Loading
    # ------------------------------------------------------------------
    def go_home(self) -> None:
        self._stack.setCurrentIndex(0)
        self._update_window_title()

    def _open_from_hub(self, gen_id: str, joinery: str) -> None:
        self._project_path = None
        self._is_dirty = False
        self._load_box(gen_id, preferred_joinery=joinery, reset_camera=True, switch_to_editor=True)

    def _on_box_combo_changed(self, idx: int) -> None:
        gid = self._box_combo.itemData(idx)
        if gid and gid != self.params.generator:
            self._load_box(gid, preferred_joinery=self.params.joinery, reset_camera=True, switch_to_editor=True)

    def _load_box(self, gen_id: str, preferred_joinery: str | None = None, reset_camera: bool = True, switch_to_editor: bool = True) -> None:
        meta = GENERATOR_MAP.get(gen_id)
        if not meta:
            return
        self._box_combo.blockSignals(True)
        for i in range(self._box_combo.count()):
            if self._box_combo.itemData(i) == gen_id:
                self._box_combo.setCurrentIndex(i)
                break
        self._box_combo.blockSignals(False)

        self.inspector.load_generator(meta, apply_defaults=True, preferred_joinery=preferred_joinery)
        self._sheet_idx = 0
        self._selected_part_id = ""
        self.view3d.set_explode(0.0)
        self._rebuild(reset_view=True, reset_camera=reset_camera, record_history=True, mark_dirty=False)
        if switch_to_editor:
            self._stack.setCurrentIndex(1)
        self._update_window_title()

    def _set_joinery(self, style: str) -> None:
        meta = GENERATOR_MAP.get(self.params.generator)
        if not meta or style not in meta.supported_joinery:
            QMessageBox.information(self, "Joinery Not Supported", f"{meta.name if meta else 'This box'} uses specialized geometry and does not support '{style}'.")
            return
        self.params.joinery = style  # type: ignore[assignment]
        self.inspector.sync_from_params()
        self._rebuild(record_history=True, mark_dirty=True)

    def _set_view_mode(self, mode: str) -> None:
        self._view_mode = mode
        self._view_seg.set_current(mode)
        self.view3d.setVisible(mode in ("3d", "split"))
        self.view2d.setVisible(mode in ("2d", "split"))
        if mode in ("2d", "split"):
            self.view2d.fit_sheet()

    def _on_part_selected(self, part_id: str) -> None:
        self._selected_part_id = part_id
        self.view2d.set_selected(part_id)
        self.view3d.set_selected(part_id)
        self.inspector.set_selected_part(part_id)

    def _on_3d_dim_drag(self, axis: str, new_val: float) -> None:
        setattr(self.params, axis, float(new_val))
        self.inspector.sync_from_params()
        self._rebuild(reset_view=False, reset_camera=False, record_history=False, mark_dirty=True)

    def _reset_defaults(self) -> None:
        self._load_box(self.params.generator, reset_camera=True, switch_to_editor=True)

    # ------------------------------------------------------------------
    # Geometry Rebuild & HUD Sync
    # ------------------------------------------------------------------
    def _rebuild(self, reset_view: bool = False, reset_camera: bool = False, record_history: bool = False, mark_dirty: bool = False) -> None:
        meta = GENERATOR_MAP[self.params.generator]
        self.result = meta.builder(self.params)
        self.layout_res = layout_parts(
            self.result.parts,
            self.params.sheet_w,
            self.params.sheet_h,
            self.params.part_gap,
            allow_rotate=self.params.allow_rotate,
            cut_speed_mm_s=self.params.cut_speed_mm_s,
        )

        n_sheets = len(self.layout_res.sheets)
        self._sheet_idx = min(self._sheet_idx, max(0, n_sheets - 1))
        active_sheet = self.layout_res.sheets[self._sheet_idx] if n_sheets else None

        self.view2d.set_sheets_meta(n_sheets, self._sheet_idx)
        self.view2d.set_sheet(active_sheet, show_labels=self.params.engrave_labels, reset_view=reset_view)
        self.view3d.set_parts(
            self.result.parts,
            self.params.t,
            param_dims=(self.params.W, self.params.D, self.params.H),
            reset_camera=reset_camera,
        )
        self.inspector.update_parts_list(self.result.parts, self._selected_part_id)

        inf = self.result.info
        self._dim_badge.setText(f"{inf.outer_w:.0f} × {inf.outer_d:.0f} × {inf.outer_h:.0f} mm")

        usage = (self.layout_res.used_area / max(1.0, self.layout_res.sheet_area)) * 100.0
        self.inspector.update_job_stats(
            len(self.result.parts),
            n_sheets,
            usage,
            self.layout_res.est_seconds,
            self.layout_res.cut_length / 1000.0,
        )

        if mark_dirty:
            self._is_dirty = True
            self._update_window_title()
        if record_history:
            self._push_history()

    def _select_sheet(self, idx: int) -> None:
        self._sheet_idx = idx
        if self.layout_res and 0 <= idx < len(self.layout_res.sheets):
            self.view2d.set_sheets_meta(len(self.layout_res.sheets), idx)
            self.view2d.set_sheet(self.layout_res.sheets[idx], show_labels=self.params.engrave_labels, reset_view=True)

    # ------------------------------------------------------------------
    # Undo / Redo
    # ------------------------------------------------------------------
    def _push_history(self) -> None:
        if self._restoring_history:
            return
        snap = copy.deepcopy(asdict(self.params))
        if self._undo_stack and self._undo_stack[-1] == snap:
            return
        self._undo_stack.append(snap)
        if len(self._undo_stack) > 60:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self._sync_history_ui()

    def _sync_history_ui(self) -> None:
        can_u = len(self._undo_stack) > 1
        can_r = len(self._redo_stack) > 0
        self._btn_undo.setEnabled(can_u)
        self._btn_redo.setEnabled(can_r)
        self._act_undo.setEnabled(can_u)
        self._act_redo.setEnabled(can_r)

    def _apply_snapshot(self, snap: dict) -> None:
        self._restoring_history = True
        gen_id = snap.get("generator", "vbox")
        for k, v in snap.items():
            if hasattr(self.params, k):
                setattr(self.params, k, copy.deepcopy(v))
        self._box_combo.blockSignals(True)
        for i in range(self._box_combo.count()):
            if self._box_combo.itemData(i) == gen_id:
                self._box_combo.setCurrentIndex(i)
                break
        self._box_combo.blockSignals(False)
        self.inspector.load_generator(GENERATOR_MAP[gen_id], apply_defaults=False)
        self._rebuild(reset_view=False, reset_camera=False, record_history=False, mark_dirty=True)
        self._restoring_history = False
        self._sync_history_ui()

    def _undo(self) -> None:
        if len(self._undo_stack) <= 1:
            return
        self._redo_stack.append(self._undo_stack.pop())
        self._apply_snapshot(self._undo_stack[-1])

    def _redo(self) -> None:
        if not self._redo_stack:
            return
        nxt = self._redo_stack.pop()
        self._undo_stack.append(nxt)
        self._apply_snapshot(nxt)

    # ------------------------------------------------------------------
    # Project File Save / Open / Presets / Exports
    # ------------------------------------------------------------------
    def _update_window_title(self) -> None:
        if self._stack.currentIndex() == 0:
            self.setWindowTitle(f"BoxForge Studio — Box Library ({len(GENERATORS)} Styles)")
            return
        name = Path(self._project_path).name if self._project_path else GENERATOR_MAP[self.params.generator].name
        star = " *" if self._is_dirty else ""
        self.setWindowTitle(f"{name}{star} — BoxForge Studio")

    def _collect_manual_placements(self) -> dict[str, dict]:
        out: dict[str, dict] = {}
        if not self.layout_res:
            return out
        for sh in self.layout_res.sheets:
            for pl in sh.placements:
                out[pl.part.id] = {"sheet": sh.index, "x": pl.x, "y": pl.y, "w": pl.w, "h": pl.h, "rotated": pl.rotated}
        return out

    def _save_project(self) -> bool:
        if not self._project_path:
            return self._save_project_as()
        self.storage.save_project_file(self._project_path, self.params, self._collect_manual_placements())
        self.storage.add_recent(self._project_path, Path(self._project_path).stem, self.params.generator, self.params.joinery)
        self._rebuild_recent_menu()
        self._is_dirty = False
        self._update_window_title()
        self._show_toast(f"Saved {Path(self._project_path).name}")
        return True

    def _save_project_as(self) -> bool:
        default = f"{self.params.generator}-{int(self.params.W)}x{int(self.params.D)}x{int(self.params.H)}.boxforge"
        path, _ = QFileDialog.getSaveFileName(self, "Save BoxForge Project", default, "BoxForge Project (*.boxforge);;JSON (*.json)")
        if not path:
            return False
        self._project_path = path
        return self._save_project()

    def _open_project_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open BoxForge Project", "", "BoxForge Project (*.boxforge *.boxforge.json *.json)")
        if path:
            self._open_project_path(path)

    def _open_project_path(self, path: str) -> None:
        try:
            p_dict, manual = self.storage.load_project_file(path)
            gen_id = p_dict.get("generator", "vbox")
            if gen_id not in GENERATOR_MAP:
                raise ValueError(f"Unknown box generator: {gen_id}")
            self._project_path = path
            self._apply_snapshot(p_dict)
            if manual and self.layout_res:
                for sh in self.layout_res.sheets:
                    for pl in sh.placements:
                        if pl.part.id in manual:
                            m = manual[pl.part.id]
                            pl.x, pl.y = float(m["x"]), float(m["y"])
                            pl.w, pl.h = float(m["w"]), float(m["h"])
                            pl.rotated = bool(m["rotated"])
                self.view2d.set_sheet(self.layout_res.sheets[self._sheet_idx], show_labels=self.params.engrave_labels, reset_view=True)
            self._is_dirty = False
            self._push_history()
            self.storage.add_recent(path, Path(path).stem, self.params.generator, self.params.joinery)
            self._rebuild_recent_menu()
            self._stack.setCurrentIndex(1)
            self._update_window_title()
        except Exception as ex:
            QMessageBox.warning(self, "Open Failed", f"Could not open project:\n{ex}")

    def _open_preset_dict(self, data: dict) -> None:
        self._project_path = None
        self._apply_snapshot(data)
        self._is_dirty = False
        self._push_history()
        self._stack.setCurrentIndex(1)
        self._update_window_title()

    def _save_user_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "Save as User Preset", "Preset name:", text=f"{GENERATOR_MAP[self.params.generator].name} ({int(self.params.W)}×{int(self.params.D)})")
        if ok and name.strip():
            self.storage.save_preset(name.strip(), self.params)
            self._show_toast(f"Saved preset '{name.strip()}'")

    def _export(self, fmt: str) -> None:
        if not self.layout_res or not self.result:
            return
        filters = {
            "dxf": "AutoCAD R12 DXF (*.dxf)",
            "svg": "Scalable Vector Graphics (*.svg)",
            "lbrn2": "LightBurn Project (*.lbrn2)",
            "csv": "Bill of Materials CSV (*.csv)",
        }
        default = f"{self.params.generator}-{int(self.params.W)}x{int(self.params.D)}x{int(self.params.H)}.{fmt}"
        path, _ = QFileDialog.getSaveFileName(self, f"Export {fmt.upper()}", default, filters[fmt])
        if not path:
            return
        if fmt == "csv":
            export_cut_list_csv(self.result, self.layout_res, path)
            self._show_toast(f"Exported {os.path.basename(path)}")
            return
        written = export_layout(self.layout_res, path, fmt=fmt, labels=self.params.engrave_labels, sheet_index=None)
        if len(written) == 1:
            self._show_toast(f"Exported {os.path.basename(written[0])}")
        else:
            QMessageBox.information(self, "Export Complete", f"Saved {len(written)} sheets:\n" + "\n".join(os.path.basename(w) for w in written))

    def _export_single_part(self, part_id: str) -> None:
        if not self.result:
            return
        part = next((pt for pt in self.result.parts if pt.id == part_id), None)
        if not part:
            return
        path, _ = QFileDialog.getSaveFileName(self, f"Export {part.name}", f"{part.id}.dxf", "AutoCAD R12 DXF (*.dxf);;SVG (*.svg);;LightBurn (*.lbrn2)")
        if not path:
            return
        ext = Path(path).suffix.lstrip(".").lower() or "dxf"
        export_single_part(part, path, fmt=ext, labels=self.params.engrave_labels)
        self._show_toast(f"Exported {part.name}")

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "About BoxForge Studio",
            f"<b>BoxForge Studio v4.0</b><br><br>"
            f"Native desktop parametric laser box CAD studio with {len(GENERATORS)} generators, "
            f"universal VBox outer-connector joinery, hardware-accelerated 3D preview, and direct DXF / SVG / LightBurn export.",
        )

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._is_dirty and self._stack.currentIndex() == 1:
            ans = QMessageBox.question(
                self, "Unsaved Changes", "Save changes to your current box project before exiting?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if ans == QMessageBox.StandardButton.Save and not self._save_project():
                event.ignore()
                return
        event.accept()
