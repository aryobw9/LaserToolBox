"""Desk, Stationery & Office Parametric Laser-Cut Generators."""
from __future__ import annotations

import math

from ..engine import BoxInfo, BoxParams, BoxResult, FitSpec, GeneratorMeta, JoineryStyle, Part
from ..engine.geom import (
    circle_pts,
    clamp,
    make_part,
    rect_pts,
    regular_polygon_pts,
    rounded_rect_pts,
    stadium_pts,
)
from ..engine.joinery import build_box_shell
from ..engine.types import ParamSpec

ALL_J: tuple[JoineryStyle, ...] = ("finger", "vbox_scallop", "vbox_ledge", "tslot")
VBOX_FINGER: tuple[JoineryStyle, ...] = ("finger", "vbox_scallop", "vbox_ledge")
SPEC_ONLY: tuple[JoineryStyle, ...] = ("finger",)


def _info(p: BoxParams, ow: float, od: float, oh: float, iw: float, id_: float, ih: float) -> BoxInfo:
    return BoxInfo(ow, od, oh, iw, id_, ih)


def _egg_crate_dividers(W: float, D: float, H: float, t: float, cols: int, rows: int, ratio: float, prefix: str) -> list[Part]:
    """Build interlocking X and Z internal dividers strictly inside cavity [t..W-t] x [t..D-t]."""
    if cols <= 1 and rows <= 1:
        return []
    iw = W - 2 * t
    id_ = D - 2 * t
    dh = clamp((H - t) * ratio, 10.0, max(10.0, H - t - 1.0))
    slot_w = t + 0.2
    half_h = dh * 0.5
    xs = [t + iw * c / cols for c in range(1, cols)] if cols > 1 else []
    zs = [t + id_ * r / rows for r in range(1, rows)] if rows > 1 else []
    parts: list[Part] = []

    # X-spanning dividers (slotted from top down at each Z-divider position? No, X-dividers sit at zs, Z-dividers sit at xs!)
    for ri, zpos in enumerate(zs):
        pts: list[tuple[float, float]] = [(0.0, 0.0), (iw - 0.6, 0.0), (iw - 0.6, dh)]
        for xpos in reversed(xs):
            lx = xpos - (t + 0.3)
            pts.extend([(lx + slot_w * 0.5, dh), (lx + slot_w * 0.5, half_h), (lx - slot_w * 0.5, half_h), (lx - slot_w * 0.5, dh)])
        pts.append((0.0, dh))
        parts.append(make_part(f"{prefix}-dx-{ri}", f"Row Divider {ri + 1}", "divider", pts, pos=(t + 0.3, t, zpos - t * 0.5)))

    for ci, xpos in enumerate(xs):
        pts = [(0.0, 0.0)]
        for zpos in zs:
            lz = zpos - (t + 0.3)
            pts.extend([(lz - slot_w * 0.5, 0.0), (lz - slot_w * 0.5, half_h), (lz + slot_w * 0.5, half_h), (lz + slot_w * 0.5, 0.0)])
        pts.extend([(id_ - 0.6, 0.0), (id_ - 0.6, dh), (0.0, dh)])
        parts.append(make_part(f"{prefix}-dz-{ci}", f"Col Divider {ci + 1}", "divider", pts, rot=(0.0, -math.pi * 0.5, 0.0), pos=(xpos + t * 0.5, t, t + 0.3)))
    return parts


