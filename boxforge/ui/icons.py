"""BoxForge V4 — Crisp Vector SVG Icon Engine & Isometric Joinery Illustrations."""
from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..engine.types import JoineryStyle

# 24x24 stroke-consistent Lucide-style SVG body fragments
_SVG_PATHS: dict[str, str] = {
    "brand_mark": (
        '<path d="M12 2.5L20.5 7.2V16.8L12 21.5L3.5 16.8V7.2L12 2.5Z"/>'
        '<path d="M12 12L20.5 7.2"/>'
        '<path d="M12 12V21.5"/>'
        '<path d="M12 12L3.5 7.2"/>'
        '<path d="M8.5 5.2L16.5 9.6"/>'
    ),
    "arrow_left": '<path d="M19 12H5"/><path d="M12 19l-7-7 7-7"/>',
    "grid_library": (
        '<rect x="3" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.5"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.5"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.5"/>'
    ),
    "clock_recent": '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
    "bookmark_preset": '<path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>',
    "layers_material": (
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 12 12 17 22 12"/>'
        '<polyline points="2 17 12 22 22 17"/>'
    ),
    "folder_open": (
        '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>'
    ),
    "save": (
        '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/>'
        '<polyline points="17 21 17 13 7 13 7 21"/>'
        '<polyline points="7 3 7 8 15 8"/>'
    ),
    "download_export": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/>'
        '<line x1="12" y1="15" x2="12" y2="3"/>'
    ),
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "trash": (
        '<polyline points="3 6 5 6 21 6"/>'
        '<path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'
    ),
    "refresh": (
        '<polyline points="23 4 23 10 17 10"/>'
        '<path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>'
    ),
    "undo": (
        '<path d="M3 7v6h6"/>'
        '<path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"/>'
    ),
    "redo": (
        '<path d="M21 7v6h-6"/>'
        '<path d="M3 17a9 9 0 0 1 9-9 9 9 0 0 1 6 2.3L21 13"/>'
    ),
    "cube_3d": (
        '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
        '<polyline points="3.27 6.96 12 12.01 20.73 6.96"/>'
        '<line x1="12" y1="22.08" x2="12" y2="12"/>'
    ),
    "sheet_2d": (
        '<rect x="3" y="4" width="18" height="16" rx="2"/>'
        '<line x1="11" y1="4" x2="11" y2="20"/>'
        '<line x1="11" y1="12" x2="21" y2="12"/>'
    ),
    "split_columns": (
        '<rect x="3" y="4" width="18" height="16" rx="2"/>'
        '<line x1="12" y1="4" x2="12" y2="20"/>'
    ),
    "maximize_fit": (
        '<path d="M15 3h6v6"/>'
        '<path d="M9 21H3v-6"/>'
        '<path d="M21 3l-7 7"/>'
        '<path d="M3 21l7-7"/>'
    ),
    "rotate_90": (
        '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/>'
        '<path d="M21 3v5h-5"/>'
    ),
    "ruler_measure": (
        '<path d="M21.3 8.7L8.7 21.3a1 1 0 0 1-1.4 0l-4.6-4.6a1 1 0 0 1 0-1.4L15.3 2.7a1 1 0 0 1 1.4 0l4.6 4.6a1 1 0 0 1 0 1.4z"/>'
        '<path d="M7.5 10.5l2 2"/>'
        '<path d="M10.5 7.5l2 2"/>'
        '<path d="M13.5 4.5l2 2"/>'
    ),
    "explode": (
        '<polygon points="12 2 19 6 12 10 5 6 12 2"/>'
        '<polyline points="5 12 12 16 19 12"/>'
        '<polyline points="5 18 12 22 19 18"/>'
    ),
    "lid_eye": (
        '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>'
        '<circle cx="12" cy="12" r="3"/>'
    ),
    "dimensions": (
        '<line x1="4" y1="20" x2="20" y2="20"/>'
        '<polyline points="7 17 4 20 7 23"/>'
        '<polyline points="17 17 20 20 17 23"/>'
        '<rect x="6" y="4" width="12" height="10" rx="1.5"/>'
    ),
    "chevron_right": '<polyline points="9 18 15 12 9 6"/>',
    "chevron_down": '<polyline points="6 9 12 15 18 9"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
}

_PIXMAP_CACHE: dict[tuple[str, str, int, float], QPixmap] = {}
_CHECK_SVG_PATH: str | None = None


