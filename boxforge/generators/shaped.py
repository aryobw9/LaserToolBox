"""Shaped & Decorative Box Generators:
22. HeartBox       — Parametric curved Heart gift box with living-hinge wrap band
23. StarBox        — 5 to 8-pointed Star prism box with radial slotted facets
24. CoffinBox      — Classic tapered 6-sided Coffin / Relic box with lid
25. TaperedPlanter — Flared trapezoidal slanted-wall planter / lantern box
26. SlattedCrate   — Rustic open-slat wooden crate with interlocking corner posts
"""
from __future__ import annotations

import math

from ..engine.geom import (
    circle_pts,
    clamp,
    dedupe,
    finger_edge_segs,
    flip_segs,
    living_hinge_cuts,
    make_part,
    panel_outline,
    poly_perimeter,
    rect_pts,
    rounded_rect_pts,
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt


def _rot_rect(cx: float, cy: float, w: float, h: float, ang: float) -> list[Pt]:
    ca, sa = math.cos(ang), math.sin(ang)
    hw, hh = w * 0.5, h * 0.5
    corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    return [(rr(cx + x * ca - y * sa), rr(cy + x * sa + y * ca)) for x, y in corners]


def _heart_outline(W: float, D: float, segs: int = 72) -> list[Pt]:
    """Classic smooth parametric heart curve scaled to fit [0..W] × [0..D]."""
    raw: list[Pt] = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        x = 16.0 * (math.sin(a) ** 3)
        y = 13.0 * math.cos(a) - 5.0 * math.cos(2 * a) - 2.0 * math.cos(3 * a) - math.cos(4 * a)
        raw.append((x, y))
    x0 = min(p[0] for p in raw)
    x1 = max(p[0] for p in raw)
    y0 = min(p[1] for p in raw)
    y1 = max(p[1] for p in raw)
    sx = W / max(1e-3, x1 - x0)
    sy = D / max(1e-3, y1 - y0)
    return dedupe([((p[0] - x0) * sx, (p[1] - y0) * sy) for p in raw])


# ---------------------------------------------------------------------------
# 22. Heart Gift Box (Curved Base + Lid + Living-Hinge Wrap Wall)
# ---------------------------------------------------------------------------

def build_heart_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 80.0), max(D, 75.0), max(H, 24.0)
    has_lid = bool(p.get("lid", True))
    hinge_pitch = clamp(float(p.get("hinge_pitch", 2.2)), 1.4, 4.0)
    ih = H - (2 * t if has_lid else t)

    base_out = _heart_outline(W, D, segs=64)
    perim = poly_perimeter(base_out)
    # Continuous living-hinge wrap band spanning the full heart perimeter
    cuts = living_hinge_cuts(4.0, perim - 4.0, 0.0, ih, pitch=hinge_pitch, bridge=3.5)
    v_male = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    v_fem = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    wrap_out = panel_outline(perim, ih, right=v_male, left=flip_segs(v_fem, ih))

    parts: list[Part] = [
        make_part("heart-base", "Heart Base", "plate", base_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("heart-wrap", "Heart Living-Hinge Wall", "wall", wrap_out, cuts=cuts, rot=(0.0, 0.0, 0.0), pos=(0.0, t + 0.5, D + 14.0)),
    ]
    if has_lid:
        lid_holes = [circle_pts(W * 0.5, D * 0.52, clamp(min(W, D) * 0.06, 4.0, 10.0), 18)]
        parts.append(make_part("heart-lid", "Heart Lid", "lid", base_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)))

    warnings = ["Bend the living-hinge wall around the heart base and interlock the seam at the tip."]
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(W, D, H, W * 0.78, D * 0.78, ih))


HEART_BOX_PARAMS = [
    ParamSpec("lid", "Include Heart Lid", "bool", True),
    ParamSpec("hinge_pitch", "Kerf Slit Pitch", "float", 2.2, 1.4, 4.0, 0.1, "mm"),
]


# ---------------------------------------------------------------------------
# 23. Star Prism Box (5 to 8 Points)
# ---------------------------------------------------------------------------

