"""Core Everyday Box Generators:
1. ClosedBox   — Classic 6-sided all-finger-jointed box (boxes.py ClosedBox)
2. OpenBox     — 5-sided open-top finger-jointed box with optional handholds
3. DividedTray — Organizer tray with N×M egg-crate dividers slotted into walls & base
4. FrameBox    — Slotted flat base/top plates + tabbed walls (upgraded BoxForge v1 frame style)
"""
from __future__ import annotations

import math

from ..engine.geom import (
    clamp,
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
from ..engine.joinery import build_box_shell
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, Pt


def build_finger_box_shell(
    W: float,
    D: float,
    H: float,
    t: float,
    finger: float,
    comp: float,
    has_top: bool = True,
    has_bottom: bool = True,
    prefix: str = "box",
    y_offset: float = 0.0,
    x_offset: float = 0.0,
    z_offset: float = 0.0,
    kind_wall: str = "wall",
    kind_plate: str = "plate",
    front_holes: list[list[Pt]] | None = None,
    side_holes: list[list[Pt]] | None = None,
    top_holes: list[list[Pt]] | None = None,
    extra_base_holes: list[list[Pt]] | None = None,
    params: BoxParams | None = None,
    cap_seat_h: float = 0.0,
    flip_half_lap: bool = False,
) -> list[Part]:
    """Universal box shell wrapper supporting Finger, VBox Scalloped/Clean Outer Ears, and T-Slot."""
    from ..engine.kerf import FitSpec
    if params is not None:
        fit = get_fit(params)
        fit = FitSpec(t=t, kerf=fit.kerf, clearance=fit.clearance, finger=finger)
        joinery = params.joinery
        lip = params.vbox_lip
        crush = params.vbox_crush_ribs
        sd = params.tslot_screw_d
        nw = params.tslot_nut_w
    else:
        kerf_est = max(0.0, comp)
        fit = FitSpec(t=t, kerf=kerf_est, clearance=0.0, finger=finger)
        joinery = "finger"
        lip = 5.0
        crush = True
        sd = 3.0
        nw = 5.5

    return build_box_shell(
        W=W, D=D, H=H, fit=fit,
        joinery=joinery, vbox_lip=lip, vbox_crush_ribs=crush,
        tslot_screw_d=sd, tslot_nut_w=nw,
        has_top=has_top, has_bottom=has_bottom, prefix=prefix,
        y_offset=y_offset, x_offset=x_offset, z_offset=z_offset,
        kind_wall=kind_wall, kind_plate=kind_plate,  # type: ignore[arg-type]
        front_holes=front_holes, side_holes=side_holes,
        top_holes=top_holes, extra_base_holes=extra_base_holes,
        cap_seat_h=cap_seat_h, flip_half_lap=flip_half_lap,
    )


# ---------------------------------------------------------------------------
# 1. Closed Finger-Joint Box
# ---------------------------------------------------------------------------

def build_closed_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 6 * t), max(D, 6 * t), max(H, 6 * t)

    top_holes: list[list[Pt]] = []
    if p.get("coin_slot", False):
        top_holes.append(stadium_pts(W * 0.5, D * 0.5, min(42.0, (W - 2 * t) * 0.45), max(4.0, t * 1.4)))

    parts = build_finger_box_shell(W, D, H, t, fit.finger, fit.finger_comp, has_top=True, has_bottom=True, top_holes=top_holes, params=p)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(
        parts=parts,
        warnings=[],
        info=BoxInfo(W + extra_w, D + extra_w, H, W - 2 * t, D - 2 * t, H - 2 * t),
    )


CLOSED_BOX_PARAMS = [
    ParamSpec("coin_slot", "Top Coin / Cable Slot", "bool", False, tooltip="Cut a neat rounded slot in the top lid"),
]


# ---------------------------------------------------------------------------
# 2. Open-Top Box / Storage Tray
# ---------------------------------------------------------------------------

