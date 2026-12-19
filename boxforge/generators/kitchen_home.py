"""Kitchen, Pantry, Coffee & Home Living Laser-Cut Generators."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, GeneratorMeta, Part
from ..engine.geom import (
    circle_pts,
    clamp,
    living_hinge_cuts,
    make_part,
    rect_pts,
    regular_polygon_pts,
    rounded_rect_pts,
)
from ..engine.types import ParamSpec
from .desk_office import ALL_J, SPEC_ONLY, _info, _shell_result, _slotted_crossbar_stand


def build_coffee_filter_holder(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    taper = clamp(float(p.extra.get("taper_pct", 15)) / 100.0, 0.05, 0.30)
    gap = clamp(float(p.extra.get("gap_pct", 30)) / 100.0, 0.15, 0.65)
    base = make_part("filt-base", "Filter Stand Base", "bottom", rounded_rect_pts(0.0, 0.0, W, D, 6.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    fin_w = W - 16.0
    fin_pts = [(0.0, 0.0), (fin_w, 0.0), (fin_w * (1.0 - taper), H), (fin_w * taper, H)]
    z0 = D * (0.5 - gap * 0.5)
    z1 = D * (0.5 + gap * 0.5)
    front_fin = make_part("filt-front", "Front Retaining Fin", "wall", fin_pts, pos=(8.0, t, z0))
    back_fin = make_part("filt-back", "Rear Retaining Fin", "wall", fin_pts, pos=(8.0, t, z1))
    return BoxResult([base, front_fin, back_fin], [], _info(p, W, D, H + t, fin_w, D * gap, H))


def build_knife_block(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    slots = int(p.extra.get("slots", 3))
    slot_w = float(p.extra.get("slot_w", 4.5))
    th = [rect_pts(20.0, 22.0 + i * ((D - 44.0) / max(1, slots - 1)) if slots > 1 else D * 0.5, W - 40.0, slot_w) for i in range(slots)]
    return _shell_result(p, W, D, H, "knife-blk", has_top=True, top_holes=th)


def build_napkin_holder(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    cr = float(p.extra.get("corner_r", 8.0))
    inset = float(p.extra.get("wall_inset", 4.0))
    base = make_part("nap-base", "Napkin Base", "bottom", rounded_rect_pts(0.0, 0.0, W, D, 5.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    wall_pts = rounded_rect_pts(0.0, 0.0, W - 2 * inset, H - t, cr)
    front = make_part("nap-front", "Front Wall", "wall", wall_pts, pos=(inset, t, inset))
    back = make_part("nap-back", "Back Wall", "wall", wall_pts, pos=(inset, t, D - inset - t))
    return BoxResult([base, front, back], [], _info(p, W, D, H, W - 2 * inset, D - 2 * inset - 2 * t, H - t))


def build_wine_rack_counter(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    cols = int(p.extra.get("cols", 3))
    rows = int(p.extra.get("rows", 2))
    br = float(p.extra.get("bottle_d", 68.0)) * 0.5
    cradle_pts = [(0.0, 0.0), (W, 0.0), (W, H), (0.0, H)]
    holes = []
    for r in range(rows):
        cy = H * (0.28 + r * (0.46 / max(1, rows - 1))) if rows > 1 else H * 0.5
        for c in range(cols):
            cx = W * (0.20 + c * (0.60 / max(1, cols - 1))) if cols > 1 else W * 0.5
            holes.append(circle_pts(cx, cy, br))
    front = make_part("wine-f", "Front Cradle", "wall", cradle_pts, holes=holes, pos=(0.0, 0.0, 0.0))
    back = make_part("wine-b", "Back Cradle", "wall", cradle_pts, holes=holes, pos=(0.0, 0.0, D - t))
    s_l = make_part("wine-l", "Left Tie Bar", "wall", rect_pts(0.0, 0.0, D - 2 * t, H * 0.8), rot=(0.0, -math.pi * 0.5, 0.0), pos=(t, H * 0.1, t))
    s_r = make_part("wine-r", "Right Tie Bar", "wall", rect_pts(0.0, 0.0, D - 2 * t, H * 0.8), rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, H * 0.1, t))
    return BoxResult([front, back, s_l, s_r], [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H))


def build_bread_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    r = min(D * 0.42, H * 0.45, float(p.extra.get("curve_r", 65.0)))
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    cheek = [(0.0, 0.0), (D, 0.0), (D, H - r)]
    for i in range(9):
        a = (math.pi * 0.5) * i / 8.0
        cheek.append((D - r + math.cos(a) * r, H - r + math.sin(a) * r))
    cheek.extend([(0.0, H)])
    base = make_part("bread-bot", "Bread Box Base", "bottom", rect_pts(0.0, 0.0, W - 2 * t, D - t), rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, t, t))
    back = make_part("bread-back", "Back Wall", "wall", rect_pts(0.0, 0.0, W - 2 * t, H - t), pos=(t, t, 0.0))
    left = make_part("bread-l", "Left Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(t, 0.0, 0.0))
    right = make_part("bread-r", "Right Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0))
    arc_len = (D - r) + (math.pi * 0.5 * r) + (H - r)
    cuts = living_hinge_cuts(4.0, W - 2 * t - 4.0, D - r - 4.0, D - r + math.pi * 0.5 * r + 4.0, pitch=pitch, bridge=bridge, margin_y=5.0)
    tambour = make_part("bread-top", "Living-Hinge Roll Top", "lid", rect_pts(0.0, 0.0, W - 2 * t, arc_len), cuts=cuts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, H + t + 0.5, 0.0))
    return BoxResult([base, back, left, right, tambour], [], _info(p, W, D, H, W - 2 * t, D - t, H - t))


def build_coaster_hex_caddy(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    sides = int(p.extra.get("sides", 6))
    count = int(p.extra.get("coaster_count", 4))
    R = min(W, D) * 0.40
    coasters = [
        make_part(
            f"hc-{i}", f"Coaster {i + 1}", "lid",
            regular_polygon_pts(R, R, R, sides, 0.0),
            rot=(math.pi * 0.5, 0.0, 0.0),
            pos=(W * 0.5 - R, t + (i + 1) * (t + 0.4), D * 0.5 - R),
        )
        for i in range(count)
    ]
    fh = [rect_pts(W * 0.28, H * 0.30, W * 0.44, H * 0.65)] if p.extra.get("front_scoop", True) else []
    return _shell_result(p, W, D, H, "hex-coaster", front_holes=fh, extra_parts=coasters)


def build_spice_drawer_insert(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    tiers = int(p.extra.get("tiers", 3))
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (0.0, H * 0.25)]
    bars = []
    for i in range(tiers):
        frac = (i + 0.5) / tiers
        bars.append((f"Jar Tier {i + 1}", D * frac, H * (0.20 + 0.62 * frac), D / tiers * 0.85))
    return _slotted_crossbar_stand(p, "spice-drw", cheek, bars)


KITCHEN_HOME_META: list[GeneratorMeta] = [
    GeneratorMeta("coffee_filter_holder", "V60 Coffee Filter Stand", "Everyday", "Countertop conical paper filter upright holder", "Slotted countertop stand with customizable taper and stack gap.", "filter", {"W": 145, "D": 75, "H": 115, "taper_pct": 15, "gap_pct": 30}, [ParamSpec("taper_pct", "Cone Taper", "int", 15, 5, 30, 2, "%"), ParamSpec("gap_pct", "Filter Stack Gap", "int", 30, 15, 65, 5, "%")], build_coffee_filter_holder, supported_joinery=SPEC_ONLY),
    GeneratorMeta("knife_block", "Slotted Kitchen Knife Block", "Workshop", "Countertop multi-row slotted knife storage block", "Enclosed knife block with customizable blade slot count and width.", "knife", {"W": 140, "D": 210, "H": 215, "finger": 14, "slots": 3, "slot_w": 4.5}, [ParamSpec("slots", "Blade Slots", "int", 3, 2, 6, 1), ParamSpec("slot_w", "Slot Width", "float", 4.5, 2.5, 8.0, 0.5, "mm")], build_knife_block, supported_joinery=ALL_J),
    GeneratorMeta("napkin_holder", "Upright Dining Napkin Holder", "Everyday", "Countertop vertical napkin cradle", "Clean upright napkin caddy with adjustable corner radius.", "napkin", {"W": 165, "D": 75, "H": 125, "corner_r": 8, "wall_inset": 4}, [ParamSpec("corner_r", "Corner Radius", "float", 8, 2, 24, 1, "mm"), ParamSpec("wall_inset", "Wall Inset", "float", 4, 2, 12, 1, "mm")], build_napkin_holder, supported_joinery=SPEC_ONLY),
    GeneratorMeta("wine_rack_counter", "Countertop Wine Bottle Rack", "Organizers", "Interlocking multi-tier bottle wine cradle", "Countertop wine stand with configurable columns, rows, and bottle size.", "wine", {"W": 310, "D": 210, "H": 200, "cols": 3, "rows": 2, "bottle_d": 68}, [ParamSpec("cols", "Bottles Wide", "int", 3, 2, 5, 1), ParamSpec("rows", "Tiers High", "int", 2, 1, 3, 1), ParamSpec("bottle_d", "Cradle Dia", "float", 68, 55, 92, 2, "mm")], build_wine_rack_counter, supported_joinery=SPEC_ONLY),
    GeneratorMeta("bread_box", "Roll-Top Living-Hinge Bread Box", "Living Hinge", "Curved tambour roll-top countertop bread keeper", "Classic bread box with configurable curve radius and living-hinge pitch.", "bread", {"W": 340, "D": 230, "H": 165, "curve_r": 65, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, [ParamSpec("curve_r", "Roll Curve Radius", "float", 65, 35, 90, 5, "mm"), ParamSpec("hinge_pitch", "Hinge Cut Pitch", "float", 4.0, 2.5, 7.0, 0.5, "mm"), ParamSpec("hinge_bridge", "Hinge Bridge", "float", 4.0, 2.5, 6.5, 0.5, "mm")], build_bread_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("coaster_hex_caddy", "Polygonal Coaster Set + Caddy", "Everyday", "Matching coasters + front-scoop tabletop holder", "Configurable polygon coasters stacked inside a matching holder.", "coaster", {"W": 115, "D": 115, "H": 48, "finger": 10, "sides": 6, "coaster_count": 4, "front_scoop": True}, [ParamSpec("sides", "Coaster Sides", "int", 6, 4, 10, 1), ParamSpec("coaster_count", "Coaster Count", "int", 4, 2, 8, 1), ParamSpec("front_scoop", "Front Grab Scoop", "bool", True)], build_coaster_hex_caddy, supported_joinery=ALL_J),
    GeneratorMeta("spice_drawer_insert", "Tiered Spice Drawer Insert", "Organizers", "Multi-tier angled spice jar rack for drawers", "Sloped rack with configurable tier count for kitchen drawers.", "spice", {"W": 260, "D": 320, "H": 62, "tiers": 3}, [ParamSpec("tiers", "Spice Tiers", "int", 3, 2, 5, 1)], build_spice_drawer_insert, supported_joinery=SPEC_ONLY),
]