def build_star_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    points = int(clamp(float(p.get("points", 5)), 5, 8))
    inner_ratio = clamp(float(p.get("inner_ratio", 0.52)), 0.38, 0.72)
    has_lid = bool(p.get("lid", True))
    W, _, H = resolve_dims(p, 2 * t, 2 * t, t)
    diameter = max(W, 110.0)
    H = max(H, 24.0)
    R_out = diameter * 0.5
    R_in = R_out * inner_ratio

    # Build star vertices (2 * points vertices, CCW)
    verts: list[Pt] = []
    n_v = points * 2
    for i in range(n_v):
        ang = -math.pi * 0.5 + 2.0 * math.pi * i / n_v
        rad = R_out if i % 2 == 0 else R_in
        verts.append((rr(R_out + rad * math.cos(ang)), rr(R_out + rad * math.sin(ang))))
    base_out = dedupe(verts)

    # Inset wall facets slightly inside each edge so facets never collide at star vertices!
    lip = max(3.5, t * 1.2)
    inset_frac = 0.24  # trim wall ends away from sharp tips/valleys
    base_holes: list[list[Pt]] = []
    parts: list[Part] = []

    slot_w = fit.slot_thickness
    for i in range(n_v):
        ax, ay = base_out[i]
        bx, by = base_out[(i + 1) % n_v]
        dx, dy = bx - ax, by - ay
        elen = math.hypot(dx, dy)
        if elen < 12.0:
            continue
        tx, ty = dx / elen, dy / elen
        # Inward normal for CCW polygon is (-ty, tx)
        nx_in, ny_in = -ty, tx
        tip_trim = max(elen * inset_frac, (lip + t) * 2.35)
        wall_w = max(8.0, elen - 2.0 * tip_trim)
        tab_w = clamp(min(fit.finger, wall_w * 0.48), 5.0, 16.0)
        tc = tab_centres(wall_w, tab_w, max(2.0, t * 0.6), pitch_mult=2.2)
        sl = fit.slot_length(tab_w)

        # Edge midpoint moved inward by (lip + t/2)
        mx = (ax + bx) * 0.5 + nx_in * (lip + t * 0.5)
        my = (ay + by) * 0.5 + ny_in * (lip + t * 0.5)
        ang = math.atan2(ty, tx)
        for c in tc:
            off = c - wall_w * 0.5
            sx = mx + tx * off
            sy = my + ty * off
            base_holes.append(_rot_rect(sx, sy, sl, slot_w, ang))

        bot_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc]
        wall_out = panel_outline(wall_w, H, bottom=bot_tabs)
        # 3D pose: local +X = (tx, 0, ty), local +Z = (nx_in, 0, ny_in)?
        # Wait: for Ry(ry), local +X = (cos(ry), 0, -sin(ry)) -> cos(ry)=tx, -sin(ry)=ty => ry = -atan2(ty, tx)
        # Check local +Z = (sin(ry), 0, cos(ry)) = (-ty, 0, tx) = (nx_in, 0, ny_in)! EXACT!
        ry = -ang
        px = (ax + bx) * 0.5 + nx_in * lip - tx * (wall_w * 0.5)
        pz = (ay + by) * 0.5 + ny_in * lip - ty * (wall_w * 0.5)
        parts.append(make_part(f"star-wall-{i + 1}", f"Star Facet {i + 1}", "wall", wall_out, rot=(0.0, ry, 0.0), pos=(px, t, pz)))

    parts.insert(0, make_part("star-base", f"{points}-Point Star Base", "plate", base_out, base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)))
    total_h = t + H
    if has_lid:
        total_h = t + H + t
        lid_holes = [circle_pts(R_out, R_out, clamp(R_in * 0.16, 4.0, 10.0), 18)]
        parts.append(make_part("star-lid", f"{points}-Point Star Lid", "lid", base_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, total_h + 0.05, 0.0)))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(diameter, diameter, total_h, R_in * 1.6, R_in * 1.6, H))


STAR_BOX_PARAMS = [
    ParamSpec("points", "Star Points", "int", 5, 5, 8, 1),
    ParamSpec("inner_ratio", "Inner Valley Ratio", "float", 0.54, 0.42, 0.72, 0.02),
    ParamSpec("lid", "Include Star Lid", "bool", True),
]


# ---------------------------------------------------------------------------
# 24. Coffin / Tapered Hex Relic Box
# ---------------------------------------------------------------------------

