"""Core data types for BoxForge geometry, parts, parameters, and results."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

Pt = tuple[float, float]
Vec3 = tuple[float, float, float]
PartKind = Literal["wall", "plate", "lid", "divider", "panel", "hinge", "handle", "drawer"]
JoineryStyle = Literal["finger", "vbox_scallop", "vbox_ledge", "tslot"]


@dataclass
class LineSeg:
    """An open vector path (used for living-hinge kerf cuts, fold scores, or engraving lines)."""
    points: list[Pt]
    layer: Literal["cut", "score", "engrave"] = "cut"


@dataclass
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def h(self) -> float:
        return self.y1 - self.y0


@dataclass
class Part:
    """A single flat laser-cut sheet part plus its 3D assembled pose.

    Part local coordinates: (u, v) in mm with v pointing up, extruded along +Z by thickness `t`.
    In 3D world space (Y-up): local point (u, v, z) is rotated by `rot` (XYZ Euler radians)
    and translated by `pos`.
    """
    id: str
    name: str
    kind: PartKind
    outline: list[Pt]
    holes: list[list[Pt]] = field(default_factory=list)
    cuts: list[LineSeg] = field(default_factory=list)  # interior open cuts (e.g. living hinge kerfs)
    rot: Vec3 = (0.0, 0.0, 0.0)
    pos: Vec3 = (0.0, 0.0, 0.0)
    label: str = ""
    bbox: BBox = field(init=False)

    def __post_init__(self) -> None:
        self.recompute_bbox()

    def recompute_bbox(self) -> None:
        xs = [p[0] for p in self.outline]
        ys = [p[1] for p in self.outline]
        if not xs:
            self.bbox = BBox(0.0, 0.0, 0.0, 0.0)
        else:
            self.bbox = BBox(min(xs), min(ys), max(xs), max(ys))


@dataclass
class ParamSpec:
    """Metadata for a generator-specific parameter so the UI builds controls automatically."""
    key: str
    label: str
    kind: Literal["float", "int", "bool", "choice"]
    default: Any
    min_val: float = 0.0
    max_val: float = 1000.0
    step: float = 1.0
    unit: str = ""
    choices: list[tuple[str, str]] = field(default_factory=list)  # (value, display_label)
    tooltip: str = ""
    group: str = "Box Options"


@dataclass
class BoxParams:
    """Universal parameter set shared by all generators, plus generator-specific extras."""
    generator: str = "vbox"
    # Core dimensions (mm)
    W: float = 250.0          # Width (X)
    D: float = 200.0          # Depth (Y / Z in 3D)
    H: float = 60.0           # Height
    inside_dims: bool = False  # If True, W/D/H are interior cavity dimensions

    # Material & laser fit (mm)
    t: float = 3.0            # Material thickness
    kerf: float = 0.14        # Laser kerf width (total cut width)
    clearance: float = 0.05   # Extra slip clearance for sliding/removable joints
    finger: float = 12.0      # Nominal finger/tab width

    # Universal joinery / outer connector style
    joinery: JoineryStyle = "finger"
    vbox_lip: float = 5.0          # Outer plate ledge & protruding corner ear width (mm)
    vbox_crush_ribs: bool = True   # Micro-serrated press-fit bumps on through-tabs
    tslot_screw_d: float = 3.0     # M3 default bolt diameter for T-slot joints
    tslot_nut_w: float = 5.5       # Hex nut width across flats for T-slot joints

    # Common optional features
    cols: int = 1
    rows: int = 1
    divider_ratio: float = 0.75

    # Sheet & nesting
    sheet_w: float = 600.0
    sheet_h: float = 400.0
    part_gap: float = 4.0
    allow_rotate: bool = True
    engrave_labels: bool = True
    cut_speed_mm_s: float = 15.0  # For cut-time estimate

    # Generator-specific parameters
    extra: dict[str, Any] = field(default_factory=dict)

    def get(self, key: str, default: Any = None) -> Any:
        return self.extra.get(key, default)


@dataclass
class BoxInfo:
    outer_w: float
    outer_d: float
    outer_h: float
    inner_w: float
    inner_d: float
    inner_h: float


@dataclass
class BoxResult:
    parts: list[Part]
    warnings: list[str]
    info: BoxInfo


@dataclass
class GeneratorMeta:
    id: str
    name: str
    category: Literal["Everyday", "Lids & Hinges", "Organizers", "Living Hinge", "Shaped", "Workshop"]
    tagline: str
    description: str
    icon: str  # icon key for vector thumbnail drawing
    defaults: dict[str, Any]
    params: list[ParamSpec]
    builder: Callable[[BoxParams], BoxResult]
    supports_dividers: bool = False
    supported_joinery: tuple[JoineryStyle, ...] = ("finger",)