def _shell_result(
    p: BoxParams,
    W: float,
    D: float,
    H: float,
    prefix: str,
    *,
    has_bottom: bool = True,
    has_top: bool = False,
    top_holes: list | None = None,
    front_holes: list | None = None,
    back_holes: list | None = None,
    side_holes: list | None = None,
    right_holes: list | None = None,
    extra_base_holes: list | None = None,
    extra_parts: list[Part] | None = None,
    cap_lid_h: float = 0.0,
    allow_dividers: bool = False,
) -> BoxResult:
    fit = FitSpec(p.t, p.kerf, p.clearance, p.finger)
    if p.inside_dims:
        W += 2 * p.t
        D += 2 * p.t
        H += (p.t if has_bottom else 0.0) + (p.t if has_top else 0.0)

    lid_opt = str(p.extra.get("lid_style", ""))
    if lid_opt == "none":
        cap_lid_h = 0.0
    elif lid_opt == "cap":
        cap_lid_h = clamp(float(p.extra.get("lid_height", cap_lid_h or 18.0)), 3 * p.t, H - p.t)
    elif lid_opt == "flat":
        cap_lid_h = 0.0
        has_top = True
    elif "lid_height" in p.extra and cap_lid_h > 0.1:
        cap_lid_h = clamp(float(p.extra.get("lid_height", cap_lid_h)), 3 * p.t, H - p.t)

    parts = build_box_shell(
        W, D, H, fit, p.joinery,
        vbox_lip=p.vbox_lip, vbox_crush_ribs=p.vbox_crush_ribs,
        tslot_screw_d=p.tslot_screw_d, tslot_nut_w=p.tslot_nut_w,
        has_bottom=has_bottom, has_top=has_top,
        front_holes=front_holes, side_holes=side_holes,
        top_holes=top_holes, extra_base_holes=extra_base_holes,
        cap_seat_h=cap_lid_h, prefix=prefix,
    )
    if cap_lid_h > 0.1:
        parts.extend(build_box_shell(
            W + 2 * p.t + 0.6, D + 2 * p.t + 0.6, cap_lid_h + p.t, fit, p.joinery,
            vbox_lip=p.vbox_lip, vbox_crush_ribs=p.vbox_crush_ribs,
            has_bottom=False, has_top=True, flip_half_lap=True,
            kind_wall="lid", kind_plate="lid",
            x_offset=-(p.t + 0.3), y_offset=H + p.t - cap_lid_h, z_offset=-(p.t + 0.3),
            prefix=f"{prefix}-lid",
        ))
    if allow_dividers and (p.cols > 1 or p.rows > 1):
        parts.extend(_egg_crate_dividers(W, D, H, p.t, p.cols, p.rows, p.divider_ratio, prefix))
    if extra_parts:
        parts.extend(extra_parts)
    iw, id_ = W - 2 * p.t, D - 2 * p.t
    ih = H - (p.t if has_bottom else 0.0) - (p.t if has_top else 0.0)
    return BoxResult(parts, [], _info(p, W, D, H + (p.t if cap_lid_h > 0.1 else 0.0), iw, id_, ih))


def _slotted_crossbar_stand(
    p: BoxParams,
    prefix: str,
    cheek_poly: list[tuple[float, float]],
    bars: list[tuple[str, float, float, float]],
    *,
    bar_extra_holes: list | None = None,
) -> BoxResult:
    """Two vertical side cheeks connected by perpendicular slotted crossbars."""
    fit = FitSpec(p.t, p.kerf, p.clearance, p.finger)
    W, D, H, t = p.W, p.D, p.H, p.t
    sw = fit.slot_thickness
    cheek_holes: list = []
    parts: list[Part] = []

    for i, (bname, bx, by, bw) in enumerate(bars):
        slot_l = min(bw * 0.55, max(8.0, bw - 8.0))
        cheek_holes.append(rect_pts(bx - slot_l * 0.5, by - sw * 0.5, slot_l, sw))
        y0 = (bw - slot_l) * 0.5
        y1 = y0 + slot_l
        bar_pts = [
            (t, 0.0), (W - t, 0.0), (W - t, y0), (W, y0), (W, y1), (W - t, y1),
            (W - t, bw), (t, bw), (t, y1), (0.0, y1), (0.0, y0), (t, y0),
        ]
        bholes = bar_extra_holes if (i == 0 and bar_extra_holes) else []
        parts.append(make_part(
            f"{prefix}-bar-{i}", bname, "divider", bar_pts, holes=bholes,
            rot=(math.pi * 0.5, 0.0, 0.0),
            pos=(0.0, by + t * 0.5, bx - bw * 0.5),
        ))

    parts.insert(0, make_part(
        f"{prefix}-left", "Left Cheek", "wall", cheek_poly, holes=cheek_holes,
        rot=(0.0, -math.pi * 0.5, 0.0), pos=(t, 0.0, 0.0),
    ))
    parts.insert(1, make_part(
        f"{prefix}-right", "Right Cheek", "wall", cheek_poly, holes=cheek_holes,
        rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0),
    ))
    return BoxResult(parts, [], _info(p, W, D, H, max(10.0, W - 2 * t), D, H))


