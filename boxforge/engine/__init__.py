"""BoxForge Core Geometry, Nesting, Export, and Verification Engine."""
from .types import BBox, BoxInfo, BoxParams, BoxResult, GeneratorMeta, JoineryStyle, LineSeg, ParamSpec, Part, PartKind, Pt, Vec3
from .kerf import FitSpec, get_fit, resolve_dims
from .joinery import build_box_shell, scalloped_plate_outline, vbox_wall_outline
from .nesting import LayoutResult, Placement, Sheet, layout_parts
from .export import export_layout, sheet_to_dxf, sheet_to_lightburn, sheet_to_svg
from .verify3d import VerifyReport, euler_xyz_matrix, verify_box_result

__all__ = [
    "BBox", "BoxInfo", "BoxParams", "BoxResult", "GeneratorMeta", "LineSeg",
    "ParamSpec", "Part", "PartKind", "Pt", "Vec3",
    "FitSpec", "get_fit", "resolve_dims",
    "LayoutResult", "Placement", "Sheet", "layout_parts",
    "export_layout", "sheet_to_dxf", "sheet_to_lightburn", "sheet_to_svg",
    "VerifyReport", "euler_xyz_matrix", "verify_box_result",
]
