"""Lid & Enclosure Box Generators:
5.  CapLidBox      — Telescoping finger-jointed cap lid box
6.  SlidingLidBox  — Sliding top lid running in side wall slots with finger pull
7.  HingedBox      — Rear pivot-pin hinged lid box with rounded hinge ears
8.  FlipTopBox     — Two-tier chest / flip-top jewelry box with inner rim lip
9.  CardDeckBox    — Compact card / TCG deck box with front U-scoop & optional divider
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
# 5. Telescoping Cap Lid Box
# ---------------------------------------------------------------------------

def build_cap_lid_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 6 * t), max(D, 6 * t), max(H, 6 * t)
    lid_h = clamp(float(p.get("lid_height", min(28.0, H * 0.4))), 3 * t, H - t)
    slip = fit.slip_gap

    # Base open box (steps down ears automatically if in VBox outer-ear mode!)
    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="base", params=p, cap_seat_h=lid_h,
    )

    # Telescoping cap lid wrapping outside base
    wl = W + 2 * (t + slip)
    dl = D + 2 * (t + slip)
    lid_parts = build_finger_box_shell(
        wl, dl, lid_h + t, t, fit.finger, fit.finger_comp,
        has_top=True, has_bottom=False, prefix="lid",
        x_offset=-(t + slip), y_offset=H - lid_h + 0.05, z_offset=-(t + slip),
        kind_wall="lid", kind_plate="lid", params=p, flip_half_lap=True,
    )
    parts.extend(lid_parts)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(
        parts=parts,
        warnings=[],
        info=BoxInfo(wl + extra_w, dl + extra_w, H + t + 0.05, W - 2 * t, D - 2 * t, H - t),
    )


CAP_LID_PARAMS = [
    ParamSpec("lid_height", "Lid Skirt Height", "float", 28.0, 10.0, 200.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 6. Sliding Lid Box (Pencil / Console Box)
# ---------------------------------------------------------------------------

def build_sliding_lid_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 3 * t)
    W, D, H = max(W, 8 * t), max(D, 8 * t), max(H, 7 * t)
    iw, id_ = W - 2 * t, D - 2 * t
    ih = H - t  # wall height above bottom plate
    slip = fit.slip_gap
    groove_y = ih - 2.2 * t  # height above bottom plate where lid slides
    groove_h = t + slip

    # Bottom plate
    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)

    # Vertical joints: Back + Left/Right go full height `ih`; Front stops at `groove_y - 0.1` so lid slides over it!
    front_h = max(2.5 * t, groove_y - 0.1)
    lr_v_back = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    lr_v_front = finger_edge_segs(front_h, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    fr_v_n = finger_edge_segs(front_h, t, fit.finger, male=False, kerf_comp=fit.finger_comp)

    bottom_out = panel_outline(W, D, bottom=plate_x_n, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    front_out = panel_outline(W, front_h, bottom=fb_h_male, right=fr_v_n, left=flip_segs(fr_v_n, front_h))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, left=flip_segs(bk_v_n, ih))

    # Left wall (rot=+pi/2, pos=(0, t, D-t)): u=0 is BACK (z=D-t), u=id_ is FRONT (z=t)
    # Cut an open-front horizontal guide groove from u=id_ inward to u=slot_margin so the lid actually slides out!
    slot_margin = max(t * 1.4, 5.0)
    groove_depth = max(8.0, id_ - slot_margin)
    lr_v_front_with_groove = list(lr_v_front) + [(groove_y, groove_y + groove_h, groove_depth)]
    left_out = panel_outline(id_, ih, bottom=lr_h_male, right=lr_v_front_with_groove, left=flip_segs(lr_v_back, ih))
    # Right wall (rot=-pi/2, pos=(W, t, t)): u=0 is FRONT (z=t), u=id_ is BACK (z=D-t)
    right_out = panel_outline(id_, ih, bottom=lr_h_male, right=lr_v_back, left=flip_segs(lr_v_front_with_groove, ih))

    left_holes: list[list[Pt]] = []
    right_holes: list[list[Pt]] = []

    # Sliding Lid: sits inside the groove, with side rails engaging the open-front grooves
    lw = iw - slip
    ld = D - t - slip
    rail_a = t + 1.0
    rail_b = D - t - slot_margin - 0.8
    lid_side_tabs = [(rail_a, rail_b, -(t * 0.72))] if rail_b > rail_a + 6.0 else []
    lid_out = panel_outline(
        lw, ld,
        right=lid_side_tabs,
        left=flip_segs(lid_side_tabs, ld),
    )
    # Thumb pull hole near the front of the lid (low v = front)
    lid_holes: list[list[Pt]] = []
    pull_r = clamp(min(lw, ld) * 0.12, 5.0, 12.0)
    if lw > 30 and ld > 30:
        lid_holes.append(circle_pts(lw * 0.5, min(22.0, ld * 0.2), pull_r, 20))

    parts: list[Part] = [
        make_part("slide-bottom", "Bottom Plate", "plate", bottom_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("slide-front", "Front Wall", "wall", front_out, rot=(0.0, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("slide-back", "Back Wall", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("slide-left", "Left Wall", "wall", left_out, left_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("slide-right", "Right Wall", "wall", right_out, right_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
        make_part("slide-lid", "Sliding Lid", "lid", lid_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + slip * 0.5, t + groove_y + t + slip * 0.5, 0.0)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_, groove_y))


# ---------------------------------------------------------------------------
# 7. Hinged Lid Box (Rear Pin Hinge with Rounded Ears)
# ---------------------------------------------------------------------------

def build_hinged_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 8 * t), max(D, 8 * t), max(H, 6 * t)
    iw, id_ = W - 2 * t, D - 2 * t
    ih = H - 2 * t
    slip = fit.slip_gap
    pin_r = max(1.8, t * 0.65)
    ear_r = pin_r + max(3.5, t * 1.2)

    # Standard open box body (height = t + ih)
    parts = build_finger_box_shell(W, D, t + ih, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, prefix="hinge")

    # Add hinge pin holes near the back-top of Left and Right walls
    left_p = next(pt for pt in parts if pt.id == "hinge-left")
    right_p = next(pt for pt in parts if pt.id == "hinge-right")
    pin_v = ih - ear_r
    pin_u_l = ear_r  # left wall u=0 is back
    pin_u_r = id_ - ear_r  # right wall u=id_ is back
    left_p.holes.append(circle_pts(pin_u_l, pin_v, pin_r + slip * 0.5, 18))
    right_p.holes.append(circle_pts(pin_u_r, pin_v, pin_r + slip * 0.5, 18))

    # Front wall thumb scoop notch (cut clean hole near top-front)
    front_p = next(pt for pt in parts if pt.id == "hinge-front")
    if iw > 40 and ih > 24:
        front_p.holes.append(stadium_pts(W * 0.5, ih - min(12.0, ih * 0.25), min(32.0, iw * 0.25), min(10.0, ih * 0.18)))

    # Hinged Top Lid with two downward rear hinge ears that sit just OUTSIDE Left & Right walls!
    lid_w = W + 2 * (t + slip)
    lid_d = D + slip
    ear_h = ear_r * 2.0  # Exact concentric alignment: ey + ear_r == t + ih - ear_r == side wall pin_v!
    ear_w = ear_r * 2.0
    ez = D - t - ear_w  # world Z start of ear (ear spans [ez .. ez + ear_w])
    lid_z0 = -slip * 0.5
    # Tab on top of ear spans [ear_r * 0.3 .. ear_r * 1.7] in ear local u (centred at ear_w/2 = ear_r)
    tab_len = ear_r * 1.4
    slot_len = fit.slot_length(tab_len)
    slot_w = fit.slot_thickness
    slot_z_center = (ez + ear_r) - lid_z0
    lid_holes = [
        rect_pts((t - slot_w) * 0.5, slot_z_center - slot_len * 0.5, slot_w, slot_len),
        rect_pts(lid_w - t + (t - slot_w) * 0.5, slot_z_center - slot_len * 0.5, slot_w, slot_len),
    ]
    lid_out = rounded_rect_pts(0.0, 0.0, lid_w, lid_d, 3.0, 6)
    parts.append(make_part("hinge-lid", "Hinged Lid", "lid", lid_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-(t + slip), t + ih + t + 0.05, lid_z0)))

    # Two Hinge Ears (tabbed into the lid plate slots, extending down outside the side walls with matching pin hole)
    ear_out = panel_outline(ear_w, ear_h, top=flip_segs([(ear_r * 0.3, ear_r * 1.7, -t)], ear_w))
    ear_holes = [circle_pts(ear_r, ear_r, pin_r + slip * 0.5, 18)]
    ey = t + ih - ear_h + 0.05
    parts.append(make_part("hinge-ear-l", "Hinge Ear Left", "hinge", ear_out, ear_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(-(t + slip), ey, ez + ear_w)))
    parts.append(make_part("hinge-ear-r", "Hinge Ear Right", "hinge", ear_out, ear_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W + t + slip, ey, ez)))

    # Two laser-cut Hinge Pins (aligned concentrically just outside the hinge ears)
    pin_out = circle_pts(pin_r, pin_r, pin_r, 18)
    parts.append(make_part("hinge-pin-l", "Hinge Pin L", "hinge", pin_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(-2.2 * t - slip, t + pin_v - pin_r, D - t - ear_r + pin_r)))
    parts.append(make_part("hinge-pin-r", "Hinge Pin R", "hinge", pin_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(W + 1.2 * t + slip, t + pin_v - pin_r, D - t - ear_r + pin_r)))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(lid_w, lid_d, H + 0.05, iw, id_, ih))


# ---------------------------------------------------------------------------
# 8. Flip-Top / Two-Tier Keepsake Chest (Nested Inner Rim Lip)
# ---------------------------------------------------------------------------

def build_flip_top_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 8 * t), max(D, 8 * t), max(H, 8 * t)
    lid_h = clamp(float(p.get("lid_height", H * 0.32)), 3.5 * t, H * 0.55)
    base_h = H - lid_h
    slip = fit.slip_gap
    lip_h = clamp(float(p.get("inner_lip", 10.0)), 4.0, min(base_h, lid_h) * 0.65)

    # Lower chest body (open top)
    parts = build_finger_box_shell(W, D, base_h, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, prefix="chest", params=p)

    # Inner alignment collar (always flush finger inside lower chest so it clears outer ears!)
    cw = W - 2 * (t + slip)
    cd = D - 2 * (t + slip)
    ch = lip_h * 2.0
    collar_parts = build_finger_box_shell(
        cw, cd, ch, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=False, prefix="collar",
        x_offset=t + slip, y_offset=base_h - lip_h, z_offset=t + slip,
        kind_wall="panel",
    )
    parts.extend(collar_parts)

    # Upper chest lid (same outer W×D, sits flush on top of lower chest!)
    lid_parts = build_finger_box_shell(
        W, D, lid_h, t, fit.finger, fit.finger_comp,
        has_top=True, has_bottom=False, prefix="lid",
        y_offset=base_h + 0.15,
        kind_wall="lid", kind_plate="lid", params=p, flip_half_lap=True,
    )
    parts.extend(lid_parts)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + extra_w, D + extra_w, H + 0.15, W - 4 * t - 2 * slip, D - 4 * t - 2 * slip, H - 2 * t))


FLIP_TOP_PARAMS = [
    ParamSpec("lid_height", "Upper Lid Height", "float", 28.0, 12.0, 150.0, 1.0, "mm"),
    ParamSpec("inner_lip", "Alignment Rim Height", "float", 10.0, 4.0, 30.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 9. Card / TCG Deck Box (Thumb Scoop + Cap Lid + Optional Divider)
# ---------------------------------------------------------------------------

def build_card_deck_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    # Default sized for sleeved standard cards (~70 × 55 × 96 mm interior)
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 8 * t), max(D, 8 * t), max(H, 8 * t)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    has_div = bool(p.get("divider", True))
    slip = fit.slip_gap
    lid_h = clamp(float(p.get("lid_height", H * 0.35)), 3.5 * t, H * 0.6)

    # Build base open box (supports VBox outer connectors + stepped cap lid!)
    parts = build_finger_box_shell(
        W, D, H, t, min(fit.finger, 10.0), fit.finger_comp,
        has_top=False, has_bottom=True, prefix="deck", params=p, cap_seat_h=lid_h,
    )
    if p.joinery == "finger":
        front_p = next(pt for pt in parts if pt.id == "deck-front")
        scoop_w = clamp(iw * 0.42, 16.0, 38.0)
        scoop_d = clamp(ih * 0.25, 10.0, 26.0)
        fb_h_male = finger_edge_segs(W, t, min(fit.finger, 10.0), male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
        fb_v_n = finger_edge_segs(ih, t, min(fit.finger, 10.0), male=False, kerf_comp=fit.finger_comp)
        top_scoop = flip_segs([(W * 0.5 - scoop_w * 0.5, W * 0.5 + scoop_w * 0.5, scoop_d)], W)
        front_p.outline = panel_outline(W, ih, bottom=fb_h_male, right=fb_v_n, top=top_scoop, left=flip_segs(fb_v_n, ih))
        front_p.recompute_bbox()

    # Optional center divider
    if has_div and id_ > 24.0:
        div_h = ih * 0.85
        div_tab = clamp(min(fit.finger, 10.0), 6.0, 14.0)
        tc = tab_centres(iw, div_tab, max(3.0, t), pitch_mult=2.2)
        bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
        base_p = next(pt for pt in parts if pt.id == "deck-bottom")
        sw = fit.slot_thickness
        sl = fit.slot_length(div_tab)
        lip_off = p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
        for c in tc:
            base_p.holes.append(rect_pts(lip_off + t + c - sl * 0.5, lip_off + D * 0.5 - sw * 0.5, sl, sw))
        parts.append(make_part("deck-div", "Card Divider", "divider", panel_outline(iw, div_h, bottom=bot_segs), rot=(0.0, 0.0, 0.0), pos=(t, t, D * 0.5 - t * 0.5)))

    # Tight telescoping cap lid
    wl = W + 2 * (t + slip)
    dl = D + 2 * (t + slip)
    parts.extend(build_finger_box_shell(
        wl, dl, lid_h + t, t, min(fit.finger, 10.0), fit.finger_comp,
        has_top=True, has_bottom=False, prefix="lid",
        x_offset=-(t + slip), y_offset=H - lid_h + 0.05, z_offset=-(t + slip),
        kind_wall="lid", kind_plate="lid", params=p, flip_half_lap=True,
    ))
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(wl + extra_w, dl + extra_w, H + t + 0.05, iw, id_, ih))


CARD_DECK_PARAMS = [
    ParamSpec("lid_height", "Cap Lid Height", "float", 32.0, 12.0, 120.0, 1.0, "mm"),
    ParamSpec("divider", "Center Card Divider", "bool", True),
]
