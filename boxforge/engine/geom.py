"""Reusable 2D/3D geometry primitives for parametric laser-cut boxes.

Every generator builds on these clean, numerically stable primitives:
- Exact finger-joint edges (male / female, corner-safe, kerf-aware)
- Crush-rib / micro-serrated press-fit tabs (matching vbox.dxf!)
- Aligned scalloped / wavy plates with rounded corners
- Living-hinge kerf slit patterns
- Stadium / finger-pull / handle cutouts
- Polygon cleaning, area, perimeter, point-in-polygon
"""
from __future__ import annotations

import math
from typing import Sequence

from .types import LineSeg, Part, PartKind, Pt, Vec3

EPS = 1e-4


def rr(v: float) -> float:
    return round(v, 3)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def dedupe(pts: Sequence[Pt], tol: float = 1e-4) -> list[Pt]:
    out: list[Pt] = []
    for x, y in pts:
        rx, ry = rr(x), rr(y)
        if not out or abs(out[-1][0] - rx) > tol or abs(out[-1][1] - ry) > tol:
            out.append((rx, ry))
    while len(out) > 2 and abs(out[0][0] - out[-1][0]) <= tol and abs(out[0][1] - out[-1][1]) <= tol:
        out.pop()
    # Remove strictly collinear middle points to keep DXF/SVG super lean
    if len(out) <= 3:
        return out
    cleaned: list[Pt] = []
    n = len(out)
    for i in range(n):
        p0 = out[(i - 1) % n]
        p1 = out[i]
        p2 = out[(i + 1) % n]
        dx1, dy1 = p1[0] - p0[0], p1[1] - p0[1]
        dx2, dy2 = p2[0] - p1[0], p2[1] - p1[1]
        cross = abs(dx1 * dy2 - dy1 * dx2)
        dot = dx1 * dx2 + dy1 * dy2
        if cross > 1e-5 or dot < 0:
            cleaned.append(p1)
    return cleaned if len(cleaned) >= 3 else out


