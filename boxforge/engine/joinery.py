"""Universal Joinery Engine — Classic Finger, VBox Outer Connectors (Scalloped / Clean Ledge), and T-Slot Bolts.

Key architectural invariant:
  `build_box_shell(W, D, H, ...)` ALWAYS preserves the exact core interior cavity:
    X in [x_offset + t .. x_offset + W - t]
    Y in [y_offset + (t if has_bottom) .. y_offset + H - (t if has_top)]
    Z in [z_offset + t .. z_offset + D - t]

  In VBox modes (`vbox_scallop` / `vbox_ledge`), the plate ledge and protruding half-lap
  corner ears grow OUTWARD by `lip`, and all caller-supplied holes (dividers, handles,
  windows, vents, coin slots) are shifted automatically so every generator gets authentic
  VBox outer connectors with zero overlap and zero broken internal alignment.
"""
from __future__ import annotations

import math

from .geom import (
    circle_pts,
    clamp,
    crush_rib_tab_pts,
    dedupe,
    finger_edge_segs,
    flip_segs,
    make_part,
    panel_outline,
    rect_pts,
    rounded_rect_pts,
    rr,
    tab_centres,
)
from .kerf import FitSpec
from .types import JoineryStyle, Part, PartKind, Pt


def scalloped_plate_outline(
    W: float,
    D: float,
    centres_x: list[float],
    centres_z: list[float],
    tab_w: float,
    wave_depth: float,
    corner_r: float,
) -> list[Pt]:
    """Rounded rectangle whose rim bulges smoothly outward over every slot centre (vbox.dxf style)."""
    if wave_depth <= 0.05:
        return rounded_rect_pts(0.0, 0.0, W, D, corner_r, segs=8)

    r = clamp(corner_r, 1.0, min(W, D) * 0.12)
    half_lobe = tab_w * 0.92

    def lobe_offset(s: float, centres: list[float], edge_len: float) -> float:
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
    x_start, x_end = wave_depth + r, W - wave_depth - r
    y_start, y_end = wave_depth + r, D - wave_depth - r

    n = max(12, int(math.ceil((x_end - x_start) / step)))
    for i in range(n + 1):
        x = x_start + (x_end - x_start) * i / n
        pts.append((x, lobe_offset(x, centres_x, W)))

    cx, cy = W - wave_depth - r, wave_depth + r
    for i in range(1, 7):
        a = -math.pi * 0.5 + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    n = max(12, int(math.ceil((y_end - y_start) / step)))
    for i in range(1, n + 1):
        y = y_start + (y_end - y_start) * i / n
        pts.append((W - lobe_offset(y, centres_z, D), y))

    cx, cy = W - wave_depth - r, D - wave_depth - r
    for i in range(1, 7):
        a = (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    n = max(12, int(math.ceil((x_end - x_start) / step)))
    for i in range(1, n + 1):
        x = x_end - (x_end - x_start) * i / n
        pts.append((x, D - lobe_offset(x, centres_x, W)))

    cx, cy = wave_depth + r, D - wave_depth - r
    for i in range(1, 7):
        a = math.pi * 0.5 + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    n = max(12, int(math.ceil((y_end - y_start) / step)))
    for i in range(1, n + 1):
        y = y_end - (y_end - y_start) * i / n
        pts.append((lobe_offset(y, centres_z, D), y))

    cx, cy = wave_depth + r, wave_depth + r
    for i in range(1, 6):
        a = math.pi + (math.pi * 0.5) * i / 6
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))

    return dedupe(pts)