def build_business_card_stand(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    lip_frac = clamp(float(p.extra.get("lip_pct", 36)) / 100.0, 0.2, 0.65)
    back_frac = clamp(float(p.extra.get("back_pct", 72)) / 100.0, 0.45, 0.88)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * back_frac, H), (D * 0.15, H * lip_frac), (0.0, H * lip_frac)]
    bars = [
        ("Base Deck", D * 0.50, p.t * 2.5, D * 0.72),
        ("Card Backstop", D * 0.78, H * 0.62, H * 0.42),
    ]
    return _slotted_crossbar_stand(p, "bcard-stand", cheek, bars)


def build_index_card_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    iw = W - 2 * t
    divs = []
    n_div = int(p.extra.get("dividers", 3))
    for i in range(n_div):
        z_pos = t + (D - 2 * t) * (i + 1) / (n_div + 1)
        dh = H * 0.82
        divs.append(make_part(
            f"idx-div-{i}", f"Card Divider {i + 1}", "divider",
            rect_pts(0.0, 0.0, iw - 0.6, dh),
            pos=(t + 0.3, t, z_pos),
        ))
    fh = [stadium_pts(W * 0.32, H * 0.62, W * 0.36, 14.0)] if p.extra.get("front_scoop", True) else []
    return _shell_result(p, W, D, H, "index-card", front_holes=fh, cap_lid_h=float(p.extra.get("lid_height", 18.0)), extra_parts=divs)


def build_pen_cup_hex(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 6))
    base_poly = regular_polygon_pts(R, R, R, sides, math.pi / sides)
    parts = [make_part("hexpen-base", "Polygon Base", "bottom", base_poly, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    if p.extra.get("has_lid", False):
        lid_poly = regular_polygon_pts(R + 2.5, R + 2.5, R + 2.5, sides, math.pi / sides)
        parts.append(make_part("hexpen-lid", "Cap Lid", "lid", lid_poly, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-2.5, H + t, -2.5)))
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = (2.0 * math.pi * i / sides) + math.pi / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"hexpen-wall-{i}", f"Facet Wall {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * (R - t), 2 * (R - t), H - t))


def build_angled_pen_rack(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    slope = clamp(float(p.extra.get("slope_pct", 30)) / 100.0, 0.15, 0.60)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.70, H), (0.0, H * slope)]
    bars = [
        ("Lower Cradle", D * 0.28, H * slope * 0.9, 28.0),
        ("Upper Cradle", D * 0.74, H * 0.70, 28.0),
    ]
    if p.extra.get("mid_bar", False):
        bars.insert(1, ("Mid Cradle", D * 0.51, H * (slope * 0.45 + 0.35), 24.0))
    return _slotted_crossbar_stand(p, "pen-rack", cheek, bars)


def build_laptop_stand(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    front_h = clamp(float(p.extra.get("front_pct", 24)) / 100.0, 0.12, 0.45)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.88, H), (0.0, H * front_h), (0.0, 0.0)]
    bars = [
        ("Front Lip Bar", D * 0.22, H * front_h * 0.9, 30.0),
        ("Mid Ventilation Bar", D * 0.56, H * 0.50, 38.0),
        ("Rear Support Bar", D * 0.86, H * 0.72, 32.0),
    ]
    return _slotted_crossbar_stand(p, "laptop-stand", cheek, bars)