def build_open_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 6 * t), max(D, 6 * t), max(H, 5 * t)

    side_holes: list[list[Pt]] = []
    if p.get("handles", True) and (H - t) >= 35.0 and (D - 2 * t) >= 70.0:
        id_ = D - 2 * t
        ih = H - t
        side_holes.append(stadium_pts(id_ * 0.5, ih - min(18.0, ih * 0.25), min(id_ * 0.45, 85.0), min(22.0, ih * 0.24)))

    parts = build_finger_box_shell(W, D, H, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, side_holes=side_holes, params=p)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(
        parts=parts,
        warnings=[],
        info=BoxInfo(W + extra_w, D + extra_w, H, W - 2 * t, D - 2 * t, H - t),
    )


OPEN_BOX_PARAMS = [
    ParamSpec("handles", "Side Carry Handholds", "bool", True, tooltip="Cut ergonomic rounded handhold slots in left & right walls"),
]


# ---------------------------------------------------------------------------
# 3. Divided Organizer Tray (N × M Egg-Crate Grid)
# ---------------------------------------------------------------------------

def build_divided_tray(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, t)
    W, D, H = max(W, 8 * t), max(D, 8 * t), max(H, 5 * t)
    iw, id_, ih = W - 2 * t, D - 2 * t, H - t
    cols = max(1, int(p.cols))
    rows = max(1, int(p.rows))
    hd = clamp(p.divider_ratio * ih, max(10.0, 3 * t), ih)
    slot_w = fit.slot_thickness
    div_tab = clamp(fit.finger * 0.8, 6.0, 18.0)
    div_slot_l = fit.slot_length(div_tab)

    warnings: list[str] = []
    if cols > 1 and iw / cols < 3 * t:
        warnings.append("Columns are very narrow for this material thickness.")
    if rows > 1 and id_ / rows < 3 * t:
        warnings.append("Rows are very narrow for this material thickness.")

    xc = [t + iw * (i + 1) / cols for i in range(cols - 1)] if cols > 1 else []
    zc = [t + id_ * (j + 1) / rows for j in range(rows - 1)] if rows > 1 else []

    base_holes: list[list[Pt]] = []
    div_parts: list[Part] = []

    for j, z in enumerate(zc):
        tc = tab_centres(iw, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
        bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
        top_raw = [(x - t - slot_w * 0.5, x - t + slot_w * 0.5, hd * 0.5 + 0.05) for x in xc]
        for c in tc:
            base_holes.append(rect_pts(t + c - div_slot_l * 0.5, z - slot_w * 0.5, div_slot_l, slot_w))
        outline = panel_outline(iw, hd, bottom=bot_segs, top=flip_segs(top_raw, iw))
        div_parts.append(make_part(f"tray-div-a-{j}", f"Divider X{j + 1}", "divider", outline, rot=(0.0, 0.0, 0.0), pos=(t, t, z - t * 0.5)))

    for i, x in enumerate(xc):
        if rows > 1:
            bot_segs = [(D - t - z - slot_w * 0.5, D - t - z + slot_w * 0.5, hd * 0.5 + 0.05) for z in zc]
        else:
            tc = tab_centres(id_, div_tab, max(4.0, t * 1.5), pitch_mult=2.2)
            bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
            for c in tc:
                base_holes.append(rect_pts(x - slot_w * 0.5, D - t - c - div_slot_l * 0.5, slot_w, div_slot_l))
        outline = panel_outline(id_, hd, bottom=bot_segs)
        div_parts.append(make_part(f"tray-div-b-{i}", f"Divider Y{i + 1}", "divider", outline, rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, D - t)))

    parts = build_finger_box_shell(W, D, H, t, fit.finger, fit.finger_comp, has_top=False, has_bottom=True, prefix="tray", extra_base_holes=base_holes, params=p)
    parts.extend(div_parts)
    extra_w = 2.0 * p.vbox_lip if p.joinery in ("vbox_scallop", "vbox_ledge") else 0.0
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(W + extra_w, D + extra_w, H, iw, id_, ih))


# ---------------------------------------------------------------------------
# 4. Frame Box (Slotted Flat Plate + Tabbed Walls + Optional Cap Lid)
# ---------------------------------------------------------------------------

