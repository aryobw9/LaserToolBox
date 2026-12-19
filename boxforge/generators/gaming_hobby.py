"""Tabletop Gaming, TCG, Dice, Miniature & Collectible Laser-Cut Generators."""
from __future__ import annotations

import math

from ..engine import BoxParams, BoxResult, GeneratorMeta, Part
from ..engine.geom import (
    circle_pts,
    clamp,
    make_part,
    rect_pts,
    regular_polygon_pts,
    rounded_rect_pts,
)
from ..engine.types import ParamSpec
from .desk_office import ALL_J, SPEC_ONLY, VBOX_FINGER, _info, _shell_result, _slotted_crossbar_stand


def build_card_shoe(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    slot_w = clamp(float(p.extra.get("slot_pct", 44)) / 100.0, 0.25, 0.70)
    ramp_tilt = clamp(float(p.extra.get("ramp_deg", 14)) * math.pi / 180.0, 0.08, 0.42)
    fh = [rect_pts(W * (0.5 - slot_w * 0.5), H * 0.08, W * slot_w, H * 0.65)]
    ramp = make_part("shoe-ramp", "Angled Card Floor", "divider", rect_pts(0.0, 0.0, W - 2 * t - 0.6, D * 0.85), rot=(ramp_tilt, 0.0, 0.0), pos=(t + 0.3, H * 0.22, t + 4.0))
    return _shell_result(p, W, D, H, "card-shoe", front_holes=fh, extra_parts=[ramp])


def build_dice_tray_oct(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 8))
    base = regular_polygon_pts(R, R, R, sides, math.pi / sides)
    parts = [make_part("oct-base", "Arena Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    if p.extra.get("has_lid", False):
        lid = regular_polygon_pts(R + 2.5, R + 2.5, R + 2.5, sides, math.pi / sides)
        parts.append(make_part("oct-lid", "Cap Lid", "lid", lid, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-2.5, H + t, -2.5)))
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = (2.0 * math.pi * i / sides) + math.pi / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"oct-wall-{i}", f"Arena Wall {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H, 2 * (R - t), 2 * (R - t), H - t))


def build_dice_vault_hex(p: BoxParams) -> BoxResult:
    R = min(p.W, p.D) * 0.5
    H, t = p.H, p.t
    sides = int(p.extra.get("sides", 6))
    base = regular_polygon_pts(R, R, R, sides, 0.0)
    parts = [make_part("dv-base", "Vault Base", "bottom", base, rot=(math.pi * 0.5, 0.0, 0.0), pos=(0.0, t, 0.0))]
    if p.extra.get("has_lid", True):
        lid_plate = regular_polygon_pts(R + 3.0, R + 3.0, R + 3.0, sides, 0.0)
        parts.append(make_part("dv-lid", "Cap Lid", "lid", lid_plate, rot=(math.pi * 0.5, 0.0, 0.0), pos=(-3.0, H + t, -3.0)))
    side_w = 2.0 * R * math.sin(math.pi / sides)
    for i in range(sides):
        ang = 2.0 * math.pi * i / sides
        mx = R + R * math.cos(ang + math.pi / sides) * math.cos(math.pi / sides)
        mz = R + R * math.sin(ang + math.pi / sides) * math.cos(math.pi / sides)
        ry = -ang - math.pi / sides + math.pi * 0.5
        parts.append(make_part(
            f"dv-wall-{i}", f"Vault Wall {i + 1}", "wall",
            rect_pts(0.0, 0.0, side_w - 0.6, H - t),
            rot=(0.0, ry, 0.0),
            pos=(mx - side_w * 0.5 * math.cos(ry), t, mz + side_w * 0.5 * math.sin(ry)),
        ))
    return BoxResult(parts, [], _info(p, 2 * R, 2 * R, H + t, 2 * (R - t), 2 * (R - t), H - t))


def build_gm_screen(p: BoxParams) -> BoxResult:
    W, H, t = p.W, p.H, p.t
    panels = int(p.extra.get("panels", 3))
    fold_ang = clamp(float(p.extra.get("fold_deg", 25)) * math.pi / 180.0, 0.05, 0.85)
    pw = max(60.0, W / panels - 2.0)
    parts: list[Part] = []
    if panels == 2:
        parts.append(make_part("gm-0", "Left Panel", "wall", rect_pts(0.0, 0.0, pw, H), rot=(0.0, fold_ang * 0.5, 0.0), pos=(0.0, 0.0, pw * math.sin(fold_ang * 0.5))))
        parts.append(make_part("gm-1", "Right Panel", "wall", rect_pts(0.0, 0.0, pw, H), rot=(0.0, -fold_ang * 0.5, 0.0), pos=(pw + 2 * t, 0.0, 0.0)))
    else:
        parts.append(make_part("gm-left", "Left Wing Panel", "wall", rect_pts(0.0, 0.0, pw, H), rot=(0.0, fold_ang, 0.0), pos=(0.0, 0.0, pw * math.sin(fold_ang) + t)))
        for i in range(1, panels - 1):
            parts.append(make_part(f"gm-mid-{i}", f"Center Panel {i}", "wall", rect_pts(0.0, 0.0, pw, H), pos=(pw * i + 2 * t * i, 0.0, 0.0)))
        parts.append(make_part("gm-right", "Right Wing Panel", "wall", rect_pts(0.0, 0.0, pw, H), rot=(0.0, -fold_ang, 0.0), pos=(pw * (panels - 1) + 2 * t * (panels - 1), 0.0, 0.0)))
    return BoxResult(parts, [], _info(p, W, pw * 0.5, H, W, pw * 0.5, H))


def build_token_bank(p: BoxParams) -> BoxResult:
    return _shell_result(p, p.W, p.D, p.H, "token-bank", cap_lid_h=float(p.extra.get("lid_height", 14.0)), allow_dividers=True)


def build_miniature_display(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    tiers = int(p.extra.get("tiers", 3))
    cheek: list[tuple[float, float]] = [(0.0, 0.0), (D, 0.0)]
    bars: list[tuple[str, float, float, float]] = []
    for i in range(tiers, 0, -1):
        x1 = D * i / tiers
        x0 = D * (i - 1) / tiers
        y_top = H * i / tiers
        cheek.append((x1, y_top))
        cheek.append((x0, y_top))
        bars.append((f"Tier {i} Deck", (x0 + x1) * 0.5, y_top - p.t * 1.4, (x1 - x0) * 0.85))
    return _slotted_crossbar_stand(p, "mini-riser", cheek, list(reversed(bars)))


def build_paint_station(p: BoxParams) -> BoxResult:
    W, D, H = p.W, p.D, p.H
    b_cols = int(p.extra.get("bottle_cols", 4))
    b_r = float(p.extra.get("bottle_d", 27.0)) * 0.5
    n_brush = int(p.extra.get("brush_holes", 5))
    th = []
    if p.extra.get("water_cup", True):
        th.append(circle_pts(W - 42.0, D * 0.5, 26.0))
    span_w = W - (78.0 if p.extra.get("water_cup", True) else 24.0)
    for i in range(b_cols):
        cx = 24.0 + i * (span_w / max(1, b_cols))
        if cx + b_r < W - 10.0:
            th.append(circle_pts(cx, 28.0, b_r))
    for i in range(n_brush):
        cx = 22.0 + i * (span_w / max(1, n_brush))
        if cx + 4.5 < W - 10.0:
            th.append(circle_pts(cx, D - 24.0, 4.5))
    return _shell_result(p, W, D, H, "paint-stn", has_top=True, top_holes=th)


def build_sprue_rack(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    iw, id_ = W - 2 * t, D - 2 * t
    bays = int(p.extra.get("bays", 6))
    h_frac = clamp(float(p.extra.get("divider_pct", 85)) / 100.0, 0.40, 0.98)
    divs = [make_part(f"sprue-rib-{i}", f"Runner Rib {i}", "divider", rect_pts(0.0, 0.0, iw - 0.6, (H - t - 1.0) * h_frac), pos=(t + 0.3, t, t + id_ * i / bays)) for i in range(1, bays)]
    return _shell_result(p, W, D, H, "sprue-rack", extra_parts=divs)


def build_poker_chip_case(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    id_ = D - 2 * t
    lanes = int(p.extra.get("lanes", 4))
    divs = [make_part(f"chip-lane-{i}", f"Chip Lane {i}", "divider", rect_pts(0.0, 0.0, id_ - 0.6, H - t - 1.0), rot=(0.0, -math.pi * 0.5, 0.0), pos=(W * i / lanes + t * 0.5, t, t + 0.3)) for i in range(1, lanes)]
    return _shell_result(p, W, D, H, "chip-case", cap_lid_h=float(p.extra.get("lid_height", 14.0)), extra_parts=divs)


def build_mahjong_rack(p: BoxParams) -> BoxResult:
    D, H = p.D, p.H
    back_frac = clamp(float(p.extra.get("back_pct", 72)) / 100.0, 0.45, 0.88)
    cheek = [(0.0, 0.0), (D, 0.0), (D, H), (D * back_frac, H), (0.0, H * 0.45)]
    bars = [("Tile Ledge", D * 0.45, H * 0.45, D * 0.65)]
    return _slotted_crossbar_stand(p, "tile-rack", cheek, bars)


def build_coin_capsule_box(p: BoxParams) -> BoxResult:
    W, D, H, t = p.W, p.D, p.H, p.t
    cols = int(p.extra.get("coin_cols", 4))
    rows = int(p.extra.get("coin_rows", 3))
    rad = float(p.extra.get("coin_d", 30.0)) * 0.5
    th = []
    for r in range(rows):
        for c in range(cols):
            cx = 26.0 + c * ((W - 52.0) / max(1, cols - 1)) if cols > 1 else W * 0.5
            cy = 26.0 + r * ((D - 52.0) / max(1, rows - 1)) if rows > 1 else D * 0.5
            th.append(circle_pts(cx, cy, rad))
    tray = make_part("coin-deck", "Coin Capsule Deck", "divider", rect_pts(0.0, 0.0, W - 2 * t - 0.8, D - 2 * t - 0.8), holes=[[((x - t), (y - t)) for x, y in h] for h in th], rot=(math.pi * 0.5, 0.0, 0.0), pos=(t + 0.4, H * 0.65, t + 0.4))
    return _shell_result(p, W, D, H, "coin-box", cap_lid_h=float(p.extra.get("lid_height", 16.0)), extra_parts=[tray])


GAMING_HOBBY_META: list[GeneratorMeta] = [
    GeneratorMeta("card_shoe", "Card Dealing Shoe", "Workshop", "Angled tabletop card dispenser with thumb draw slot", "Casino-style sloped card shoe with adjustable ramp angle and draw slot.", "shoe", {"W": 92, "D": 180, "H": 105, "finger": 12, "ramp_deg": 14, "slot_pct": 44, "lid_style": "none"}, [ParamSpec("ramp_deg", "Floor Angle", "int", 14, 5, 25, 1, "deg"), ParamSpec("slot_pct", "Draw Slot Width", "int", 44, 25, 70, 2, "%"), ParamSpec("lid_style", "Top Cover", "choice", "none", choices=[("none", "Open Top"), ("flat", "Flat Top"), ("cap", "Cap Lid")])], build_card_shoe, supported_joinery=ALL_J),
    GeneratorMeta("dice_tray_oct", "Polygonal Dice Arena", "Everyday", "Multi-sided low-wall tabletop dice rolling tray", "Faceted dice rolling tray with configurable sides and optional lid.", "oct", {"W": 210, "D": 210, "H": 38, "sides": 8, "has_lid": False}, [ParamSpec("sides", "Polygon Sides", "int", 8, 5, 12, 1), ParamSpec("has_lid", "Include Cap Lid", "bool", False)], build_dice_tray_oct, supported_joinery=SPEC_ONLY),
    GeneratorMeta("dice_vault_hex", "Polygonal RPG Dice Vault", "Lids & Hinges", "Multi-sided polyhedral dice vault with cap lid", "Faceted RPG dice box with configurable sides and lid.", "hex", {"W": 110, "D": 110, "H": 48, "sides": 6, "has_lid": True}, [ParamSpec("sides", "Polygon Sides", "int", 6, 4, 12, 1), ParamSpec("has_lid", "Include Cap Lid", "bool", True)], build_dice_vault_hex, supported_joinery=SPEC_ONLY),
    GeneratorMeta("gm_screen", "Multi-Panel GM Screen", "Workshop", "Folding tabletop RPG Game Master reference screen", "Configurable 2-to-5 panel folding RPG screen.", "screen", {"W": 660, "D": 220, "H": 220, "panels": 3, "fold_deg": 25}, [ParamSpec("panels", "Screen Panels", "int", 3, 2, 5, 1), ParamSpec("fold_deg", "Wing Fold Angle", "int", 25, 5, 50, 5, "deg")], build_gm_screen, supported_joinery=SPEC_ONLY),
    GeneratorMeta("token_bank", "Board Game Token Bank", "Organizers", "Divided resource tray with customizable grid & lid", "Divided resource & token organizer with egg-crate grid and lid options.", "token", {"W": 240, "D": 160, "H": 50, "finger": 12, "cols": 3, "rows": 2, "lid_style": "cap", "lid_height": 14}, [ParamSpec("lid_style", "Lid Style", "choice", "cap", choices=[("cap", "Cap Lid"), ("none", "Open Top"), ("flat", "Flat Top")]), ParamSpec("lid_height", "Lid Skirt Height", "float", 14, 10, 35, 1, "mm")], build_token_bank, supports_dividers=True, supported_joinery=VBOX_FINGER),
    GeneratorMeta("miniature_display", "Stepped Mini Display Riser", "Organizers", "Multi-tier stair riser for miniatures & collectibles", "Adjustable 2-to-5 tier stair riser for tabletop minis.", "riser", {"W": 240, "D": 165, "H": 120, "tiers": 3}, [ParamSpec("tiers", "Step Tiers", "int", 3, 2, 5, 1)], build_miniature_display, supported_joinery=SPEC_ONLY),
    GeneratorMeta("paint_station", "Hobby Painting Station", "Workshop", "Bottle wells, brush holes & water-cup deck", "Customizable painting caddy for Vallejo/Citadel bottles and brushes.", "paint", {"W": 250, "D": 160, "H": 60, "finger": 12, "bottle_cols": 4, "bottle_d": 27, "brush_holes": 5, "water_cup": True}, [ParamSpec("bottle_cols", "Bottle Wells", "int", 4, 2, 8, 1), ParamSpec("bottle_d", "Bottle Diameter", "float", 27, 22, 38, 1, "mm"), ParamSpec("brush_holes", "Brush Holes", "int", 5, 2, 12, 1), ParamSpec("water_cup", "Water Cup Cutout", "bool", True)], build_paint_station, supported_joinery=ALL_J),
    GeneratorMeta("sprue_rack", "Model Kit Sprue Rack", "Workshop", "Multi-bay vertical runner organizer for Gunpla/kits", "Slotted rack with configurable bay count and rib height.", "sprue", {"W": 240, "D": 200, "H": 110, "finger": 14, "bays": 6, "divider_pct": 85}, [ParamSpec("bays", "Runner Bays", "int", 6, 3, 12, 1), ParamSpec("divider_pct", "Rib Height", "int", 85, 40, 98, 5, "%")], build_sprue_rack, supported_joinery=ALL_J),
    GeneratorMeta("poker_chip_case", "Poker Chip Carrier", "Lids & Hinges", "Multi-lane poker chip organizer tray with lid", "Structured carrier with configurable chip lanes and lid.", "chip", {"W": 220, "D": 190, "H": 58, "finger": 14, "lanes": 4, "lid_style": "cap", "lid_height": 14}, [ParamSpec("lanes", "Chip Lanes", "int", 4, 2, 8, 1), ParamSpec("lid_style", "Lid Style", "choice", "cap", choices=[("cap", "Cap Lid"), ("none", "Open Top")]), ParamSpec("lid_height", "Lid Skirt Height", "float", 14, 10, 35, 1, "mm")], build_poker_chip_case, supported_joinery=VBOX_FINGER),
    GeneratorMeta("mahjong_rack", "Tile Rack (Mahjong/Scrabble)", "Everyday", "Angled tile holder ledge for tabletop tile games", "Slanted rack keeping game tiles upright toward the player.", "tile", {"W": 260, "D": 55, "H": 45, "back_pct": 72}, [ParamSpec("back_pct", "Backrest Angle", "int", 72, 45, 88, 2, "%")], build_mahjong_rack, supported_joinery=SPEC_ONLY),
    GeneratorMeta("coin_capsule_box", "Coin Capsule Display Box", "Lids & Hinges", "Custom-grid coin capsule collector tray + cap lid", "Precision-drilled coin presentation deck with configurable grid and diameter.", "coin", {"W": 210, "D": 165, "H": 48, "finger": 12, "coin_cols": 4, "coin_rows": 3, "coin_d": 30, "lid_height": 16}, [ParamSpec("coin_cols", "Coin Columns", "int", 4, 2, 6, 1), ParamSpec("coin_rows", "Coin Rows", "int", 3, 1, 5, 1), ParamSpec("coin_d", "Capsule Dia", "float", 30, 18, 42, 1, "mm"), ParamSpec("lid_height", "Lid Skirt Height", "float", 16, 10, 32, 1, "mm")], build_coin_capsule_box, supported_joinery=VBOX_FINGER),
]