def build_tablet_dock(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    slots = int(p.extra.get("slots", 2))
    slot_w = float(p.extra.get("slot_w", 16.0))
    th = [rounded_rect_pts(W * 0.12, 16.0 + i * ((D - 32.0 - slot_w) / max(1, slots - 1)) if slots > 1 else D * 0.5 - slot_w * 0.5, W * 0.76, slot_w, 4.0) for i in range(slots)]
    bh = [rounded_rect_pts(W * 0.28, H * 0.15, W * 0.44, H * 0.42, 5.0)] if p.extra.get("cable_arch", True) else []
    return _shell_result(p, W, D, H, "tablet-dock", has_top=True, top_holes=th, front_holes=bh)


def build_headphone_stand(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    base_h = float(p.extra.get("base_h", 26.0))
    stem_w = float(p.extra.get("stem_w", 34.0))
    cradle_w = float(p.extra.get("cradle_w", 74.0))
    stem = make_part("hp-stem", "Headphone Stem", "wall", rounded_rect_pts(0.0, 0.0, stem_w, H - base_h, 6.0), pos=((W - stem_w) * 0.5, base_h, D * 0.5 - t * 0.5))
    arch = make_part("hp-cradle", "Headband Cradle", "lid", stadium_pts(0.0, 0.0, cradle_w, 42.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=((W - cradle_w) * 0.5, H, D * 0.5 - 21.0))
    return _shell_result(p, W, D, base_h, "hp-base", extra_parts=[stem, arch], allow_dividers=True)


def build_usb_sd_organizer(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    n_usb = int(p.extra.get("usb_count", 5))
    n_sd = int(p.extra.get("sd_count", 4))
    th: list = []
    for i in range(n_usb):
        th.append(rect_pts(14.0 + i * ((W - 28.0) / max(1, n_usb)), 18.0, 14.0, 5.5))
    for i in range(n_sd):
        th.append(rect_pts(16.0 + i * ((W - 32.0) / max(1, n_sd)), D * 0.55, 25.0, 3.0))
    return _shell_result(p, W, D, H, "usb-sd", has_top=True, top_holes=th)


def build_mail_sorter(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    iw = W - 2 * t
    n_slots = int(p.extra.get("slots", 3))
    divs = [
        make_part(f"mail-div-{i}", f"Mail Partition {i + 1}", "divider", rect_pts(0.0, 0.0, iw - 0.6, H * (0.58 + 0.32 * (i + 1) / max(1, n_slots - 1))), pos=(t + 0.3, t, D * (i + 1) / n_slots))
        for i in range(n_slots - 1)
    ]
    return _shell_result(p, W, D, H, "mail-sorter", extra_parts=divs)


def build_desk_riser_drawer(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    shell = _shell_result(p, W, D, H, "riser-shell", has_top=True, front_holes=[rect_pts(t + 1.0, 0.0, W - 2 * t - 2.0, H - 2 * t - 1.0)]).parts
    dw, dd, dh = W - 2 * t - 4.0, D - 2 * t - 4.0, H - 2 * t - 4.0
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    hstyle = str(p.extra.get("handle_style", "stadium"))
    if hstyle == "circle":
        fh = [circle_pts(dw * 0.5, dh * 0.5, 9.0)]
    elif hstyle == "notch":
        fh = [rect_pts(dw * 0.35, dh * 0.65, dw * 0.30, dh * 0.35)]
    else:
        fh = [stadium_pts(dw * 0.35, dh * 0.45, dw * 0.30, 12.0)]
    drawer = build_box_shell(
        dw, dd, dh, fit, "finger", has_bottom=True, has_top=False,
        front_holes=fh, x_offset=t + 2.0, y_offset=t + 1.0, z_offset=t + 2.0, prefix="riser-drw",
    )
    if p.cols > 1 or p.rows > 1:
        drawer.extend(_egg_crate_dividers(dw, dd, dh, t, p.cols, p.rows, p.divider_ratio, "riser-drw"))
    return BoxResult(shell + drawer, [], _info(p, W, D, H, dw - 2 * t, dd - 2 * t, dh - t))


def build_stamp_carousel_rack(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    step_frac = clamp(float(p.extra.get("step_pct", 52)) / 100.0, 0.30, 0.72)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.65, H), (D * 0.65, H * step_frac), (0.0, H * step_frac)]
    bars = [
        ("Front Tier", D * 0.32, H * (step_frac - 0.07), D * 0.55),
        ("Rear Tier", D * 0.80, H * 0.88, D * 0.30),
    ]
    return _slotted_crossbar_stand(p, "stamp-rack", cheek, bars)


def build_cable_comb_rack(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    n_slots = int(p.extra.get("slots", 8))
    slot_w = float(p.extra.get("slot_w", 8.0))
    depth_frac = clamp(float(p.extra.get("slot_depth_pct", 65)) / 100.0, 0.35, 0.80)
    pitch = (W - 20.0) / max(1, n_slots)
    deck_d = max(12.0, D - t - 0.2)
    pts: list[tuple[float, float]] = [(0.0, 0.0), (W, 0.0), (W, deck_d)]
    for i in range(n_slots - 1, -1, -1):
        sx = 10.0 + i * pitch + pitch * 0.25
        sw = min(slot_w, pitch * 0.60)
        pts.extend([(sx + sw, deck_d), (sx + sw, deck_d * (1.0 - depth_frac)), (sx, deck_d * (1.0 - depth_frac)), (sx, deck_d)])
    pts.append((0.0, deck_d))
    comb = make_part("comb-top", "Cable Comb Deck", "lid", pts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, t + 0.2))
    holes = [circle_pts(18.0, H * 0.7, 2.5), circle_pts(W - 18.0, H * 0.7, 2.5)] if p.extra.get("wall_holes", True) else []
    back = make_part("comb-back", "Wall Mount Plate", "wall", rect_pts(0.0, 0.0, W, H), holes=holes, pos=(0.0, 0.0, 0.0))
    return BoxResult([back, comb], [], _info(p, W, D, H, W, D - t, H - t))


DESK_OFFICE_META: list[GeneratorMeta] = [
    GeneratorMeta("business_card_stand", "Business Card Stand", "Organizers", "Slanted desktop card display with stepped backstop", "Angled laser-cut business card easel.", "stand", {"W": 110, "D": 75, "H": 60, "lip_pct": 36, "back_pct": 72}, [ParamSpec("lip_pct", "Front Lip Height", "int", 36, 20, 65, 2, "%"), ParamSpec("back_pct", "Backrest Slope", "int", 72, 45, 88, 2, "%")], build_business_card_stand, supported_joinery=SPEC_ONLY),
    GeneratorMeta("index_card_box", "Index Card Filing Box", "Organizers", "3x5 / 4x6 index card box with tabbed dividers", "Card catalog box with divider plates and lid options.", "index", {"W": 140, "D": 210, "H": 95, "finger": 12, "dividers": 3, "lid_style": "cap", "lid_height": 18, "front_scoop": True}, [ParamSpec("dividers", "Divider Plates", "int", 3, 1, 10, 1), ParamSpec("lid_style", "Lid Style", "choice", "cap", choices=[("cap", "Cap Lid"), ("none", "Open Top"), ("flat", "Flat Top")]), ParamSpec("lid_height", "Lid Skirt Height", "float", 18, 10, 45, 1, "mm"), ParamSpec("front_scoop", "Front Thumb Scoop", "bool", True)], build_index_card_box, supported_joinery=VBOX_FINGER),
    GeneratorMeta("pen_cup_hex", "Polygonal Pen Cup", "Organizers", "Multi-sided faceted desktop pen & pencil holder", "Geometric polygonal pen cup with optional cap lid.", "hex", {"W": 96, "D": 96, "H": 110, "sides": 6, "has_lid": False}, [ParamSpec("sides", "Polygon Sides", "int", 6, 4, 12, 1), ParamSpec("has_lid", "Include Cap Lid", "bool", False)], build_pen_cup_hex, supported_joinery=SPEC_ONLY),
    GeneratorMeta("angled_pen_rack", "Angled Pen Display Rack", "Organizers", "Slanted fountain pen & brush display stand", "Stepped display rack for pens or brushes.", "rack", {"W": 160, "D": 120, "H": 110, "slope_pct": 30, "mid_bar": False}, [ParamSpec("slope_pct", "Front Height", "int", 30, 15, 60, 2, "%"), ParamSpec("mid_bar", "Add Middle Bar", "bool", False)], build_angled_pen_rack, supported_joinery=SPEC_ONLY),
    GeneratorMeta("laptop_stand", "Ventilated Laptop Stand", "Workshop", "Ergonomic angled laptop riser with airflow bars", "Slotted side cheeks with three structural crossbars.", "laptop", {"W": 240, "D": 230, "H": 120, "front_pct": 24}, [ParamSpec("front_pct", "Front Lip Height", "int", 24, 12, 45, 2, "%")], build_laptop_stand, supported_joinery=SPEC_ONLY),
    GeneratorMeta("tablet_dock", "Multi-Slot Tablet & Phone Dock", "Organizers", "Adjustable multi-bay charging dock", "Top-slotted dock holding phones and tablets upright.", "dock", {"W": 190, "D": 135, "H": 65, "finger": 12, "slots": 2, "slot_w": 16, "cable_arch": True}, [ParamSpec("slots", "Device Slots", "int", 2, 1, 4, 1), ParamSpec("slot_w", "Slot Width", "float", 16, 10, 26, 1, "mm"), ParamSpec("cable_arch", "Front Cable Arch", "bool", True)], build_tablet_dock, supported_joinery=ALL_J),
    GeneratorMeta("headphone_stand", "Headphone Stand & Tray", "Organizers", "Weighted valet base with upright headband cradle", "Desk stand combining a divided tray base with a tall cradle.", "headphone", {"W": 150, "D": 130, "H": 245, "finger": 12, "base_h": 26, "stem_w": 34, "cradle_w": 74}, [ParamSpec("base_h", "Tray Base Height", "float", 26, 18, 55, 2, "mm"), ParamSpec("stem_w", "Stem Width", "float", 34, 20, 60, 2, "mm"), ParamSpec("cradle_w", "Cradle Width", "float", 74, 48, 110, 2, "mm")], build_headphone_stand, supports_dividers=True, supported_joinery=ALL_J),
    GeneratorMeta("usb_sd_organizer", "USB & SD Card Caddy", "Workshop", "Precision-slotted tray for flash drives & SD cards", "Top deck with customizable USB-A and SD card slot counts.", "usb", {"W": 155, "D": 100, "H": 42, "finger": 10, "usb_count": 5, "sd_count": 4}, [ParamSpec("usb_count", "USB-A Slots", "int", 5, 2, 10, 1), ParamSpec("sd_count", "SD Card Slots", "int", 4, 2, 10, 1)], build_usb_sd_organizer, supported_joinery=ALL_J),
    GeneratorMeta("mail_sorter", "Tiered Mail Sorter", "Organizers", "Multi-slot graduated envelope & document organizer", "Desktop mail and bill sorter with adjustable bay count.", "mail", {"W": 230, "D": 140, "H": 135, "finger": 12, "slots": 3}, [ParamSpec("slots", "Envelope Bays", "int", 3, 2, 6, 1)], build_mail_sorter, supported_joinery=ALL_J),
    GeneratorMeta("desk_riser_drawer", "Desk Riser + Drawer", "Organizers", "Monitor shelf with divided pull-out drawer", "Elevated desk shelf housing a customizable pull-out drawer.", "drawer", {"W": 360, "D": 210, "H": 85, "finger": 14, "handle_style": "stadium"}, [ParamSpec("handle_style", "Drawer Pull", "choice", "stadium", choices=[("stadium", "Oval Pull"), ("notch", "Top Notch"), ("circle", "Finger Hole")])], build_desk_riser_drawer, supports_dividers=True, supported_joinery=ALL_J),
    GeneratorMeta("stamp_carousel_rack", "Stamp & Ink Pad Rack", "Organizers", "2-tier stepped shelf for stamps and ink pads", "Compact 2-level craft & office stamp organizer.", "stamp", {"W": 210, "D": 150, "H": 100, "step_pct": 52}, [ParamSpec("step_pct", "Lower Tier Height", "int", 52, 30, 72, 2, "%")], build_stamp_carousel_rack, supported_joinery=SPEC_ONLY),
    GeneratorMeta("cable_comb_rack", "Cable & Lead Comb Rack", "Workshop", "Wall-mounted slotted comb for USB & probe leads", "Keyhole-mounted rack with customizable slot count and width.", "comb", {"W": 240, "D": 65, "H": 55, "slots": 8, "slot_w": 8, "slot_depth_pct": 65, "wall_holes": True}, [ParamSpec("slots", "Comb Slots", "int", 8, 3, 16, 1), ParamSpec("slot_w", "Slot Width", "float", 8, 4, 20, 0.5, "mm"), ParamSpec("slot_depth_pct", "Slot Depth", "int", 65, 35, 80, 5, "%"), ParamSpec("wall_holes", "Wall Mount Holes", "bool", True)], build_cable_comb_rack, supported_joinery=SPEC_ONLY),
]
