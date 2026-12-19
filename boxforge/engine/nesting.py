"""Fast 2D sheet nesting (Best-Fit Shelf + optional 90° rotation) and cut metrics."""
from __future__ import annotations

from dataclasses import dataclass, field

from .geom import part_cut_length, poly_area, rr
from .types import LineSeg, Part, Pt


@dataclass
class Placement:
    part: Part
    x: float
    y: float
    w: float
    h: float
    rotated: bool = False  # True if rotated 90° CCW before placing

    def transformed(self) -> tuple[list[Pt], list[list[Pt]], list[LineSeg]]:
        """Return (outline, holes, cuts) in sheet coordinates (origin bottom-left, mm)."""
        bx0, by0 = self.part.bbox.x0, self.part.bbox.y0
        bw, bh = self.part.bbox.w, self.part.bbox.h

        if not self.rotated:
            dx = self.x - bx0
            dy = self.y - by0
            outline = [(rr(p[0] + dx), rr(p[1] + dy)) for p in self.part.outline]
            holes = [[(rr(p[0] + dx), rr(p[1] + dy)) for p in h] for h in self.part.holes]
            cuts = [LineSeg([(rr(p[0] + dx), rr(p[1] + dy)) for p in seg.points], seg.layer) for seg in self.part.cuts]
            return outline, holes, cuts

        # 90° CCW rotation: (u, v) -> (bh - v, u) where u = x - bx0, v = y - by0
        def rot_pt(p: Pt) -> Pt:
            u = p[0] - bx0
            v = p[1] - by0
            return (rr(self.x + (bh - v)), rr(self.y + u))

        outline = [rot_pt(p) for p in self.part.outline]
        holes = [[rot_pt(p) for p in h] for h in self.part.holes]
        cuts = [LineSeg([rot_pt(p) for p in seg.points], seg.layer) for seg in self.part.cuts]
        return outline, holes, cuts


@dataclass
class Sheet:
    index: int
    w: float
    h: float
    placements: list[Placement] = field(default_factory=list)


@dataclass
class LayoutResult:
    sheets: list[Sheet]
    overflow: list[Part]
    used_area: float       # mm² of actual part material
    bbox_area: float       # mm² of bounding boxes
    sheet_area: float      # mm² of all sheets
    cut_length: float      # mm total cut path
    est_seconds: float     # estimated cut time


@dataclass
class _Shelf:
    y: float
    h: float
    x: float


@dataclass
class _OpenSheet:
    sheet: Sheet
    shelves: list[_Shelf]
    stack_y: float


def layout_parts(
    parts: list[Part],
    sheet_w: float,
    sheet_h: float,
    gap: float = 4.0,
    allow_rotate: bool = True,
    cut_speed_mm_s: float = 15.0,
) -> LayoutResult:
    """Pack parts onto one or more sheets with Best-Fit Shelf + 90° rotation optimization."""
    sheet_w = max(50.0, float(sheet_w))
    sheet_h = max(50.0, float(sheet_h))
    gap = max(0.5, float(gap))

    # Prepare items; if allow_rotate, orient each item landscape (w >= h) if it fits better
    items: list[tuple[Part, float, float, bool]] = []
    for p in parts:
        w, h = p.bbox.w, p.bbox.h
        if allow_rotate and h > w and h <= sheet_w - 2 * gap and w <= sheet_h - 2 * gap:
            items.append((p, h, w, True))
        else:
            items.append((p, w, h, False))

    # Sort tallest first, then widest first
    items.sort(key=lambda it: (max(it[1], it[2]), it[2], it[1]), reverse=True)

    open_sheets: list[_OpenSheet] = []
    overflow: list[Part] = []

    def new_sheet() -> _OpenSheet:
        os = _OpenSheet(
            sheet=Sheet(index=len(open_sheets), w=sheet_w, h=sheet_h),
            shelves=[],
            stack_y=gap,
        )
        open_sheets.append(os)
        return os

    for part, w0, h0, rot0 in items:
        orientations = [(w0, h0, rot0)]
        if allow_rotate and abs(w0 - h0) > 0.5:
            orientations.append((h0, w0, not rot0))

        # Filter to orientations that actually fit on an empty sheet
        valid = [(w, h, r) for (w, h, r) in orientations if w <= sheet_w - 2 * gap + 1e-3 and h <= sheet_h - 2 * gap + 1e-3]
        if not valid:
            overflow.append(part)
            continue

        placed = False

        # 1. Best-fit existing shelf across all open sheets (minimizes wasted shelf height)
        best_choice: tuple[float, _OpenSheet, _Shelf, float, float, bool] | None = None
        for os in open_sheets:
            for sh in os.shelves:
                for w, h, r in valid:
                    if h <= sh.h + 1e-3 and sh.x + w + gap <= sheet_w + 1e-3:
                        waste = sh.h - h
                        if best_choice is None or waste < best_choice[0]:
                            best_choice = (waste, os, sh, w, h, r)
        if best_choice is not None:
            _, os, sh, w, h, r = best_choice
            os.sheet.placements.append(Placement(part=part, x=sh.x, y=sh.y, w=w, h=h, rotated=r))
            sh.x += w + gap
            placed = True

        if placed:
            continue

        # 2. Open a new shelf on an existing sheet (pick orientation with smallest height)
        valid_by_h = sorted(valid, key=lambda o: o[1])
        for os in open_sheets:
            for w, h, r in valid_by_h:
                if os.stack_y + h + gap <= sheet_h + 1e-3:
                    sh = _Shelf(y=os.stack_y, h=h, x=gap)
                    os.shelves.append(sh)
                    os.stack_y += h + gap
                    os.sheet.placements.append(Placement(part=part, x=sh.x, y=sh.y, w=w, h=h, rotated=r))
                    sh.x += w + gap
                    placed = True
                    break
            if placed:
                break

        if placed:
            continue

        # 3. Brand new sheet
        os = new_sheet()
        w, h, r = valid_by_h[0]
        sh = _Shelf(y=os.stack_y, h=h, x=gap)
        os.shelves.append(sh)
        os.stack_y += h + gap
        os.sheet.placements.append(Placement(part=part, x=sh.x, y=sh.y, w=w, h=h, rotated=r))
        sh.x += w + gap

    sheets = [os.sheet for os in open_sheets]
    if not sheets:
        sheets = [Sheet(index=0, w=sheet_w, h=sheet_h)]

    used_area = 0.0
    bbox_area = 0.0
    cut_length = 0.0
    for sh in sheets:
        for pl in sh.placements:
            bbox_area += pl.w * pl.h
            area = poly_area(pl.part.outline) - sum(poly_area(h) for h in pl.part.holes)
            used_area += max(0.0, area)
            cut_length += part_cut_length(pl.part)

    sheet_area = sheet_w * sheet_h * len(sheets)
    speed = max(1.0, float(cut_speed_mm_s))
    est_seconds = cut_length / speed

    return LayoutResult(
        sheets=sheets,
        overflow=overflow,
        used_area=used_area,
        bbox_area=bbox_area,
        sheet_area=sheet_area,
        cut_length=cut_length,
        est_seconds=est_seconds,
    )
