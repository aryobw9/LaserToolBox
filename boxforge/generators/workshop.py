"""Workshop, Desk & Gaming Organizer Generators:
32. PaintRack        — Multi-row circular-hole organizer (paints, essential oils, vials, spices)
33. WallPocket       — Keyhole wall-mounted mail / tool / key pocket
34. FileHolder       — Tall angled magazine / folder / vinyl desk organizer
35. DeviceStand      — Interlocking slotted laptop / tablet / book stand
36. DiceTower        — Tabletop gaming dice tower with 2 internal baffles + catch tray
37. BatteryDispenser — Gravity-fed vertical battery hopper (AA / AAA / 18650) with ramp
"""
from __future__ import annotations

import math

from ..engine.geom import (
    circle_pts,
    clamp,
    dedupe,
    finger_edge_segs,
    flip_segs,
    make_part,
    panel_outline,
    rect_pts,
    rounded_rect_pts,
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 32. Paint / Bottle / Vial Rack (Multi-Row Circular-Hole Organizer)
# ---------------------------------------------------------------------------

def build_paint_rack(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    hole_d = clamp(float(p.get("hole_d", 28.0)), 10.0, 80.0)
    cols = max(2, int(p.cols) if p.cols > 1 else 5)
    rows = max(1, int(p.rows) if p.rows > 1 else 2)
    spacing = max(5.0, float(p.get("spacing", 8.0)))

    # Auto-compute minimum outer footprint for the grid, or use user W/D if larger
    min_iw = cols * hole_d + (cols + 1) * spacing
    min_id = rows * hole_d + (rows + 1) * spacing
    W = max(p.W, min_iw + 2 * t)
    D = max(p.D, min_id + 2 * t)
    H = max(p.H, 45.0)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t

    # Perforated top deck sits at y = t + ih * 0.72 (with side tabs into Left/Right walls!)
    deck_y = t + ih * 0.72
    slot_w = fit.slot_thickness
    tab_w = clamp(fit.finger, 8.0, 18.0)
    sl = fit.slot_length(tab_w)
    tc = tab_centres(id_, tab_w, max(5.0, t * 2.0), pitch_mult=2.2)

    deck_holes: list[list[Pt]] = []
    for r_i in range(rows):
        cy = id_ * (r_i + 0.5) / rows
        for c_i in range(cols):
            cx = iw * (c_i + 0.5) / cols
            deck_holes.append(circle_pts(cx, cy, hole_d * 0.5, 24))

    side_tabs = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in tc]
    deck_out = panel_outline(iw, id_, right=side_tabs, left=flip_segs(side_tabs, id_))

    # Open-front & open-back rack frame (base + 2 end walls + perforated deck)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)

    base_out = panel_outline(W, D, right=plate_z_n, left=flip_segs(plate_z_n, D))
    side_out = panel_outline(id_, ih, bottom=lr_h_male)

    left_holes = [rect_pts(id_ - c - sl * 0.5, deck_y - 2 * t + (t - slot_w) * 0.5, sl, slot_w) for c in tc]
    right_holes = [rect_pts(c - sl * 0.5, deck_y - 2 * t + (t - slot_w) * 0.5, sl, slot_w) for c in tc]

    parts: list[Part] = [
        make_part("rack-base", "Rack Base", "plate", base_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("rack-left", "Left Support", "wall", side_out, left_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("rack-right", "Right Support", "wall", side_out, right_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
        make_part("rack-deck", f"Hole Deck ({cols}×{rows})", "lid", deck_out, deck_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, deck_y, t)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, ih))


PAINT_RACK_PARAMS = [
    ParamSpec("hole_d", "Bottle Hole Diameter", "float", 28.0, 10.0, 80.0, 1.0, "mm"),
    ParamSpec("spacing", "Min Hole Spacing", "float", 8.0, 4.0, 25.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 33. Wall-Mounted Mail / Key / Tool Pocket
# ---------------------------------------------------------------------------

def build_wall_pocket(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 120.0), max(D, 42.0), max(H, 100.0)
    back_rise = clamp(float(p.get("back_rise", 40.0)), 18.0, 100.0)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    back_h = ih + back_rise

    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_v_male = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    fb_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)

    bottom_out = panel_outline(W, D, bottom=plate_x_n, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    # Front wall with top scoop cutout
    scoop_w = clamp(iw * 0.45, 28.0, 90.0)
    scoop_d = clamp(ih * 0.22, 12.0, 32.0)
    front_out = panel_outline(W, ih, bottom=fb_h_male, right=fb_v_n, top=flip_segs([(W * 0.5 - scoop_w * 0.5, W * 0.5 + scoop_w * 0.5, scoop_d)], W), left=flip_segs(fb_v_n, ih))
    # Tall backplate with 2 mounting screw holes in the upper rise!
    back_v_l = [(back_h - b, back_h - a, ins) for a, b, ins in fb_v_n]
    back_out = panel_outline(W, back_h, bottom=fb_h_male, right=fb_v_n, left=back_v_l)
    mount_y = ih + back_rise * 0.55
    back_holes = [
        circle_pts(W * 0.22, mount_y, 3.0, 16),
        circle_pts(W * 0.78, mount_y, 3.0, 16),
    ]
    lr_out = panel_outline(id_, ih, bottom=lr_h_male, right=lr_v_male, left=flip_segs(lr_v_male, ih))

    parts: list[Part] = [
        make_part("wp-bottom", "Pocket Base", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("wp-front", "Scooped Front", "wall", front_out, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("wp-back", "Mounting Backplate", "wall", back_out, back_holes, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("wp-left", "Left Side", "wall", lr_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("wp-right", "Right Side", "wall", lr_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, t + back_h, iw, id_, ih))


WALL_POCKET_PARAMS = [
    ParamSpec("back_rise", "Mounting Tab Height", "float", 38.0, 18.0, 100.0, 2.0, "mm"),
]


# ---------------------------------------------------------------------------
# 34. Magazine / File / Vinyl Holder
# ---------------------------------------------------------------------------

def build_file_holder(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 65.0), max(D, 160.0), max(H, 160.0)
    front_h = clamp(float(p.get("front_height", H * 0.42)), 40.0, H - 30.0)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    fh = front_h - t
    top_flat = id_ * 0.35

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
    front_holes = [circle_pts(W * 0.5, fh * 0.55, clamp(min(iw, fh) * 0.16, 8.0, 14.0), 20)]
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, left=flip_segs(bk_v_n, ih))

    def make_side(front_is_right: bool) -> list[Pt]:
        pts: list[Pt] = [(0.0, 0.0)]
        for a, b, ins in sorted(lr_h_male, key=lambda s: s[0]):
            pts.extend([(a, 0.0), (a, ins), (b, ins), (b, 0.0)])
        pts.append((id_, 0.0))
        rv = lr_v_fr if front_is_right else lr_v_bk
        rh = fh if front_is_right else ih
        for a, b, ins in sorted(rv, key=lambda s: s[0]):
            pts.extend([(id_, a), (id_ - ins, a), (id_ - ins, b), (id_, b)])
        pts.append((id_, rh))
        if front_is_right:
            pts.extend([(top_flat, ih), (0.0, ih)])
        else:
            pts.extend([(id_ - top_flat, ih), (0.0, fh)])
        lv = lr_v_bk if front_is_right else lr_v_fr
        for a, b, ins in sorted(lv, key=lambda s: s[0], reverse=True):
            pts.extend([(0.0, b), (ins, b), (ins, a), (0.0, a)])
        return dedupe(pts)

    parts: list[Part] = [
        make_part("file-bottom", "Base Plate", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("file-front", "Front Spine", "wall", front_out, front_holes, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("file-back", "Back Wall", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("file-left", "Left Cheek", "wall", make_side(True), rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("file-right", "Right Cheek", "wall", make_side(False), rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, ih))


FILE_HOLDER_PARAMS = [
    ParamSpec("front_height", "Front Spine Height", "float", 105.0, 40.0, 260.0, 5.0, "mm"),
]


# ---------------------------------------------------------------------------
# 35. Laptop / Tablet / Book Stand (Interlocking Slotted Frame)
# ---------------------------------------------------------------------------

def build_device_stand(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 0.0, 0.0, 0.0)
    W, D, H = max(W, 120.0), max(D, 140.0), max(H, 60.0)
    lip_h = clamp(float(p.get("lip_height", 18.0)), 8.0, 35.0)
    slot_w = fit.slot_thickness

    # Two triangular side legs with front hook lip + 2 cross-braces locking them together via half-lap slots!
    def make_leg(mirror: bool) -> list[Pt]:
        # Right leg (u=0 front, u=D back): low front hook rising to back height H
        if not mirror:
            pts = [
                (0.0, 0.0), (D, 0.0), (D, H),
                (14.0, lip_h * 0.65), (14.0, lip_h * 0.65 + lip_h),
                (0.0, lip_h * 0.65 + lip_h),
            ]
            # Cut 2 bottom half-lap slots for cross braces at u = D*0.32 and u = D*0.76
            return dedupe(pts)
        pts = [
            (0.0, 0.0), (D, 0.0), (D, lip_h * 0.65 + lip_h),
            (D - 14.0, lip_h * 0.65 + lip_h), (D - 14.0, lip_h * 0.65),
            (0.0, H),
        ]
        return dedupe(pts)

    # Cross braces sit at z1 = D*0.35 and z2 = D*0.78, spanning W with tabs entering closed slots in the 2 legs!
    z1, z2 = D * 0.35, D * 0.78
    bh1 = max(14.0, min(H * 0.38, 28.0))
    bh2 = max(18.0, min(H * 0.55, 42.0))
    leg_inset = W * 0.14
    span_x = W - 2 * leg_inset - 2 * t
    tab_h1, tab_h2 = bh1 * 0.55, bh2 * 0.55
    sl1, sl2 = fit.slot_length(tab_h1), fit.slot_length(tab_h2)

    right_leg_holes = [
        rect_pts(z1 - slot_w * 0.5, (bh1 - sl1) * 0.5 + 3.0, slot_w, sl1),
        rect_pts(z2 - slot_w * 0.5, (bh2 - sl2) * 0.5 + 4.0, slot_w, sl2),
    ]
    left_leg_holes = [
        rect_pts(D - z1 - slot_w * 0.5, (bh1 - sl1) * 0.5 + 3.0, slot_w, sl1),
        rect_pts(D - z2 - slot_w * 0.5, (bh2 - sl2) * 0.5 + 4.0, slot_w, sl2),
    ]

    b1_tabs = [((bh1 - tab_h1) * 0.5, (bh1 + tab_h1) * 0.5, -t)]
    b2_tabs = [((bh2 - tab_h2) * 0.5, (bh2 + tab_h2) * 0.5, -t)]
    brace1_out = panel_outline(span_x, bh1, right=b1_tabs, left=flip_segs(b1_tabs, bh1))
    brace2_out = panel_outline(span_x, bh2, right=b2_tabs, left=flip_segs(b2_tabs, bh2))
    brace2_holes = [stadium_pts(span_x * 0.5, bh2 * 0.5, min(span_x * 0.45, 70.0), min(bh2 * 0.4, 16.0))]

    parts: list[Part] = [
        make_part("stand-leg-l", "Left Stand Leg", "wall", make_leg(True), left_leg_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(leg_inset, 0.0, D)),
        make_part("stand-leg-r", "Right Stand Leg", "wall", make_leg(False), right_leg_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W - leg_inset, 0.0, 0.0)),
        make_part("stand-brace-1", "Front Cross Brace", "divider", brace1_out, rot=(0.0, 0.0, 0.0), pos=(leg_inset + t, 3.0, z1 - t * 0.5)),
        make_part("stand-brace-2", "Rear Cable Brace", "divider", brace2_out, brace2_holes, rot=(0.0, 0.0, 0.0), pos=(leg_inset + t, 4.0, z2 - t * 0.5)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, span_x, D, H))


DEVICE_STAND_PARAMS = [
    ParamSpec("lip_height", "Front Retention Lip", "float", 18.0, 8.0, 35.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 36. Tabletop Dice Tower (2 Internal Angled Baffles + Integrated Catch Tray)
# ---------------------------------------------------------------------------

def build_dice_tower(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 70.0), max(D, 150.0), max(H, 140.0)
    tower_d = clamp(float(p.get("tower_depth", D * 0.44)), 55.0, D * 0.65)
    tray_h = clamp(float(p.get("tray_height", 28.0)), 18.0, H * 0.35)

    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    t_id = tower_d - t  # interior depth of tower shaft (back zone)
    tray_z = D - tower_d  # world Z where front wall of tower drops down
    exit_h = max(32.0, tray_h + 14.0)  # open arch at bottom of tower front wall so dice roll out!
    slot_w = fit.slot_thickness

    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    fr_v_n = finger_edge_segs(tray_h, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    lr_v_bk = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    lr_v_fr = finger_edge_segs(tray_h, t, fit.finger, male=True, kerf_comp=fit.finger_comp)

    bottom_out = panel_outline(W, D, bottom=plate_x_n, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    tray_front_out = panel_outline(W, tray_h, bottom=fb_h_male, right=fr_v_n, left=flip_segs(fr_v_n, tray_h))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, left=flip_segs(bk_v_n, ih))

    # L-shaped Left & Right full-profile walls (tall tower at back, low catch-tray sides at front!)
    def make_tower_side(front_is_right: bool) -> list[Pt]:
        pts: list[Pt] = [(0.0, 0.0)]
        for a, b, ins in sorted(lr_h_male, key=lambda s: s[0]):
            pts.extend([(a, 0.0), (a, ins), (b, ins), (b, 0.0)])
        pts.append((id_, 0.0))
        rv = lr_v_fr if front_is_right else lr_v_bk
        rh = tray_h if front_is_right else ih
        for a, b, ins in sorted(rv, key=lambda s: s[0]):
            pts.extend([(id_, a), (id_ - ins, a), (id_ - ins, b), (id_, b)])
        pts.append((id_, rh))
        if front_is_right:
            # back is u=0..t_id (height ih), front is u=t_id..id_ (height tray_h)
            pts.extend([(t_id, tray_h), (t_id, ih), (0.0, ih)])
        else:
            # front is u=0..id_-t_id (height tray_h), back is u=id_-t_id..id_ (height ih)
            pts.extend([(id_ - t_id, ih), (id_ - t_id, tray_h), (0.0, tray_h)])
        lv = lr_v_bk if front_is_right else lr_v_fr
        for a, b, ins in sorted(lv, key=lambda s: s[0], reverse=True):
            pts.extend([(0.0, b), (ins, b), (ins, a), (0.0, a)])
        return dedupe(pts)

    # Tower Front Drop Wall (spans iw between side walls, inset inside tall shaft so slots stay strictly inside side walls!)
    drop_inset = max(t + 2.0, 5.0)
    drop_u_l = t_id - drop_inset
    drop_u_r = id_ - t_id + drop_inset
    drop_z = D - t - drop_u_l - t * 0.5
    drop_h = max(25.0, ih - exit_h)
    drop_tabs = [(drop_h * 0.25, drop_h * 0.75, -t)]
    drop_out = panel_outline(iw, drop_h, right=drop_tabs, left=flip_segs(drop_tabs, drop_h))
    sl_d = fit.slot_length(drop_h * 0.5)
    left_holes = [rect_pts(drop_u_l - slot_w * 0.5, exit_h + (drop_h - sl_d) * 0.5, slot_w, sl_d)]
    right_holes = [rect_pts(drop_u_r - slot_w * 0.5, exit_h + (drop_h - sl_d) * 0.5, slot_w, sl_d)]

    # 2 Internal Angled Dice Baffles (fitted inside the shaft between back wall and drop panel!)
    shaft_clear = max(18.0, drop_u_l - t * 0.5 - 2.0)
    baf_len = shaft_clear * 0.72
    baf_ang = math.radians(28.0)
    baf_out = panel_outline(iw - 0.4, baf_len)
    y_b1 = t + ih * 0.68
    y_b2 = t + exit_h * 0.85

    parts: list[Part] = [
        make_part("dice-bottom", "Tower & Tray Base", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("dice-tray-front", "Tray Front Lip", "wall", tray_front_out, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("dice-back", "Tower Back Wall", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("dice-left", "Left Side Wall", "wall", make_tower_side(True), left_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("dice-right", "Right Side Wall", "wall", make_tower_side(False), right_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
        make_part("dice-drop", "Tower Front Panel", "wall", drop_out, rot=(0.0, 0.0, 0.0), pos=(t, t + exit_h, drop_z)),
        make_part("dice-baffle-1", "Upper Baffle", "divider", baf_out, rot=(math.pi * 0.5 - baf_ang, 0.0, 0.0), pos=(t + 0.2, y_b1, D - t - baf_len * math.cos(baf_ang) - 1.5)),
        make_part("dice-baffle-2", "Lower Ramp", "divider", baf_out, rot=(math.pi * 0.5 + baf_ang, 0.0, 0.0), pos=(t + 0.2, y_b2, drop_z + t + 1.5)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, ih))


DICE_TOWER_PARAMS = [
    ParamSpec("tower_depth", "Tower Shaft Depth", "float", 72.0, 50.0, 120.0, 2.0, "mm"),
    ParamSpec("tray_height", "Catch Tray Wall Height", "float", 28.0, 16.0, 60.0, 2.0, "mm"),
]


# ---------------------------------------------------------------------------
# 37. Gravity Battery Dispenser (AA / AAA / 18650 Vertical Hopper)
# ---------------------------------------------------------------------------

def build_battery_dispenser(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    bat = str(p.get("battery", "AA"))
    # Battery length (width inside) and diameter
    specs = {"AA": (52.5, 15.0), "AAA": (46.5, 11.2), "18650": (68.0, 19.2)}
    bat_len, bat_d = specs.get(bat, (52.5, 15.0))
    lanes = int(clamp(float(p.get("lanes", 2)), 1, 4))

    iw = lanes * bat_len + (lanes - 1) * t
    W = max(p.W if not p.inside_dims else iw + 2 * t, iw + 2 * t)
    D = max(p.D, bat_d * 3.8 + 2 * t)
    H = max(p.H, bat_d * 8.0 + t)
    id_, ih = D - 2 * t, H - t

    # Open-top vertical hopper with low front grab tray (height = bat_d * 1.4) + angled gravity ramp!
    tray_h = max(16.0, bat_d * 1.35)
    parts = build_finger_box_shell(W, D, H, t, min(fit.finger, 10.0), fit.finger_comp, has_top=False, has_bottom=True, prefix="bat", params=p)
    # Cut large viewing/grab window in front wall!
    front_p = next(pt for pt in parts if pt.id == "bat-front")
    lip_shift = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    win_w = max(16.0, W - 4 * t - 8.0)
    win_h = max(24.0, ih - tray_h - 14.0)
    if win_w > 12 and win_h > 14:
        front_p.holes.append(rounded_rect_pts(lip_shift + (W - win_w) * 0.5, tray_h + 6.0, win_w, win_h, 4.0))

    # Internal angled gravity ramp guiding batteries smoothly to the front tray!
    ramp_len = max(20.0, id_ - 4.0)
    ramp_ang = math.radians(16.0)
    ramp_out = panel_outline(W - 2 * t - 0.3, ramp_len)
    parts.append(make_part(
        "bat-ramp", "Gravity Feed Ramp", "divider", ramp_out,
        rot=(math.pi * 0.5 - ramp_ang, 0.0, 0.0),
        pos=(t + 0.15, t + 4.0, t + 2.0),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, W - 2 * t, id_, ih))


BATTERY_DISPENSER_PARAMS = [
    ParamSpec("battery", "Battery Cell Size", "choice", "AA", choices=[("AA", "AA (50.5mm)"), ("AAA", "AAA (44.5mm)"), ("18650", "18650 Li-Ion (65mm)")]),
    ParamSpec("lanes", "Parallel Columns", "int", 2, 1, 4, 1),
]
