# LaserToolBox (BoxForge Studio)

An ultra-lightweight native desktop parametric laser box maker built with Python and PySide6.

Design boxes, organizers, enclosures, living-hinge projects, and shaped crafts with real-time 2D/3D preview, kerf compensation, sheet nesting, and laser-ready vector exports.

## Features

- **123 Parametric Generators** across 6 categories:
  - **Everyday** (14)
  - **Lids & Hinges** (15)
  - **Organizers** (31)
  - **Living Hinge** (10)
  - **Shaped** (23)
  - **Workshop** (30)
- **Multiple Joinery Styles**: finger joints, VBox scallop, VBox ledge, and T-slot joinery.
- **Laser-Ready Engine**:
  - Automatic sheet nesting (`boxforge/engine/nesting.py`)
  - Kerf compensation (`boxforge/engine/kerf.py`)
  - 3D assembly verification (`boxforge/engine/verify3d.py`)
- **Vector Exports**:
  - **SVG** (physical mm units with cut/score/engrave layers)
  - **DXF** (R12)
  - **LightBurn** (`.lbrn2`)

## Requirements

- Python `>= 3.11`
- `numpy >= 1.24`
- `PySide6 >= 6.7`

## Setup & Run

Using [uv](https://github.com/astral-sh/uv):

```bash
uv sync
uv run python -m boxforge.main
```

Or with standard `pip`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install "numpy>=1.24" "PySide6>=6.7"
python -m boxforge.main
```

On Windows, you can also double-click `BoxForge.pyw` or run `launch.bat` to launch the app without a terminal window.

## Project Structure

```text
boxforge/
  engine/       # Geometry, joinery, kerf, nesting, 3D verification, DXF/SVG/LBRN2 export
  generators/   # 123 parametric generators organized by category/module
  ui/           # PySide6 studio UI, 2D/3D viewports, catalog, inspector, theme
  app_storage.py
  main.py
tests/
  verify_all.py
BoxForge.pyw    # Windows windowless launcher
launch.bat      # Windows batch launcher
```

## Verification

```bash
python tests/verify_all.py
```
