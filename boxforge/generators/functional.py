"""Functional Home & Electronics Enclosure Generators:
27. TissueBox      — Dispenser box with oval top slot + removable bottom refill panel
28. ShadowBox      — Display / Coin Bank box with front window cutout + top coin slot
29. ElectronicsBox — Project enclosure with side mounting flanges, vents & cable ports
30. CableBox       — Power-strip & charger cable management box with cord slots & phone stand
31. BarnDoorBox    — Storage cabinet with twin front swinging doors & finger pulls
"""
from __future__ import annotations

import math

from ..engine.geom import (
    circle_pts,
    clamp,
    finger_edge_segs,
    flip_segs,
    make_part,
    panel_outline,
    rect_pts,
    rounded_rect_pts,
    rr,
    stadium_pts,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 27. Tissue / Wipes Dispenser Box
# ---------------------------------------------------------------------------

def build_tissue_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 110.0), max(D, 90.0), max(H, 55.0)
    slot_w = clamp(float(p.get("slot_width", W * 0.55)), 40.0, W - 4 * t)
    slot_h = clamp(float(p.get("slot_depth", 30.0)), 14.0, D - 4 * t)
    slip = fit.slip_gap

    # Top-closed, bottom-open box shell + removable sliding/inset refill bottom cover!
    top_holes = [stadium_pts(W * 0.5, D * 0.5, slot_w, slot_h, segs=16)]
    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=True, has_bottom=False, prefix="tissue",
        y_offset=t + 0.05, top_holes=top_holes, params=p,
    )
    # Removable bottom refill plate with finger-pull notch
    bw, bd = W - 2 * t - slip, D - 2 * t - slip
    refill_holes = [circle_pts(bw * 0.5, min(20.0, bd * 0.25), clamp(min(bw, bd) * 0.08, 5.0, 10.0), 18)]
    parts.append(make_part(
        "tissue-refill", "Bottom Refill Cover", "lid",
        rounded_rect_pts(0.0, 0.0, bw, bd, 2.0), refill_holes,
        rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + slip * 0.5, t, t + slip * 0.5),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H + t, W - 2 * t, D - 2 * t, H - t))


TISSUE_BOX_PARAMS = [
    ParamSpec("slot_width", "Dispense Slot Length", "float", 130.0, 40.0, 260.0, 2.0, "mm"),
    ParamSpec("slot_depth", "Dispense Slot Width", "float", 32.0, 14.0, 80.0, 1.0, "mm"),
]


# ---------------------------------------------------------------------------
# 28. Shadow Box / Piggy Coin Bank (Window Frame Front)
# ---------------------------------------------------------------------------

def build_shadow_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 90.0), max(D, 45.0), max(H, 90.0)
    border = clamp(float(p.get("frame_border", 16.0)), max(8.0, 2.5 * t), min(W, H) * 0.32)
    coin_slot = bool(p.get("coin_slot", True))

    iw, id_, ih = W - 2 * t, D - 2 * t, H - 2 * t
    front_holes = [rounded_rect_pts(border, border, W - 2 * border, ih - 2 * border, 4.0)]
    top_holes = [stadium_pts(W * 0.5, D * 0.5, min(40.0, iw * 0.4), max(4.0, t * 1.4))] if coin_slot else []

    parts = build_finger_box_shell(
        W, D, H, t, fit.finger, fit.finger_comp,
        has_top=True, has_bottom=True, prefix="shadow",
        front_holes=front_holes, top_holes=top_holes, params=p,
    )
    # Optional acrylic window pane cutting template (placed cleanly inside front frame!)
    slip = fit.slip_gap
    gw, gh = iw - slip, ih - slip
    parts.append(make_part(
        "shadow-glass", "Acrylic Window Pane", "panel",
        rect_pts(0.0, 0.0, gw, gh),
        rot=(0.0, 0.0, 0.0), pos=(t + slip * 0.5, t + slip * 0.5, t + 0.15),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_ - t, ih))


SHADOW_BOX_PARAMS = [
    ParamSpec("frame_border", "Window Frame Border", "float", 16.0, 8.0, 50.0, 1.0, "mm"),
    ParamSpec("coin_slot", "Top Coin Slot", "bool", True),
]


