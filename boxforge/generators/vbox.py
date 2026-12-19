"""Exact VBox Generator — Stepped-Ear Half-Lap Box (faithfully matching & fixing vbox.dxf).

Features:
- Scalloped (or straight) base & lid plates with smooth rounded corners and outward lobes aligned over every slot.
- Closed through-slots sized for true laser press-fit (t - kerf + clearance).
- Optional micro-serrated crush-rib tabs (just like vbox.dxf!) for glue-free press-fit assembly.
- True alternating top/bottom half-lap stepped-ear corners (fixes the top-only slot bug in vbox.dxf).
- Optional tight-fit cap lid whose skirt rests directly on the stepped corner ears, or flat inset lid.
- Optional egg-crate internal dividers (cleanly notched, zero double-cut edges) and finger pull.
"""
from __future__ import annotations

import math

from ..engine.geom import (
    clamp,
    crush_rib_tab_pts,
    dedupe,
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
from ..engine.types import BoxInfo, BoxParams, BoxResult, ParamSpec, Part, PartKind, Pt


def _scalloped_plate_outline(
    W: float,
    D: float,
    centres_x: list[float],
    centres_z: list[float],
    tab_w: float,
    wave_depth: float,
    corner_r: float,
) -> list[Pt]:
    """Build a rounded rectangle whose rim bulges smoothly outward over each slot centre.

    Baseline sits `wave_depth` inward from [0..W]×[0..D]; directly outside each slot,
    a raised-cosine lobe reaches the outer boundary (0 or W/D), giving extra material
    strength around every slot and zero corner kinks.
    """
    if wave_depth <= 0.05:
        return rounded_rect_pts(0.0, 0.0, W, D, corner_r, segs=8)

    r = clamp(corner_r, 1.0, min(W, D) * 0.12)
    half_lobe = tab_w * 0.92  # smooth bell span around each slot centre

    def lobe_offset(s: float, centres: list[float], edge_len: float) -> float:
        """Return inward offset from outer edge: 0 at lobe peak, `wave_depth` at baseline."""
        # Keep straight/flat near corners
        if s < r + 2.0 or s > edge_len - r - 2.0:
            return wave_depth
        best = 0.0
        for c in centres:
            d = abs(s - c)
            if d < half_lobe:
                v = 0.5 * (1.0 + math.cos(math.pi * d / half_lobe))
                if v > best:
                    best = v
        return wave_depth * (1.0 - best)

    pts: list[Pt] = []
    step = 2.0
    # Four corners of the baseline inset box: [wave_depth .. W - wave_depth] × [wave_depth .. D - wave_depth]
    # Bottom edge: left -> right (x from r + wave_depth to W - r - wave_depth)
    x_start = wave_depth + r
    x_end = W - wave_depth - r
    y_start = wave_depth + r
    y_end = D - wave_depth - r

    # 1. Bottom edge
    n = max(12, int(math.ceil((x_end - x_start) / step)))
    for i in range(n + 1):
        x = x_start + (x_end - x_start) * i / n
        y = lobe_offset(x, centres_x, W)
        pts.append((x, y))

    # Bottom-right rounded corner
    cx, cy = W - wave_depth - r, wave_depth + r
    for i in range(1, 7):
        a = -math.pi * 0.5 + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    # 2. Right edge: bottom -> top
    n = max(12, int(math.ceil((y_end - y_start) / step)))
    for i in range(1, n + 1):
        y = y_start + (y_end - y_start) * i / n
        x = W - lobe_offset(y, centres_z, D)
        pts.append((x, y))

    # Top-right rounded corner
    cx, cy = W - wave_depth - r, D - wave_depth - r
    for i in range(1, 7):
        a = 0.0 + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    # 3. Top edge: right -> left
    n = max(12, int(math.ceil((x_end - x_start) / step)))
    for i in range(1, n + 1):
        x = x_end - (x_end - x_start) * i / n
        y = D - lobe_offset(x, centres_x, W)
        pts.append((x, y))

    # Top-left rounded corner
    cx, cy = wave_depth + r, D - wave_depth - r
    for i in range(1, 7):
        a = math.pi * 0.5 + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    # 4. Left edge: top -> bottom
    n = max(12, int(math.ceil((y_end - y_start) / step)))
    for i in range(1, n + 1):
        y = y_end - (y_end - y_start) * i / n
        x = lobe_offset(y, centres_z, D)
        pts.append((x, y))

    # Bottom-left rounded corner
    cx, cy = wave_depth + r, wave_depth + r
    for i in range(1, 6):
        a = math.pi + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    return dedupe(pts)


def _vbox_wall_outline(
    L: float,
    H: float,
    t: float,
    lip: float,
    slot_w: float,
    ear_h: float,
    half_lap: str,  # "top" (Front/Back) or "bottom" (Left/Right)
    centres: list[float],
    tab_w: float,
    teeth_at: str,  # "bottom" (body) or "top" (lid)
    crush_ribs: bool,
) -> list[Pt]:
    """Build one VBox wall strip with stepped corner ears, alternating half-lap corner slots,
    and bottom (or top) through-tabs (optionally with micro-serrated crush ribs)."""
    # Slot spans [sx0, sx1] on the left corner and [L - sx1, L - sx0] on the right corner.
    # Nominal partner wall sits at [lip, lip + t]. Centre the slot on [lip + t/2].
    mid_slot_l = lip + t * 0.5
    sx0 = rr(mid_slot_l - slot_w * 0.5)
    sx1 = rr(mid_slot_l + slot_w * 0.5)
    rx0 = rr(L - sx1)
    rx1 = rr(L - sx0)

    mid_y = rr(ear_h * 0.5)
    pad_y = 0.05  # tiny overlap clearance at half-lap midpoint so walls seat flush
    stepped = ear_h < H - 0.1
    bumps = 3 if crush_ribs else 0
    bump_h = 0.22 if crush_ribs else 0.0

    pts: list[Pt] = []

    # ---- Bottom edge: left -> right (y = 0) ----
    pts.append((0.0, 0.0))
    if half_lap == "bottom":
        pts.extend([(sx0, 0.0), (sx0, mid_y + pad_y), (sx1, mid_y + pad_y), (sx1, 0.0)])

    if teeth_at == "bottom":
        for c in sorted(centres):
            a = rr(c - tab_w * 0.5)
            b = rr(c + tab_w * 0.5)
            if a > sx1 + 0.5 and b < rx0 - 0.5:
                pts.extend(crush_rib_tab_pts(a, b, 0.0, t, direction=-1, bumps=bumps, bump_h=bump_h))

    if half_lap == "bottom":
        pts.extend([(rx0, 0.0), (rx0, mid_y + pad_y), (rx1, mid_y + pad_y), (rx1, 0.0)])
    pts.append((L, 0.0))

    # ---- Right end edge up to ear_h ----
    pts.append((L, ear_h))

    # ---- Top edge: right -> left ----
    if half_lap == "top":
        pts.extend([(rx1, ear_h), (rx1, mid_y - pad_y), (rx0, mid_y - pad_y), (rx0, H)])
    elif stepped:
        # Left/Right wall with stepped ear: ear stops at ear_h, main wall rises at rx0 (= L - lip - t)
        pts.extend([(rx0, ear_h), (rx0, H)])
    else:
        pts.append((L, H))

    if teeth_at == "top":
        for c in sorted(centres, reverse=True):
            # Reverse order right -> left: flip tab points
            a = rr(c - tab_w * 0.5)
            b = rr(c + tab_w * 0.5)
            if a > sx1 + 0.5 and b < rx0 - 0.5:
                tab_pts = crush_rib_tab_pts(a, b, H, t, direction=+1, bumps=bumps, bump_h=bump_h)
                pts.extend(reversed(tab_pts))

    if half_lap == "top":
        pts.extend([(sx1, H), (sx1, mid_y - pad_y), (sx0, mid_y - pad_y), (sx0, ear_h)])
    elif stepped:
        pts.extend([(sx1, H), (sx1, ear_h)])
    else:
        pts.append((0.0, H))

    pts.append((0.0, ear_h))
    return dedupe(pts)


def build_vbox(p: BoxParams) -> BoxResult:
    fit = get_fit(p)
    t = fit.t
    lip = clamp(float(p.get("lip", p.vbox_lip)), max(2.5, t * 0.9), 25.0)
    tab_w = clamp(fit.finger, 6.0, 45.0)
    scallop = (p.joinery != "vbox_ledge") and bool(p.get("scallop", True))
    crush_ribs = bool(p.vbox_crush_ribs) and bool(p.get("crush_ribs", True))
    lid_type = str(p.get("lid", "cap"))
    lid_h_req = float(p.get("lid_height", 20.0))
    pull = bool(p.get("pull", False))

    # Resolve inside vs outside dimensions
    end_in = lip + t
    W, D, H = resolve_dims(p, wall_extra_w=2.0 * end_in, wall_extra_d=2.0 * end_in, wall_extra_h=t)
    W = max(W, 2.0 * end_in + tab_w + 16.0)
    D = max(D, 2.0 * end_in + tab_w + 16.0)
    H = max(H, max(16.0, 4.0 * t))

    iw = W - 2.0 * end_in
    id_ = D - 2.0 * end_in
    warnings: list[str] = []
    parts: list[Part] = []

    lid_h = clamp(lid_h_req, max(8.0, 2.5 * t), H - max(8.0, 2.5 * t)) if lid_type == "cap" else 0.0
    ear_h = H - lid_h if lid_type == "cap" else H
    if lid_type == "cap" and lid_h_req > H - 2.5 * t:
        warnings.append("Lid skirt height was clamped so the body corner ears stay strong.")

    # Tab layout along interior span, expressed in wall-local coordinates [0..W] / [0..D]
    margin = end_in + max(6.0, tab_w * 0.55)
    centres_x = tab_centres(W, tab_w, margin, pitch_mult=2.2)
    centres_z = tab_centres(D, tab_w, margin, pitch_mult=2.2)

    slot_w = fit.slot_thickness
    slot_l = fit.slot_length(tab_w)
    wave_depth = min(2.4, max(0.0, lip - 2.6)) if scallop else 0.0
    corner_r = min(5.0, lip)

    # ---- 1. Base Plate ----
    base_holes: list[list[Pt]] = []
    slot_y_front = rr(lip + (t - slot_w) * 0.5)
    slot_y_back = rr(D - lip - t + (t - slot_w) * 0.5)
    slot_x_left = rr(lip + (t - slot_w) * 0.5)
    slot_x_right = rr(W - lip - t + (t - slot_w) * 0.5)

    for cx in centres_x:
        base_holes.append(rect_pts(cx - slot_l * 0.5, slot_y_front, slot_l, slot_w))
        base_holes.append(rect_pts(cx - slot_l * 0.5, slot_y_back, slot_l, slot_w))
    for cz in centres_z:
        base_holes.append(rect_pts(slot_x_left, cz - slot_l * 0.5, slot_w, slot_l))
        base_holes.append(rect_pts(slot_x_right, cz - slot_l * 0.5, slot_w, slot_l))

    base_outline = _scalloped_plate_outline(W, D, centres_x, centres_z, tab_w, wave_depth, corner_r)

    # ---- 2. Four Body Wall Strips ----
    # Front/Back: top-down half-lap slot (own bottom half of corner)
    # Left/Right: bottom-up half-lap slot (own top half of corner)
    fb_outline = _vbox_wall_outline(W, H, t, lip, slot_w, ear_h, "top", centres_x, tab_w, "bottom", crush_ribs)
    lr_outline = _vbox_wall_outline(D, H, t, lip, slot_w, ear_h, "bottom", centres_z, tab_w, "bottom", crush_ribs)

    front_holes: list[list[Pt]] = []
    if pull and H >= 28.0:
        front_holes.append(stadium_pts(W * 0.5, H - min(18.0, H * 0.25), min(iw * 0.35, 70.0), min(18.0, H * 0.22)))

    # 3D poses (Y-up; local Z=+t extrudes inward/outward according to rotation):
    # Base plate: rot=(+pi/2, 0, 0), pos=(0, t, 0) -> local (x, y, z) maps to world (x, t - z, y), so z∈[0,t] -> y∈[0,t]!
    # Front wall: rot=(0, 0, 0), pos=(0, t, lip) -> local (u, v, z) -> world (u, t+v, lip+z), tabs v∈[-t,0] -> y∈[0,t]!
    # Back wall:  rot=(0, pi, 0), pos=(W, t, D - lip) -> local (u, v, z) -> world (W-u, t+v, D-lip-z)
    # Left wall:  rot=(0, pi/2, 0), pos=(lip, t, D) -> local (u, v, z) -> world (lip+z, t+v, D-u)
    # Right wall: rot=(0, -pi/2, 0), pos=(W - lip, t, 0) -> local (u, v, z) -> world (W-lip-z, t+v, u)
    # Wait: for Back/Left walls, because u is reversed (W-u / D-u) and centres_x/z are symmetric, slots align 100%!
    parts.append(make_part("vbox-front", "Front Wall", "wall", fb_outline, front_holes, rot=(0.0, 0.0, 0.0), pos=(0.0, t, lip)))
    parts.append(make_part("vbox-back", "Back Wall", "wall", fb_outline, [], rot=(0.0, math.pi, 0.0), pos=(W, t, D - lip)))
    parts.append(make_part("vbox-left", "Left Wall", "wall", lr_outline, [], rot=(0.0, math.pi * 0.5, 0.0), pos=(lip, t, D)))
    parts.append(make_part("vbox-right", "Right Wall", "wall", lr_outline, [], rot=(0.0, -math.pi * 0.5, 0.0), pos=(W - lip, t, 0.0)))

    # ---- 3. Optional Internal Egg-Crate Dividers (cleanly notched, zero double-cut holes!) ----
    cols = max(1, int(p.cols))
    rows = max(1, int(p.rows))
    hd = clamp(p.divider_ratio * H, max(10.0, 3.0 * t), H - 0.5)
    div_tab = clamp(tab_w * 0.8, 6.0, 18.0)
    div_slot_l = fit.slot_length(div_tab)
    xc = [end_in + iw * (i + 1) / cols for i in range(cols - 1)] if cols > 1 else []
    zc = [end_in + id_ * (j + 1) / rows for j in range(rows - 1)] if rows > 1 else []

    if cols > 1 and iw / cols < 3.0 * t:
        warnings.append("Column compartments are very narrow relative to material thickness.")
    if rows > 1 and id_ / rows < 3.0 * t:
        warnings.append("Row compartments are very narrow relative to material thickness.")

    for j, z in enumerate(zc):
        tc = tab_centres(iw, div_tab, max(4.0, t * 1.5), pitch_mult=2.4)
        bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
        top_raw = [(x - end_in - slot_w * 0.5, x - end_in + slot_w * 0.5, hd * 0.5 + 0.05) for x in xc]
        top_segs = flip_segs(top_raw, iw)
        for c in tc:
            base_holes.append(rect_pts(end_in + c - div_slot_l * 0.5, z - slot_w * 0.5, div_slot_l, slot_w))
        outline = panel_outline(iw, hd, bottom=bot_segs, top=top_segs)
        parts.append(make_part(f"div-a-{j}", f"Divider A{j + 1}", "divider", outline, rot=(0.0, 0.0, 0.0), pos=(end_in, t, z - t * 0.5)))

    for i, x in enumerate(xc):
        if rows > 1:
            # Cross-lap slots from bottom (in Left-wall orientation u = D - end_in - z)
            bot_segs = [(D - end_in - z - slot_w * 0.5, D - end_in - z + slot_w * 0.5, hd * 0.5 + 0.05) for z in zc]
        else:
            tc = tab_centres(id_, div_tab, max(4.0, t * 1.5), pitch_mult=2.4)
            bot_segs = [(c - div_tab * 0.5, c + div_tab * 0.5, -t) for c in tc]
            for c in tc:
                base_holes.append(rect_pts(x - slot_w * 0.5, D - end_in - c - div_slot_l * 0.5, slot_w, div_slot_l))
        outline = panel_outline(id_, hd, bottom=bot_segs)
        parts.append(make_part(f"div-b-{i}", f"Divider B{i + 1}", "divider", outline, rot=(0.0, math.pi * 0.5, 0.0), pos=(x - t * 0.5, t, D - end_in)))

    # Prepend base plate with all holes
    parts.insert(0, make_part("vbox-base", "Base Plate", "plate", base_outline, base_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0)))

    # ---- 4. Optional Cap Lid or Flat Lid ----
    total_h = t + H
    outer_w, outer_d = W, D
    if lid_type == "cap":
        slip = fit.slip_gap
        e = t + slip
        WL = W + 2.0 * e
        DL = D + 2.0 * e
        outer_w, outer_d = WL, DL
        total_h = t + H + t

        l_centres_x = tab_centres(WL, tab_w, margin, pitch_mult=2.2)
        l_centres_z = tab_centres(DL, tab_w, margin, pitch_mult=2.2)

        lid_holes: list[list[Pt]] = []
        lsy_f = rr(lip + (t - slot_w) * 0.5)
        lsy_b = rr(DL - lip - t + (t - slot_w) * 0.5)
        lsx_l = rr(lip + (t - slot_w) * 0.5)
        lsx_r = rr(WL - lip - t + (t - slot_w) * 0.5)
        for cx in l_centres_x:
            lid_holes.append(rect_pts(cx - slot_l * 0.5, lsy_f, slot_l, slot_w))
            lid_holes.append(rect_pts(cx - slot_l * 0.5, lsy_b, slot_l, slot_w))
        for cz in l_centres_z:
            lid_holes.append(rect_pts(lsx_l, cz - slot_l * 0.5, slot_w, slot_l))
            lid_holes.append(rect_pts(lsx_r, cz - slot_l * 0.5, slot_w, slot_l))

        lid_plate_outline = _scalloped_plate_outline(WL, DL, l_centres_x, l_centres_z, tab_w, wave_depth, corner_r)
        # Lid skirt walls: tabs at TOP (going up into lid plate), alternating half-lap corners!
        l_fb_outline = _vbox_wall_outline(WL, lid_h, t, lip, slot_w, lid_h, "bottom", l_centres_x, tab_w, "top", crush_ribs)
        l_lr_outline = _vbox_wall_outline(DL, lid_h, t, lip, slot_w, lid_h, "top", l_centres_z, tab_w, "top", crush_ribs)

        ly = t + H - lid_h + 0.05  # rests cleanly on the stepped ears!
        parts.append(make_part("vbox-lid-plate", "Lid Plate", "lid", lid_plate_outline, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-e, total_h + 0.05, -e)))
        parts.append(make_part("vbox-lid-front", "Lid Front", "lid", l_fb_outline, [], rot=(0.0, 0.0, 0.0), pos=(-e, ly, -e + lip)))
        parts.append(make_part("vbox-lid-back", "Lid Back", "lid", l_fb_outline, [], rot=(0.0, math.pi, 0.0), pos=(-e + WL, ly, -e + DL - lip)))
        parts.append(make_part("vbox-lid-left", "Lid Left", "lid", l_lr_outline, [], rot=(0.0, math.pi * 0.5, 0.0), pos=(-e + lip, ly, -e + DL)))
        parts.append(make_part("vbox-lid-right", "Lid Right", "lid", l_lr_outline, [], rot=(0.0, -math.pi * 0.5, 0.0), pos=(-e + WL - lip, ly, -e)))
    elif lid_type == "flat":
        slip = fit.slip_gap
        total_h = t + H + t
        lw, ld = iw - slip, id_ - slip
        lid_out = rounded_rect_pts(0.0, 0.0, lw, ld, 2.0, segs=6)
        lid_holes = [stadium_pts(lw * 0.5, ld * 0.5, min(28.0, lw * 0.25), min(12.0, ld * 0.15))] if lw > 40 else []
        parts.append(make_part("vbox-flat-lid", "Flat Lid", "lid", lid_out, lid_holes, rot=(math.pi * 0.5, 0.0, 0.0), pos=(end_in + slip * 0.5, t + H + t, end_in + slip * 0.5)))

    if len(centres_x) < 2 or len(centres_z) < 2:
        warnings.append("Box is small for this tab width — reduce Finger/Tab width for more joints.")

    return BoxResult(
        parts=parts,
        warnings=warnings,
        info=BoxInfo(outer_w=outer_w, outer_d=outer_d, outer_h=total_h, inner_w=iw, inner_d=id_, inner_h=H),
    )


VBOX_PARAMS = [
    ParamSpec("lid", "Lid Style", "choice", "cap", choices=[("cap", "Stepped Cap Lid"), ("flat", "Flat Inset Lid"), ("none", "Open (No Lid)")]),
    ParamSpec("lid_height", "Lid Skirt Height", "float", 20.0, 8.0, 150.0, 1.0, "mm"),
    ParamSpec("pull", "Front Finger Pull", "bool", False),
]
