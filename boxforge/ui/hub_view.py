"""BoxForge V4 — Editorial 3D Home Hub (Hero VBox Banner, Grouped Fluid 3D Grid, Presets & Materials)."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..app_storage import AppStorage, MaterialProfile
from ..engine.types import BoxParams, GeneratorMeta, JoineryStyle
from ..generators import CATEGORIES, GENERATORS, GENERATOR_MAP
from .icons import svg_icon, svg_pixmap
from .render3d import render_thumbnail


class _BoxCard(QFrame):
    """Fluid clickable 3D shaded preview card for one box generator."""

    clicked = Signal(str)

    def __init__(self, meta: GeneratorMeta, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.meta = meta
        self.setObjectName("Card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(210)
        self.setFixedHeight(232)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 10)
        lay.setSpacing(7)

        self.thumb = QLabel()
        self.thumb.setFixedHeight(148)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setStyleSheet("background-color: #1c1f26; border-radius: 7px; color: #6c7382;")
        self.thumb.setText("Rendering 3D…")
        lay.addWidget(self.thumb)

        title = QLabel(meta.name)
        title.setStyleSheet("font-weight: 600; font-size: 13px; color: #f3f4f6; background: transparent;")
        lay.addWidget(title)

        sub = QLabel(meta.tagline)
        sub.setStyleSheet("font-size: 11.5px; color: #88909e; background: transparent;")
        sub.setWordWrap(True)
        sub.setMaximumHeight(34)
        lay.addWidget(sub)

    def set_pixmap(self, pm: QPixmap) -> None:
        self.thumb.setPixmap(pm)
        self.thumb.setScaledContents(False)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.meta.id)


class HomeHubView(QWidget):
    """Editorial Home Hub showing Featured VBox Hero, grouped 3D box sections, Recent, Presets & Materials."""

    open_generator = Signal(str, str)     # (generator_id, preferred_joinery)
    open_project_file = Signal(str)       # file path
    open_preset = Signal(dict)            # BoxParams dict
    open_file_dialog = Signal()
    materials_changed = Signal()

    def __init__(self, storage: AppStorage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.storage = storage
        self._active_category = "All"
        self._last_cols = 0
        self._thumb_mem: dict[tuple[str, str], QPixmap] = {}
        self._render_queue: list[tuple[GeneratorMeta, JoineryStyle]] = []
        self._render_timer = QTimer(self)
        self._render_timer.setInterval(12)
        self._render_timer.timeout.connect(self._process_thumb_batch)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Left Navigation Rail ----
        rail = QFrame()
        rail.setObjectName("NavRail")
        rail.setFixedWidth(216)
        rl = QVBoxLayout(rail)
        rl.setContentsMargins(12, 16, 12, 16)
        rl.setSpacing(4)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(9)
        badge = QLabel()
        badge.setFixedSize(30, 30)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet("background: #e5484d; border-radius: 7px;")
        badge.setPixmap(svg_pixmap("brand_mark", "#ffffff", 18, stroke_width=2.0))
        brand_row.addWidget(badge)
        bcol = QVBoxLayout()
        bcol.setSpacing(0)
        bt = QLabel("BoxForge")
        bt.setObjectName("BrandTitle")
        bs = QLabel("Laser Box Studio")
        bs.setObjectName("Muted")
        bcol.addWidget(bt)
        bcol.addWidget(bs)
        brand_row.addLayout(bcol, 1)
        rl.addLayout(brand_row)
        rl.addSpacing(14)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        def add_nav(label: str, callback, icon_name: str | None = None, checked: bool = False) -> QPushButton:
            b = QPushButton(label)
            b.setObjectName("NavBtn")
            b.setCheckable(True)
            b.setChecked(checked)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            if icon_name:
                b.setIcon(svg_icon(icon_name, "#9aa2b0", 15))
            b.clicked.connect(callback)
            self._nav_group.addButton(b)
            rl.addWidget(b)
            return b

        self._nav_all = add_nav(f"All boxes ({len(GENERATORS)})", lambda: self._show_catalog("All"), "grid_library", checked=True)
        add_nav("Recent projects", self._show_recent, "clock_recent")
        add_nav("Saved presets", self._show_presets, "bookmark_preset")
        add_nav("Material library", self._show_materials, "layers_material")

        rl.addSpacing(14)
        cat_hdr = QLabel("Categories")
        cat_hdr.setObjectName("Muted")
        cat_hdr.setStyleSheet("padding-left: 10px; font-weight: 600;")
        rl.addWidget(cat_hdr)

        for cat in CATEGORIES:
            if cat == "All":
                continue
            cnt = sum(1 for g in GENERATORS if g.category == cat)
            add_nav(f"{cat.replace('&', '&&')} ({cnt})", lambda checked=False, c=cat: self._show_catalog(c))

        rl.addStretch(1)
        root.addWidget(rail)

        # ---- Right Main Hub Stack ----
        self._pages = QStackedWidget()
        root.addWidget(self._pages, 1)

        # Page 0: Editorial 3D Box Catalog
        self._cat_page = self._build_catalog_page()
        self._pages.addWidget(self._cat_page)

        # Page 1: Recent Projects
        self._recent_page = QWidget()
        self._recent_lay = QVBoxLayout(self._recent_page)
        self._recent_lay.setContentsMargins(28, 22, 28, 24)
        self._recent_lay.setSpacing(12)
        self._pages.addWidget(self._recent_page)

        # Page 2: Saved Presets
        self._presets_page = QWidget()
        self._presets_lay = QVBoxLayout(self._presets_page)
        self._presets_lay.setContentsMargins(28, 22, 28, 24)
        self._presets_lay.setSpacing(12)
        self._pages.addWidget(self._presets_page)

        # Page 3: Material Library
        self._materials_page = QWidget()
        self._materials_lay = QVBoxLayout(self._materials_page)
        self._materials_lay.setContentsMargins(28, 22, 28, 24)
        self._materials_lay.setSpacing(12)
        self._pages.addWidget(self._materials_page)

        self._queue_thumbnails()

    def _default_joinery_for(self, meta: GeneratorMeta) -> JoineryStyle:
        if meta.id == "vbox" and "vbox_scallop" in meta.supported_joinery:
            return "vbox_scallop"
        return meta.supported_joinery[0]

    def _build_catalog_page(self) -> QWidget:
        page = QWidget()
        vl = QVBoxLayout(page)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(0)

        # Clean Hub Header Bar
        hdr = QFrame()
        hdr.setObjectName("HubHeader")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(28, 14, 28, 14)
        hl.setSpacing(14)

        self._cat_title = QLabel("Box library")
        self._cat_title.setObjectName("PageTitle")
        hl.addWidget(self._cat_title)
        hl.addSpacing(6)

        self._search = QLineEdit()
        self._search.setPlaceholderText(f"Search {len(GENERATORS)} box styles (vbox, drawer, hex, lid, dice)…")
        self._search.setClearButtonEnabled(True)
        self._search.addAction(svg_icon("search", "#7d8696", 14), QLineEdit.ActionPosition.LeadingPosition)
        self._search.setFixedWidth(340)
        self._search.textChanged.connect(lambda: self._relayout_catalog(force=True))
        hl.addWidget(self._search)

        hl.addStretch(1)

        btn_open = QPushButton("Open Project…")
        btn_open.setObjectName("GhostBtn")
        btn_open.setIcon(svg_icon("folder_open", "#cfd4de", 15))
        btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_open.clicked.connect(self.open_file_dialog.emit)
        hl.addWidget(btn_open)

        vl.addWidget(hdr)

        # Scrollable Editorial Catalog Container
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._catalog_host = QWidget()
        self._catalog_host.setStyleSheet("background: transparent;")
        self._catalog_v = QVBoxLayout(self._catalog_host)
        self._catalog_v.setContentsMargins(28, 20, 28, 28)
        self._catalog_v.setSpacing(18)

        # Featured Signature VBox Hero Banner
        self._hero = self._build_hero_banner()
        self._catalog_v.addWidget(self._hero)

        # Dynamic Section Container
        self._sections_wrap = QWidget()
        self._sections_wrap.setStyleSheet("background: transparent;")
        self._sections_v = QVBoxLayout(self._sections_wrap)
        self._sections_v.setContentsMargins(0, 0, 0, 0)
        self._sections_v.setSpacing(22)
        self._catalog_v.addWidget(self._sections_wrap)
        self._catalog_v.addStretch(1)

        self._hidden_pool = QWidget(self)
        self._hidden_pool.hide()

        # Persistent card pool (cards stay parented to _hidden_pool when not in a grid — NEVER setParent(None)!)
        self._cards: dict[str, _BoxCard] = {}
        for gen in GENERATORS:
            card = _BoxCard(gen, self._hidden_pool)
            card.clicked.connect(self._on_card_clicked)
            self._cards[gen.id] = card

        self._scroll.setWidget(self._catalog_host)
        vl.addWidget(self._scroll, 1)
        self._relayout_catalog(force=True)
        return page

    def _build_hero_banner(self) -> QFrame:
        hero = QFrame()
        hero.setObjectName("HeroBanner")
        hero.setFixedHeight(158)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(18, 14, 22, 14)
        hl.setSpacing(20)

        self._hero_thumb = QLabel()
        self._hero_thumb.setFixedSize(268, 130)
        self._hero_thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hero_thumb.setStyleSheet("background-color: #191c22; border-radius: 8px; color: #6c7382;")
        self._hero_thumb.setText("Rendering VBox…")
        hl.addWidget(self._hero_thumb)

        col = QVBoxLayout()
        col.setSpacing(6)
        col.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        eyebrow = QLabel("Signature Architecture")
        eyebrow.setStyleSheet("color: #60a5fa; font-size: 11.5px; font-weight: 600; background: transparent;")
        col.addWidget(eyebrow)

        htitle = QLabel("Signature VBox — Glue-Free Stepped Interlock")
        htitle.setStyleSheet("font-size: 17px; font-weight: 600; color: #f7f8fa; background: transparent;")
        col.addWidget(htitle)

        hdesc = QLabel(
            "Protruding outer corner ears, aligned wavy base & rim ledges, stepped-ear cap lid, "
            "and micro-serrated crush ribs for tight press-fit assembly."
        )
        hdesc.setWordWrap(True)
        hdesc.setStyleSheet("color: #9ba3b2; font-size: 12px; background: transparent;")
        col.addWidget(hdesc)
        hl.addLayout(col, 1)

        btn_vbox = QPushButton("Open VBox Studio")
        btn_vbox.setObjectName("HeroBtn")
        btn_vbox.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_vbox.clicked.connect(lambda: self.open_generator.emit("vbox", "vbox_scallop"))
        hl.addWidget(btn_vbox, 0, Qt.AlignmentFlag.AlignVCenter)
        return hero

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._relayout_catalog(force=False)

    def _on_card_clicked(self, gen_id: str) -> None:
        meta = GENERATOR_MAP[gen_id]
        self.open_generator.emit(gen_id, self._default_joinery_for(meta))

    def _show_catalog(self, category: str) -> None:
        self._active_category = category
        self._cat_title.setText("Box library" if category == "All" else category)
        self._pages.setCurrentIndex(0)
        self._relayout_catalog(force=True)

    def _relayout_catalog(self, force: bool = False) -> None:
        avail_w = max(480, self.width() - 216 - 56)
        cols = max(2, min(5, avail_w // 238))
        if not force and cols == self._last_cols:
            return
        self._last_cols = cols

        q = self._search.text().strip().lower()
        show_hero = (self._active_category == "All" and not q)
        self._hero.setVisible(show_hero)

        # Park cards in hidden pool safely before rebuilding section containers (never setParent(None))
        for card in self._cards.values():
            card.hide()
            card.setParent(self._hidden_pool)
        while self._sections_v.count():
            it = self._sections_v.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

        def make_grid_section(title: str | None, metas: list[GeneratorMeta]) -> None:
            if not metas:
                return
            sec = QWidget()
            sec.setStyleSheet("background: transparent;")
            sl = QVBoxLayout(sec)
            sl.setContentsMargins(0, 0, 0, 0)
            sl.setSpacing(10)
            if title:
                hdr = QLabel(title)
                hdr.setObjectName("CatSectionTitle")
                sl.addWidget(hdr)
            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(14)
            for c in range(cols):
                grid.setColumnStretch(c, 1)
            for idx, m in enumerate(metas):
                card = self._cards[m.id]
                card.setVisible(True)
                grid.addWidget(card, idx // cols, idx % cols)
            sl.addLayout(grid)
            self._sections_v.addWidget(sec)

        def matches(g: GeneratorMeta) -> bool:
            cat_ok = self._active_category == "All" or g.category == self._active_category
            txt_ok = not q or (q in g.name.lower() or q in g.tagline.lower() or q in g.description.lower() or q in g.category.lower())
            return cat_ok and txt_ok

        if show_hero:
            # Group by category when viewing full library
            for cat in CATEGORIES:
                if cat == "All":
                    continue
                items = [g for g in GENERATORS if g.category == cat and matches(g)]
                make_grid_section(cat, items)
        else:
            items = [g for g in GENERATORS if matches(g)]
            make_grid_section(None, items)

    def _queue_thumbnails(self) -> None:
        self._render_queue.clear()
        for meta in GENERATORS:
            eff_join = self._default_joinery_for(meta)
            key = (meta.id, eff_join)
            if key in self._thumb_mem:
                self._apply_thumb(meta.id, self._thumb_mem[key])
                continue
            cpath = self.storage.thumb_cache_path(meta.id, eff_join)
            if cpath.exists():
                pm = QPixmap(str(cpath))
                if not pm.isNull():
                    self._thumb_mem[key] = pm
                    self._apply_thumb(meta.id, pm)
                    continue
            self._render_queue.append((meta, eff_join))
        if self._render_queue and not self._render_timer.isActive():
            self._render_timer.start()

    def _apply_thumb(self, gen_id: str, pm: QPixmap) -> None:
        if gen_id in self._cards:
            self._cards[gen_id].set_pixmap(pm.scaled(260, 148, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        if gen_id == "vbox":
            self._hero_thumb.setPixmap(pm.scaled(268, 130, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def _process_thumb_batch(self) -> None:
        for _ in range(2):
            if not self._render_queue:
                self._render_timer.stop()
                return
            meta, eff_join = self._render_queue.pop(0)
            p = BoxParams(generator=meta.id, joinery=eff_join)
            for k, v in meta.defaults.items():
                if k == "joinery":
                    continue
                if hasattr(p, k):
                    setattr(p, k, v)
                else:
                    p.extra[k] = v
            res = meta.builder(p)
            img = render_thumbnail(res.parts, p.t, w=280, h=164)
            cpath = self.storage.thumb_cache_path(meta.id, eff_join)
            img.save(str(cpath), "PNG")
            pm = QPixmap.fromImage(img)
            self._thumb_mem[(meta.id, eff_join)] = pm
            self._apply_thumb(meta.id, pm)

    # ---- Recent Projects Page ----
    def _clear_layout(self, lay: QVBoxLayout) -> None:
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

    def _show_recent(self) -> None:
        self._clear_layout(self._recent_lay)
        hdr = QLabel("Recent projects")
        hdr.setObjectName("PageTitle")
        self._recent_lay.addWidget(hdr)

        recents = self.storage.load_recent()
        if not recents:
            empty = QLabel("No saved .boxforge projects yet. Open any box and press Ctrl+S to save a project.")
            empty.setObjectName("Muted")
            self._recent_lay.addWidget(empty)
        else:
            for rp in recents:
                card = QFrame()
                card.setObjectName("Card")
                hl = QHBoxLayout(card)
                hl.setContentsMargins(16, 12, 16, 12)
                col = QVBoxLayout()
                t1 = QLabel(rp.name)
                t1.setStyleSheet("font-weight: 600; font-size: 13px; background: transparent;")
                t2 = QLabel(f"{rp.generator}  ·  {rp.joinery}  ·  {rp.path}")
                t2.setObjectName("Muted")
                col.addWidget(t1)
                col.addWidget(t2)
                hl.addLayout(col, 1)
                btn = QPushButton("Open")
                btn.setObjectName("PrimaryBtn")
                btn.clicked.connect(lambda checked=False, pth=rp.path: self.open_project_file.emit(pth))
                hl.addWidget(btn)
                self._recent_lay.addWidget(card)
        self._recent_lay.addStretch(1)
        self._pages.setCurrentIndex(1)

    # ---- Saved Presets Page ----
    def _show_presets(self) -> None:
        self._clear_layout(self._presets_lay)
        hdr = QLabel("Saved presets")
        hdr.setObjectName("PageTitle")
        self._presets_lay.addWidget(hdr)

        presets = self.storage.load_presets()
        if not presets:
            empty = QLabel("No user presets saved yet. In the Studio Editor, use File → Save as User Preset to build your template library.")
            empty.setObjectName("Muted")
            self._presets_lay.addWidget(empty)
        else:
            for up in presets:
                card = QFrame()
                card.setObjectName("Card")
                hl = QHBoxLayout(card)
                hl.setContentsMargins(16, 12, 16, 12)
                col = QVBoxLayout()
                t1 = QLabel(up.name)
                t1.setStyleSheet("font-weight: 600; font-size: 13px; background: transparent;")
                w_v = up.params.get("W", 0)
                d_v = up.params.get("D", 0)
                h_v = up.params.get("H", 0)
                j_v = up.params.get("joinery", "finger")
                t2 = QLabel(f"{up.generator}  ·  {w_v:.0f} × {d_v:.0f} × {h_v:.0f} mm  ·  {j_v}  {up.notes}")
                t2.setObjectName("Muted")
                col.addWidget(t1)
                col.addWidget(t2)
                hl.addLayout(col, 1)
                b_open = QPushButton("Load")
                b_open.setObjectName("PrimaryBtn")
                b_open.clicked.connect(lambda checked=False, d=up.params: self.open_preset.emit(d))
                b_del = QPushButton("Delete")
                b_del.setObjectName("GhostBtn")
                b_del.clicked.connect(lambda checked=False, pid=up.id: (self.storage.delete_preset(pid), self._show_presets()))
                hl.addWidget(b_open)
                hl.addWidget(b_del)
                self._presets_lay.addWidget(card)
        self._presets_lay.addStretch(1)
        self._pages.setCurrentIndex(2)

    # ---- Material Library Page ----
    def _show_materials(self) -> None:
        self._clear_layout(self._materials_lay)
        top = QHBoxLayout()
        hdr = QLabel("Material library")
        hdr.setObjectName("PageTitle")
        top.addWidget(hdr)
        top.addStretch(1)
        btn_add = QPushButton("Add Material")
        btn_add.setObjectName("PrimaryBtn")
        btn_add.setIcon(svg_icon("plus", "#ffffff", 14))
        btn_add.clicked.connect(self._add_material_dialog)
        top.addWidget(btn_add)
        wrap_top = QWidget()
        wrap_top.setLayout(top)
        self._materials_lay.addWidget(wrap_top)

        for mat in self.storage.load_materials():
            card = QFrame()
            card.setObjectName("Card")
            hl = QHBoxLayout(card)
            hl.setContentsMargins(16, 12, 16, 12)
            col = QVBoxLayout()
            t1 = QLabel(mat.name)
            t1.setStyleSheet("font-weight: 600; font-size: 13px; background: transparent;")
            t2 = QLabel(f"Thickness {mat.thickness:.2f} mm  ·  Kerf {mat.kerf:.2f} mm  ·  Clearance {mat.clearance:.2f} mm  ·  Speed {mat.cut_speed:.1f} mm/s")
            t2.setObjectName("Muted")
            col.addWidget(t1)
            col.addWidget(t2)
            hl.addLayout(col, 1)
            if not mat.builtin:
                b_del = QPushButton("Delete")
                b_del.setObjectName("GhostBtn")
                b_del.clicked.connect(lambda checked=False, mid=mat.id: (self.storage.delete_material(mid), self.materials_changed.emit(), self._show_materials()))
                hl.addWidget(b_del)
            self._materials_lay.addWidget(card)
        self._materials_lay.addStretch(1)
        self._pages.setCurrentIndex(3)

    def _add_material_dialog(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Add Custom Material")
        form = QFormLayout(dlg)
        name_e = QLineEdit("3 mm Walnut Plywood")
        t_s = QDoubleSpinBox()
        t_s.setRange(0.8, 12.0); t_s.setValue(3.0); t_s.setSuffix(" mm")
        k_s = QDoubleSpinBox()
        k_s.setRange(0.0, 0.5); k_s.setSingleStep(0.01); k_s.setValue(0.14); k_s.setSuffix(" mm")
        c_s = QDoubleSpinBox()
        c_s.setRange(0.0, 0.5); c_s.setSingleStep(0.01); c_s.setValue(0.05); c_s.setSuffix(" mm")
        sp_s = QDoubleSpinBox()
        sp_s.setRange(1.0, 100.0); sp_s.setValue(14.0); sp_s.setSuffix(" mm/s")
        form.addRow("Name:", name_e)
        form.addRow("Thickness:", t_s)
        form.addRow("Laser Kerf:", k_s)
        form.addRow("Clearance:", c_s)
        form.addRow("Cut Speed:", sp_s)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.DialogCode.Accepted and name_e.text().strip():
            self.storage.save_material(MaterialProfile("", name_e.text().strip(), t_s.value(), k_s.value(), c_s.value(), sp_s.value(), False))
            self.materials_changed.emit()
            self._show_materials()
