"""Specialty Box Generators:
17. PolygonalBox      — N-sided regular polygon prism box (Pentagon, Hexagon, Octagon, ... 5-12 sides!)
18. SlantedDisplayBox — Angled-front retail / card display tray
19. SlopedConsole     — Sloped-top desktop electronics / control panel enclosure
20. BottleCarrier     — Divided bottle / craft tote with arched carry handle
"""
from __future__ import annotations

import math

from ..engine.geom import (
    clamp,
    dedupe,
    finger_edge_segs,
    flip_segs,
    make_part,
    panel_outline,
    rect_pts,
    regular_polygon_pts,
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 17. Polygonal Box (5 to 12 Sides — Hexagon, Octagon, etc.)
# ---------------------------------------------------------------------------

def build_polygonal_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    sides = int(clamp(float(p.get("sides", 6)), 5, 12))
    has_lid = bool(p.get("lid", True))
    W, _, H = resolve_dims(p, 2 * t, 2 * t, t)
    diameter = max(W, 60.0)
    H = max(H, 24.0)
    R_outer = diameter * 0.5
    # Inset radius where wall inner face sits
    lip = clamp(float(p.get("lip", 5.0)), max(3.0, t), 16.0)
    R_wall_out = R_outer - lip
    R_wall_in = R_wall_out - t / math.cos(math.pi / sides)
    # Chord length of each wall panel (outer face to fit cleanly without colliding at polygon corners!)
    apothem_in = R_wall_in * math.cos(math.pi / sides)
    wall_w = 2.0 * apothem_in * math.tan(math.pi / sides) - 0.15
    if wall_w < 12.0:
        wall_w = 12.0

    tab_w = clamp(min(fit.finger, wall_w * 0.45), 6.0, 22.0)
    tc = tab_centres(wall_w, tab_w, max(3.0, t), pitch_mult=2.2)
    slot_w = fit.slot_thickness
    slot_l = fit.slot_length(tab_w)

    # Base polygon plate with closed radial slots on all N sides!
    base_out = regular_polygon_pts(R_outer, R_outer, R_outer, sides, phase=math.pi / sides)
    base_holes: list[list[Pt]] = []

    def rot_rect(cx: float, cy: float, w: float, h: float, ang: float) -> list[Pt]:
        ca, sa = math.cos(ang), math.sin(ang)
        hw, hh = w * 0.5, h * 0.5
        corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
        return [(rr(cx + x * ca - y * sa), rr(cy + x * sa + y * ca)) for x, y in corners]

    apothem_mid = apothem_in + t * 0.5
    parts: list[Part] = []

    bot_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc]
    wall_out = panel_outline(wall_w, H, bottom=bot_tabs)

    for i in range(sides):
        # Edge normal angle pointing outward from center
        theta = 2.0 * math.pi * i / sides
        nx, ny = math.cos(theta), math.sin(theta)
        tx, ty = -ny, nx  # tangent along edge
        # Slot positions in plate 2D coords
        for c in tc:
            off = c - wall_w * 0.5
            sx = R_outer + nx * apothem_mid + tx * off
            sy = R_outer + ny * apothem_mid + ty * off
            base_holes.append(rot_rect(sx, sy, slot_l, slot_w, theta + math.pi * 0.5))

        # 3D wall placement: local +Z points inward (-nx, -ny in plate = (-nx, 0, -ny) in world),
        # local +X points along edge tangent!
        # Wait: plate has rot=(+pi/2, 0, 0), pos=(0, t, 0) -> plate (x, y) maps to world (x, z).
        # For wall rotated by ry around Y: local (u, v, z) -> (u*cos(ry) + z*sin(ry), v, -u*sin(ry) + z*cos(ry)).
        # We want local +X = (tx, 0, ty) and local +Z = (-nx, 0, -ny)? Check right-hand rule: X × Y = Z -> (tx,0,ty)×(0,1,0) = (-ty,0,tx) = (-nx,0,-ny)! YES!
        # Wait: cos(ry) = tx = -sin(theta), -sin(ry) = ty = cos(theta) => ry = theta + pi/2!
        ry = -theta - math.pi * 0.5
        # Corner of wall at u=0, z=0 sits at outer face (apothem_in + t) minus half wall_w along tangent:
        px = R_outer + nx * (apothem_in + t) - tx * (wall_w * 0.5)
        pz = R_outer + ny * (apothem_in + t) - ty * (wall_w * 0.5)
        parts.append(make_part(f"poly-wall-{i + 1}", f"Side {i + 1}", "wall", wall_out, rot=(0.0, ry, 0.0), pos=(px, t, pz)))

    parts.insert(0, make_part("poly-base", f"{sides}-Sided Base", "plate", base_out, base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)))

    total_h = t + H
    if has_lid:
        total_h = t + H + t
        lid_holes = [stadium_pts(R_outer, R_outer, min(28.0, R_outer * 0.4), min(10.0, R_outer * 0.16))]
        parts.append(make_part("poly-lid", f"{sides}-Sided Lid", "lid", base_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, total_h + 0.05, 0.0)))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(diameter, diameter, total_h, apothem_in * 2, apothem_in * 2, H))