def svg_pixmap(
    name: str,
    color: str = "#e6e9ef",
    size: int = 16,
    stroke_width: float = 1.85,
) -> QPixmap:
    """Render a crisp 2x-oversampled vector SVG icon into a cached QPixmap."""
    key = (name, color, size, stroke_width)
    if key in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[key]

    body = _SVG_PATHS.get(name, _SVG_PATHS["cube_3d"])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2.0
    px = int(round(size * dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(p, QRectF(0, 0, px, px))
    p.end()
    pm.setDevicePixelRatio(dpr)
    _PIXMAP_CACHE[key] = pm
    return pm


def svg_icon(
    name: str,
    color: str = "#d7dce6",
    size: int = 16,
    disabled_color: str = "#525866",
) -> QIcon:
    """Create a QIcon with crisp Normal and Disabled states."""
    ic = QIcon()
    ic.addPixmap(svg_pixmap(name, color, size), QIcon.Mode.Normal, QIcon.State.Off)
    ic.addPixmap(svg_pixmap(name, "#ffffff", size), QIcon.Mode.Normal, QIcon.State.On)
    ic.addPixmap(svg_pixmap(name, disabled_color, size), QIcon.Mode.Disabled, QIcon.State.Off)
    return ic


def joinery_pixmap(style: JoineryStyle, active: bool) -> QPixmap:
    """High-contrast 48x32 vector illustration of the corner joint geometry."""
    accent = "#60a5fa" if active else "#9aa3b2"
    wood = "#e8c496" if active else "#c5ccd8"
    dark = "#18202c" if active else "#1a1d24"

    if style == "finger":
        body = (
            f'<polygon points="6,26 6,15 13,15 13,9 21,9 21,15 28,15 28,9 35,9 35,15 42,15 42,26" '
            f'fill="{dark}" stroke="{wood}" stroke-width="1.6"/>'
            f'<polyline points="6,15 13,15 13,9 21,9 21,15 28,15 28,9 35,9 35,15 42,15" '
            f'fill="none" stroke="{accent}" stroke-width="2.0"/>'
        )
    elif style == "vbox_scallop":
        body = (
            f'<path d="M4,25 Q12,21 20,25 T36,25 L44,25" fill="none" stroke="{accent}" stroke-width="2.0"/>'
            f'<polygon points="7,24 7,12 12,12 12,16 17,16 17,6 31,6 31,16 36,16 36,12 41,12 41,24" '
            f'fill="{dark}" stroke="{wood}" stroke-width="1.5"/>'
            f'<circle cx="11" cy="24.5" r="1.4" fill="{accent}"/>'
            f'<circle cx="37" cy="24.5" r="1.4" fill="{accent}"/>'
        )
    elif style == "vbox_ledge":
        body = (
            f'<line x1="4" y1="25" x2="44" y2="25" stroke="{accent}" stroke-width="2.0"/>'
            f'<polygon points="7,25 7,12 12,12 12,16 17,16 17,6 31,6 31,16 36,16 36,12 41,12 41,25" '
            f'fill="{dark}" stroke="{wood}" stroke-width="1.5"/>'
        )
    else:  # tslot
        body = (
            f'<polygon points="7,26 7,7 20,7 20,13 15,13 15,19 20,19 20,22 28,22 28,19 33,19 33,13 28,13 28,7 41,7 41,26" '
            f'fill="{dark}" stroke="{wood}" stroke-width="1.5"/>'
            f'<line x1="24" y1="3" x2="24" y2="23" stroke="{accent}" stroke-width="1.8" stroke-dasharray="2.5 2"/>'
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 32" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2.0
    pm = QPixmap(int(48 * dpr), int(32 * dpr))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(p, QRectF(0, 0, pm.width(), pm.height()))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def checkbox_check_svg_path() -> str:
    """Return a filesystem path to a crisp white checkmark SVG for QSS QCheckBox::indicator:checked."""
    global _CHECK_SVG_PATH
    if _CHECK_SVG_PATH and Path(_CHECK_SVG_PATH).exists():
        return _CHECK_SVG_PATH
    tmp = Path(tempfile.gettempdir()) / "boxforge_check_v4.svg"
    tmp.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none">'
        '<path d="M3.5 8.5L6.5 11.5L12.5 4.5" stroke="#ffffff" stroke-width="2.1" '
        'stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8",
    )
    _CHECK_SVG_PATH = str(tmp).replace("\\", "/")
    return _CHECK_SVG_PATH