def build_coffin_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 90.0), max(D, 150.0), max(H, 30.0)
    shoulder_pos = clamp(float(p.get("shoulder", 0.68)), 0.55, 0.8)
    has_lid = bool(p.get("lid", True))

    top_w = W * 0.56
    bot_w = W * 0.44
    sh_y = D * shoulder_pos
    # Classic 6-sided coffin outline (CCW)
    base_out = dedupe([
        ((W - bot_w) * 0.5, 0.0),
        ((W + bot_w) * 0.5, 0.0),
        (W, sh_y),
        ((W + top_w) * 0.5, D),
        ((W - top_w) * 0.5, D),
        (0.0, sh_y),
    ])

    lip = max(4.0, t * 1.3)
    slot_w = fit.slot_thickness
    base_holes: list[list[Pt]] = []
    parts: list[Part] = []

    for i in range(6):
        ax, ay = base_out[i]
        bx, by = base_out[(i + 1) % 6]
        dx, dy = bx - ax, by - ay
        elen = math.hypot(dx, dy)
        tx, ty = dx / elen, dy / elen
        nx_in, ny_in = -ty, tx
        trim = max(lip * 1.4, t * 2.2)
        wall_w = max(10.0, elen - 2.0 * trim)
        tab_w = clamp(min(fit.finger, wall_w * 0.45), 6.0, 18.0)
        tc = tab_centres(wall_w, tab_w, max(2.5, t), pitch_mult=2.2)
        sl = fit.slot_length(tab_w)

        mx = (ax + bx) * 0.5 + nx_in * (lip + t * 0.5)
        my = (ay + by) * 0.5 + ny_in * (lip + t * 0.5)
        ang = math.atan2(ty, tx)
        for c in tc:
            off = c - wall_w * 0.5
            base_holes.append(_rot_rect(mx + tx * off, my + ty * off, sl, slot_w, ang))

        bot_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc]
        wall_out = panel_outline(wall_w, H, bottom=bot_tabs)
        ry = -ang
        px = (ax + bx) * 0.5 + nx_in * lip - tx * (wall_w * 0.5)
        pz = (ay + by) * 0.5 + ny_in * lip - ty * (wall_w * 0.5)
        parts.append(make_part(f"coffin-wall-{i + 1}", f"Wall {i + 1}", "wall", wall_out, rot=(0.0, ry, 0.0), pos=(px, t, pz)))

    parts.insert(0, make_part("coffin-base", "Coffin Base", "plate", base_out, base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)))
    total_h = t + H
    if has_lid:
        total_h = t + H + t
        parts.append(make_part("coffin-lid", "Coffin Lid", "lid", base_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, total_h + 0.05, 0.0)))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, total_h, W - 2 * (lip + t), D - 2 * (lip + t), H))


COFFIN_BOX_PARAMS = [
    ParamSpec("shoulder", "Shoulder Position", "float", 0.68, 0.55, 0.8, 0.02),
    ParamSpec("lid", "Include Coffin Lid", "bool", True),
]


# ---------------------------------------------------------------------------
# 25. Tapered / Flared Planter & Lantern Box
# ---------------------------------------------------------------------------

def build_tapered_planter(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 80.0), max(D, 80.0), max(H, 55.0)
    flare = clamp(float(p.get("flare", 18.0)), 4.0, min(W, D) * 0.3)
    drain = bool(p.get("drain_hole", True))

    # Bottom plate is narrower by `2 * flare` than top opening W × D
    bw = max(40.0, W - 2.0 * flare)
    bd = max(40.0, D - 2.0 * flare)
    slant_h = math.hypot(H, flare)
    tilt = math.atan2(flare, H)  # outward tilt angle from vertical

    def trap_panel(w_bot: float, w_top: float, h: float) -> list[Pt]:
        dx = (w_top - w_bot) * 0.5
        return dedupe([(dx, 0.0), (dx + w_bot, 0.0), (w_top, h), (0.0, h)])

    # Trim inner pair cleanly so flared corners never collide at any material thickness!
    t_clear = t / max(0.5, math.cos(tilt)) + 0.5
    fb_out = trap_panel(bw - 0.4, W - 0.4, slant_h)
    lr_out = trap_panel(max(16.0, bd - 2 * t_clear), max(24.0, D - 2 * t_clear), slant_h)
    base_holes = [circle_pts(bw * 0.5, bd * 0.5, clamp(min(bw, bd) * 0.1, 4.0, 12.0), 20)] if drain else []

    # Exact XYZ Euler rotations so all 4 walls flare OUTWARD symmetrically around the base plate!
    parts: list[Part] = [
        make_part("planter-base", "Base Plate", "plate", rounded_rect_pts(0.0, 0.0, bw, bd, 2.0), base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(flare, t, flare)),
        make_part("planter-front", "Front Wall", "wall", fb_out, rot=(-tilt, 0.0, 0.0), pos=(0.2, t + 0.15, flare - t_clear)),
        make_part("planter-back", "Back Wall", "wall", fb_out, rot=(-tilt, math.pi, 0.0), pos=(W - 0.2, t + 0.15, flare + bd + t_clear)),
        make_part("planter-left", "Left Wall", "wall", lr_out, rot=(-math.pi * 0.5, math.pi * 0.5 - tilt, math.pi * 0.5), pos=(flare - t_clear, t + 0.15, D - t_clear)),
        make_part("planter-right", "Right Wall", "wall", lr_out, rot=(-math.pi * 0.5, -(math.pi * 0.5 - tilt), -math.pi * 0.5), pos=(flare + bw + t_clear, t + 0.15, t_clear)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, t + H, bw - 2 * t, bd - 2 * t, H))