def vbox_wall_outline(
    L: float,
    H: float,
    t: float,
    lip: float,
    slot_w: float,
    ear_h: float,
    half_lap: str,          # "top" (Front/Back) or "bottom" (Left/Right)
    centres: list[float],
    tab_w: float,
    has_bottom: bool,
    has_top: bool,
    crush_ribs: bool,
) -> list[Pt]:
    """Build a VBox wall strip with protruding half-lap corner ears and bottom/top through-tabs."""
    mid_slot_l = lip + t * 0.5
    sx0 = rr(mid_slot_l - slot_w * 0.5)
    sx1 = rr(mid_slot_l + slot_w * 0.5)
    rx0 = rr(L - sx1)
    rx1 = rr(L - sx0)

    mid_y = rr(ear_h * 0.5)
    pad_y = 0.05
    stepped = ear_h < H - 0.1
    bumps = 3 if crush_ribs else 0
    bump_h = 0.22 if crush_ribs else 0.0

    pts: list[Pt] = [(0.0, 0.0)]

    # Bottom edge: left -> right
    if half_lap == "bottom":
        pts.extend([(sx0, 0.0), (sx0, mid_y + pad_y), (sx1, mid_y + pad_y), (sx1, 0.0)])

    if has_bottom:
        for c in sorted(centres):
            a, b = rr(c - tab_w * 0.5), rr(c + tab_w * 0.5)
            if a > sx1 + 0.5 and b < rx0 - 0.5:
                pts.extend(crush_rib_tab_pts(a, b, 0.0, t, direction=-1, bumps=bumps, bump_h=bump_h))

    if half_lap == "bottom":
        pts.extend([(rx0, 0.0), (rx0, mid_y + pad_y), (rx1, mid_y + pad_y), (rx1, 0.0)])
    pts.append((L, 0.0))

    # Right end up to ear_h
    pts.append((L, ear_h))

    # Top edge: right -> left
    if half_lap == "top":
        pts.extend([(rx1, ear_h), (rx1, mid_y - pad_y), (rx0, mid_y - pad_y), (rx0, H)])
    elif stepped:
        pts.extend([(rx0, ear_h), (rx0, H)])
    else:
        pts.append((L, H))

    if has_top:
        for c in sorted(centres, reverse=True):
            a, b = rr(c - tab_w * 0.5), rr(c + tab_w * 0.5)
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


def _shift_holes(holes: list[list[Pt]] | None, dx: float, dy: float) -> list[list[Pt]]:
    if not holes:
        return []
    return [[(rr(px + dx), rr(py + dy)) for px, py in h] for h in holes]


def _tslot_cutout(cx: float, edge_y: float, direction: int, screw_d: float, nut_w: float, nut_h: float, depth: float) -> list[Pt]:
    """Closed T-slot bolt + captive-nut pocket inside a wall (direction=+1 from bottom, -1 from top)."""
    sr = screw_d * 0.5
    nw = nut_w * 0.5
    y0 = edge_y + direction * 2.0
    y1 = y0 + direction * (depth * 0.42)
    y2 = y1 + direction * nut_h
    y3 = y0 + direction * depth
    pts = [
        (cx - sr, y0),
        (cx - sr, y1),
        (cx - nw, y1),
        (cx - nw, y2),
        (cx - sr, y2),
        (cx - sr, y3),
        (cx + sr, y3),
        (cx + sr, y2),
        (cx + nw, y2),
        (cx + nw, y1),
        (cx + sr, y1),
        (cx + sr, y0),
    ]
    return dedupe(pts if direction > 0 else list(reversed(pts)))