POLYGONAL_PARAMS = [
    ParamSpec("sides", "Number of Sides", "int", 6, 5, 12, 1, tooltip="5=Pentagon, 6=Hexagon, 8=Octagon, 12=Dodecagon"),
    ParamSpec("lip", "Base Rim Lip", "float", 5.0, 3.0, 16.0, 0.5, "mm"),
    ParamSpec("lid", "Include Top Lid", "bool", True),
]


# ---------------------------------------------------------------------------
# 18. Slanted Display / Retail Card Tray
# ---------------------------------------------------------------------------

def build_slanted_display(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 60.0), max(D, 60.0), max(H, 40.0)
    front_h = clamp(float(p.get("front_height", H * 0.4)), 3 * t, H - 2 * t)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    fh = max(2.5 * t, front_h - t)

    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    fr_v_n = finger_edge_segs(fh, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    lr_v_bk = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    lr_v_fr = finger_edge_segs(fh, t, fit.finger, male=True, kerf_comp=fit.finger_comp)

    bottom_out = panel_outline(W, D, bottom=plate_x_n, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    front_out = panel_outline(W, fh, bottom=fb_h_male, right=fr_v_n, left=flip_segs(fr_v_n, fh))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, left=flip_segs(bk_v_n, ih))

    def make_slanted_side(front_is_right: bool) -> list[Pt]:
        pts: list[Pt] = [(0.0, 0.0)]
        for a, b, ins in sorted(lr_h_male, key=lambda s: s[0]):
            pts.extend([(a, 0.0), (a, ins), (b, ins), (b, 0.0)])
        pts.append((id_, 0.0))
        rv = lr_v_fr if front_is_right else lr_v_bk
        rh = fh if front_is_right else ih
        lh = ih if front_is_right else fh
        for a, b, ins in sorted(rv, key=lambda s: s[0]):
            pts.extend([(id_, a), (id_ - ins, a), (id_ - ins, b), (id_, b)])
        pts.append((id_, rh))
        pts.append((0.0, lh))
        lv = lr_v_bk if front_is_right else lr_v_fr
        for a, b, ins in sorted(lv, key=lambda s: s[0], reverse=True):
            pts.extend([(0.0, b), (ins, b), (ins, a), (0.0, a)])
        return dedupe(pts)

    parts: list[Part] = [
        make_part("disp-bottom", "Base Plate", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("disp-front", "Front Lip", "wall", front_out, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("disp-back", "Tall Back", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("disp-left", "Left Side", "wall", make_slanted_side(True), rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("disp-right", "Right Side", "wall", make_slanted_side(False), rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, ih))


SLANTED_DISPLAY_PARAMS = [
    ParamSpec("front_height", "Front Wall Height", "float", 35.0, 14.0, 200.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 19. Sloped Console / Electronics Enclosure
# ---------------------------------------------------------------------------

def build_sloped_console(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 80.0), max(D, 75.0), max(H, 45.0)
    front_h = clamp(float(p.get("front_height", H * 0.5)), 4 * t, H - 3 * t)
    vent = bool(p.get("vent_slots", True))

    # Build base slanted body first
    p_sub = BoxParams(W=W, D=D, H=H, t=t, kerf=p.kerf, clearance=p.clearance, finger=p.finger, extra={"front_height": front_h})
    base_res = build_sloped_body = build_slanted_display(p_sub)
    parts = list(base_res.parts)
    for pt in parts:
        pt.id = pt.id.replace("disp-", "con-")

    # Optional rear ventilation slots on back wall
    if vent:
        back_p = next(pt for pt in parts if pt.id == "con-back")
        ih = H - t
        n_v = max(3, min(10, int((W - 4 * t) / 14.0)))
        span = (W - 6 * t)
        for i in range(n_v):
            vx = 3 * t + span * (i + 0.5) / n_v
            back_p.holes.append(stadium_pts(vx, ih * 0.55, 4.0, min(28.0, ih * 0.45)))

    # Sloped top face resting cleanly on the slanted side walls!
    fh = max(2.5 * t, front_h - t)
    ih = H - t
    id_ = D - 2 * t
    slope_len = math.hypot(id_, ih - fh)
    slope_angle = math.atan2(ih - fh, id_)

    top_out = panel_outline(W, slope_len)
    # Place sloped top panel resting flush on top of the sloped sides (no overlap!)
    # Rotation around X: +pi/2 - slope_angle tilts the panel from front (y=t+fh) up to back (y=t+ih)
    rx = math.pi * 0.5 - slope_angle
    # Offset upward along normal by t so bottom face of lid touches top edges of walls
    ny = math.cos(slope_angle)
    nz = -math.sin(slope_angle)
    parts.append(make_part(
        "con-top", "Sloped Control Panel", "lid", top_out,
        rot=(rx, 0.0, 0.0),
        pos=(0.0, t + fh + t * ny + 0.1, t + t * nz),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H + t, W - 2 * t, id_, ih))


SLOPED_CONSOLE_PARAMS = [
    ParamSpec("front_height", "Front Panel Height", "float", 38.0, 16.0, 200.0, 1.0, "mm"),
    ParamSpec("vent_slots", "Rear Cooling Vents", "bool", True),
]


# ---------------------------------------------------------------------------
# 20. Bottle / Craft Tote Carrier (Divided + Arched Carry Handle)
# ---------------------------------------------------------------------------

def build_bottle_carrier(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 140.0), max(D, 110.0), max(H, 90.0)
    handle_h = clamp(float(p.get("handle_height", 95.0)), 40.0, 180.0)
    cols = max(2, int(p.cols) if p.cols > 1 else 3)

    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    slot_w = fit.slot_thickness
    div_tab = clamp(fit.finger * 0.8, 8.0, 16.0)
    sl = fit.slot_length(div_tab)
    base_holes: list[list[Pt]] = []

    # Center spine wall rises up by `handle_h` above the box with an ergonomic handle cutout!
    total_spine_h = ih + handle_h
    tc = tab_centres(iw, div_tab, max(6.0, 2 * t), pitch_mult=2.4)
    for c in tc:
        base_holes.append(rect_pts(t + c - sl * 0.5, D * 0.5 - slot_w * 0.5, sl, slot_w))

    # Build arched top handle profile for center spine
    pts: list[Pt] = [(0.0, 0.0)]
    for c in tc:
        a, b = c - div_tab * 0.5, c + div_tab * 0.5
        pts.extend([(a, 0.0), (a, -t), (b, -t), (b, 0.0)])
    pts.extend([(iw, 0.0), (iw, ih)])
    # Taper smoothly up to handle top
    grip_w = min(iw * 0.58, 125.0)
    x_l = (iw - grip_w) * 0.5
    x_r = iw - x_l
    pts.extend([(x_r, total_spine_h), (x_l, total_spine_h), (0.0, ih)])
    spine_holes = [stadium_pts(iw * 0.5, total_spine_h - min(24.0, handle_h * 0.3), min(grip_w * 0.72, 90.0), min(24.0, handle_h * 0.28))]

    # Cross dividers perpendicular to center spine
    xc = [t + iw * (i + 1) / cols for i in range(cols - 1)]
    div_h = ih * 0.85
    # Add slots in center spine for cross dividers? Wait: cross dividers sit on each side OR half-lap into spine!
    # Cleanest zero-overlap: two half-dividers OR half-lap slots in bottom of cross dividers + top of spine lower zone?
    # Even cleaner: cross dividers span each half (id_/2 - t/2 - 0.1) so they never overlap the tall spine handle!
    half_d = id_ * 0.5 - t * 0.5 - 0.15
    div_parts: list[Part] = []
    for i, x in enumerate(xc):
        for side_idx, z_start in enumerate((t, D * 0.5 + t * 0.5 + 0.15)):
            tc_h = tab_centres(half_d, min(div_tab, half_d * 0.45), 3.0, pitch_mult=2.2)
            bot_s = [(c - min(div_tab, half_d * 0.45) * 0.5, c + min(div_tab, half_d * 0.45) * 0.5, -t) for c in tc_h]
            d_sl = fit.slot_length(min(div_tab, half_d * 0.45))
            for c in tc_h:
                base_holes.append(rect_pts(x - slot_w * 0.5, z_start + half_d - c - d_sl * 0.5, slot_w, d_sl))
            div_parts.append(make_part(
                f"tote-div-{i}-{side_idx}", f"Divider {i + 1}{'F' if side_idx == 0 else 'B'}", "divider",
                panel_outline(half_d, div_h, bottom=bot_s),
                rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, z_start + half_d),
            ))

    parts = build_finger_box_shell(W, D, H, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, prefix="tote", extra_base_holes=base_holes, params=p)
    parts.append(make_part("tote-handle", "Center Handle Spine", "handle", dedupe(pts), spine_holes, rot=(0.0, 0.0, 0.0), pos=(t, t, D * 0.5 - t * 0.5)))
    parts.extend(div_parts)

    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, t + total_spine_h, iw, id_, ih))


BOTTLE_CARRIER_PARAMS = [
    ParamSpec("handle_height", "Handle Rise Above Box", "float", 90.0, 40.0, 180.0, 5.0, "mm"),
]
