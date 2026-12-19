"""Organizer & Storage Generators:
13. DrawerCabinet  — Outer cabinet sleeve + 1 to 6 stackable sliding drawers with pulls
14. StackableBin   — Open-front scoop parts bin with interlocking stacking feet/notches
15. PenCaddy       — Multi-height stepped desktop pen & tool organizer
16. TieredStand    — Multi-tier slotted display riser / spice / craft stand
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
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 13. Drawer Cabinet (Outer Shell + N Sliding Drawers)
# ---------------------------------------------------------------------------

def build_drawer_cabinet(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    n_drawers = int(clamp(float(p.get("drawers", 2)), 1, 6))
    W, D, H = resolve_dims(p, 2 * t, t, 2 * t)
    W, D = max(W, 60.0), max(D, 60.0)
    H = max(H, n_drawers * (6 * t + 10.0) + 2 * t)
    slip = max(0.6, fit.slip_gap + 0.35)

    iw = W - 2 * t
    id_ = D - t  # open front!
    ih = H - 2 * t

    # Outer cabinet: bottom, top, back, left, right (NO front wall!)
    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=0.0, end_pad=t)
    lr_v_male = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)

    plate_out = panel_outline(W, D, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, top=flip_segs(fb_h_male, W), left=flip_segs(bk_v_n, ih))
    # Left wall: u=0 is back (z=D-t), u=id_ is front (z=0)
    left_out = panel_outline(id_, ih, bottom=lr_h_male, top=flip_segs(lr_h_male, id_), left=flip_segs(lr_v_male, ih))
    # Right wall: u=0 is front (z=0), u=id_ is back (z=D-t)
    right_out = panel_outline(id_, ih, bottom=lr_h_male, right=lr_v_male, top=flip_segs(lr_h_male, id_))

    parts: list[Part] = [
        make_part("cab-bottom", "Cabinet Bottom", "plate", plate_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("cab-top", "Cabinet Top", "plate", plate_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)),
        make_part("cab-back", "Cabinet Back", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("cab-left", "Cabinet Left", "wall", left_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("cab-right", "Cabinet Right", "wall", right_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, 0.0)),
    ]

    # Shelves between drawers + individual drawer boxes!
    bay_h = (ih - (n_drawers - 1) * t) / n_drawers
    dw = iw - 2 * slip
    dd = id_ - slip
    dh = max(4 * t, bay_h - 1.5 * slip)
    slot_w = fit.slot_thickness
    shelf_tab = clamp(fit.finger, 8.0, 18.0)
    sl = fit.slot_length(shelf_tab)

    left_p = next(pt for pt in parts if pt.id == "cab-left")
    right_p = next(pt for pt in parts if pt.id == "cab-right")

    for k in range(n_drawers):
        by = t + k * (bay_h + t)
        if k > 0:
            # Horizontal divider shelf tabbed into Left & Right cabinet walls
            sy = by - t
            tc = tab_centres(id_, shelf_tab, max(6.0, 2 * t), pitch_mult=2.4)
            s_tabs = [(c - shelf_tab * 0.5, c + shelf_tab * 0.5, -t) for c in tc]
            shelf_out = panel_outline(iw, id_, right=s_tabs, left=flip_segs(s_tabs, id_))
            for c in tc:
                # Left wall u = id_ - c (back is u=0, front is u=id_)
                left_p.holes.append(rect_pts(id_ - c - sl * 0.5, sy - t + (t - slot_w) * 0.5, sl, slot_w))
                right_p.holes.append(rect_pts(c - sl * 0.5, sy - t + (t - slot_w) * 0.5, sl, slot_w))
            parts.append(make_part(f"cab-shelf-{k}", f"Shelf {k}", "divider", shelf_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, by, 0.0)))

        # Drawer k: open-top finger box with front finger pull!
        pull_h = min(16.0, (dh - t) * 0.35)
        pull_w = min(65.0, (dw - 2 * t) * 0.45)
        f_holes = [stadium_pts(dw * 0.5, (dh - t) * 0.55, pull_w, pull_h)] if dw > 35 and (dh - t) > 20 else []
        d_parts = build_finger_box_shell(
            dw, dd, dh, t, min(fit.finger, 12.0), fit.finger_comp,
            has_top=False, has_bottom=True, prefix=f"drw{k + 1}",
            x_offset=t + slip, y_offset=by + slip * 0.4, z_offset=0.0,
            kind_wall="drawer", kind_plate="drawer", front_holes=f_holes,
        )
        parts.extend(d_parts)

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, dw - 2 * t, dd - 2 * t, dh - t))


DRAWER_CABINET_PARAMS = [
    ParamSpec("drawers", "Number of Drawers", "int", 2, 1, 6, 1),
]


# ---------------------------------------------------------------------------
# 14. Stackable Parts Bin (Open-Front Scoop + Interlocking Stacking Feet)
# ---------------------------------------------------------------------------

def build_stackable_bin(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 60.0), max(D, 75.0), max(H, 45.0)
    front_ratio = clamp(float(p.get("front_ratio", 0.48)), 0.25, 0.8)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    fh = max(3 * t, ih * front_ratio)
    scoop_x = id_ * 0.35  # horizontal run of angled top front slope

    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    fr_v_n = finger_edge_segs(fh, t, fit.finger, male=False, kerf_comp=fit.finger_comp)

    bottom_out = panel_outline(W, D, bottom=plate_x_n, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    front_out = panel_outline(W, fh, bottom=fb_h_male, right=fr_v_n, left=flip_segs(fr_v_n, fh))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, left=flip_segs(bk_v_n, ih))

    # Sloped Side Wall (built cleanly with bottom fingers, back vertical fingers, front vertical fingers, angled top + stacking notch!)
    lr_v_bk = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    lr_v_fr = finger_edge_segs(fh, t, fit.finger, male=True, kerf_comp=fit.finger_comp)

    def make_side(front_is_right: bool) -> list[Pt]:
        pts: list[Pt] = [(0.0, 0.0)]
        # Bottom edge fingers
        for a, b, ins in sorted(lr_h_male, key=lambda s: s[0]):
            pts.extend([(a, 0.0), (a, ins), (b, ins), (b, 0.0)])
        pts.append((id_, 0.0))

        # Right vertical edge
        rv = lr_v_fr if front_is_right else lr_v_bk
        rh = fh if front_is_right else ih
        for a, b, ins in sorted(rv, key=lambda s: s[0]):
            pts.extend([(id_, a), (id_ - ins, a), (id_ - ins, b), (id_, b)])
        pts.append((id_, rh))

        # Top edge (sloped scoop + subtle stacking notch on flat rear section)
        if front_is_right:
            # right=front (fh), left=back (ih)
            pts.append((id_ - scoop_x, ih))
            pts.append((0.0, ih))
        else:
            # right=back (ih), left=front (fh)
            pts.append((scoop_x, ih))
            pts.append((0.0, fh))

        # Left vertical edge (descending from top to 0)
        lv = lr_v_bk if front_is_right else lr_v_fr
        for a, b, ins in sorted(lv, key=lambda s: s[0], reverse=True):
            pts.extend([(0.0, b), (ins, b), (ins, a), (0.0, a)])
        return dedupe(pts)

    left_out = make_side(front_is_right=True)
    right_out = make_side(front_is_right=False)

    parts: list[Part] = [
        make_part("bin-bottom", "Bin Bottom", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("bin-front", "Low Front Wall", "wall", front_out, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("bin-back", "Tall Back Wall", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("bin-left", "Left Scoop Wall", "wall", left_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("bin-right", "Right Scoop Wall", "wall", right_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, ih))


STACKABLE_BIN_PARAMS = [
    ParamSpec("front_ratio", "Front Scoop Height", "float", 0.48, 0.25, 0.8, 0.05),
]


# ---------------------------------------------------------------------------
# 15. Stepped Pen / Tool Caddy (Multi-Height Desktop Organizer)
# ---------------------------------------------------------------------------

def build_pen_caddy(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 80.0), max(D, 70.0), max(H, 60.0)
    cols = max(2, int(p.cols) if p.cols > 1 else 3)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    front_h = ih * 0.48
    mid_z = t + id_ * 0.5

    # Build a 2-row stepped caddy: tall back section (for pens/rulers) + short front section (for clips/erasers)
    slot_w = fit.slot_thickness
    div_tab = clamp(fit.finger * 0.8, 6.0, 14.0)
    sl = fit.slot_length(div_tab)
    base_holes: list[list[Pt]] = []
    div_parts: list[Part] = []

    # Center cross divider (full width iw, height = front_h * 1.25)
    ch = min(ih * 0.72, front_h * 1.3)
    tc = tab_centres(iw, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
    xc = [t + iw * (i + 1) / cols for i in range(cols - 1)]
    bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
    top_raw = [(x - t - slot_w * 0.5, x - t + slot_w * 0.5, ch * 0.5 + 0.05) for x in xc]
    for c in tc:
        base_holes.append(rect_pts(t + c - sl * 0.5, mid_z - slot_w * 0.5, sl, slot_w))
    div_parts.append(make_part("caddy-cross", "Center Divider", "divider", panel_outline(iw, ch, bottom=bot_segs, top=flip_segs(top_raw, iw)), rot=(0.0, 0.0, 0.0), pos=(t, t, mid_z - t * 0.5)))

    # Vertical dividers (slot over center divider!)
    for i, x in enumerate(xc):
        bot_s = [(D - t - mid_z - slot_w * 0.5, D - t - mid_z + slot_w * 0.5, ch * 0.5 + 0.05)]
        div_parts.append(make_part(f"caddy-div-{i}", f"Divider {i + 1}", "divider", panel_outline(id_, ch, bottom=bot_s), rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, D - t)))

    parts = build_finger_box_shell(W, D, H, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, prefix="caddy", extra_base_holes=base_holes, params=p)
    parts.extend(div_parts)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, ih))


# ---------------------------------------------------------------------------
# 16. Tiered Display Stand / Spice Riser
# ---------------------------------------------------------------------------

def build_tiered_stand(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    tiers = int(clamp(float(p.get("tiers", 3)), 2, 6))
    W, D, H = resolve_dims(p, 2 * t, 0.0, 0.0)
    W, D, H = max(W, 80.0), max(D, tiers * 35.0), max(H, tiers * 22.0)

    step_d = D / tiers
    step_h = H / tiers
    slot_w = fit.slot_thickness
    tab_w = clamp(min(fit.finger, step_d * 0.45), 6.0, 18.0)
    sl = fit.slot_length(tab_w)

    # Stepped side cheeks (2 identical mirrored pieces)
    # In Right cheek (rot=-pi/2, pos=(W, 0, 0)): local u maps directly to world Z (0=front low, D=back high).
    # In Left cheek  (rot=+pi/2, pos=(0, 0, D)): local u maps to world D - Z (0=back high, D=front low).
    def make_cheek(mirror: bool) -> tuple[list[Pt], list[list[Pt]]]:
        holes: list[list[Pt]] = []
        if not mirror:
            # u=0 is front (step 0, height=step_h), u=D is back (step tiers-1, height=H)
            pts: list[Pt] = [(0.0, 0.0), (D, 0.0), (D, H)]
            for k in range(tiers - 1, -1, -1):
                u_front = k * step_d
                y_top = (k + 1) * step_h
                pts.append((u_front, y_top))
                if k > 0:
                    pts.append((u_front, k * step_h))
                cx = u_front + step_d * 0.5
                holes.append(rect_pts(cx - sl * 0.5, y_top - t - (slot_w - t) * 0.5, sl, slot_w))
        else:
            # u=0 is back (height=H), u=D is front (height=step_h)
            pts = [(0.0, 0.0), (D, 0.0), (D, step_h)]
            for k in range(tiers):
                # k=0 is frontmost (u in [D-step_d .. D], y_top=step_h), k=tiers-1 is backmost (u in [0..step_d], y_top=H)
                u_back = D - (k + 1) * step_d
                y_top = (k + 1) * step_h
                pts.append((u_back, y_top))
                if k < tiers - 1:
                    pts.append((u_back, (k + 2) * step_h))
                cx = u_back + step_d * 0.5
                holes.append(rect_pts(cx - sl * 0.5, y_top - t - (slot_w - t) * 0.5, sl, slot_w))
        return dedupe(pts), holes

    left_out, left_h = make_cheek(mirror=True)
    right_out, right_h = make_cheek(mirror=False)

    parts: list[Part] = [
        make_part("stand-left", "Left Cheek", "wall", left_out, left_h, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, 0.0, D)),
        make_part("stand-right", "Right Cheek", "wall", right_out, right_h, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0)),
    ]

    # Shelf planks (span iw = W - 2t, with end tabs into cheek slots!)
    iw = W - 2 * t
    shelf_tab = [(step_d * 0.5 - tab_w * 0.5, step_d * 0.5 + tab_w * 0.5, -t)]
    shelf_out = panel_outline(iw, step_d - 0.5, right=shelf_tab, left=flip_segs(shelf_tab, step_d - 0.5))
    for k in range(tiers):
        y_top = (k + 1) * step_h
        z_front = k * step_d
        parts.append(make_part(f"stand-tier-{k + 1}", f"Tier {k + 1} Shelf", "plate", shelf_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, y_top, z_front)))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, step_d, H))


TIERED_STAND_PARAMS = [
    ParamSpec("tiers", "Number of Tiers", "int", 3, 2, 6, 1),
]