def build_box_shell(
    W: float,
    D: float,
    H: float,
    fit: FitSpec,
    joinery: JoineryStyle = "finger",
    vbox_lip: float = 5.0,
    vbox_crush_ribs: bool = True,
    tslot_screw_d: float = 3.0,
    tslot_nut_w: float = 5.5,
    has_top: bool = True,
    has_bottom: bool = True,
    prefix: str = "box",
    y_offset: float = 0.0,
    x_offset: float = 0.0,
    z_offset: float = 0.0,
    kind_wall: PartKind = "wall",
    kind_plate: PartKind = "plate",
    front_holes: list[list[Pt]] | None = None,
    side_holes: list[list[Pt]] | None = None,
    top_holes: list[list[Pt]] | None = None,
    extra_base_holes: list[list[Pt]] | None = None,
    cap_seat_h: float = 0.0,
    flip_half_lap: bool = False,
) -> list[Part]:
    """Build a zero-interference 3D box shell in any of the 4 joinery styles.

    Core interior cavity is invariant across all joinery styles:
      X: [x_offset + t .. x_offset + W - t]
      Y: [y_offset + (t if has_bottom) .. y_offset + H - (t if has_top)]
      Z: [z_offset + t .. z_offset + D - t]
    """
    t = fit.t
    iw = W - 2.0 * t
    id_ = D - 2.0 * t
    y_bot = y_offset + (t if has_bottom else 0.0)
    ih = H - (t if has_bottom else 0.0) - (t if has_top else 0.0)

    # ---------------- VBOX OUTER-CONNECTOR MODES ----------------
    if joinery in ("vbox_scallop", "vbox_ledge"):
        lip = clamp(vbox_lip, max(2.5, t * 0.9), 22.0)
        Wp = W + 2.0 * lip
        Dp = D + 2.0 * lip
        tab_w = clamp(fit.finger, 6.0, 42.0)
        slot_w = fit.slot_thickness
        slot_l = fit.slot_length(tab_w)
        end_in = lip + t
        margin = end_in + max(4.0, tab_w * 0.5)

        centres_x = tab_centres(Wp, tab_w, margin, pitch_mult=2.2)
        centres_z = tab_centres(Dp, tab_w, margin, pitch_mult=2.2)
        wave_depth = min(2.4, max(0.0, lip - 2.6)) if joinery == "vbox_scallop" else 0.0
        corner_r = min(5.0, lip)

        def make_plate_slots() -> list[list[Pt]]:
            holes: list[list[Pt]] = []
            sy_f = rr(lip + (t - slot_w) * 0.5)
            sy_b = rr(Dp - lip - t + (t - slot_w) * 0.5)
            sx_l = rr(lip + (t - slot_w) * 0.5)
            sx_r = rr(Wp - lip - t + (t - slot_w) * 0.5)
            for cx in centres_x:
                holes.append(rect_pts(cx - slot_l * 0.5, sy_f, slot_l, slot_w))
                holes.append(rect_pts(cx - slot_l * 0.5, sy_b, slot_l, slot_w))
            for cz in centres_z:
                holes.append(rect_pts(sx_l, cz - slot_l * 0.5, slot_w, slot_l))
                holes.append(rect_pts(sx_r, cz - slot_l * 0.5, slot_w, slot_l))
            return holes

        plate_out = scalloped_plate_outline(Wp, Dp, centres_x, centres_z, tab_w, wave_depth, corner_r)
        parts: list[Part] = []

        if has_bottom:
            b_holes = make_plate_slots() + _shift_holes(extra_base_holes, lip, lip)
            parts.append(make_part(
                f"{prefix}-bottom", f"{prefix.title()} Bottom", kind_plate, plate_out,
                holes=b_holes,
                rot=(math.pi * 0.5, 0.0, 0.0), pos=(x_offset - lip, y_offset + t, z_offset - lip),
            ))

        if has_top:
            t_holes = make_plate_slots() + _shift_holes(top_holes, lip, lip)
            parts.append(make_part(
                f"{prefix}-top", f"{prefix.title()} Top", "lid" if kind_plate == "lid" else kind_plate, plate_out,
                holes=t_holes,
                rot=(math.pi * 0.5, 0.0, 0.0), pos=(x_offset - lip, y_offset + H, z_offset - lip),
            ))

        ear_h = max(4.0, ih - cap_seat_h) if cap_seat_h > 0.1 else ih
        fb_lap = "bottom" if flip_half_lap else "top"
        lr_lap = "top" if flip_half_lap else "bottom"

        fb_out = vbox_wall_outline(Wp, ih, t, lip, slot_w, ear_h, fb_lap, centres_x, tab_w, has_bottom, has_top, vbox_crush_ribs)
        lr_out = vbox_wall_outline(Dp, ih, t, lip, slot_w, ear_h, lr_lap, centres_z, tab_w, has_bottom, has_top, vbox_crush_ribs)

        # Shift caller-provided front/side holes from core wall coords to VBox extended wall coords!
        # Core front wall u ∈ [0..W] -> VBox front wall u ∈ [lip .. lip+W]
        # Core side wall u ∈ [0..id_] -> VBox side wall u ∈ [lip+t .. lip+t+id_]
        f_holes_shifted = _shift_holes(front_holes, lip, 0.0)
        s_holes_shifted = _shift_holes(side_holes, lip + t, 0.0)

        parts.append(make_part(
            f"{prefix}-front", f"{prefix.title()} Front", kind_wall, fb_out,
            holes=f_holes_shifted,
            rot=(0.0, 0.0, 0.0), pos=(x_offset - lip, y_bot, z_offset),
        ))
        parts.append(make_part(
            f"{prefix}-back", f"{prefix.title()} Back", kind_wall, fb_out,
            rot=(0.0, math.pi, 0.0), pos=(x_offset + W + lip, y_bot, z_offset + D),
        ))
        parts.append(make_part(
            f"{prefix}-left", f"{prefix.title()} Left", kind_wall, lr_out,
            holes=s_holes_shifted,
            rot=(0.0, math.pi * 0.5, 0.0), pos=(x_offset, y_bot, z_offset + D + lip),
        ))
        parts.append(make_part(
            f"{prefix}-right", f"{prefix.title()} Right", kind_wall, lr_out,
            holes=s_holes_shifted,
            rot=(0.0, -math.pi * 0.5, 0.0), pos=(x_offset + W, y_bot, z_offset - lip),
        ))
        return parts

    # ---------------- CLASSIC FINGER & T-SLOT BOLT MODES ----------------
    finger = fit.finger
    comp = fit.finger_comp

    fb_h_male = finger_edge_segs(W, t, finger, male=True, kerf_comp=comp, start_pad=t, end_pad=t)
    plate_x_notches = finger_edge_segs(W, t, finger, male=False, kerf_comp=comp, start_pad=t, end_pad=t)
    lr_h_male = finger_edge_segs(id_, t, finger, male=True, kerf_comp=comp, start_pad=0.0, end_pad=0.0)
    plate_z_notches = finger_edge_segs(D, t, finger, male=False, kerf_comp=comp, start_pad=t, end_pad=t)
    lr_v_male = finger_edge_segs(ih, t, finger, male=True, kerf_comp=comp, start_pad=0.0, end_pad=0.0)
    fb_v_notches = finger_edge_segs(ih, t, finger, male=False, kerf_comp=comp, start_pad=0.0, end_pad=0.0)

    b_holes = list(extra_base_holes or [])
    t_holes = list(top_holes or [])
    f_holes = list(front_holes or [])
    bk_holes: list[list[Pt]] = []
    s_holes = list(side_holes or [])

    # Add T-slot captive-nut pockets & mating bolt holes when joinery == "tslot"
    # Always place bolts at the centre of solid EVEN plate segments (never inside a notch!)
    if joinery == "tslot" and ih >= 22.0 and iw >= 36.0 and id_ >= 36.0:
        from .geom import finger_count
        sd = clamp(tslot_screw_d, 2.0, 5.0)
        nw = clamp(tslot_nut_w, sd + 1.5, 9.0)
        nh = max(2.2, sd * 0.85)
        depth = max(8.0, sd * 3.0)

        def solid_bolt_positions(total_len: float, pad: float) -> list[float]:
            usable = total_len - 2.0 * pad
            n = finger_count(usable, finger)
            sw = usable / n
            # Even segments (0, 2, 4, ..., n-1) are SOLID on the plate (notches are odd segments!)
            if n >= 5:
                idxs = [2, n - 3] if n >= 7 else [2]
            else:
                idxs = [0]
            return [rr(pad + (idx + 0.5) * sw) for idx in idxs]

        bx_list = solid_bolt_positions(W, t)
        bz_list = solid_bolt_positions(D, t)

        for bx in bx_list:
            if has_bottom:
                b_holes.append(circle_pts(bx, t * 0.5, sd * 0.5 + 0.1, 16))
                b_holes.append(circle_pts(bx, D - t * 0.5, sd * 0.5 + 0.1, 16))
                f_holes.append(_tslot_cutout(bx, 0.0, +1, sd, nw, nh, depth))
                bk_holes.append(_tslot_cutout(bx, 0.0, +1, sd, nw, nh, depth))
            if has_top:
                t_holes.append(circle_pts(bx, t * 0.5, sd * 0.5 + 0.1, 16))
                t_holes.append(circle_pts(bx, D - t * 0.5, sd * 0.5 + 0.1, 16))
                f_holes.append(_tslot_cutout(bx, ih, -1, sd, nw, nh, depth))
                bk_holes.append(_tslot_cutout(bx, ih, -1, sd, nw, nh, depth))

        for bz in bz_list:
            u_s = bz - t
            if u_s < 8.0 or u_s > id_ - 8.0:
                continue
            if has_bottom:
                b_holes.append(circle_pts(t * 0.5, bz, sd * 0.5 + 0.1, 16))
                b_holes.append(circle_pts(W - t * 0.5, bz, sd * 0.5 + 0.1, 16))
                s_holes.append(_tslot_cutout(u_s, 0.0, +1, sd, nw, nh, depth))
            if has_top:
                t_holes.append(circle_pts(t * 0.5, bz, sd * 0.5 + 0.1, 16))
                t_holes.append(circle_pts(W - t * 0.5, bz, sd * 0.5 + 0.1, 16))
                s_holes.append(_tslot_cutout(u_s, ih, -1, sd, nw, nh, depth))

    parts = []
    if has_bottom:
        p_out = panel_outline(W, D, bottom=plate_x_notches, right=plate_z_notches, top=flip_segs(plate_x_notches, W), left=flip_segs(plate_z_notches, D))
        parts.append(make_part(
            f"{prefix}-bottom", f"{prefix.title()} Bottom", kind_plate, p_out,
            holes=b_holes,
            rot=(math.pi * 0.5, 0.0, 0.0), pos=(x_offset, y_offset + t, z_offset),
        ))

    if has_top:
        t_out = panel_outline(W, D, bottom=plate_x_notches, right=plate_z_notches, top=flip_segs(plate_x_notches, W), left=flip_segs(plate_z_notches, D))
        parts.append(make_part(
            f"{prefix}-top", f"{prefix.title()} Top", "lid" if kind_plate == "lid" else kind_plate, t_out,
            holes=t_holes,
            rot=(math.pi * 0.5, 0.0, 0.0), pos=(x_offset, y_offset + H, z_offset),
        ))

    fb_out = panel_outline(W, ih, bottom=fb_h_male if has_bottom else (), right=fb_v_notches, top=flip_segs(fb_h_male, W) if has_top else (), left=flip_segs(fb_v_notches, ih))
    parts.append(make_part(f"{prefix}-front", f"{prefix.title()} Front", kind_wall, fb_out, holes=f_holes, rot=(0.0, 0.0, 0.0), pos=(x_offset, y_bot, z_offset)))
    parts.append(make_part(f"{prefix}-back", f"{prefix.title()} Back", kind_wall, fb_out, holes=bk_holes, rot=(0.0, math.pi, 0.0), pos=(x_offset + W, y_bot, z_offset + D)))

    lr_out = panel_outline(id_, ih, bottom=lr_h_male if has_bottom else (), right=lr_v_male, top=flip_segs(lr_h_male, id_) if has_top else (), left=flip_segs(lr_v_male, ih))
    parts.append(make_part(f"{prefix}-left", f"{prefix.title()} Left", kind_wall, lr_out, holes=s_holes, rot=(0.0, math.pi * 0.5, 0.0), pos=(x_offset, y_bot, z_offset + D - t)))
    parts.append(make_part(f"{prefix}-right", f"{prefix.title()} Right", kind_wall, lr_out, holes=s_holes, rot=(0.0, -math.pi * 0.5, 0.0), pos=(x_offset + W, y_bot, z_offset + t)))
    return parts
