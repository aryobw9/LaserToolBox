"""Geometric, Living-Hinge, Multi-Drawer & Display Case Generators."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, FitSpec, GeneratorMeta, Part
from ..engine.geom import (
    circle_pts,
    clamp,
    living_hinge_cuts,
    make_part,
    rect_pts,
    regular_polygon_pts,
    stadium_pts,
)
from ..engine.joinery import build_box_shell
from ..engine.types import ParamSpec
from .desk_office import ALL_J, SPEC_ONLY, _info, _shell_result, _slotted_crossbar_stand


def _n_gon_box(p: BoxParams, default_sides: int, prefix: str, default_lid: bool = True) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", default_sides))
    has_lid = bool(p.extra.get("has_lid", default_lid))
    base = regular_polygon_pts(R, R, R, sides, 0.0)
    parts = [make_part(f"{prefix}-base", "Polygon Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    if has_lid:
        lid = regular_polygon_pts(R + 2.5, R + 2.5, R + 2.5, sides, 0.0)
        parts.append(make_part(f"{prefix}-lid", "Polygon Cap Lid", "lid", lid, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-2.5, H + t, -2.5)))
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"{prefix}-w-{i}", f"Side {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H + (t if has_lid else 0.0), 2 * (R - t), 2 * (R - t), H - t))


def build_pyramid_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    ratio = clamp(float(p.extra.get("top_pct", 58)) / 100.0, 0.25, 0.90)
    has_lid = bool(p.extra.get("has_lid", True))
    top_w, top_d = W * ratio, D * ratio
    base = make_part("pyr-base", "Square Base", "bottom", rect_pts(0.0, 0.0, W, D), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    parts = [base]
    if has_lid:
        parts.append(make_part("pyr-lid", "Top Cap", "lid", rect_pts(0.0, 0.0, top_w + 6.0, top_d + 6.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=((W - top_w) * 0.5 - 3.0, H + t, (D - top_d) * 0.5 - 3.0)))
    dx = (W - top_w) * 0.5
    tilt = math.atan2(dx, H - t)
    slant_h = math.hypot(dx, H - t)
    trap_w = [(0.0, 0.0), (W, 0.0), (W - dx, slant_h), (dx, slant_h)]
    parts.extend([
        make_part("pyr-f", "Front Taper", "wall", trap_w, rot=(tilt, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("pyr-b", "Back Taper", "wall", trap_w, rot=(-tilt, 0.0, 0.0), pos=(0.0, t, D - t)),
    ])
    return BoxResult(parts, [], _info(p, W, D, H + (t if has_lid else 0.0), top_w, top_d, H - t))


def build_prism_triangle(p: BoxParams) -> BoxResult:
    return _n_gon_box(p, 3, "tri", default_lid=True)


def build_octagon_box(p: BoxParams) -> BoxResult:
    return _n_gon_box(p, 8, "oct", default_lid=True)


def build_decagon_box(p: BoxParams) -> BoxResult:
    return _n_gon_box(p, 10, "dec", default_lid=True)


def build_oval_hinge_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    bot = make_part("oval-bot", "Oval Base", "bottom", stadium_pts(0.0, 0.0, W, D), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    top = make_part("oval-top", "Oval Lid", "lid", stadium_pts(0.0, 0.0, W, D), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0))
    perim = 2.0 * max(0.0, W - D) + math.pi * D
    cuts = living_hinge_cuts(10.0, perim - 10.0, 0.0, H - 2 * t, pitch=pitch, bridge=bridge, margin_y=4.0)
    band = make_part("oval-band", "Living-Hinge Wrap Wall", "wall", rect_pts(0.0, 0.0, perim, H - 2 * t), cuts=cuts, pos=(0.0, t, -t - 1.0))
    return BoxResult([bot, top, band], [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H - 2 * t))


def build_cylinder_hinge_box(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    bot = make_part("cyl-bot", "Circular Base", "bottom", circle_pts(R, R, R, 36), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    top = make_part("cyl-top", "Circular Lid", "lid", circle_pts(R, R, R, 36), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0))
    perim = 2.0 * math.pi * R
    cuts = living_hinge_cuts(8.0, perim - 8.0, 0.0, H - 2 * t, pitch=pitch, bridge=bridge, margin_y=4.0)
    band = make_part("cyl-band", "Living-Hinge Drum Wall", "wall", rect_pts(0.0, 0.0, perim, H - 2 * t), cuts=cuts, pos=(0.0, t, -t - 1.0))
    return BoxResult([bot, top, band], [], _info(p, 2 * R, 2 * R, H, 2 * (R - t), 2 * (R - t), H - 2 * t))


def build_tambour_chest(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    r = min(D * 0.4, H * 0.42, float(p.extra.get("curve_r", 40.0)))
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    cheek = [(0.0, 0.0), (D, 0.0), (D, H - r)]
    for i in range(9):
        a = (math.pi * 0.5) * i / 8.0
        cheek.append((D - r + math.cos(a) * r, H - r + math.sin(a) * r))
    cheek.append((0.0, H))
    bot = make_part("tam-bot", "Chest Floor", "bottom", rect_pts(0.0, 0.0, W - 2 * t, D - t), rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, t, t))
    back = make_part("tam-back", "Back Wall", "wall", rect_pts(0.0, 0.0, W - 2 * t, H - t), pos=(t, t, 0.0))
    left = make_part("tam-l", "Left Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(t, 0.0, 0.0))
    right = make_part("tam-r", "Right Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0))
    arc_len = (D - r) + (math.pi * 0.5 * r) + (H - r)
    cuts = living_hinge_cuts(4.0, W - 2 * t - 4.0, D - r - 4.0, D - r + math.pi * 0.5 * r + 4.0, pitch=pitch, bridge=bridge, margin_y=4.0)
    top = make_part("tam-top", "Tambour Roll Top", "lid", rect_pts(0.0, 0.0, W - 2 * t, arc_len), cuts=cuts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, H + t + 0.5, 0.0))
    return BoxResult([bot, back, left, right, top], [], _info(p, W, D, H, W - 2 * t, D - t, H - t))


def build_accordion_book_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    span_w = 2 * W + math.pi * (H * 0.5)
    cuts = living_hinge_cuts(W - 4.0, W + math.pi * (H * 0.5) + 4.0, 0.0, D, pitch=pitch, bridge=bridge, margin_y=5.0)
    wrap = make_part("acc-wrap", "Living-Hinge Book Cover", "lid", rect_pts(0.0, 0.0, span_w, D), cuts=cuts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H + t + 0.5, 0.0))
    return _shell_result(p, W, D, H, "acc-tray", extra_parts=[wrap], allow_dividers=True)


def build_double_drawer_desk(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    bays = int(p.extra.get("bays", 2))
    bay_w = (W - (bays + 1) * t) / bays
    fh = [rect_pts(t + i * (bay_w + t) + 1.0, 0.0, bay_w - 2.0, H - 2 * t - 1.0) for i in range(bays)]
    shell = _shell_result(p, W, D, H, "dbl-sh", has_top=True, front_holes=fh).parts
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    dw, dd, dh = bay_w - 4.0, D - 2 * t - 4.0, H - 2 * t - 4.0
    drawers: list[Part] = []
    for i in range(bays):
        x0 = t + i * (bay_w + t) + 2.0
        drawers.extend(build_box_shell(dw, dd, dh, fit, "finger", has_bottom=True, has_top=False, front_holes=[stadium_pts(dw * 0.35, dh * 0.45, dw * 0.30, 10.0)], x_offset=x0, y_offset=t + 1.0, z_offset=t + 2.0, prefix=f"dbl-d{i}"))
    return BoxResult(shell + drawers, [], _info(p, W, D, H, dw - 2 * t, dd - 2 * t, dh - t))


def build_tower_drawer_3(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    tiers = int(p.extra.get("tiers", 3))
    ih = H - 2 * t
    bay_h = (ih - (tiers - 1) * t) / tiers
    fh = [rect_pts(t + 1.0, i * (bay_h + t), W - 2 * t - 2.0, bay_h - 1.0) for i in range(tiers)]
    shell = _shell_result(p, W, D, H, "twr3-sh", has_top=True, front_holes=fh).parts
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    dw, dd, dh = W - 2 * t - 4.0, D - 2 * t - 4.0, bay_h - 3.0
    drawers: list[Part] = []
    for i in range(tiers):
        y0 = t + 1.0 + i * (bay_h + t)
        drawers.extend(build_box_shell(dw, dd, dh, fit, "finger", has_bottom=True, has_top=False, front_holes=[stadium_pts(dw * 0.35, dh * 0.45, dw * 0.30, 10.0)], x_offset=t + 2.0, y_offset=y0, z_offset=t + 2.0, prefix=f"twr3-d{i}"))
    return BoxResult(shell + drawers, [], _info(p, W, D, H, dw - 2 * t, dd - 2 * t, dh - t))


def build_angled_brochure_holder(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    lip_frac = clamp(float(p.extra.get("lip_pct", 25)) / 100.0, 0.14, 0.45)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.65, H), (0.0, H * lip_frac)]
    bars = [
        ("Front Pocket Lip", D * 0.20, H * (lip_frac - 0.03), D * 0.32),
        ("Literature Backrest", D * 0.78, H * 0.70, D * 0.38),
    ]
    return _slotted_crossbar_stand(p, "brochure", cheek, bars)


def build_hex_honeycomb_shelf(p: BoxParams) -> BoxResult:
    return _n_gon_box(p, 6, "hcomb", default_lid=False)


_POLY_PARAMS = [ParamSpec("sides", "Polygon Sides", "int", 8, 3, 14, 1), ParamSpec("has_lid", "Include Cap Lid", "bool", True)]
_HINGE_PARAMS = [ParamSpec("hinge_pitch", "Hinge Cut Pitch", "float", 4.0, 2.5, 7.0, 0.5, "mm"), ParamSpec("hinge_bridge", "Hinge Bridge", "float", 4.0, 2.5, 6.5, 0.5, "mm")]

PARAMETRIC_SHELLS_META: list[GeneratorMeta] = [
    GeneratorMeta("pyramid_box", "Tapered Pyramid Gift Box", "Shaped", "4-sided frustum gift box with adjustable taper", "Tapered architectural gift box with configurable top ratio and cap lid.", "pyramid", {"W": 160, "D": 160, "H": 135, "top_pct": 58, "has_lid": True}, [ParamSpec("top_pct", "Top Taper Ratio", "int", 58, 25, 90, 5, "%"), ParamSpec("has_lid", "Include Cap Lid", "bool", True)], build_pyramid_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("prism_triangle", "Triangular Prism Box", "Shaped", "3-sided Toblerone-style geometric box + lid", "Triangular prism box with configurable sides and lid.", "tri", {"W": 160, "D": 160, "H": 110, "sides": 3, "has_lid": True}, _POLY_PARAMS, build_prism_triangle, supported_joinery=SPEC_ONLY),
    GeneratorMeta("octagon_box", "Octagonal Collector Box", "Shaped", "8-sided symmetrical box with matching cap lid", "Eight-sided presentation box with configurable sides and lid.", "oct", {"W": 170, "D": 170, "H": 85, "sides": 8, "has_lid": True}, _POLY_PARAMS, build_octagon_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("decagon_box", "Decagonal 10-Sided Box", "Shaped", "10-sided faceted jewel/keepsake box + lid", "Ten-sided faceted gift box with configurable sides and lid.", "dec", {"W": 180, "D": 180, "H": 85, "sides": 10, "has_lid": True}, _POLY_PARAMS, build_decagon_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("oval_hinge_box", "Living-Hinge Oval Case", "Living Hinge", "Stadium/oval flexible wrap box for glasses or pens", "Curved pill-shaped box with tunable living-hinge flexibility.", "oval", {"W": 175, "D": 78, "H": 45, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, _HINGE_PARAMS, build_oval_hinge_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("cylinder_hinge_box", "Living-Hinge Cylinder Drum", "Living Hinge", "Circular drum box with flexible wrap wall", "Round drum container with tunable living-hinge pitch & bridge.", "cyl", {"W": 130, "D": 130, "H": 110, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, _HINGE_PARAMS, build_cylinder_hinge_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("tambour_chest", "Roll-Top Tambour Valet", "Living Hinge", "Curved roll-top desk chest with flexible lid", "Compact tambour-lid chest with adjustable curve radius and hinge pitch.", "tam", {"W": 210, "D": 150, "H": 95, "curve_r": 40, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, [ParamSpec("curve_r", "Roll Radius", "float", 40, 20, 65, 5, "mm")] + _HINGE_PARAMS, build_tambour_chest, supported_joinery=SPEC_ONLY),
    GeneratorMeta("accordion_book_box", "Living-Hinge Book Archive", "Living Hinge", "Wrap-spine book-style presentation box", "Hardcover book-style enclosure with flexible spine and dividers.", "acc", {"W": 170, "D": 230, "H": 48, "finger": 12, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, _HINGE_PARAMS, build_accordion_book_box, supports_dividers=True, supported_joinery=ALL_J),
    GeneratorMeta("double_drawer_desk", "Multi-Bay Side-by-Side Drawers", "Organizers", "2-to-4 side-by-side pull-out desk drawers", "Horizontal multi-bay desktop organizer with configurable drawer count.", "dbl", {"W": 300, "D": 180, "H": 85, "finger": 14, "bays": 2}, [ParamSpec("bays", "Drawer Bays", "int", 2, 2, 4, 1)], build_double_drawer_desk, supported_joinery=ALL_J),
    GeneratorMeta("tower_drawer_3", "Multi-Tier Vertical Drawer Tower", "Organizers", "2-to-5 stacked vertical desktop parts drawers", "Vertical drawer tower with configurable drawer count.", "twr3", {"W": 175, "D": 180, "H": 225, "finger": 14, "tiers": 3}, [ParamSpec("tiers", "Drawer Tiers", "int", 3, 2, 5, 1)], build_tower_drawer_3, supported_joinery=ALL_J),
    GeneratorMeta("angled_brochure_holder", "A5 Brochure Counter Stand", "Organizers", "Slanted literature & flyer counter display", "Slotted countertop stand with adjustable front pocket height.", "brochure", {"W": 165, "D": 115, "H": 195, "lip_pct": 25}, [ParamSpec("lip_pct", "Pocket Lip Height", "int", 25, 14, 45, 2, "%")], build_angled_brochure_holder, supported_joinery=SPEC_ONLY),
    GeneratorMeta("hex_honeycomb_shelf", "Polygonal Honeycomb Shelf", "Shaped", "Open multi-sided modular wall shelf unit", "Modular polygonal wall cubby shelf with configurable sides.", "hcomb", {"W": 210, "D": 210, "H": 115, "sides": 6, "has_lid": False}, _POLY_PARAMS, build_hex_honeycomb_shelf, supported_joinery=SPEC_ONLY),
]
