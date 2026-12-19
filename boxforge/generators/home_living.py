"""Home, Living & Specialty Box Generators (Expanding Library to 45 Total):
38. TreasureChest     — Rectangular base + vaulted domed living-hinge lid with side arches
39. MatchboxSleeve    — Open-ended outer sleeve + snug push-through inner sliding tray
40. TeaDispenser      — Vertical multi-column gravity tea-bag / packet dispenser tower
41. MonitorRiser      — Heavy-duty reinforced desk monitor stand with keyboard cubby
42. SpiceRack         — Multi-shelf countertop/wall spice rack with front retaining rails
43. CoasterCaddy      — Set of N matching coasters + compact slotted tabletop holder
44. GameInsert        — Board-game organizer tray with scooped finger wells & dividers
45. GeometricLantern  — Decorative lattice cutout luminaire / candle lantern box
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
    rect_pts,
    regular_polygon_pts,
    rounded_rect_pts,
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 38. Domed Treasure Chest (Base + Arched Vaulted Lid)
# ---------------------------------------------------------------------------

def build_treasure_chest(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 100.0), max(D, 75.0), max(H, 65.0)
    arch_r = clamp(float(p.get("arch_height", D * 0.38)), 16.0, D * 0.5)
    base_h = max(3.5 * t, H - arch_r)
    hinge_pitch = clamp(float(p.get("hinge_pitch", 2.2)), 1.4, 4.0)

    # Lower chest body (supports Finger / VBox Outer Ears / T-Slot!)
    parts = build_finger_box_shell(
        W, D, base_h, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="chest", params=p,
    )

    # Two arched end-ribs sitting on top of the chest sides (y = base_h + 0.15)
    segs = 18
    arch_pts: list[Pt] = [(0.0, 0.0), (D, 0.0)]
    for i in range(segs + 1):
        a = math.pi * i / segs
        x = D * 0.5 + (D * 0.5) * math.cos(a)
        y = arch_r * math.sin(a)
        arch_pts.append((rr(x), rr(y)))
    arch_out = dedupe(arch_pts)

    # Living-hinge vaulted dome cover (arc length of semi-ellipse)
    arc_len = math.pi * (0.5 * D * 0.5 + 0.5 * arch_r) * 1.02
    dome_cuts = living_hinge_cuts(4.0, arc_len - 4.0, 0.0, W, pitch=hinge_pitch, bridge=3.5)
    dome_out = rect_pts(0.0, 0.0, arc_len, W)

    lip_x = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    parts.append(make_part("chest-arch-l", "Left Dome Arch", "lid", arch_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, base_h + 0.15, D)))
    parts.append(make_part("chest-arch-r", "Right Dome Arch", "lid", arch_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, base_h + 0.15, 0.0)))
    parts.append(make_part("chest-dome", "Vaulted Lid Wrap", "lid", dome_out, cuts=dome_cuts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, base_h + arch_r + t + 0.3, D + lip_x + 12.0)))

    warnings = ["Bend the vaulted living-hinge wrap over the two arched end-ribs."]
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(W + 2 * lip_x, D + 2 * lip_x, base_h + arch_r + t, W - 2 * t, D - 2 * t, base_h + arch_r - t))


TREASURE_CHEST_PARAMS = [
    ParamSpec("arch_height", "Dome Arch Rise", "float", 36.0, 16.0, 90.0, 2.0, "mm"),
    ParamSpec("hinge_pitch", "Dome Slit Pitch", "float", 2.2, 1.4, 4.0, 0.1, "mm"),
]


# ---------------------------------------------------------------------------
# 39. Matchbox Sleeve & Push-Through Sliding Tray
# ---------------------------------------------------------------------------

def build_matchbox_sleeve(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 65.0), max(D, 75.0), max(H, 32.0)
    slip = max(0.6, fit.slip_gap + 0.3)

    # Outer sleeve: open at FRONT (z=0) and BACK (z=D) -> Bottom, Top, Left, Right!
    id_ = D
    ih = H - 2 * t
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    plate_out = panel_outline(W, D, right=plate_z_n, left=flip_segs(plate_z_n, D))
    side_out = panel_outline(id_, ih, bottom=lr_h_male, top=flip_segs(lr_h_male, id_))

    # Thumb-push semicircle cutout on top/bottom sleeve front edge (clean interior hole near front)
    top_holes = [circle_pts(W * 0.5, min(16.0, D * 0.2), clamp(W * 0.11, 5.0, 12.0), 18)] if W > 40 else []

    parts: list[Part] = [
        make_part("mb-bottom", "Sleeve Bottom", "plate", plate_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("mb-top", "Sleeve Top", "lid", plate_out, top_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)),
        make_part("mb-left", "Sleeve Left", "wall", side_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D)),
        make_part("mb-right", "Sleeve Right", "wall", side_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, 0.0)),
    ]

    # Inner push-through tray (open-top finger box sitting snugly inside sleeve!)
    tw = W - 2 * (t + slip)
    td = D - 1.0
    th = ih - 2 * slip
    tray_parts = build_finger_box_shell(
        tw, td, th, t, min(fit.finger, 10.0), fit.finger_comp,
        has_top=False, has_bottom=True, prefix="tray",
        x_offset=t + slip, y_offset=t + slip, z_offset=0.5,
        kind_wall="drawer", kind_plate="drawer",
    )
    parts.extend(tray_parts)
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, tw - 2 * t, td - 2 * t, th - t))


# ---------------------------------------------------------------------------
# 40. Tea Bag / Packet Dispenser Tower
# ---------------------------------------------------------------------------

def build_tea_dispenser(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    bays = int(clamp(float(p.get("bays", 3)), 1, 6))
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W = max(W, bays * 52.0 + 2 * t)
    D = max(D, 75.0)
    H = max(H, 130.0)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t

    # Cut lower front packet-grab arch cutouts (one per bay!)
    front_holes: list[list[Pt]] = []
    bay_w = iw / bays
    grab_w = max(14.0, bay_w - 2 * t - 8.0)
    grab_h = clamp(ih * 0.24, 20.0, 42.0)
    for i in range(bays):
        cx = t + bay_w * (i + 0.5)
        front_holes.append(rounded_rect_pts(cx - grab_w * 0.5, 6.0, grab_w, grab_h, 4.0))

    # Internal vertical bay dividers
    base_holes: list[list[Pt]] = []
    div_parts: list[Part] = []
    div_tab = clamp(fit.finger * 0.8, 6.0, 14.0)
    slot_w = fit.slot_thickness
    sl = fit.slot_length(div_tab)
    for i in range(bays - 1):
        x = t + bay_w * (i + 1)
        tc = tab_centres(id_, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
        bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
        for c in tc:
            base_holes.append(rect_pts(x - slot_w * 0.5, D - t - c - sl * 0.5, slot_w, sl))
        div_parts.append(make_part(
            f"tea-div-{i + 1}", f"Bay Divider {i + 1}", "divider",
            panel_outline(id_, ih - 1.0, bottom=bot_segs),
            rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, D - t),
        ))

    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="tea",
        front_holes=front_holes, extra_base_holes=base_holes, params=p,
    )
    parts.extend(div_parts)

    # Lift-off refill lid
    lip_x = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    lw, ld = W + 2 * lip_x, D + 2 * lip_x
    lid_holes = [stadium_pts(lw * 0.5, ld * 0.5, min(32.0, iw * 0.35), 10.0)]
    parts.append(make_part(
        "tea-lid", "Refill Lid", "lid",
        rounded_rect_pts(0.0, 0.0, lw, ld, 3.0), lid_holes,
        rot=(math.pi * 0.5, 0.0, 0.0), pos=(-lip_x, H + t + 0.1, -lip_x),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(lw, ld, H + t, iw, id_, ih))


TEA_DISPENSER_PARAMS = [
    ParamSpec("bays", "Tea Bag Columns", "int", 3, 1, 6, 1),
]


# ---------------------------------------------------------------------------
# 41. Desk Monitor Riser with Keyboard Cubby
# ---------------------------------------------------------------------------

def build_monitor_riser(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 0.0, 0.0, 0.0)
    W, D, H = max(W, 280.0), max(D, 160.0), max(H, 65.0)
    slot_w = fit.slot_thickness
    tab_w = clamp(fit.finger, 10.0, 24.0)
    sl = fit.slot_length(tab_w)
    leg_inset = clamp(W * 0.06, 12.0, 32.0)
    leg_h = H - t

    # Top deck with closed through-slots for Left Leg, Right Leg, and Rear Spine!
    tc_z = tab_centres(D, tab_w, max(12.0, 2 * t), pitch_mult=2.4)
    tc_x = tab_centres(W - 2 * leg_inset - 2 * t, tab_w, max(12.0, 2 * t), pitch_mult=2.4)
    top_holes: list[list[Pt]] = []
    for cz in tc_z:
        top_holes.append(rect_pts(leg_inset + (t - slot_w) * 0.5, cz - sl * 0.5, slot_w, sl))
        top_holes.append(rect_pts(W - leg_inset - t + (t - slot_w) * 0.5, cz - sl * 0.5, slot_w, sl))
    spine_z = D - max(18.0, D * 0.14)
    for cx in tc_x:
        top_holes.append(rect_pts(leg_inset + t + cx - sl * 0.5, spine_z + (t - slot_w) * 0.5, sl, slot_w))

    top_out = rounded_rect_pts(0.0, 0.0, W, D, 5.0)
    leg_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc_z]
    leg_out = panel_outline(D, leg_h, top=flip_segs(leg_tabs, D))

    # Rear stiffening spine (with center cable pass-through hole!)
    spine_w = W - 2 * leg_inset - 2 * t - 0.2
    spine_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc_x]
    spine_out = panel_outline(spine_w, leg_h * 0.65, top=flip_segs(spine_tabs, spine_w))
    spine_holes = [stadium_pts(spine_w * 0.5, leg_h * 0.3, min(70.0, spine_w * 0.3), min(22.0, leg_h * 0.3))]

    parts: list[Part] = [
        make_part("riser-top", "Monitor Deck", "plate", top_out, top_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)),
        make_part("riser-leg-l", "Left Leg", "wall", leg_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(leg_inset, 0.0, D)),
        make_part("riser-leg-r", "Right Leg", "wall", leg_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W - leg_inset, 0.0, 0.0)),
        make_part("riser-spine", "Rear Support Spine", "divider", spine_out, spine_holes, rot=(0.0, 0.0, 0.0), pos=(leg_inset + t + 0.1, leg_h * 0.35, spine_z)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, spine_w, D, leg_h))


# ---------------------------------------------------------------------------
# 42. Multi-Shelf Spice Rack with Guard Rails
# ---------------------------------------------------------------------------

def build_spice_rack(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    shelves = int(clamp(float(p.get("shelves", 2)), 2, 4))
    W, D, H = resolve_dims(p, 2 * t, t, 0.0)
    W, D, H = max(W, 140.0), max(D, 65.0), max(H, shelves * 75.0)
    iw = W - 2 * t
    id_ = D - t
    slot_w = fit.slot_thickness
    tab_w = clamp(min(fit.finger, id_ * 0.4), 8.0, 18.0)
    sl = fit.slot_length(tab_w)
    rail_h = clamp(float(p.get("rail_height", 18.0)), 10.0, 35.0)

    tc_z = tab_centres(id_, tab_w, max(6.0, t * 2.0), pitch_mult=2.2)
    shelf_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc_z]
    shelf_out = panel_outline(iw, id_, right=shelf_tabs, left=flip_segs(shelf_tabs, id_))

    rail_tab = [(rail_h * 0.2, rail_h * 0.8, -t)]
    rail_out = panel_outline(iw, rail_h, right=rail_tab, left=flip_segs(rail_tab, rail_h))
    sl_r = fit.slot_length(rail_h * 0.6)

    left_holes: list[list[Pt]] = []
    right_holes: list[list[Pt]] = []
    parts: list[Part] = []

    bay_h = H / shelves
    for k in range(shelves):
        sy = k * bay_h + t
        ry = sy + 14.0
        for c in tc_z:
            left_holes.append(rect_pts(id_ - c - sl * 0.5, sy - t + (t - slot_w) * 0.5, sl, slot_w))
            right_holes.append(rect_pts(c - sl * 0.5, sy - t + (t - slot_w) * 0.5, sl, slot_w))
        left_holes.append(rect_pts(id_ - t * 1.5 - slot_w * 0.5, ry + (rail_h - sl_r) * 0.5, slot_w, sl_r))
        right_holes.append(rect_pts(t * 1.5 - slot_w * 0.5, ry + (rail_h - sl_r) * 0.5, slot_w, sl_r))

        parts.append(make_part(f"spice-shelf-{k + 1}", f"Shelf {k + 1}", "plate", shelf_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, sy, 0.0)))
        parts.append(make_part(f"spice-rail-{k + 1}", f"Guard Rail {k + 1}", "panel", rail_out, rot=(0.0, 0.0, 0.0), pos=(t, ry, t)))

    side_out = rounded_rect_pts(0.0, 0.0, id_, H, 4.0)
    back_out = rounded_rect_pts(0.0, 0.0, W, H, 4.0)
    back_holes = [circle_pts(W * 0.2, H - 14.0, 3.0, 16), circle_pts(W * 0.8, H - 14.0, 3.0, 16)]

    parts.insert(0, make_part("spice-back", "Backplate", "wall", back_out, back_holes, rot=(0.0, math.pi, 0.0), pos=(W, 0.0, D)))
    parts.insert(1, make_part("spice-left", "Left Side", "wall", side_out, left_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, 0.0, id_)))
    parts.insert(2, make_part("spice-right", "Right Side", "wall", side_out, right_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0)))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, H))


SPICE_RACK_PARAMS = [
    ParamSpec("shelves", "Number of Shelves", "int", 2, 2, 4, 1),
    ParamSpec("rail_height", "Front Guard Rail Height", "float", 18.0, 10.0, 35.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 43. Coaster Set + Slotted Tabletop Caddy
# ---------------------------------------------------------------------------

def build_coaster_caddy(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    count = int(clamp(float(p.get("coasters", 6)), 2, 10))
    shape = str(p.get("shape", "hex"))
    cd = clamp(p.W, 70.0, 130.0)
    slip = max(1.2, fit.slip_gap + 0.8)

    # Holder interior sized snugly around the coaster stack
    iw = cd + 2 * slip
    id_ = cd + 2 * slip
    stack_h = count * (t + 0.4) + 6.0
    W = iw + 2 * t
    D = id_ + 2 * t
    H = max(stack_h + t, 30.0)

    parts = build_finger_box_shell(
        W, D, H, t, min(fit.finger, 10.0), fit.finger_comp,
        has_top=False, has_bottom=True, prefix="caddy", params=p,
    )
    # Add front thumb-grab slot so coasters lift out easily
    front_p = next(pt for pt in parts if pt.id == "caddy-front")
    lip_x = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    front_p.holes.append(stadium_pts(lip_x + W * 0.5, (H - t) * 0.55, min(28.0, iw * 0.35), min(14.0, (H - t) * 0.4)))

    # Generate N coasters stacked neatly inside the caddy in 3D!
    if shape == "round":
        c_out = circle_pts(cd * 0.5, cd * 0.5, cd * 0.5, 36)
    elif shape == "square":
        c_out = rounded_rect_pts(0.0, 0.0, cd, cd, 8.0)
    else:
        c_out = regular_polygon_pts(cd * 0.5, cd * 0.5, cd * 0.5, 6, phase=math.pi / 6.0)

    for i in range(count):
        cy = t + 0.4 + (i + 1) * (t + 0.35)
        parts.append(make_part(
            f"coaster-{i + 1}", f"Coaster {i + 1}", "lid", c_out,
            rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + slip, cy, t + slip),
        ))

    extra_w = 2.0 * lip_x
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, H - t))


COASTER_CADDY_PARAMS = [
    ParamSpec("coasters", "Number of Coasters", "int", 6, 2, 10, 1),
    ParamSpec("shape", "Coaster Shape", "choice", "hex", choices=[("hex", "Hexagon"), ("round", "Round"), ("square", "Rounded Square")]),
]


# ---------------------------------------------------------------------------
# 44. Board-Game Box Organizer Insert
# ---------------------------------------------------------------------------

def build_game_insert(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 140.0), max(D, 120.0), max(H, 32.0)
    cols = max(2, int(p.cols) if p.cols > 1 else 3)
    rows = max(1, int(p.rows) if p.rows > 1 else 2)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    hd = clamp(p.divider_ratio * ih, max(12.0, 3 * t), ih - 0.5)
    slot_w = fit.slot_thickness
    div_tab = clamp(fit.finger * 0.8, 6.0, 16.0)
    sl = fit.slot_length(div_tab)

    xc = [t + iw * (i + 1) / cols for i in range(cols - 1)]
    zc = [t + id_ * (j + 1) / rows for j in range(rows - 1)] if rows > 1 else []

    base_holes: list[list[Pt]] = []
    div_parts: list[Part] = []

    for j, z in enumerate(zc):
        tc = tab_centres(iw, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
        bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
        top_raw = [(x - t - slot_w * 0.5, x - t + slot_w * 0.5, hd * 0.5 + 0.05) for x in xc]
        for c in tc:
            base_holes.append(rect_pts(t + c - sl * 0.5, z - slot_w * 0.5, sl, slot_w))
        div_parts.append(make_part(f"ins-div-x-{j + 1}", f"Row Divider {j + 1}", "divider", panel_outline(iw, hd, bottom=bot_segs, top=flip_segs(top_raw, iw)), rot=(0.0, 0.0, 0.0), pos=(t, t, z - t * 0.5)))

    for i, x in enumerate(xc):
        if rows > 1:
            bot_segs = [(D - t - z - slot_w * 0.5, D - t - z + slot_w * 0.5, hd * 0.5 + 0.05) for z in zc]
        else:
            tc = tab_centres(id_, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
            bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
            for c in tc:
                base_holes.append(rect_pts(x - slot_w * 0.5, D - t - c - sl * 0.5, slot_w, sl))
        div_parts.append(make_part(f"ins-div-y-{i + 1}", f"Col Divider {i + 1}", "divider", panel_outline(id_, hd, bottom=bot_segs), rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, D - t)))

    # Add weight-saving & finger-lift circular cutouts on bottom under each well? Clean solid base + finger pulls on sides!
    side_holes = [stadium_pts(id_ * 0.5, ih * 0.65, min(42.0, id_ * 0.35), min(14.0, ih * 0.3))] if ih > 28 else []
    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="insert",
        side_holes=side_holes, extra_base_holes=base_holes, params=p,
    )
    parts.extend(div_parts)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, ih))


# ---------------------------------------------------------------------------
# 45. Decorative Geometric Cutout Lantern / Luminaire
# ---------------------------------------------------------------------------

def build_geometric_lantern(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 90.0), max(D, 90.0), max(H, 120.0)
    pattern = str(p.get("pattern", "diamond"))
    iw, id_, ih = W - 2 * t, D - 2 * t, H - 2 * t

    def lattice_holes(pw: float, ph: float) -> list[list[Pt]]:
        holes: list[list[Pt]] = []
        margin = max(14.0, 3.0 * t)
        uw, uh = pw - 2 * margin, ph - 2 * margin
        if uw < 20 or uh < 20:
            return holes
        if pattern == "arch":
            holes.append(stadium_pts(pw * 0.5, ph * 0.5, min(uw, uh * 0.72), uh, segs=14))
        elif pattern == "honeycomb":
            r = clamp(min(uw, uh) * 0.16, 6.0, 16.0)
            nx = max(2, int(uw / (r * 2.5)))
            ny = max(2, int(uh / (r * 2.3)))
            for j in range(ny):
                for i in range(nx):
                    cx = margin + uw * (i + 0.5) / nx
                    cy = margin + uh * (j + 0.5) / ny
                    holes.append(regular_polygon_pts(cx, cy, r * 0.88, 6))
        else:
            # Diamond lattice grid
            nx = max(2, min(4, int(uw / 24.0)))
            ny = max(2, min(5, int(uh / 24.0)))
            dw = (uw / nx) * 0.74
            dh = (uh / ny) * 0.74
            for j in range(ny):
                for i in range(nx):
                    cx = margin + uw * (i + 0.5) / nx
                    cy = margin + uh * (j + 0.5) / ny
                    holes.append(dedupe([(cx, cy - dh * 0.5), (cx + dw * 0.5, cy), (cx, cy + dh * 0.5), (cx - dw * 0.5, cy)]))
        return holes

    f_holes = lattice_holes(W, ih)
    s_holes = lattice_holes(id_, ih)
    top_holes = [circle_pts(W * 0.5, D * 0.5, clamp(min(iw, id_) * 0.22, 12.0, 34.0), 24)]
    base_holes = [circle_pts(W * 0.5, D * 0.5, 6.0, 16)]  # LED cord / tea-light center hole

    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=True, has_bottom=True, prefix="lantern",
        front_holes=f_holes, side_holes=s_holes, top_holes=top_holes, extra_base_holes=base_holes,
        params=p,
    )
    # Mirror front lattice cutouts onto back wall too!
    back_p = next(pt for pt in parts if pt.id == "lantern-back")
    lip_x = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    back_p.holes.extend([[(px + lip_x, py) for px, py in h] for h in f_holes])
    extra_w = 2.0 * lip_x
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, ih))


GEOMETRIC_LANTERN_PARAMS = [
    ParamSpec("pattern", "Window Lattice Style", "choice", "diamond", choices=[("diamond", "Diamond Grid"), ("honeycomb", "Honeycomb Hex"), ("arch", "Tall Arch")]),
]