# ---------------------------------------------------------------------------
# 29. Electronics / Project Enclosure (Mounting Ears + Vents + Cable Ports)
# ---------------------------------------------------------------------------

def build_electronics_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 80.0), max(D, 65.0), max(H, 32.0)
    flange = clamp(float(p.get("flange", 14.0)), 0.0, 30.0)
    bolt_d = clamp(float(p.get("bolt_d", 4.2)), 2.5, 8.0)
    cable_d = clamp(float(p.get("cable_d", 10.0)), 0.0, min(H - 2 * t, D - 2 * t) * 0.65)
    vents = bool(p.get("vents", True))

    iw, id_, ih = W - 2 * t, D - 2 * t, H - 2 * t
    side_holes: list[list[Pt]] = []
    if cable_d >= 3.0:
        side_holes.append(circle_pts(id_ * 0.5, ih * 0.5, cable_d * 0.5, 20))

    top_holes: list[list[Pt]] = []
    if vents and iw > 40 and id_ > 35:
        n_v = max(3, min(10, int(iw / 12.0)))
        for i in range(n_v):
            vx = 2 * t + (W - 4 * t) * (i + 0.5) / n_v
            top_holes.append(stadium_pts(vx, D * 0.5, 3.2, min(id_ * 0.45, 35.0)))

    parts = build_finger_box_shell(
        W, D, H, t, min(fit.finger, 12.0), fit.finger_comp,
        has_top=True, has_bottom=True, prefix="elec",
        side_holes=side_holes, top_holes=top_holes, params=p,
    )

    # Extend bottom plate into side mounting flanges with bolt holes!
    if flange >= 6.0:
        base_p = next(pt for pt in parts if pt.id == "elec-bottom")
        # Add separate screw-mount baseplate underneath or widen bottom plate?
        # Separate flanged mounting sub-plate under bottom plate guarantees zero interference with finger notches!
        fw = W + 2 * flange
        f_holes: list[list[Pt]] = []
        for fx in (flange * 0.5, fw - flange * 0.5):
            for fy in (min(16.0, D * 0.25), D - min(16.0, D * 0.25)):
                f_holes.append(circle_pts(fx, fy, bolt_d * 0.5, 18))
        parts.append(make_part(
            "elec-mount", "Mounting Flange Plate", "panel",
            rounded_rect_pts(0.0, 0.0, fw, D, 4.0), f_holes,
            rot=(math.pi * 0.5, 0.0, 0.0), pos=(-flange, -0.05, 0.0),
        ))

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + 2 * flange, D, H + (t if flange >= 6 else 0), iw, id_, ih))


ELECTRONICS_BOX_PARAMS = [
    ParamSpec("flange", "Mounting Flange Width", "float", 14.0, 0.0, 30.0, 1.0, "mm"),
    ParamSpec("bolt_d", "Mounting Hole Dia", "float", 4.2, 2.5, 8.0, 0.2, "mm"),
    ParamSpec("cable_d", "Side Cable Port Dia", "float", 10.0, 0.0, 30.0, 1.0, "mm"),
    ParamSpec("vents", "Top Cooling Vents", "bool", True),
]


# ---------------------------------------------------------------------------
# 30. Cable & Charger Management Box (Power-Strip Hider)
# ---------------------------------------------------------------------------

def build_cable_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 180.0), max(D, 100.0), max(H, 80.0)
    cord_w = clamp(float(p.get("cord_slot", 24.0)), 10.0, min(D - 4 * t, 60.0))
    phone_slots = int(clamp(float(p.get("phone_slots", 2)), 0, 4))

    iw, id_, ih = W - 2 * t, D - 2 * t, H - 2 * t
    # Side cord entry cutouts (tall stadium slots for power bricks/plugs)
    side_holes = [stadium_pts(id_ * 0.5, ih * 0.35, cord_w, min(ih * 0.55, 48.0))]
    # Top lid phone/cable pass-through slots
    top_holes: list[list[Pt]] = []
    if phone_slots > 0:
        span = W - 4 * t
        for i in range(phone_slots):
            cx = 2 * t + span * (i + 0.5) / phone_slots
            top_holes.append(stadium_pts(cx, D * 0.35, min(28.0, span / phone_slots * 0.45), 10.0))

    parts = build_finger_box_shell(
        W, D, H - t, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="cable",
        side_holes=side_holes, params=p,
    )
    # Lift-off slotted top lid resting on walls
    slip = fit.slip_gap
    parts.append(make_part(
        "cable-lid", "Lift-Off Charger Lid", "lid",
        rounded_rect_pts(0.0, 0.0, W + 2 * t, D + 2 * t, 4.0), top_holes,
        rot=(math.pi * 0.5, 0.0, 0.0), pos=(-t, H + 0.05, -t),
    ))
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W + 2 * t, D + 2 * t, H, iw, id_, ih))


