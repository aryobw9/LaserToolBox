"""Lamps, Lanterns, Planters, Birdhouses, Gifts & Decor Laser-Cut Generators."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, GeneratorMeta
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


def _lattice_holes(W: float, H: float, cols: int = 3, rows: int = 3, margin: float = 16.0) -> list:
    holes = []
    uw = max(12.0, W - 2 * margin)
    uh = max(12.0, H - 2 * margin)
    cw, ch = uw / cols, uh / rows
    pad = min(cw, ch) * 0.22
    for r in range(rows):
        for c in range(cols):
            holes.append(rounded_rect_pts(margin + c * cw + pad, margin + r * ch + pad, cw - 2 * pad, ch - 2 * pad, 3.0))
    return holes


def build_lantern_arabic(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    lc = int(p.extra.get("lattice_cols", 3))
    lr = int(p.extra.get("lattice_rows", 3))
    fh = _lattice_holes(W, H, lc, lr, 18.0)
    sh = _lattice_holes(D - 2 * p.t, H, lc, lr, 18.0)
    th = [circle_pts(W * 0.5, D * 0.5, min(W, D) * 0.22)] if p.extra.get("top_vent", True) else []
    return _shell_result(p, W, D, H, "lantern-geo", has_top=True, top_holes=th, front_holes=fh, side_holes=sh)


def build_lantern_pagoda(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    overhang = float(p.extra.get("eave_overhang", 18.0))
    fh = [rounded_rect_pts(W * 0.22, H * 0.18, W * 0.56, H * 0.62, 6.0)]
    sh = [rounded_rect_pts((D - 2 * t) * 0.22, H * 0.18, (D - 2 * t) * 0.56, H * 0.62, 6.0)]
    eave = make_part("pagoda-eave", "Pagoda Overhang Roof", "lid", rounded_rect_pts(0.0, 0.0, W + 2 * overhang, D + 2 * overhang, 8.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=(-overhang, H + t + 0.5, -overhang))
    return _shell_result(p, W, D, H, "pagoda", has_top=True, front_holes=fh, side_holes=sh, extra_parts=[eave])


def build_lantern_hex(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 6))
    base = regular_polygon_pts(R, R, R, sides, 0.0)
    parts = [make_part("hlamp-base", "Lamp Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    side_w = 2.0 * R * math.sin(math.pi / sides)
    wh = H - t
    win = [rounded_rect_pts(side_w * 0.24, wh * 0.18, side_w * 0.52, wh * 0.64, 5.0)] if p.extra.get("windows", True) else []
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"hlamp-w-{i}", f"Lamp Panel {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, wh), holes=win,
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * (R - t), 2 * (R - t), wh))


def build_pendant_lampshade(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    n_fins = int(p.extra.get("fins", 10))
    inner_frac = clamp(float(p.extra.get("inner_pct", 55)) / 100.0, 0.30, 0.72)
    ring_out = circle_pts(R, R, R, 36)
    ring_in = circle_pts(R, R, R * inner_frac, 36)
    top_ring = make_part("shade-top", "Top Collar Ring", "lid", ring_out, holes=[ring_in], rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0))
    bot_ring = make_part("shade-bot", "Bottom Collar Ring", "bottom", ring_out, holes=[ring_in], rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    parts = [top_ring, bot_ring]
    fin_w = R * (0.92 - inner_frac)
    fin_pts = [(0.0, 0.0), (fin_w, 0.0), (fin_w * 1.15, (H - 2 * t) * 0.5), (fin_w, H - 2 * t), (0.0, H - 2 * t)]
    for i in range(n_fins):
        ang = 2.0 * math.pi * i / n_fins
        rx = R + math.cos(ang) * (R * (inner_frac + 0.05))
        rz = R + math.sin(ang) * (R * (inner_frac + 0.05))
        parts.append(make_part(f"shade-fin-{i}", f"Radial Fin {i + 1}", "wall", fin_pts, rot=(0.0, -ang, 0.0), pos=(rx, t, rz)))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, R, R, H - 2 * t))


def build_planter_hex(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 6))
    drain_r = float(p.extra.get("drain_d", 12.0)) * 0.5
    base = regular_polygon_pts(R, R, R, sides, 0.0)
    holes = [circle_pts(R, R, drain_r)] if drain_r >= 2.0 else []
    parts = [make_part("hplanter-b", "Planter Base", "bottom", base, holes=holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"hplanter-w-{i}", f"Planter Wall {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * (R - t), 2 * (R - t), H - t))


def build_birdhouse_classic(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    entry_r = float(p.extra.get("entry_d", 32.0)) * 0.5
    overhang = float(p.extra.get("roof_overhang", 12.0))
    fh = [circle_pts(W * 0.5, H * 0.60, entry_r)]
    roof_l = make_part("bird-rl", "Left Roof Slope", "lid", rect_pts(0.0, 0.0, W * 0.60, D + 2 * overhang), rot=(math.pi * 0.5, 0.0, 0.42), pos=(-overhang + 2.0, H + t + 22.0, -overhang))
    roof_r = make_part("bird-rr", "Right Roof Slope", "lid", rect_pts(0.0, 0.0, W * 0.60, D + 2 * overhang), rot=(math.pi * 0.5, 0.0, -0.42), pos=(W * 0.5, H + t + 22.0, -overhang))
    return _shell_result(p, W, D, H, "birdhouse", front_holes=fh, extra_parts=[roof_l, roof_r])


def build_birdhouse_modern(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    entry_r = float(p.extra.get("entry_d", 32.0)) * 0.5
    tilt = clamp(float(p.extra.get("roof_deg", 8)) * math.pi / 180.0, 0.02, 0.35)
    fh = [circle_pts(W * 0.5, H * 0.62, entry_r)]
    roof = make_part("mbird-roof", "Overhang Slant Roof", "lid", rect_pts(0.0, 0.0, W + 24.0, D + 28.0), rot=(math.pi * 0.5 - tilt, 0.0, 0.0), pos=(-12.0, H + t + 10.0, -14.0))
    return _shell_result(p, W, D, H, "mbird", front_holes=fh, extra_parts=[roof])


def build_wine_gift_hinge(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    pitch = float(p.extra.get("hinge_pitch", 4.0))
    bridge = float(p.extra.get("hinge_bridge", 4.0))
    cuts = living_hinge_cuts(W * 0.08, W * 0.27, 0.0, H, pitch=pitch, bridge=bridge, margin_y=6.0)
    lip_off = p.vbox_lip if p.joinery.startswith("vbox") else 0.0
    wrap = make_part("wwrap-hinge", "Living-Hinge Front Panel", "lid", rect_pts(0.0, 0.0, W, H), cuts=cuts, pos=(0.0, 0.0, -t - 1.0 - lip_off))
    return _shell_result(p, W, D, H, "wine-hinge", extra_parts=[wrap])


def build_photo_frame_stand(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    bez = clamp(float(p.extra.get("bezel_w", 22.0)), 10.0, min(W, H) * 0.35)
    frame = make_part("pf-front", "Matte Photo Frame", "wall", rect_pts(0.0, 0.0, W, H), holes=[rect_pts(bez, bez, W - 2 * bez, H - 2 * bez)], pos=(0.0, 0.0, 0.0))
    back = make_part("pf-back", "Photo Backing", "bottom", rect_pts(0.0, 0.0, W - 4.0, H - 4.0), pos=(2.0, 2.0, t + 0.5))
    leg = make_part("pf-easel", "Rear Easel Leg", "divider", [(0.0, 0.0), (D, 0.0), (0.0, H * 0.65)], rot=(0.0, -math.pi * 0.5, 0.0), pos=(W * 0.5 + t * 0.5, 0.0, 2 * t + 1.0))
    return BoxResult([frame, back, leg], [], _info(p, W, D + 2 * t, H, W - 2 * bez, D, H - 2 * bez))


def build_book_nook_shell(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    bez = float(p.extra.get("arch_margin", 14.0))
    cr = float(p.extra.get("arch_r", 18.0))
    fh = [rounded_rect_pts(bez, 12.0, W - 2 * bez, H - 24.0, cr)]
    th = [circle_pts(W * 0.5, D * 0.5, 14.0)] if p.extra.get("light_hole", True) else []
    return _shell_result(p, W, D, H, "book-nook", has_top=True, top_holes=th, front_holes=fh)


def build_jewelry_tree_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    base_h = float(p.extra.get("base_h", 28.0))
    tree_h = H - base_h
    tree_pts = [(W * 0.35, 0.0), (W * 0.65, 0.0), (W * 0.56, tree_h * 0.45), (W * 0.85, tree_h * 0.72), (W * 0.56, tree_h * 0.72), (W * 0.52, tree_h), (W * 0.48, tree_h), (W * 0.44, tree_h * 0.72), (W * 0.15, tree_h * 0.72), (W * 0.44, tree_h * 0.45)]
    tree = make_part("jtree-up", "Jewelry Tree Upright", "divider", tree_pts, pos=(0.0, base_h, D * 0.5 - t * 0.5))
    return _shell_result(p, W, D, base_h, "jtree-base", extra_parts=[tree], allow_dividers=True)


def build_cake_stand_tier(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    R1 = min(W, D) * 0.48
    R2 = R1 * clamp(float(p.extra.get("upper_pct", 70)) / 100.0, 0.45, 0.90)
    bot_slot = [rect_pts(R1 - R2 * 0.45 - 0.3, R1 - t * 0.5 - 0.2, R2 * 0.9 + 0.6, t + 0.4)]
    bot = make_part("cake-bot", "Lower Platter", "bottom", circle_pts(R1, R1, R1, 32), holes=bot_slot, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H * 0.45, 0.0))
    top = make_part("cake-top", "Upper Platter", "lid", circle_pts(R2, R2, R2, 32), rot=(math.pi * 0.5, 0.0, 0.0), pos=(R1 - R2, H, R1 - R2))
    pw = R2 * 0.9
    ph1 = H - t
    ph2 = H * 0.45 - t
    mid_y = ph2 * 0.5
    slot_w = t + 0.3
    cx = pw * 0.5
    p1_pts = [(0.0, 0.0), (cx - slot_w * 0.5, 0.0), (cx - slot_w * 0.5, mid_y), (cx + slot_w * 0.5, mid_y), (cx + slot_w * 0.5, 0.0), (pw, 0.0), (pw, ph1), (0.0, ph1)]
    p2_pts = [(0.0, 0.0), (pw, 0.0), (pw, ph2), (cx + slot_w * 0.5, ph2), (cx + slot_w * 0.5, mid_y), (cx - slot_w * 0.5, mid_y), (cx - slot_w * 0.5, ph2), (0.0, ph2)]
    p1 = make_part("cake-p1", "Cross Pillar A", "wall", p1_pts, pos=(R1 - pw * 0.5, 0.0, R1 - t * 0.5))
    p2 = make_part("cake-p2", "Cross Pillar B", "wall", p2_pts, rot=(0.0, -math.pi * 0.5, 0.0), pos=(R1 + t * 0.5, 0.0, R1 - pw * 0.5))
    return BoxResult([bot, top, p1, p2], [], _info(p, 2 * R1, 2 * R1, H, 2 * R1, 2 * R1, H))


def build_candle_holder_trio(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    candles = int(p.extra.get("candles", 3))
    cr = float(p.extra.get("candle_d", 39.0)) * 0.5
    th = [circle_pts(32.0 + i * ((W - 64.0) / max(1, candles - 1)) if candles > 1 else W * 0.5, D * 0.5, cr) for i in range(candles)]
    fh = _lattice_holes(W, H, 4, 2, 16.0)
    return _shell_result(p, W, D, H, "tea-trio", has_top=True, top_holes=th, front_holes=fh)


def build_music_stand_fold(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    lip_frac = clamp(float(p.extra.get("lip_pct", 22)) / 100.0, 0.12, 0.45)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.80, H), (0.0, H * lip_frac)]
    bars = [
        ("Book Ledge Lip", D * 0.16, H * (lip_frac - 0.04), 28.0),
        ("Page Backrest", D * 0.65, H * 0.62, 42.0),
    ]
    return _slotted_crossbar_stand(p, "music-easel", cheek, bars)


ARCHITECTURE_CRAFT_META: list[GeneratorMeta] = [
    GeneratorMeta("lantern_arabic", "Geometric Lattice Lantern", "Shaped", "4-sided Mashrabiya LED candle lantern", "Pierced geometric grid lantern with configurable lattice density.", "lantern", {"W": 130, "D": 130, "H": 210, "finger": 14, "lattice_cols": 3, "lattice_rows": 3, "top_vent": True}, [ParamSpec("lattice_cols", "Lattice Columns", "int", 3, 2, 6, 1), ParamSpec("lattice_rows", "Lattice Rows", "int", 3, 1, 5, 1), ParamSpec("top_vent", "Top Vent Hole", "bool", True)], build_lantern_arabic, supported_joinery=ALL_J),
    GeneratorMeta("lantern_pagoda", "Pagoda Table Lantern", "Shaped", "Overhanging-eave Japanese/garden LED lantern", "Windowed table lantern with adjustable roof overhang.", "pagoda", {"W": 135, "D": 135, "H": 195, "finger": 14, "eave_overhang": 18}, [ParamSpec("eave_overhang", "Roof Overhang", "float", 18, 6, 36, 2, "mm")], build_lantern_pagoda, supported_joinery=ALL_J),
    GeneratorMeta("lantern_hex", "Polygonal Table Lamp", "Shaped", "Multi-sided windowed LED table lamp", "Faceted luminaire with configurable sides and light windows.", "hexlamp", {"W": 160, "D": 160, "H": 210, "sides": 6, "windows": True}, [ParamSpec("sides", "Lamp Sides", "int", 6, 4, 10, 1), ParamSpec("windows", "Window Cutouts", "bool", True)], build_lantern_hex, supported_joinery=SPEC_ONLY),
    GeneratorMeta("pendant_lampshade", "Ribbed Pendant Lampshade", "Shaped", "Parametric multi-fin radial ceiling lampshade", "Interlocking collar rings with configurable radial fin count.", "shade", {"W": 240, "D": 240, "H": 190, "fins": 10, "inner_pct": 55}, [ParamSpec("fins", "Radial Fins", "int", 10, 6, 20, 1), ParamSpec("inner_pct", "Inner Ring Ratio", "int", 55, 30, 72, 5, "%")], build_pendant_lampshade, supported_joinery=SPEC_ONLY),
    GeneratorMeta("planter_hex", "Polygonal Succulent Planter", "Shaped", "Multi-sided geometric tabletop planter pot", "Polygonal planter box with configurable sides and drain hole.", "planter", {"W": 140, "D": 140, "H": 90, "sides": 6, "drain_d": 12}, [ParamSpec("sides", "Planter Sides", "int", 6, 4, 10, 1), ParamSpec("drain_d", "Drain Hole Dia", "float", 12, 0, 24, 2, "mm")], build_planter_hex, supported_joinery=SPEC_ONLY),
    GeneratorMeta("birdhouse_classic", "Classic Gabled Birdhouse", "Shaped", "Pitched-roof birdhouse with configurable entry", "Traditional gabled garden birdhouse with adjustable hole and eaves.", "bird", {"W": 140, "D": 140, "H": 210, "finger": 14, "entry_d": 32, "roof_overhang": 12}, [ParamSpec("entry_d", "Entry Hole Dia", "float", 32, 22, 48, 2, "mm"), ParamSpec("roof_overhang", "Eave Overhang", "float", 12, 4, 28, 2, "mm")], build_birdhouse_classic, supported_joinery=ALL_J),
    GeneratorMeta("birdhouse_modern", "Modern Slanted Birdhouse", "Shaped", "Minimalist mono-pitch roof garden birdhouse", "Clean angled-roof modern birdhouse with adjustable pitch.", "mbird", {"W": 145, "D": 135, "H": 200, "finger": 14, "entry_d": 32, "roof_deg": 8}, [ParamSpec("entry_d", "Entry Hole Dia", "float", 32, 22, 48, 2, "mm"), ParamSpec("roof_deg", "Roof Pitch", "int", 8, 2, 20, 1, "deg")], build_birdhouse_modern, supported_joinery=ALL_J),
    GeneratorMeta("wine_gift_hinge", "Living-Hinge Bottle Box", "Living Hinge", "Flexible wrap-front presentation bottle box", "Bottle gift box with configurable living-hinge flexibility.", "wineh", {"W": 96, "D": 96, "H": 320, "finger": 14, "hinge_pitch": 4.0, "hinge_bridge": 4.0}, [ParamSpec("hinge_pitch", "Hinge Cut Pitch", "float", 4.0, 2.5, 7.0, 0.5, "mm"), ParamSpec("hinge_bridge", "Hinge Bridge", "float", 4.0, 2.5, 6.5, 0.5, "mm")], build_wine_gift_hinge, supported_joinery=ALL_J),
    GeneratorMeta("photo_frame_stand", "Easel Photo Frame", "Everyday", "Layered matte photo frame with rear easel leg", "Freestanding photo frame with adjustable matte bezel width.", "photo", {"W": 170, "D": 80, "H": 220, "bezel_w": 22}, [ParamSpec("bezel_w", "Matte Bezel Width", "float", 22, 10, 45, 2, "mm")], build_photo_frame_stand, supported_joinery=SPEC_ONLY),
    GeneratorMeta("book_nook_shell", "Bookshelf Book-Nook Shell", "Shaped", "Arched-front diorama enclosure for bookshelves", "Deep bookshelf diorama shell with adjustable arch frame and LED hole.", "nook", {"W": 115, "D": 210, "H": 240, "finger": 14, "arch_margin": 14, "arch_r": 18, "light_hole": True}, [ParamSpec("arch_margin", "Frame Border", "float", 14, 8, 30, 2, "mm"), ParamSpec("arch_r", "Arch Radius", "float", 18, 4, 45, 2, "mm"), ParamSpec("light_hole", "Top LED Wire Hole", "bool", True)], build_book_nook_shell, supported_joinery=ALL_J),
    GeneratorMeta("jewelry_tree_box", "Jewelry Tree + Ring Tray", "Organizers", "Divided tray base with branching earring tree", "Combines a customizable ring valet base with an upright tree.", "jtree", {"W": 180, "D": 120, "H": 220, "finger": 12, "base_h": 28}, [ParamSpec("base_h", "Tray Base Height", "float", 28, 18, 60, 2, "mm")], build_jewelry_tree_box, supports_dividers=True, supported_joinery=ALL_J),
    GeneratorMeta("cake_stand_tier", "2-Tier Dessert Display Stand", "Shaped", "Interlocking cross-pillar 2-tier round stand", "Tool-free slotted 2-tier round stand with adjustable platter ratio.", "cake", {"W": 240, "D": 240, "H": 180, "upper_pct": 70}, [ParamSpec("upper_pct", "Upper Platter Ratio", "int", 70, 45, 90, 5, "%")], build_cake_stand_tier, supported_joinery=SPEC_ONLY),
    GeneratorMeta("candle_holder_trio", "Candle Lattice Centerpiece", "Shaped", "Multi-candle table centerpiece with lattice glow", "Table centerpiece with configurable tea-light count and hole size.", "trio", {"W": 240, "D": 85, "H": 70, "finger": 12, "candles": 3, "candle_d": 39}, [ParamSpec("candles", "Candle Wells", "int", 3, 2, 5, 1), ParamSpec("candle_d", "Tea-Light Dia", "float", 39, 36, 48, 1, "mm")], build_candle_holder_trio, supported_joinery=ALL_J),
    GeneratorMeta("music_stand_fold", "Desktop Cookbook / Music Easel", "Workshop", "Angled tabletop stand for cookbooks & tablets", "Slotted desktop easel with adjustable front ledge height.", "easel", {"W": 240, "D": 160, "H": 210, "lip_pct": 22}, [ParamSpec("lip_pct", "Front Lip Height", "int", 22, 12, 45, 2, "%")], build_music_stand_fold, supported_joinery=SPEC_ONLY),
]