def build_frame_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    lip = clamp(float(p.get("lip", 6.0)), max(3.0, t), 25.0)
    lid_type = str(p.get("lid", "none"))
    lid_h = float(p.get("lid_height", 24.0))
    W, D, H = resolve_dims(p, 2 * (lip + t), 2 * (lip + t), t)
    W = max(W, 2 * (lip + t) + 20.0)
    D = max(D, 2 * (lip + t) + 20.0)
    H = max(H, 5 * t)

    lf = W - 2 * lip
    ls = D - 2 * lip - 2 * t
    iw = lf - 2 * t
    id_ = ls
    tab_w = clamp(fit.finger, 6.0, 40.0)
    slot_w = fit.slot_thickness
    slot_l = fit.slot_length(tab_w)

    fb_c = tab_centres(lf, tab_w, max(4.0, 2 * t), pitch_mult=2.2)
    lr_c = tab_centres(ls, tab_w, max(4.0, 2 * t), pitch_mult=2.2)
    fb_v_notches = finger_edge_segs(H, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    lr_v_male = finger_edge_segs(H, t, fit.finger, male=True, kerf_comp=fit.finger_comp)

    base_holes: list[list[Pt]] = []
    for c in fb_c:
        base_holes.append(rect_pts(lip + c - slot_l * 0.5, lip + (t - slot_w) * 0.5, slot_l, slot_w))
        base_holes.append(rect_pts(lip + c - slot_l * 0.5, D - lip - t + (t - slot_w) * 0.5, slot_l, slot_w))
    for c in lr_c:
        base_holes.append(rect_pts(lip + (t - slot_w) * 0.5, lip + t + c - slot_l * 0.5, slot_w, slot_l))
        base_holes.append(rect_pts(W - lip - t + (t - slot_w) * 0.5, lip + t + c - slot_l * 0.5, slot_w, slot_l))

    fb_out = panel_outline(lf, H, bottom=[(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in fb_c], right=fb_v_notches, left=flip_segs(fb_v_notches, H))
    lr_out = panel_outline(ls, H, bottom=[(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in lr_c], right=lr_v_male, left=flip_segs(lr_v_male, H))

    parts: list[Part] = [
        make_part("frame-base", "Base Plate", "plate", rounded_rect_pts(0, 0, W, D, min(4.0, lip * 0.6)), base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("frame-front", "Front Wall", "wall", fb_out, rot=(0.0, 0.0, 0.0), pos=(lip, t, lip)),
        make_part("frame-back", "Back Wall", "wall", fb_out, rot=(0.0, math.pi, 0.0), pos=(W - lip, t, D - lip)),
        make_part("frame-left", "Left Wall", "wall", lr_out, rot=(0.0, math.pi * 0.5, 0.0), pos=(lip, t, D - lip - t)),
        make_part("frame-right", "Right Wall", "wall", lr_out, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W - lip, t, lip + t)),
    ]

    total_h = t + H
    if lid_type == "cap":
        lh = clamp(lid_h, 3 * t, H - t)
        slip = fit.slip_gap
        wl = lf + 2 * (t + slip)
        dl = (D - 2 * lip) + 2 * (t + slip)
        lid_parts = build_finger_box_shell(
            wl, dl, lh + t, t, fit.finger, fit.finger_comp,
            has_top=True, has_bottom=False, prefix="lid",
            x_offset=lip - t - slip, y_offset=t + H - lh + 0.05, z_offset=lip - t - slip,
            kind_wall="lid", kind_plate="lid",
        )
        parts.extend(lid_parts)
        total_h = t + H + t + 0.05

    return BoxResult(parts=parts, warnings=[], info=BoxInfo(W, D, total_h, iw, id_, H))


FRAME_BOX_PARAMS = [
    ParamSpec("lip", "Base Plate Lip", "float", 6.0, 3.0, 25.0, 0.5, "mm"),
    ParamSpec("lid", "Lid Style", "choice", "none", choices=[("none", "Open"), ("cap", "Cap Lid")]),
    ParamSpec("lid_height", "Lid Skirt Height", "float", 24.0, 10.0, 150.0, 1.0, "mm"),
]
