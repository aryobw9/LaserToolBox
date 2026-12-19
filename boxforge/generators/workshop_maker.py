"""Workshop, Tools, Hardware & Electronics Laser-Cut Generators."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, GeneratorMeta
from ..engine.geom import circle_pts, clamp, make_part, rect_pts, rounded_rect_pts
from ..engine.types import ParamSpec
from .desk_office import ALL_J, SPEC_ONLY, _info, _shell_result, _slotted_crossbar_stand


def build_screwdriver_rack(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    n = int(p.extra.get("holes", 7))
    min_d = float(p.extra.get("min_d", 8.0))
    max_d = float(p.extra.get("max_d", 15.0))
    th = [circle_pts(22.0 + i * ((W - 44.0) / max(1, n - 1)), D * 0.5, (min_d + (max_d - min_d) * (i / max(1, n - 1))) * 0.5) for i in range(n)]
    bh = [circle_pts(20.0, H * 0.65, 2.5), circle_pts(W - 20.0, H * 0.65, 2.5)] if p.extra.get("wall_holes", True) else []
    return _shell_result(p, W, D, H, "screw-rack", has_bottom=False, has_top=True, top_holes=th, front_holes=bh)


def build_drill_bit_index(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    cols = int(p.extra.get("cols", 8))
    rows = int(p.extra.get("rows", 3))
    th = []
    for r in range(rows):
        rad = 2.0 + r * 1.2
        cy = 18.0 + r * ((D - 36.0) / max(1, rows - 1)) if rows > 1 else D * 0.5
        for c in range(cols):
            cx = 20.0 + c * ((W - 40.0) / max(1, cols - 1)) if cols > 1 else W * 0.5
            th.append(circle_pts(cx, cy, rad))
    return _shell_result(p, W, D, H, "drill-idx", has_top=True, top_holes=th)


def build_router_bit_tray(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    cols = int(p.extra.get("cols", 6))
    shank = str(p.extra.get("shank", "both"))
    th = []
    for r in range(2):
        rad = 3.3 if (shank == "quarter" or (shank == "both" and r == 0)) else 6.4
        for c in range(cols):
            cx = 24.0 + c * ((W - 48.0) / max(1, cols - 1)) if cols > 1 else W * 0.5
            th.append(circle_pts(cx, 28.0 + r * (D - 56.0), rad))
    return _shell_result(p, W, D, H, "router-tray", has_top=True, top_holes=th)


def build_solder_station(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    iron_r = float(p.extra.get("iron_d", 20.0)) * 0.5
    th = [circle_pts(W * 0.25, D * 0.5, iron_r)]
    if p.extra.get("sponge_tray", True):
        th.append(rounded_rect_pts(W * 0.52, D * 0.28, W * 0.36, D * 0.44, 4.0))
    return _shell_result(p, W, D, H, "solder-stn", has_top=True, top_holes=th)


def build_multimeter_stand(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    slope = clamp(float(p.extra.get("front_pct", 30)) / 100.0, 0.15, 0.50)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * 0.65, H), (0.0, H * slope)]
    bars = [
        ("Meter Ledge", D * 0.22, H * (slope - 0.06), 24.0),
        ("Meter Backrest", D * 0.76, H * 0.72, 34.0),
    ]
    return _slotted_crossbar_stand(p, "dmm-stand", cheek, bars)


def build_pcb_vise_rack(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    iw = W - 2 * t
    bays = int(p.extra.get("bays", 6))
    h_frac = clamp(float(p.extra.get("divider_pct", 72)) / 100.0, 0.40, 0.96)
    divs = [make_part(f"pcb-div-{i}", f"PCB Slot {i}", "divider", rect_pts(0.0, 0.0, iw - 0.6, H * h_frac), pos=(t + 0.3, t, D * i / bays)) for i in range(1, bays)]
    return _shell_result(p, W, D, H, "pcb-rack", extra_parts=divs)


def build_raspberry_pi_case(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    n_vents = int(p.extra.get("vents", 6))
    th = [rect_pts(16.0 + i * 10.0, 14.0, 4.0, D - 28.0) for i in range(n_vents) if 16.0 + i * 10.0 + 4.0 < W - 14.0]
    sh = [rounded_rect_pts(12.0, H * 0.22, 16.0, 12.0, 2.0), rounded_rect_pts(36.0, H * 0.22, 16.0, 12.0, 2.0)] if p.extra.get("io_ports", True) else []
    return _shell_result(p, W, D, H, "rpi-case", has_top=True, top_holes=th, side_holes=sh)


def build_power_supply_box(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    mw = clamp(float(p.extra.get("meter_w", 45.0)), 20.0, W * 0.60)
    mh = clamp(float(p.extra.get("meter_h", 26.0)), 14.0, H * 0.60)
    fh = [rounded_rect_pts(18.0, (H - mh) * 0.5, mw, mh, 3.0)]
    if p.extra.get("binding_posts", True):
        fh.extend([circle_pts(W * 0.78, H * 0.38, 5.0), circle_pts(W * 0.78, H * 0.65, 5.0)])
    return _shell_result(p, W, D, H, "psu-box", has_top=True, front_holes=fh)


def build_tape_dispenser_rack(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    axle_r = float(p.extra.get("axle_d", 14.0)) * 0.5
    sh = [circle_pts(D * 0.5 - t, H * 0.60, axle_r)]
    return _shell_result(p, W, D, H, "tape-rack", side_holes=sh, allow_dividers=True)


def build_sandpaper_sorter(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    iw, id_ = W - 2 * t, D - 2 * t
    n_tiers = int(p.extra.get("shelves", 5))
    shelves = [
        make_part(f"grit-sh-{i}", f"Grit Shelf {i}", "divider", rect_pts(0.0, 0.0, iw - 0.8, id_ - 0.8), rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + 0.4, t + i * (H - t) / n_tiers, t + 0.4))
        for i in range(1, n_tiers)
    ]
    return _shell_result(p, W, D, H, "sand-sort", extra_parts=shelves)


def build_clamp_rack(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    n = int(p.extra.get("slots", 6))
    slot_w = float(p.extra.get("slot_w", 14.0))
    pitch = (W - 20.0) / max(1, n)
    deck_d = max(14.0, D - t - 0.2)
    pts: list[tuple[float, float]] = [(0.0, 0.0), (W, 0.0), (W, deck_d)]
    for i in range(n - 1, -1, -1):
        sx = 10.0 + i * pitch + pitch * 0.22
        sw = min(slot_w, pitch * 0.60)
        pts.extend([(sx + sw, deck_d), (sx + sw, deck_d * 0.30), (sx, deck_d * 0.30), (sx, deck_d)])
    pts.append((0.0, deck_d))
    deck = make_part("clamp-top", "Clamp Slot Deck", "lid", pts, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, H, t + 0.2))
    back = make_part("clamp-back", "Wall Mount Plate", "wall", rect_pts(0.0, 0.0, W, H), holes=[circle_pts(22.0, H * 0.7, 2.5), circle_pts(W - 22.0, H * 0.7, 2.5)], pos=(0.0, 0.0, 0.0))
    return BoxResult([back, deck], [], _info(p, W, D, H, W, D - t, H - t))


def build_battery_tester_caddy(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    cols = int(p.extra.get("cols", 6))
    aa_r = float(p.extra.get("aa_d", 15.2)) * 0.5
    aaa_r = float(p.extra.get("aaa_d", 11.2)) * 0.5
    th = []
    for c in range(cols):
        cx = 20.0 + c * ((W - 40.0) / max(1, cols - 1)) if cols > 1 else W * 0.5
        th.append(circle_pts(cx, 22.0, aa_r))
        th.append(circle_pts(cx, D - 22.0, aaa_r))
    return _shell_result(p, W, D, H, "bat-caddy", has_top=True, top_holes=th)


WORKSHOP_MAKER_META: list[GeneratorMeta] = [
    GeneratorMeta("screwdriver_rack", "Screwdriver & Plier Rack", "Workshop", "Wall/bench rack with graduated driver holes", "Driver & plier organizer with configurable hole count and size range.", "screw", {"W": 240, "D": 70, "H": 55, "finger": 12, "holes": 7, "min_d": 8, "max_d": 15, "wall_holes": True}, [ParamSpec("holes", "Driver Holes", "int", 7, 3, 12, 1), ParamSpec("min_d", "Smallest Hole", "float", 8, 4, 14, 1, "mm"), ParamSpec("max_d", "Largest Hole", "float", 15, 10, 24, 1, "mm"), ParamSpec("wall_holes", "Mount Holes", "bool", True)], build_screwdriver_rack, supported_joinery=ALL_J),
    GeneratorMeta("drill_bit_index", "Drill Bit Index Stand", "Workshop", "Multi-row graduated drill bit bench stand", "Stepped rows of drill bit sockets with customizable grid.", "drill", {"W": 210, "D": 95, "H": 48, "finger": 12, "cols": 8, "rows": 3}, [ParamSpec("cols", "Bits per Row", "int", 8, 4, 14, 1), ParamSpec("rows", "Bit Rows", "int", 3, 1, 4, 1)], build_drill_bit_index, supported_joinery=ALL_J),
    GeneratorMeta("router_bit_tray", "Router Bit & Collet Tray", "Workshop", "1/4-inch & 1/2-inch router bit storage block", "Customizable router bit block for 1/4\" and 1/2\" shanks.", "router", {"W": 220, "D": 105, "H": 42, "finger": 12, "cols": 6, "shank": "both"}, [ParamSpec("cols", "Bits per Row", "int", 6, 3, 10, 1), ParamSpec("shank", "Shank Type", "choice", "both", choices=[("both", "1/4\" + 1/2\""), ("quarter", "All 1/4\""), ("half", "All 1/2\"")])], build_router_bit_tray, supported_joinery=ALL_J),
    GeneratorMeta("solder_station", "Soldering & Spool Caddy", "Workshop", "Iron stand hole & sponge/brass-wool tray", "Bench box with configurable iron socket and sponge cutout.", "solder", {"W": 170, "D": 115, "H": 55, "finger": 12, "iron_d": 20, "sponge_tray": True}, [ParamSpec("iron_d", "Iron Socket Dia", "float", 20, 12, 32, 1, "mm"), ParamSpec("sponge_tray", "Sponge Cutout", "bool", True)], build_solder_station, supported_joinery=ALL_J),
    GeneratorMeta("multimeter_stand", "Angled Multimeter Stand", "Workshop", "Tilted bench cradle for digital multimeters", "Ergonomic angled bench stand with adjustable tilt height.", "dmm", {"W": 115, "D": 130, "H": 125, "front_pct": 30}, [ParamSpec("front_pct", "Front Lip Height", "int", 30, 15, 50, 2, "%")], build_multimeter_stand, supported_joinery=SPEC_ONLY),
    GeneratorMeta("pcb_vise_rack", "PCB Vertical Storage Rack", "Workshop", "Multi-bay anti-tip rack for circuit boards", "Slotted organizer keeping bare or populated PCBs upright.", "pcb", {"W": 180, "D": 190, "H": 75, "finger": 12, "bays": 6, "divider_pct": 72}, [ParamSpec("bays", "PCB Bays", "int", 6, 3, 12, 1), ParamSpec("divider_pct", "Divider Height", "int", 72, 40, 96, 4, "%")], build_pcb_vise_rack, supported_joinery=ALL_J),
    GeneratorMeta("raspberry_pi_case", "Ventilated SBC / Pi Case", "Workshop", "Slotted top vents & side I/O port cutouts", "Laser-cut enclosure with configurable vent slots and I/O ports.", "rpi", {"W": 102, "D": 72, "H": 36, "finger": 10, "vents": 6, "io_ports": True}, [ParamSpec("vents", "Top Vent Slots", "int", 6, 2, 10, 1), ParamSpec("io_ports", "Side I/O Cutouts", "bool", True)], build_raspberry_pi_case, supported_joinery=ALL_J),
    GeneratorMeta("power_supply_box", "Bench PSU Instrument Box", "Workshop", "Panel meter cutout, binding posts & vents", "Instrument enclosure with customizable panel meter window.", "psu", {"W": 150, "D": 135, "H": 75, "finger": 12, "meter_w": 45, "meter_h": 26, "binding_posts": True}, [ParamSpec("meter_w", "Meter Cutout W", "float", 45, 20, 80, 1, "mm"), ParamSpec("meter_h", "Meter Cutout H", "float", 26, 14, 48, 1, "mm"), ParamSpec("binding_posts", "Banana Post Holes", "bool", True)], build_power_supply_box, supported_joinery=ALL_J),
    GeneratorMeta("tape_dispenser_rack", "Multi-Roll Tape Rack", "Workshop", "Dowel-axle rack for masking & Kapton tapes", "Open-top rack with customizable dowel axle size and dividers.", "tape", {"W": 210, "D": 120, "H": 105, "finger": 12, "axle_d": 14}, [ParamSpec("axle_d", "Axle Dowel Dia", "float", 14, 6, 26, 1, "mm")], build_tape_dispenser_rack, supports_dividers=True, supported_joinery=ALL_J),
    GeneratorMeta("sandpaper_sorter", "Multi-Tier Sandpaper Sorter", "Workshop", "Stacked shelf box for grit-sorted abrasive sheets", "Horizontal shelf cabinet with configurable tier count.", "sand", {"W": 245, "D": 160, "H": 140, "finger": 14, "shelves": 5}, [ParamSpec("shelves", "Grit Tiers", "int", 5, 2, 8, 1)], build_sandpaper_sorter, supported_joinery=ALL_J),
    GeneratorMeta("clamp_rack", "Wall Clamp & Ruler Rack", "Workshop", "Heavy slotted wall rack for F-clamps & squares", "Wall bracket with configurable slot count and width.", "clamp", {"W": 280, "D": 95, "H": 65, "slots": 6, "slot_w": 14}, [ParamSpec("slots", "Clamp Slots", "int", 6, 3, 12, 1), ParamSpec("slot_w", "Slot Width", "float", 14, 6, 24, 1, "mm")], build_clamp_rack, supported_joinery=SPEC_ONLY),
    GeneratorMeta("battery_tester_caddy", "AA / AAA Battery Caddy", "Workshop", "Dual-row upright AA & AAA battery bench tray", "Configurable upright AA and AAA battery sockets.", "bat", {"W": 175, "D": 85, "H": 45, "finger": 12, "cols": 6, "aa_d": 15.2, "aaa_d": 11.2}, [ParamSpec("cols", "Cells per Row", "int", 6, 3, 12, 1), ParamSpec("aa_d", "AA Hole Dia", "float", 15.2, 14.0, 17.0, 0.2, "mm"), ParamSpec("aaa_d", "AAA Hole Dia", "float", 11.2, 10.0, 13.0, 0.2, "mm")], build_battery_tester_caddy, supported_joinery=ALL_J),
]
