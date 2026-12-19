"""BoxForge V4 — Semantic Laser-Workshop Graphite Theme & Typography."""
from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

UI_FONT_FAMILY = "Segoe UI Variable Text"
MONO_FONT_FAMILY = "Cascadia Mono"


def init_typography(app: QApplication) -> None:
    """Select crisp variable UI & tabular monospace fonts available on this machine."""
    global UI_FONT_FAMILY, MONO_FONT_FAMILY
    families = set(QFontDatabase.families())
    for candidate in ("Segoe UI Variable Text", "Segoe UI Variable Display", "Segoe UI", "Inter"):
        if candidate in families:
            UI_FONT_FAMILY = candidate
            break
    for candidate in ("Cascadia Mono", "Cascadia Code", "Consolas", "JetBrains Mono"):
        if candidate in families:
            MONO_FONT_FAMILY = candidate
            break

    f = QFont(UI_FONT_FAMILY, 10)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(f)


def build_qss() -> str:
    """Build the full V4 stylesheet including the vector checkbox checkmark path."""
    from .icons import checkbox_check_svg_path

    check_path = checkbox_check_svg_path()
    return f"""
* {{
    font-family: "{UI_FONT_FAMILY}", "Segoe UI", sans-serif;
    font-size: 12.5px;
    color: #eef0f4;
}}

QMainWindow, QWidget#Root {{
    background-color: #15171a;
}}

/* Native Desktop Menu Bar */
QMenuBar {{
    background-color: #121417;
    border-bottom: 1px solid #242830;
    padding: 2px 8px;
    spacing: 2px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 5px 10px;
    border-radius: 5px;
    color: #b8c0cd;
}}

QMenuBar::item:selected, QMenuBar::item:pressed {{
    background-color: #242830;
    color: #ffffff;
}}

QMenu {{
    background-color: #1c1f24;
    border: 1px solid #303540;
    border-radius: 8px;
    padding: 5px;
}}

QMenu::item {{
    padding: 6px 26px 6px 14px;
    border-radius: 5px;
    color: #e4e7ee;
}}

QMenu::item:selected {{
    background-color: #2b303a;
    color: #ffffff;
}}

QMenu::separator {{
    height: 1px;
    background: #2b303a;
    margin: 4px 8px;
}}

/* Chrome Panels */
QFrame#TopBar {{
    background-color: #191c21;
    border-bottom: 1px solid #272b34;
}}

QFrame#NavRail {{
    background-color: #181a1f;
    border-right: 1px solid #262a33;
}}

QFrame#RightDock {{
    background-color: #1a1d22;
    border-left: 1px solid #272b34;
}}

QFrame#HubHeader {{
    background-color: #15171a;
    border-bottom: 1px solid #242830;
}}

QFrame#Card {{
    background-color: #1f2228;
    border: 1px solid #2b303a;
    border-radius: 10px;
}}

QFrame#Card:hover {{
    border-color: #3b82f6;
    background-color: #23272f;
}}

QFrame#HeroBanner {{
    background-color: #1d2026;
    border: 1px solid #2d333e;
    border-radius: 12px;
}}

QFrame#StatCard {{
    background-color: #16181c;
    border: 1px solid #282d36;
    border-radius: 8px;
}}

/* Floating Viewport HUDs */
QFrame#ViewportHud {{
    background-color: rgba(20, 22, 27, 0.88);
    border: 1px solid #2f3542;
    border-radius: 10px;
}}

QLabel#ToastPill {{
    background-color: rgba(24, 27, 33, 0.94);
    border: 1px solid #353b48;
    border-radius: 8px;
    padding: 7px 14px;
    color: #f1f3f7;
    font-weight: 500;
}}

/* Typography */
QLabel#PageTitle {{
    font-size: 20px;
    font-weight: 600;
    color: #f7f8fa;
}}

QLabel#BrandTitle {{
    font-size: 14px;
    font-weight: 700;
    color: #f7f8fa;
}}

QLabel#SectionTitle {{
    font-size: 12.5px;
    font-weight: 600;
    color: #e2e6ee;
    padding-top: 2px;
    padding-bottom: 2px;
}}

QLabel#CatSectionTitle {{
    font-size: 15px;
    font-weight: 600;
    color: #f1f3f7;
}}

QLabel#Muted {{
    color: #88909e;
    font-size: 11.5px;
}}

QLabel#DimBadge {{
    background-color: #14161a;
    border: 1px solid #2a2f39;
    border-radius: 6px;
    padding: 3px 9px;
    color: #b8c0cd;
    font-family: "{MONO_FONT_FAMILY}", "Consolas", monospace;
    font-size: 11.5px;
}}

/* Inputs & ScrubSpinBox */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: #14161a;
    border: 1px solid #2c313b;
    border-radius: 6px;
    padding: 5px 8px;
    color: #f1f3f7;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
}}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1.5px solid #3b82f6;
}}

QFrame#ScrubBox {{
    background-color: #14161a;
    border: 1px solid #2c313b;
    border-radius: 6px;
}}

QFrame#ScrubBox:hover {{
    border-color: #3d4452;
}}

QLabel#ScrubPrefix {{
    color: #7d8696;
    font-weight: 700;
    font-size: 11px;
    padding-right: 2px;
    background: transparent;
}}

QLabel#ScrubRowLabel {{
    color: #c7cdd8;
    background: transparent;
}}

QDoubleSpinBox#ScrubInnerSpin {{
    background: transparent;
    border: none;
    padding: 0px;
    color: #f1f3f7;
    font-family: "{MONO_FONT_FAMILY}", "Consolas", monospace;
    font-size: 12px;
}}

QDoubleSpinBox#ScrubInnerSpin:focus {{
    border: none;
    color: #ffffff;
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox QAbstractItemView {{
    background-color: #1d2026;
    border: 1px solid #363c48;
    selection-background-color: #2b313d;
    selection-color: #ffffff;
}}

/* Buttons */
QPushButton {{
    background-color: #23272f;
    border: 1px solid #2f3540;
    border-radius: 6px;
    padding: 6px 11px;
    color: #dde1ea;
    font-weight: 500;
}}

QPushButton:hover {{
    background-color: #2b303a;
    border-color: #424957;
    color: #ffffff;
}}

QPushButton:checked {{
    background-color: rgba(59, 130, 246, 0.16);
    border-color: #3b82f6;
    color: #93c5fd;
}}

QPushButton:disabled {{
    color: #545a66;
    background-color: #1a1d22;
    border-color: #242830;
}}

QPushButton#PrimaryBtn {{
    background-color: #e5484d;
    border-color: #e5484d;
    color: #ffffff;
    font-weight: 600;
    padding: 6px 14px;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: #f0565b;
    border-color: #f0565b;
}}

QPushButton#HeroBtn {{
    background-color: #e5484d;
    border-color: #e5484d;
    color: #ffffff;
    font-weight: 600;
    padding: 8px 16px;
    border-radius: 7px;
}}

QPushButton#HeroBtn:hover {{
    background-color: #f0565b;
    border-color: #f0565b;
}}

QPushButton#GhostBtn {{
    background-color: transparent;
    border: 1px solid #2e333e;
    color: #d2d7e0;
    padding: 5px 10px;
}}

QPushButton#GhostBtn:hover {{
    background-color: #23272f;
    border-color: #424957;
    color: #ffffff;
}}

QPushButton#HudBtn {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 4px 8px;
    color: #c2c8d4;
    font-size: 11.5px;
}}

QPushButton#HudBtn:hover {{
    background-color: #282d37;
    color: #ffffff;
}}

QPushButton#HudBtn:checked {{
    background-color: rgba(59, 130, 246, 0.22);
    border-color: #3b82f6;
    color: #93c5fd;
}}

QPushButton#DisclosureBtn {{
    text-align: left;
    background: transparent;
    border: none;
    padding: 4px 0px;
    color: #a8b0be;
    font-weight: 600;
    font-size: 12px;
}}

QPushButton#DisclosureBtn:hover {{
    color: #ffffff;
}}

/* Segmented Pill Track */
QFrame#SegmentedTrack {{
    background-color: #131519;
    border: 1px solid #292e38;
    border-radius: 7px;
}}

QPushButton#SegmentBtn {{
    background: transparent;
    border: none;
    border-radius: 5px;
    padding: 4px 10px;
    color: #949ba8;
    font-size: 11.5px;
    font-weight: 500;
}}

QPushButton#SegmentBtn:hover {{
    color: #e6e9ef;
}}

QPushButton#SegmentBtn:checked {{
    background-color: #282d37;
    color: #ffffff;
    font-weight: 600;
}}

QPushButton#NavBtn {{
    text-align: left;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 7px 10px;
    color: #aab2bf;
    font-weight: 500;
}}

QPushButton#NavBtn:hover {{
    background-color: #22262e;
    color: #f1f3f7;
}}

QPushButton#NavBtn:checked {{
    background-color: #262b34;
    border-color: #343a47;
    color: #ffffff;
    font-weight: 600;
}}

QPushButton#JoinCard {{
    text-align: left;
    background-color: #16181c;
    border: 1px solid #2b303a;
    border-radius: 8px;
    padding: 6px 8px;
}}

QPushButton#JoinCard:hover {{
    background-color: #1f232a;
    border-color: #414856;
}}

QPushButton#JoinCard:checked {{
    background-color: rgba(59, 130, 246, 0.13);
    border: 1.5px solid #3b82f6;
}}

/* Inspector Tabs */
QTabWidget::pane {{
    border: none;
    background: transparent;
}}

QTabBar::tab {{
    background-color: #16181c;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 14px;
    color: #8c94a3;
    font-weight: 500;
}}

QTabBar::tab:hover {{
    color: #e4e7ee;
}}

QTabBar::tab:selected {{
    color: #ffffff;
    border-bottom: 2px solid #3b82f6;
    font-weight: 600;
}}

/* Sliders & Checkboxes */
QSlider::groove:horizontal {{
    height: 4px;
    background: #2b303a;
    border-radius: 2px;
}}

QSlider::sub-page:horizontal {{
    background: #3b82f6;
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
    background: #f1f3f7;
    border: 2px solid #3b82f6;
}}

QCheckBox {{
    spacing: 8px;
    color: #dce0e8;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #3c424f;
    background: #14161a;
}}

QCheckBox::indicator:checked {{
    background: #3b82f6;
    border-color: #3b82f6;
    image: url("{check_path}");
}}

/* Lists */
QListWidget {{
    background-color: #14161a;
    border: 1px solid #2b303a;
    border-radius: 7px;
    outline: none;
}}

QListWidget::item {{
    padding: 6px 8px;
    border-radius: 4px;
    color: #dce0e8;
}}

QListWidget::item:hover {{
    background-color: #21252c;
}}

QListWidget::item:selected {{
    background-color: rgba(59, 130, 246, 0.18);
    color: #ffffff;
}}

QScrollArea {{
    border: none;
    background: transparent;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 7px;
    margin: 2px;
}}

QScrollBar::handle:vertical {{
    background: #2f343f;
    border-radius: 3px;
    min-height: 28px;
}}

QScrollBar::handle:vertical:hover {{
    background: #464d5c;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QSplitter::handle {{
    background-color: #252932;
    width: 2px;
}}
"""


QSS = build_qss()