TAPERED_PLANTER_PARAMS = [
    ParamSpec("flare", "Outward Flare (per side)", "float", 18.0, 4.0, 60.0, 1.0, "mm"),
    ParamSpec("drain_hole", "Center Drainage / Cord Hole", "bool", True),
]


# ---------------------------------------------------------------------------
# 26. Rustic Slatted Wooden Crate (Interlocking Corner Posts + Open Slats)
# ---------------------------------------------------------------------------

def build_slatted_crate(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    slats = int(clamp(float(p.get("slats", 3)), 2, 5))
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 120.0), max(D, 90.0), max(H, 60.0)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t

    slat_h = max(10.0, (ih * 0.72) / slats)
    gap_y = (ih - slats * slat_h) / max(1, slats)
    post_w = max(12.0, min(24.0, min(W, D) * 0.12))
    slot_w = fit.slot_thickness

    # Base plate with 4 corner post slots
    base_holes: list[list[Pt]] = []
    tab_p = min(post_w * 0.55, 12.0)
    sl_p = fit.slot_length(tab_p)
    for px in (t + post_w * 0.5, W - t - post_w * 0.5):
        for pz in (t * 0.5, D - t * 0.5):
            base_holes.append(rect_pts(px - sl_p * 0.5, pz - slot_w * 0.5, sl_p, slot_w))

    # Build Front/Back slat rails & Left/Right slat rails (tabbed into the 4 vertical corner posts? Even cleaner:
    # 2 full-height End Frames (Left & Right) with horizontal slat cutouts + Front/Back slats with finger tabs!)
    # Let's build the iconic 4-sided slatted crate:
    # - Base plate (with finger notches on all 4 edges)
    # - 2 Left/Right slotted ladder walls (full height with slatted window cutouts!)
    # - 2 Front/Back slatted ladder walls (full height with slatted window cutouts!)
    # That gives rock-solid laser-cut strength, true finger-joint assembly, AND authentic open-slat look!
    from .basic import build_finger_box_shell

    front_holes: list[list[Pt]] = []
    side_holes: list[list[Pt]] = []
    # Cut horizontal open slat gaps cleanly between slats (keeping corner posts `post_w` solid!)
    for k in range(slats - 1):
        gy0 = (k + 1) * slat_h + k * gap_y
        gy1 = gy0 + gap_y
        if gy1 - gy0 >= 4.0 and W - 2 * post_w >= 16.0:
            front_holes.append(rounded_rect_pts(post_w, gy0, W - 2 * post_w, gy1 - gy0, min(2.0, (gy1 - gy0) * 0.3)))
        if gy1 - gy0 >= 4.0 and id_ - 2 * post_w >= 16.0:
            side_holes.append(rounded_rect_pts(post_w, gy0, id_ - 2 * post_w, gy1 - gy0, min(2.0, (gy1 - gy0) * 0.3)))

    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="crate",
        front_holes=front_holes, side_holes=side_holes, params=p,
    )
    # Copy front slat cutouts to back wall too (shifted if VBox outer ears)!
    back_p = next(pt for pt in parts if pt.id == "crate-back")
    lip_shift = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    back_p.holes.extend([[(px + lip_shift, py) for px, py in h] for h in front_holes])
    extra_w = 2.0 * lip_shift
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, ih))


SLATTED_CRATE_PARAMS = [
    ParamSpec("slats", "Horizontal Slats", "int", 3, 2, 5, 1),
]