CABLE_BOX_PARAMS = [
    ParamSpec("cord_slot", "Side Cord Entry Width", "float", 26.0, 10.0, 60.0, 2.0, "mm"),
    ParamSpec("phone_slots", "Top Cable Pass-Throughs", "int", 2, 0, 4, 1),
]


# ---------------------------------------------------------------------------
# 31. Double-Door / Barn-Door Display Cabinet Box
# ---------------------------------------------------------------------------

def build_barn_door_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 110.0), max(D, 75.0), max(H, 90.0)
    iw, id_, ih = W - 2 * t, D - t, H - 2 * t
    slip = max(0.5, fit.slip_gap + 0.2)

    # Open-front cabinet shell (reuses cabinet geometry: bottom, top, back, left, right)
    fb_h_male = finger_edge_segs(W, t, fit.finger, male=True, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    plate_x_n = finger_edge_segs(W, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    plate_z_n = finger_edge_segs(D, t, fit.finger, male=False, kerf_comp=fit.finger_comp, start_pad=0.0, end_pad=t)
    lr_v_male = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    bk_v_n = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)

    # Hinge pivot pin holes in top & bottom plates near front-left and front-right corners!
    pin_r = max(1.6, t * 0.55)
    pin_x_l = t + slip + t * 0.8
    pin_x_r = W - pin_x_l
    pin_z = t * 0.5 + 1.0
    plate_holes = [
        circle_pts(pin_x_l, pin_z, pin_r + slip * 0.4, 16),
        circle_pts(pin_x_r, pin_z, pin_r + slip * 0.4, 16),
    ]

    plate_out = panel_outline(W, D, right=plate_z_n, top=flip_segs(plate_x_n, W), left=flip_segs(plate_z_n, D))
    back_out = panel_outline(W, ih, bottom=fb_h_male, right=bk_v_n, top=flip_segs(fb_h_male, W), left=flip_segs(bk_v_n, ih))
    left_out = panel_outline(id_, ih, bottom=lr_h_male, top=flip_segs(lr_h_male, id_), left=flip_segs(lr_v_male, ih))
    right_out = panel_outline(id_, ih, bottom=lr_h_male, right=lr_v_male, top=flip_segs(lr_h_male, id_))

    # Twin front doors with vertical finger pull cutouts!
    door_w = (iw - 3.0 * slip) * 0.5
    door_h = ih - 2.0 * slip
    pull_r = clamp(min(door_w, door_h) * 0.08, 4.0, 9.0)
    left_door_holes = [circle_pts(door_w - max(10.0, pull_r * 2.0), door_h * 0.5, pull_r, 18)]
    right_door_holes = [circle_pts(max(10.0, pull_r * 2.0), door_h * 0.5, pull_r, 18)]
    door_out = rounded_rect_pts(0.0, 0.0, door_w, door_h, 2.0)

    parts: list[Part] = [
        make_part("barn-bottom", "Cabinet Bottom", "plate", plate_out, plate_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("barn-top", "Cabinet Top", "plate", plate_out, plate_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)),
        make_part("barn-back", "Cabinet Back", "wall", back_out, rot=(0.0, math.pi, 0.0), pos=(W, t, D)),
        make_part("barn-left", "Cabinet Left", "wall", left_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D - t)),
        make_part("barn-right", "Cabinet Right", "wall", right_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, 0.0)),
        make_part("barn-door-l", "Left Door", "lid", door_out, left_door_holes, rot=(0.0, 0.0, 0.0), pos=(t + slip, t + slip, 0.0)),
        make_part("barn-door-r", "Right Door", "lid", door_out, right_door_holes, rot=(0.0, 0.0, 0.0), pos=(t + slip + door_w + slip, t + slip, 0.0)),
    ]
    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, H, iw, id_ - t, ih))
