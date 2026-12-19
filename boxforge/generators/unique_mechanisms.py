"""Genuinely Unique Mechanical, Articulated & Non-Rectangular Box Architectures."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, FitSpec, GeneratorMeta, Part
from ..engine.geom import (
    circle_pts,
    clamp,
    make_part,
    rect_pts,
    regular_polygon_pts,
    rounded_rect_pts,
    stadium_pts,
)
from ..engine.joinery import build_box_shell
from ..engine.types import ParamSpec
from .desk_office import SPEC_ONLY, _info


def build_l_corner_organizer(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    arm_w = W * clamp(float(p.extra.get("arm_w_pct", 42)) / 100.0, 0.25, 0.70)
    arm_d = D * clamp(float(p.extra.get("arm_d_pct", 42)) / 100.0, 0.25, 0.70)
    l_poly = [(0.0, 0.0), (W, 0.0), (W, arm_d), (arm_w, arm_d), (arm_w, D), (0.0, D)]
    base = make_part("lcorn-base", "L-Shaped Base", "bottom", l_poly, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    wh = H - t
    parts = [
        base,
        make_part("lcorn-w1", "Back Wall (X)", "wall", rect_pts(0.0, 0.0, W, wh), pos=(0.0, t, 0.0)),
        make_part("lcorn-w2", "Left Wall (Z)", "wall", rect_pts(0.0, 0.0, D - t, wh), rot=(0.0, math.pi * 0.5, 0.0), pos=(0.0, t, D)),
        make_part("lcorn-w3", "Right Tip Wall", "wall", rect_pts(0.0, 0.0, arm_d - t, wh), rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, t, t)),
        make_part("lcorn-w4", "Inner Step (X)", "wall", rect_pts(0.0, 0.0, W - arm_w - t, wh), pos=(arm_w, t, arm_d - t)),
        make_part("lcorn-w5", "Inner Step (Z)", "wall", rect_pts(0.0, 0.0, D - arm_d - t, wh), rot=(0.0, -math.pi * 0.5, 0.0), pos=(arm_w, t, arm_d)),
        make_part("lcorn-w6", "Top Tip Wall", "wall", rect_pts(0.0, 0.0, arm_w - t, wh), pos=(t, t, D - t)),
    ]
    return BoxResult(parts, [], _info(p, W, D, H, W - 2 * t, D - 2 * t, wh))


def build_carousel_caddy(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    hub_r = float(p.extra.get("hub_r", 8.0))
    fins = int(p.extra.get("quadrants", 4))
    base = make_part("car-base", "Turntable Base", "bottom", circle_pts(R, R, R * 0.92, 36), holes=[circle_pts(R, R, hub_r)], rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))
    mid = make_part("car-deck", "Rotating Turntable Deck", "lid", circle_pts(R, R, R, 36), holes=[circle_pts(R, R, hub_r)], rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t * 2 + 2.0, 0.0))
    axle = make_part("car-axle", "Center Pivot Axle", "divider", rect_pts(0.0, 0.0, hub_r * 1.6, H - t), pos=(R - hub_r * 0.8, 0.0, R - t * 0.5))
    fin_len = R - hub_r - 6.0
    fin_h = H - 2 * t - 2.0
    parts = [base, mid, axle]
    for i in range(fins):
        ang = i * (2.0 * math.pi / fins)
        fx = R + math.cos(ang) * (hub_r + 3.0)
        fz = R + math.sin(ang) * (hub_r + 3.0)
        parts.append(make_part(
            f"car-fin-{i}", f"Radial Fin {i + 1}", "divider",
            rect_pts(0.0, 0.0, fin_len, fin_h),
            rot=(0.0, -ang, 0.0),
            pos=(fx, t * 2 + 2.0, fz),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * R, 2 * R, fin_h))


def build_pivot_lid_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    open_rad = clamp(float(p.extra.get("open_deg", 14)) * math.pi / 180.0, 0.0, 0.75)
    pin_d = float(p.extra.get("pin_d", 4.4))
    shell = build_box_shell(W, D, H - t, fit, "finger", has_bottom=True, has_top=False, prefix="piv")
    lid = make_part(
        "piv-lid", "Swivel Pivot Lid", "lid", rounded_rect_pts(0.0, 0.0, W, D, 5.0),
        holes=[circle_pts(12.0, 12.0, pin_d * 0.5)],
        rot=(math.pi * 0.5, open_rad, 0.0),
        pos=(0.0, H, 0.0),
    )
    return BoxResult(shell + [lid], [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H - 2 * t))


def build_guillotine_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    gate_lift = float(p.extra.get("gate_lift", 14.0))
    shell = build_box_shell(
        W, D, H, fit, "finger", has_bottom=True, has_top=True,
        front_holes=[rect_pts(t + 1.0, 0.0, W - 2 * t - 2.0, H - 2 * t - 1.0)],
        prefix="guil",
    )
    gate_w = W - 2 * t - 2.4
    gate_h = H - 2 * t
    gate = make_part(
        "guil-gate", "Sliding Guillotine Gate", "lid",
        rounded_rect_pts(0.0, 0.0, gate_w, gate_h, 3.0),
        holes=[stadium_pts(gate_w * 0.30, gate_h * 0.72, gate_w * 0.40, 12.0)],
        pos=(t + 1.2, t + gate_lift, -t - 0.8),
    )
    return BoxResult(shell + [gate], [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H - 2 * t))


def build_cantilever_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    h1 = H * 0.52
    h2 = H * 0.42
    upper_d = D * clamp(float(p.extra.get("upper_d_pct", 65)) / 100.0, 0.40, 0.85)
    bot_tray = build_box_shell(W, D, h1, fit, "finger", has_bottom=True, has_top=False, prefix="cant-bot")
    top_tray = build_box_shell(
        W - 4.0, upper_d, h2, fit, "finger", has_bottom=True, has_top=False,
        x_offset=2.0, y_offset=h1 + 2.0, z_offset=-D * 0.28, prefix="cant-top",
    )
    arm_len = math.hypot(D * 0.28, h1 * 0.55)
    arm_pts = stadium_pts(0.0, 0.0, arm_len, 14.0)
    l_arm = make_part("cant-arml", "Left Cantilever Arm", "divider", arm_pts, rot=(0.0, -math.pi * 0.5, 0.55), pos=(-1.0, h1 * 0.5, D * 0.30))
    r_arm = make_part("cant-armr", "Right Cantilever Arm", "divider", arm_pts, rot=(0.0, -math.pi * 0.5, 0.55), pos=(W + t + 1.0, h1 * 0.5, D * 0.30))
    return BoxResult(bot_tray + top_tray + [l_arm, r_arm], [], _info(p, W, D * 1.28, h1 + h2 + 2.0, W - 2 * t, D - 2 * t, h1 - t))


def build_dodecagon_bowl(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 12))
    flare = clamp(float(p.extra.get("flare_deg", 16)) * math.pi / 180.0, 0.08, 0.45)
    base_r = R * 0.72
    base = regular_polygon_pts(R, R, base_r, sides, 0.0)
    parts = [make_part("dod-base", "Polygon Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    bw = 2.0 * base_r * math.sin(math.pi / sides) - 2.4 * t
    tw = bw * 1.14
    slant_h = (H - t) / math.cos(flare)
    dx = (tw - bw) * 0.5
    petal = [(dx, 0.0), (dx + bw, 0.0), (tw, slant_h), (0.0, slant_h)]
    r_mid = base_r * math.cos(math.pi / sides) + t * 0.6
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        mx = R + r_mid * math.cos(ang + math.pi / sides)
        mz = R + r_mid * math.sin(ang + math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"dod-p-{i}", f"Flared Petal {i + 1}", "wall", petal,
            rot=(-flare, ry, 0.0),
            pos=(mx - tw * 0.5 * math.cos(ry), t + 0.5, mz + tw * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * (base_r - t), 2 * (base_r - t), H - t))


def build_butterfly_door_cabinet(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    fit = FitSpec(t, p.kerf, p.clearance, p.finger)
    swing = clamp(float(p.extra.get("door_deg", 24)) * math.pi / 180.0, 0.0, 0.85)
    n_shelves = int(p.extra.get("shelves", 1))
    shell = build_box_shell(
        W, D, H, fit, "finger", has_bottom=True, has_top=True,
        front_holes=[rect_pts(t + 1.0, 0.0, W - 2 * t - 2.0, H - 2 * t - 1.0)],
        prefix="bfly",
    )
    door_w = (W - 2 * t - 3.0) * 0.5
    door_h = H - 2 * t - 1.0
    l_door = make_part("bfly-dl", "Left Swing Door", "lid", rect_pts(0.0, 0.0, door_w, door_h), rot=(0.0, swing, 0.0), pos=(t + 1.0, t + 0.5, -t - 1.5))
    r_door = make_part("bfly-dr", "Right Swing Door", "lid", rect_pts(0.0, 0.0, door_w, door_h), rot=(0.0, -swing, 0.0), pos=(W - t - 1.0 - door_w * math.cos(swing), t + 0.5, -t - 1.5 - door_w * math.sin(swing)))
    shelves = [
        make_part(f"bfly-sh-{i}", f"Cabinet Shelf {i + 1}", "divider", rect_pts(0.0, 0.0, W - 2 * t - 1.0, D - 2 * t - 1.0), rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + 0.5, t + (i + 1) * (H - 2 * t) / (n_shelves + 1), t + 0.5))
        for i in range(n_shelves)
    ]
    return BoxResult(shell + [l_door, r_door] + shelves, [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H - 2 * t))


def build_hopper_bin_angled(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    front_h = H * clamp(float(p.extra.get("front_h_pct", 45)) / 100.0, 0.25, 0.75)
    top_d_frac = clamp(float(p.extra.get("top_d_pct", 35)) / 100.0, 0.15, 0.75)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * top_d_frac, H), (0.0, front_h)]
    parts = [
        make_part("hop-bot", "Hopper Floor", "bottom", rect_pts(0.0, 0.0, W - 2 * t, D - 2 * t), rot=(math.pi * 0.5, 0.0, 0.0), pos=(t, t, t)),
        make_part("hop-back", "Tall Back Wall", "wall", rect_pts(0.0, 0.0, W - 2 * t, H), pos=(t, 0.0, D - t)),
        make_part("hop-front", "Low Scoop Front", "wall", rect_pts(0.0, 0.0, W - 2 * t, front_h), pos=(t, 0.0, 0.0)),
        make_part("hop-l", "Left Trapezoid Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(t, 0.0, 0.0)),
        make_part("hop-r", "Right Trapezoid Cheek", "wall", cheek, rot=(0.0, -math.pi * 0.5, 0.0), pos=(W, 0.0, 0.0)),
    ]
    return BoxResult(parts, [], _info(p, W, D, H, W - 2 * t, D - 2 * t, H - t))


def build_iris_aperture_box(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 8))
    n_blades = int(p.extra.get("blades", 6))
    base = regular_polygon_pts(R, R, R, sides, math.pi / sides)
    parts = [make_part("iris-bot", "Polygon Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = (2.0 * math.pi * i / sides) + math.pi / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"iris-w-{i}", f"Body Wall {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - 2 * t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    ring = make_part("iris-ring", "Aperture Actuator Ring", "lid", circle_pts(R, R, R * 1.03, 36), holes=[circle_pts(R, R, R * 0.62, 36)], rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, 0.0))
    parts.append(ring)
    blade_pts = [(0.0, 0.0), (R * 0.46, 0.0), (R * 0.36, R * 0.24), (0.0, R * 0.16)]
    for i in range(n_blades):
        ang = i * (2.0 * math.pi / n_blades)
        bx = R + math.cos(ang) * (R * 0.72)
        bz = R + math.sin(ang) * (R * 0.72)
        parts.append(make_part(f"iris-bl-{i}", f"Iris Blade {i + 1}", "lid", blade_pts, rot=(math.pi * 0.5, 0.0, -ang - 2.3), pos=(bx, H + t + 0.5 + i * 0.1, bz)))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H + t, 2 * (R - t), 2 * (R - t), H - 2 * t))


def build_rhombus_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    skew = D * clamp(float(p.extra.get("skew_pct", 42)) / 100.0, 0.15, 0.65)
    has_lid = bool(p.extra.get("has_lid", True))
    base_pts = [(0.0, 0.0), (W, 0.0), (W + skew, D), (skew, D)]
    lid_pts = [(-3.0, -3.0), (W + 3.0, -3.0), (W + skew + 3.0, D + 3.0), (skew - 3.0, D + 3.0)]
    slant = math.hypot(skew, D)
    ang = math.atan2(skew, D)
    wh = H - t
    parts = [make_part("rhom-bot", "Rhombus Base", "bottom", base_pts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    if has_lid:
        parts.append(make_part("rhom-lid", "Rhombus Cap Lid", "lid", lid_pts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H + t, 0.0)))
    parts.extend([
        make_part("rhom-f", "Front Wall", "wall", rect_pts(0.0, 0.0, W, wh), pos=(0.0, t, 0.0)),
        make_part("rhom-b", "Back Wall", "wall", rect_pts(0.0, 0.0, W, wh), pos=(skew, t, D - t)),
        make_part("rhom-l", "Left Angled Wall", "wall", rect_pts(0.0, 0.0, slant - 2 * t - 2.0, wh), rot=(0.0, -math.pi * 0.5 + ang, 0.0), pos=(t + 0.5, t, t + 1.0)),
        make_part("rhom-r", "Right Angled Wall", "wall", rect_pts(0.0, 0.0, slant - 2 * t - 2.0, wh), rot=(0.0, -math.pi * 0.5 + ang, 0.0), pos=(W, t, t + 1.0)),
    ])
    return BoxResult(parts, [], _info(p, W + skew, D, H + (t if has_lid else 0.0), W - 2 * t, D - 2 * t, wh))


UNIQUE_MECHANISMS_META: list[GeneratorMeta] = [
    GeneratorMeta("l_corner_organizer", "L-Shaped Corner Caddy", "Organizers", "True 90-degree L-footprint corner desk organizer", "Wrap-around L-shaped tray with adjustable arm widths.", "lcorner", {"W": 240, "D": 220, "H": 75, "arm_w_pct": 42, "arm_d_pct": 42}, [ParamSpec("arm_w_pct", "Left Arm Width", "int", 42, 25, 70, 2, "%"), ParamSpec("arm_d_pct", "Back Arm Depth", "int", 42, 25, 70, 2, "%")], build_l_corner_organizer, supported_joinery=SPEC_ONLY),
    GeneratorMeta("carousel_caddy", "Rotating Carousel Turntable", "Organizers", "360-degree rotating lazy-Susan radial caddy", "Circular rotating organizer with configurable compartment count.", "carousel", {"W": 210, "D": 210, "H": 95, "quadrants": 4, "hub_r": 8}, [ParamSpec("quadrants", "Radial Bays", "int", 4, 3, 8, 1), ParamSpec("hub_r", "Center Axle Radius", "float", 8, 5, 16, 1, "mm")], build_carousel_caddy, supported_joinery=SPEC_ONLY),
    GeneratorMeta("pivot_lid_box", "Swivel Pivot-Lid Box", "Lids & Hinges", "Corner-pinned rotating swivel lid keepsake box", "Single-pin rotating lid with adjustable swing angle and pin size.", "pivot", {"W": 180, "D": 130, "H": 65, "finger": 12, "open_deg": 14, "pin_d": 4.4}, [ParamSpec("open_deg", "Preview Swing", "int", 14, 0, 45, 2, "deg"), ParamSpec("pin_d", "Pivot Pin Dia", "float", 4.4, 3.0, 8.0, 0.2, "mm")], build_pivot_lid_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("guillotine_box", "Guillotine Sliding-Gate Box", "Lids & Hinges", "Vertical drop-in sliding front gate enclosure", "Vertical channel-track front gate box with adjustable gate height.", "guillotine", {"W": 115, "D": 100, "H": 125, "finger": 12, "gate_lift": 14}, [ParamSpec("gate_lift", "Preview Gate Lift", "float", 14, 0, 45, 2, "mm")], build_guillotine_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("cantilever_box", "Cantilever Tiered Tackle Box", "Organizers", "Articulated swing-out 2-tier craft/tackle chest", "Stepped cantilever upper tray with adjustable upper tray depth.", "cantilever", {"W": 240, "D": 145, "H": 115, "finger": 12, "upper_d_pct": 65}, [ParamSpec("upper_d_pct", "Upper Tray Depth", "int", 65, 40, 85, 5, "%")], build_cantilever_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("dodecagon_bowl", "Flared Petal Bowl", "Shaped", "Outward-flared multi-petal geometric dice/valet bowl", "Outward-angled petals with configurable petal count and flare.", "bowl", {"W": 210, "D": 210, "H": 58, "sides": 12, "flare_deg": 16}, [ParamSpec("sides", "Petal Count", "int", 12, 6, 16, 1), ParamSpec("flare_deg", "Flare Angle", "int", 16, 5, 26, 1, "deg")], build_dodecagon_bowl, supported_joinery=SPEC_ONLY),
    GeneratorMeta("butterfly_door_cabinet", "Butterfly Twin-Door Cabinet", "Lids & Hinges", "Double swing-open French doors + shelves", "Countertop miniature cabinet with configurable shelves and door swing.", "cabinet", {"W": 210, "D": 135, "H": 220, "finger": 14, "shelves": 1, "door_deg": 24}, [ParamSpec("shelves", "Internal Shelves", "int", 1, 0, 3, 1), ParamSpec("door_deg", "Preview Door Swing", "int", 24, 0, 50, 2, "deg")], build_butterfly_door_cabinet, supported_joinery=SPEC_ONLY),
    GeneratorMeta("hopper_bin_angled", "Angled Trapezoid Hopper Bin", "Workshop", "Sloped trapezoid cheek bin for fast parts picking", "True trapezoid side-cheek hopper with adjustable scoop front.", "hopper", {"W": 140, "D": 195, "H": 105, "front_h_pct": 45, "top_d_pct": 35}, [ParamSpec("front_h_pct", "Front Lip Height", "int", 45, 25, 75, 5, "%"), ParamSpec("top_d_pct", "Top Deck Depth", "int", 35, 15, 75, 5, "%")], build_hopper_bin_angled, supported_joinery=SPEC_ONLY),
    GeneratorMeta("iris_aperture_box", "Iris Aperture-Top Box", "Lids & Hinges", "Multi-blade rotating mechanical iris shutter box", "Polygonal body topped with a configurable-blade iris shutter.", "iris", {"W": 170, "D": 170, "H": 80, "sides": 8, "blades": 6}, [ParamSpec("sides", "Body Sides", "int", 8, 6, 12, 1), ParamSpec("blades", "Iris Blades", "int", 6, 4, 10, 1)], build_iris_aperture_box, supported_joinery=SPEC_ONLY),
    GeneratorMeta("rhombus_box", "Diamond / Rhombus Prism Box", "Shaped", "Sheared diamond gift box with adjustable skew", "Parallelogram prism gift enclosure with configurable skew and lid.", "rhombus", {"W": 150, "D": 140, "H": 78, "skew_pct": 42, "has_lid": True}, [ParamSpec("skew_pct", "Diamond Skew", "int", 42, 15, 65, 5, "%"), ParamSpec("has_lid", "Include Cap Lid", "bool", True)], build_rhombus_box, supported_joinery=SPEC_ONLY),
]
