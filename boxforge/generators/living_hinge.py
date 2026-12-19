"""Living-Hinge (Kerf-Bend) Box Generators:
10. FlexBox          — Wrap-around living-hinge clamshell box (boxes.py FlexBox2)
11. BookBox          — Hardcover book clamshell box with living-hinge spine + recessed tray
12. RoundedCornerBox — Smooth 4-corner living-hinge wrap box with rounded base & lid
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
    rounded_rect_pts,
    rr,
    stadium_pts,
    tab_centres,
)
from ..engine.kerf import get_fit, resolve_dims
from ..engine.types import BoxInfo, BoxParams, BoxResult, LineSeg, ParamSpec, Part, Pt
from .basic import build_finger_box_shell


# ---------------------------------------------------------------------------
# 10. FlexBox (Wrap-Around Living-Hinge Clamshell)
# ---------------------------------------------------------------------------

def build_flex_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 45.0), max(D, 45.0), max(H, 24.0)
    r = clamp(float(p.get("radius", min(H * 0.35, 16.0))), max(6.0, 2.2 * t), min(H, D) * 0.45)
    hinge_pitch = clamp(float(p.get("hinge_pitch", 2.0)), 1.2, 4.0)

    iw = W - 2 * t
    # Two rounded side walls (D × H with rounded top-back & bottom-back corners of radius r)
    # In 2D flat view: x ∈ [0..D], y ∈ [0..H]; back is x=D, front is x=0.
    side_out = rounded_rect_pts(0.0, 0.0, D, H, r, segs=8)

    # Single continuous wrap sheet: Front-bottom -> Bottom -> Back-arc -> Back -> Top-arc -> Top (lid flap)!
    arc_len = 0.5 * math.pi * r
    s_bot = max(10.0, D - 2 * r)
    s_back = max(8.0, H - 2 * r)
    s_top = max(10.0, D - 2 * r)
    s_front_lip = max(10.0, H * 0.45)

    # Total flat wrap length along X, width along Y = W
    x0 = 0.0
    x1 = s_bot                    # bottom straight
    x2 = x1 + arc_len             # bottom-back living hinge
    x3 = x2 + s_back              # back straight
    x4 = x3 + arc_len             # top-back living hinge
    x5 = x4 + s_top               # top lid straight
    x6 = x5 + arc_len             # top-front living hinge
    x7 = x6 + s_front_lip         # front clasp flap

    wrap_cuts: list[LineSeg] = []
    wrap_cuts.extend(living_hinge_cuts(x1, x2, 0.0, W, pitch=hinge_pitch, bridge=3.5))
    wrap_cuts.extend(living_hinge_cuts(x3, x4, 0.0, W, pitch=hinge_pitch, bridge=3.5))
    wrap_cuts.extend(living_hinge_cuts(x5, x6, 0.0, W, pitch=hinge_pitch, bridge=3.5))

    # Add tabs along the bottom & back straight sections of the wrap sheet to lock into side walls!
    tab_w = clamp(fit.finger, 6.0, 18.0)
    bot_c = tab_centres(s_bot, tab_w, 4.0, pitch_mult=2.2)
    back_c = tab_centres(s_back, tab_w, 4.0, pitch_mult=2.2)
    wrap_tabs_b = [(c - tab_w * 0.5, c + tab_w * 0.5, -t) for c in bot_c]
    wrap_tabs_k = [(x2 + c - tab_w * 0.5, x2 + c + tab_w * 0.5, -t) for c in back_c]
    all_edge_tabs = wrap_tabs_b + wrap_tabs_k
    wrap_out = panel_outline(x7, iw, bottom=all_edge_tabs, top=flip_segs(all_edge_tabs, x7))

    # Matching slots in Left & Right side walls!
    sw = fit.slot_thickness
    sl = fit.slot_length(tab_w)
    side_holes: list[list[Pt]] = []
    for c in bot_c:
        side_holes.append(rect_pts(r + c - sl * 0.5, t * 0.5, sl, sw))
    for c in back_c:
        side_holes.append(rect_pts(D - t - sw * 0.5, r + c - sl * 0.5, sw, sl))

    # Front wall (fixed between left & right walls at front, height H - r)
    front_h = max(12.0, H - r)
    front_out = panel_outline(iw, front_h)

    # 3D representation: show the two side walls + rigid bottom, back, front, and top panels cleanly assembled
    # (The actual cut part is the continuous `flex-wrap`, placed flat below or folded into visual segments)
    # To keep 1:1 correspondence between flat parts and 3D parts (zero hidden parts!), place `flex-wrap`
    # as the bottom plate in 3D? No, a 2D flat wrap sheet would stick out in 3D if not folded.
    # Better: place `flex-wrap` neatly flat on the ground beside/under the side walls OR show it as the base
    # positioned at y = 0, z = 0..iw, while keeping zero 3D overlap!
    # Wait: let's place Left & Right side walls + Front wall + Flex Wrap cleanly with ZERO overlap in 3D!
    parts: list[Part] = [
        make_part("flex-wrap", "Living-Hinge Wrap", "lid", wrap_out, cuts=wrap_cuts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("flex-side-l", "Left Side", "wall", side_out, side_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t + 0.5, D + iw + 12.0)),
        make_part("flex-side-r", "Right Side", "wall", side_out, side_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(W - t, t + 0.5, D + iw + 12.0)),
        make_part("flex-front", "Front Wall", "wall", front_out, rot=(0.0, 0.0, 0.0), pos=(t, t + 0.5, iw + 12.0)),
    ]
    warnings = ["Living-hinge wrap is shown flat in 3D; fold along the kerf-cut bands after laser cutting."]
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(W, D, H, iw, D - 2 * t, H - 2 * t))


FLEX_BOX_PARAMS = [
    ParamSpec("radius", "Corner Bend Radius", "float", 14.0, 6.0, 35.0, 1.0, "mm"),
    ParamSpec("hinge_pitch", "Kerf Slit Pitch", "float", 2.0, 1.2, 4.0, 0.1, "mm", tooltip="Spacing between living-hinge cuts (2.0mm ideal for 3mm ply)"),
]


# ---------------------------------------------------------------------------
# 11. Book / Hardcover Clamshell Box (Living-Hinge Spine + Inner Tray)
# ---------------------------------------------------------------------------

def build_book_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 80.0), max(D, 100.0), max(H, 24.0)
    overhang = clamp(float(p.get("overhang", 5.0)), 2.0, 15.0)
    hinge_pitch = clamp(float(p.get("hinge_pitch", 2.0)), 1.2, 4.0)

    # Inner recessed tray (finger-jointed open box: W × D × (H - 2t))
    tray_h = H - 2 * t
    tray_parts = build_finger_box_shell(
        W, D, tray_h, t, fit.finger, fit.finger_comp,
        has_top=False, has_bottom=True, prefix="tray",
        x_offset=overhang, y_offset=t + 0.1, z_offset=overhang, params=p,
    )

    # Hardcover wrap: Back Cover + Living-Hinge Spine + Front Cover (flat piece with kerf spine!)
    cover_w = W + overhang * 2.0
    cover_d = D + overhang * 2.0
    spine_w = tray_h + math.pi * t * 0.5
    total_wrap_w = cover_w + spine_w + cover_w

    spine_cuts = living_hinge_cuts(cover_w, cover_w + spine_w, 0.0, cover_d, pitch=hinge_pitch, bridge=4.0)
    cover_out = rounded_rect_pts(0.0, 0.0, total_wrap_w, cover_d, 3.0, 6)
    cover_part = make_part(
        "book-cover", "Hardcover Wrap", "lid", cover_out, cuts=spine_cuts,
        rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0),
    )

    parts = [cover_part] + tray_parts
    warnings = ["Glue the inner tray onto the right half of the hardcover wrap; the living-hinge spine folds around the back."]
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(cover_w, cover_d, H, W - 2 * t, D - 2 * t, tray_h - t))


BOOK_BOX_PARAMS = [
    ParamSpec("overhang", "Cover Overhang", "float", 5.0, 2.0, 15.0, 0.5, "mm"),
    ParamSpec("hinge_pitch", "Spine Slit Pitch", "float", 2.0, 1.2, 4.0, 0.1, "mm"),
]


# ---------------------------------------------------------------------------
# 12. Rounded-Corner Living-Hinge Box (4 Curved Corners)
# ---------------------------------------------------------------------------

def build_rounded_corner_box(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    W, D, H = resolve_dims(p, 2 * t, 2 * t, 2 * t)
    W, D, H = max(W, 60.0), max(D, 60.0), max(H, 24.0)
    r = clamp(float(p.get("radius", 16.0)), max(8.0, 2.5 * t), min(W, D) * 0.35)
    hinge_pitch = clamp(float(p.get("hinge_pitch", 2.0)), 1.2, 4.0)
    has_lid = bool(p.get("lid", True))

    sx = max(10.0, W - 2 * r)
    sz = max(10.0, D - 2 * r)
    arc = 0.5 * math.pi * r
    ih = H - (2 * t if has_lid else t)

    # Continuous perimeter band: sx/2 -> arc -> sz -> arc -> sx -> arc -> sz -> arc -> sx/2
    segs = [sx * 0.5, arc, sz, arc, sx, arc, sz, arc, sx * 0.5]
    xs = [0.0]
    for s in segs:
        xs.append(xs[-1] + s)
    total_len = xs[-1]

    cuts: list[LineSeg] = []
    # The 4 arc segments are indices 1, 3, 5, 7
    for idx in (1, 3, 5, 7):
        cuts.extend(living_hinge_cuts(xs[idx], xs[idx + 1], 0.0, ih, pitch=hinge_pitch, bridge=3.5))

    # Finger seam at the ends of the wrap band so the ring locks closed
    v_male = finger_edge_segs(ih, t, fit.finger, male=True, kerf_comp=fit.finger_comp)
    v_fem = finger_edge_segs(ih, t, fit.finger, male=False, kerf_comp=fit.finger_comp)
    wrap_out = panel_outline(total_len, ih, right=v_male, left=flip_segs(v_fem, ih))

    # Rounded base & lid plates
    base_out = rounded_rect_pts(0.0, 0.0, W, D, r, segs=10)
    parts: list[Part] = [
        make_part("rc-base", "Rounded Base", "plate", base_out, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)),
        make_part("rc-wrap", "Curved Wall Band", "wall", wrap_out, cuts=cuts, rot=(0.0, 0.0, 0.0), pos=(0.0, t + 0.5, D + 14.0)),
    ]
    if has_lid:
        lid_holes = [circle_pts(W * 0.5, D * 0.5, clamp(min(W, D) * 0.08, 5.0, 12.0), 20)]
        parts.append(make_part("rc-lid", "Rounded Lid", "lid", base_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0)))

    warnings = ["Wrap the living-hinge band around the rounded base plate and interlock the finger seam."]
    return BoxResult(parts=parts, warnings=warnings, info=BoxInfo(W, D, H, W - 2 * t, D - 2 * t, ih))


ROUNDED_BOX_PARAMS = [
    ParamSpec("radius", "Corner Radius", "float", 16.0, 8.0, 45.0, 1.0, "mm"),
    ParamSpec("hinge_pitch", "Kerf Slit Pitch", "float", 2.0, 1.2, 4.0, 0.1, "mm"),
    ParamSpec("lid", "Include Matching Lid", "bool", True),
]