def poly_area(pts: Sequence[Pt]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return abs(a) * 0.5


def poly_signed_area(pts: Sequence[Pt]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a * 0.5


def ensure_ccw(pts: list[Pt]) -> list[Pt]:
    return pts if poly_signed_area(pts) >= 0 else list(reversed(pts))


def poly_perimeter(pts: Sequence[Pt]) -> float:
    total = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        total += math.hypot(x2 - x1, y2 - y1)
    return total


def part_cut_length(part: Part) -> float:
    total = poly_perimeter(part.outline)
    for h in part.holes:
        total += poly_perimeter(h)
    for seg in part.cuts:
        pts = seg.points
        for i in range(len(pts) - 1):
            total += math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
    return total


def point_in_poly(pts: Sequence[Pt], x: float, y: float) -> bool:
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < ((xj - xi) * (y - yi)) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def rect_pts(x: float, y: float, w: float, h: float) -> list[Pt]:
    return [
        (rr(x), rr(y)),
        (rr(x + w), rr(y)),
        (rr(x + w), rr(y + h)),
        (rr(x), rr(y + h)),
    ]


def rounded_rect_pts(x: float, y: float, w: float, h: float, r: float, segs: int = 8) -> list[Pt]:
    r = clamp(r, 0.0, min(w, h) * 0.49)
    if r < 0.05:
        return rect_pts(x, y, w, h)
    pts: list[Pt] = []
    corners = [
        (x + w - r, y + r, -math.pi / 2, 0.0),
        (x + w - r, y + h - r, 0.0, math.pi / 2),
        (x + r, y + h - r, math.pi / 2, math.pi),
        (x + r, y + r, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return dedupe(pts)


def circle_pts(cx: float, cy: float, r: float, segs: int = 24) -> list[Pt]:
    return dedupe([(cx + math.cos(2 * math.pi * i / segs) * r, cy + math.sin(2 * math.pi * i / segs) * r) for i in range(segs)])


def stadium_pts(cx: float, cy: float, w: float, h: float, segs: int = 12) -> list[Pt]:
    if w < h:
        # vertical stadium
        r = w * 0.5
        pts: list[Pt] = []
        for i in range(segs + 1):
            a = math.pi + math.pi * i / segs
            pts.append((cx + math.cos(a) * r, cy - h * 0.5 + r + math.sin(a) * r))
        for i in range(segs + 1):
            a = math.pi * i / segs
            pts.append((cx + math.cos(a) * r, cy + h * 0.5 - r + math.sin(a) * r))
        return dedupe(pts)
    r = min(h * 0.5, w * 0.5)
    pts = []
    for i in range(segs + 1):
        a = -math.pi * 0.5 + math.pi * i / segs
        pts.append((cx + w * 0.5 - r + math.cos(a) * r, cy + math.sin(a) * r))
    for i in range(segs + 1):
        a = math.pi * 0.5 + math.pi * i / segs
        pts.append((cx - w * 0.5 + r + math.cos(a) * r, cy + math.sin(a) * r))
    return dedupe(pts)


def regular_polygon_pts(cx: float, cy: float, radius: float, sides: int, phase: float = 0.0) -> list[Pt]:
    return dedupe([
        (cx + radius * math.cos(phase + 2 * math.pi * i / sides),
         cy + radius * math.sin(phase + 2 * math.pi * i / sides))
        for i in range(sides)
    ])


# ---------------------------------------------------------------------------
# Edge-feature builder for rectangular panels
# ---------------------------------------------------------------------------

def finger_count(length: float, finger_w: float, margin: float = 0.0) -> int:
    """Return an odd number of segments >= 3 so fingers are symmetric."""
    usable = max(0.0, length - 2.0 * margin)
    if usable < finger_w * 1.5:
        return 1
    n = max(3, int(round(usable / max(2.0, finger_w))))
    if n % 2 == 0:
        n += 1
    return min(n, 31)


def finger_edge_segs(
    length: float,
    depth: float,
    finger_w: float,
    male: bool,
    kerf_comp: float = 0.0,
    start_pad: float = 0.0,
    end_pad: float = 0.0,
    invert_parity: bool = False,
) -> list[tuple[float, float, float]]:
    """Build (a, b, inset) segments along an edge of `length`.

    Convention:
      - inset < 0 protrudes OUTWARD from the nominal rectangle (a tab / finger)
      - inset > 0 cuts INWARD into the nominal rectangle (a notch / slot)

    For a mating pair of panels of thickness `t`:
      - Panel A (nominal edge = outer boundary, `male=True`, `invert_parity=False`):
        protrudes OUTWARD by `depth` on odd segments (`inset = -depth`), widened by +kerf_comp/2.
        Wait: standard finger joint where BOTH panels have nominal size = interior cavity:
          - Male fingers stick OUT from nominal by `depth` (inset = -depth) on segments 1, 3, 5...
          - Female (partner) sticks OUT from nominal by `depth` on segments 0, 2, 4... (corners!)
        OR if panel is sized to outer dimensions (e.g. `w` includes `t`):
          - Notches cut INWARD (`inset = +depth`) on matching segments.
    """
    usable = length - start_pad - end_pad
    if usable < 2.0:
        return []
    n = finger_count(usable, finger_w)
    seg_w = usable / n
    segs: list[tuple[float, float, float]] = []
    # For male (tabs sticking out): widen tabs slightly (+kerf/2 each side)
    # For female (notches cut in): narrow notches slightly (-kerf/2 each side)
    dk = kerf_comp * 0.5
    for i in range(n):
        is_feature = (i % 2 == 1) if not invert_parity else (i % 2 == 0)
        if not is_feature:
            continue
        a = start_pad + i * seg_w
        b = start_pad + (i + 1) * seg_w
        if male:
            # Protruding finger: widen by dk (clamped inside edge)
            fa = max(start_pad, a - dk)
            fb = min(length - end_pad, b + dk)
            if fb - fa > 0.3:
                segs.append((fa, fb, -depth))
        else:
            # Cut-in notch: narrow by dk so mating finger press-fits
            fa = a + dk
            fb = b - dk
            if fb - fa > 0.3:
                segs.append((fa, fb, depth))
    return segs


def _edge_pt(edge: str, w: float, h: float, s: float, d: float) -> Pt:
    """Map edge traversal parameter (s along edge, d inward) to (u, v)."""
    if edge == "bottom":
        return (s, d)
    if edge == "right":
        return (w - d, s)
    if edge == "top":
        return (w - s, h - d)
    if edge == "left":
        return (d, h - s)
    raise ValueError(f"Unknown edge: {edge}")


def _push_edge(
    out: list[Pt],
    edge: str,
    w: float,
    h: float,
    length: float,
    segs: Sequence[tuple[float, float, float]],
) -> None:
    s = 0.0
    for a, b, inset in sorted(segs, key=lambda item: item[0]):
        a = clamp(a, 0.0, length)
        b = clamp(b, 0.0, length)
        if b - a < 0.05 or abs(inset) < 1e-4:
            continue
        if a > s + 1e-4:
            out.append(_edge_pt(edge, w, h, a, 0.0))
        out.append(_edge_pt(edge, w, h, a, inset))
        out.append(_edge_pt(edge, w, h, b, inset))
        out.append(_edge_pt(edge, w, h, b, 0.0))
        s = b


def panel_outline(
    w: float,
    h: float,
    bottom: Sequence[tuple[float, float, float]] = (),
    right: Sequence[tuple[float, float, float]] = (),
    top: Sequence[tuple[float, float, float]] = (),
    left: Sequence[tuple[float, float, float]] = (),
) -> list[Pt]:
    """Build a CCW rectangular panel outline with arbitrary tabs (inset<0) and notches (inset>0)."""
    out: list[Pt] = [(0.0, 0.0)]
    _push_edge(out, "bottom", w, h, w, bottom)
    out.append((w, 0.0))
    _push_edge(out, "right", w, h, h, right)
    out.append((w, h))
    _push_edge(out, "top", w, h, w, top)
    out.append((0.0, h))
    _push_edge(out, "left", w, h, h, left)
    return dedupe(out)


def flip_segs(segs: Sequence[tuple[float, float, float]], length: float) -> list[tuple[float, float, float]]:
    """Convert segments defined in ascending coordinate (0..length) to edge-traversal order for top/left edges."""
    return [(length - b, length - a, inset) for a, b, inset in segs]


def tab_centres(length: float, tab_w: float, margin: float, pitch_mult: float = 2.0) -> list[float]:
    """Evenly spaced tab centres along `length`, keeping `margin` clear at both ends."""
    usable = length - 2.0 * margin - tab_w
    if usable < 0.0:
        if length - 2.0 * margin >= tab_w * 0.6:
            return [length * 0.5]
        return []
    pitch = max(tab_w * pitch_mult, tab_w + 4.0)
    n = max(1, int(math.floor(usable / pitch)) + 1)
    n = min(n, 20)
    if n == 1:
        return [length * 0.5]
    actual_pitch = usable / (n - 1) if n > 1 else 0.0
    # Prefer crisp pitch if well-proportioned
    start = (length - (n - 1) * actual_pitch) * 0.5
    return [rr(start + i * actual_pitch) for i in range(n)]


def crush_rib_tab_pts(
    a: float,
    b: float,
    base_y: float,
    depth: float,
    direction: int = -1,
    bumps: int = 3,
    bump_h: float = 0.25,
) -> list[Pt]:
    """Generate a tab with micro-serrated crush ribs along its left & right walls (just like vbox.dxf!).

    `direction = -1` protrudes downward (y = base_y -> base_y - depth).
    `direction = +1` protrudes upward (y = base_y -> base_y + depth).
    When traversed left-to-right (a -> b), returns the sequence of vertices from (a, base_y) to (b, base_y).
    """
    if bumps <= 0 or bump_h <= 0.01 or depth < 1.5:
        tip_y = base_y + direction * depth
        return [(a, base_y), (a, tip_y), (b, tip_y), (b, base_y)]

    pts: list[Pt] = [(a, base_y)]
    # Left wall going from base_y toward tip_y
    step = depth / bumps
    for i in range(bumps):
        y0 = base_y + direction * (i * step)
        ym = base_y + direction * ((i + 0.5) * step)
        y1 = base_y + direction * ((i + 1.0) * step)
        pts.append((a, y0))
        pts.append((a - bump_h, ym))
        pts.append((a, y1))
    # Flat tip
    tip_y = base_y + direction * depth
    pts.append((a + 0.1, tip_y))
    pts.append((b - 0.1, tip_y))
    # Right wall going from tip_y back to base_y
    for i in range(bumps - 1, -1, -1):
        y1 = base_y + direction * ((i + 1.0) * step)
        ym = base_y + direction * ((i + 0.5) * step)
        y0 = base_y + direction * (i * step)
        pts.append((b, y1))
        pts.append((b + bump_h, ym))
        pts.append((b, y0))
    pts.append((b, base_y))
    return pts


def living_hinge_cuts(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    pitch: float = 2.0,
    bridge: float = 3.5,
    margin_y: float = 0.0,
) -> list[LineSeg]:
    """Generate a classic alternating laser-cut living-hinge slit pattern across [x0, x1] × [y0, y1].

    Even columns: one long interior slit leaving `bridge` at top & bottom.
    Odd columns: two slits from top & bottom edges leaving `bridge` in the middle (or 3 segments for tall hinges).
    """
    segs: list[LineSeg] = []
    span_x = x1 - x0
    span_y = (y1 - margin_y) - (y0 + margin_y)
    if span_x < pitch or span_y < bridge * 3:
        return segs

    n_cols = max(3, int(round(span_x / pitch)))
    actual_pitch = span_x / n_cols
    ya = y0 + margin_y
    yb = y1 - margin_y
    # Choose number of bridges per column based on height
    n_bridges = max(2, int(round(span_y / 38.0)) + 1)

    for c in range(1, n_cols):
        x = rr(x0 + c * actual_pitch)
        if c % 2 == 1:
            # Interior slits between bridges
            seg_len = (span_y - (n_bridges + 1) * bridge) / n_bridges
            if seg_len < 3.0:
                segs.append(LineSeg([(x, rr(ya + bridge)), (x, rr(yb - bridge))], "cut"))
            else:
                for k in range(n_bridges):
                    sy0 = ya + bridge + k * (seg_len + bridge)
                    sy1 = sy0 + seg_len
                    segs.append(LineSeg([(x, rr(sy0)), (x, rr(sy1))], "cut"))
        else:
            # Edge-reaching slits staggered halfway
            n_inner = n_bridges - 1
            step = span_y / n_bridges
            # bottom edge slit
            segs.append(LineSeg([(x, rr(ya)), (x, rr(ya + step * 0.5 - bridge * 0.5))], "cut"))
            # middle slits
            for k in range(n_inner):
                sy0 = ya + (k + 0.5) * step + bridge * 0.5
                sy1 = ya + (k + 1.5) * step - bridge * 0.5
                if sy1 - sy0 > 1.5:
                    segs.append(LineSeg([(x, rr(sy0)), (x, rr(sy1))], "cut"))
            # top edge slit
            segs.append(LineSeg([(x, rr(yb - step * 0.5 + bridge * 0.5)), (x, rr(yb))], "cut"))
    return segs


def make_part(
    pid: str,
    name: str,
    kind: PartKind,
    outline: list[Pt],
    holes: list[list[Pt]] | None = None,
    cuts: list[LineSeg] | None = None,
    rot: Vec3 = (0.0, 0.0, 0.0),
    pos: Vec3 = (0.0, 0.0, 0.0),
    label: str = "",
) -> Part:
    return Part(
        id=pid,
        name=name,
        kind=kind,
        outline=ensure_ccw(dedupe(outline)),
        holes=[dedupe(h) for h in (holes or []) if len(h) >= 3],
        cuts=list(cuts or []),
        rot=rot,
        pos=pos,
        label=label or name,
    )
