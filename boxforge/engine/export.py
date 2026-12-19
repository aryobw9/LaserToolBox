"""Laser-ready vector exporters: R12 DXF, valid SVG (mm), and LightBurn (.lbrn2)."""
from __future__ import annotations

import os
from xml.sax.saxutils import escape as xml_escape

from .nesting import LayoutResult, Sheet
from .types import Pt


def _fmt(v: float) -> str:
    s = f"{round(v, 3):.3f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


# ---------------------------------------------------------------------------
# SVG Export (strictly valid positive viewBox, physical mm units)
# ---------------------------------------------------------------------------

def sheet_to_svg(sheet: Sheet, labels: bool = True, include_dims: bool = False) -> str:
    H = sheet.h
    out: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_fmt(sheet.w)}mm" height="{_fmt(H)}mm" viewBox="0 0 {_fmt(sheet.w)} {_fmt(H)}">',
        f'  <!-- BoxForge Sheet {sheet.index + 1}: {_fmt(sheet.w)} x {_fmt(H)} mm -->',
    ]

    def poly_d(pts: list[Pt], closed: bool = True) -> str:
        body = "L".join(f"{_fmt(p[0])},{_fmt(H - p[1])}" for p in pts)
        return f"M{body}{'Z' if closed else ''}"

    # Cut layer (red)
    out.append('  <g id="CUT" fill="none" stroke="#ff0000" stroke-width="0.2" stroke-linejoin="round">')
    score_paths: list[str] = []
    engrave_paths: list[str] = []

    for pl in sheet.placements:
        outline, holes, cuts = pl.transformed()
        d_parts = [poly_d(outline, closed=True)]
        for h in holes:
            d_parts.append(poly_d(h, closed=True))
        out.append(f'    <path id="{xml_escape(pl.part.id)}" d="{" ".join(d_parts)}" />')
        for seg in cuts:
            if len(seg.points) < 2:
                continue
            pd = poly_d(seg.points, closed=False)
            if seg.layer == "cut":
                out.append(f'    <path d="{pd}" />')
            elif seg.layer == "score":
                score_paths.append(pd)
            else:
                engrave_paths.append(pd)
    out.append("  </g>")

    if score_paths:
        out.append('  <g id="SCORE" fill="none" stroke="#00aa00" stroke-width="0.2">')
        for pd in score_paths:
            out.append(f'    <path d="{pd}" />')
        out.append("  </g>")

    if labels or engrave_paths:
        out.append('  <g id="ENGRAVE" fill="#0000ff" stroke="none" font-family="sans-serif" font-size="4">')
        for pd in engrave_paths:
            out.append(f'    <path d="{pd}" fill="none" stroke="#0000ff" stroke-width="0.2" />')
        if labels:
            for pl in sheet.placements:
                cx = pl.x + pl.w * 0.5
                cy = H - (pl.y + pl.h * 0.5)
                fs = max(2.8, min(6.0, min(pl.w, pl.h) * 0.16))
                out.append(
                    f'    <text x="{_fmt(cx)}" y="{_fmt(cy)}" text-anchor="middle" dominant-baseline="middle" font-size="{_fmt(fs)}">{xml_escape(pl.part.name)}</text>'
                )
                if include_dims:
                    out.append(
                        f'    <text x="{_fmt(cx)}" y="{_fmt(cy + fs + 1.2)}" text-anchor="middle" font-size="{_fmt(fs * 0.78)}">{pl.w:.1f} x {pl.h:.1f} mm</text>'
                    )
        out.append("  </g>")

    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# DXF Export (AutoCAD R12 AC1009, mm units, CUT / SCORE / ENGRAVE layers)
# ---------------------------------------------------------------------------

def sheet_to_dxf(sheet: Sheet, labels: bool = True) -> str:
    lines: list[str] = []

    def add(*vals: object) -> None:
        for v in vals:
            lines.append(str(v))

    add(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$INSUNITS", 70, 4, 0, "ENDSEC")
    add(0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LAYER", 70, 3)
    add(0, "LAYER", 2, "CUT", 70, 0, 62, 1, 6, "CONTINUOUS")       # Red
    add(0, "LAYER", 2, "SCORE", 70, 0, 62, 3, 6, "CONTINUOUS")     # Green
    add(0, "LAYER", 2, "ENGRAVE", 70, 0, 62, 5, 6, "CONTINUOUS")   # Blue
    add(0, "ENDTAB", 0, "ENDSEC")
    add(0, "SECTION", 2, "ENTITIES")

    def write_poly(pts: list[Pt], layer: str, closed: bool = True) -> None:
        if len(pts) < 2:
            return
        add(0, "POLYLINE", 8, layer, 66, 1, 70, 1 if closed else 0)
        for px, py in pts:
            add(0, "VERTEX", 8, layer, 10, _fmt(px), 20, _fmt(py), 30, 0)
        add(0, "SEQEND", 8, layer)

    layer_map = {"cut": "CUT", "score": "SCORE", "engrave": "ENGRAVE"}

    for pl in sheet.placements:
        outline, holes, cuts = pl.transformed()
        write_poly(outline, "CUT", closed=True)
        for h in holes:
            write_poly(h, "CUT", closed=True)
        for seg in cuts:
            write_poly(seg.points, layer_map.get(seg.layer, "CUT"), closed=False)
        if labels:
            cx = pl.x + pl.w * 0.5
            cy = pl.y + pl.h * 0.5
            th = max(2.5, min(5.0, min(pl.w, pl.h) * 0.14))
            add(0, "TEXT", 8, "ENGRAVE", 10, _fmt(cx), 20, _fmt(cy), 30, 0, 40, _fmt(th), 1, pl.part.name)

    add(0, "ENDSEC", 0, "EOF")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Native LightBurn (.lbrn2) Export
# ---------------------------------------------------------------------------

def sheet_to_lightburn(sheet: Sheet, labels: bool = True) -> str:
    """Export directly to LightBurn .lbrn2 XML format with Cut (C00) and Score (C01) layers."""
    out: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<LightBurnProject AppVersion="1.4.00" FormatVersion="1" MaterialHeight="0" MirrorX="False" MirrorY="False">',
        '  <CutSetting type="Cut">',
        '    <index Value="0"/>',
        '    <name Value="CUT"/>',
        '    <maxPower Value="80"/>',
        '    <speed Value="15"/>',
        '    <priority Value="1"/>',
        '  </CutSetting>',
        '  <CutSetting type="Cut">',
        '    <index Value="1"/>',
        '    <name Value="SCORE"/>',
        '    <maxPower Value="25"/>',
        '    <speed Value="60"/>',
        '    <priority Value="0"/>',
        '  </CutSetting>',
    ]

    def write_path(pts: list[Pt], cut_idx: int, closed: bool) -> None:
        if len(pts) < 2:
            return
        vlist = "".join(f"V{_fmt(p[0])} {_fmt(p[1])}" for p in pts)
        plist = "".join(f"L{i} {i + 1}" for i in range(len(pts) - 1))
        if closed:
            plist += f"L{len(pts) - 1} 0"
        out.append(f'  <Shape Type="Path" CutIndex="{cut_idx}" VertID="0" PrimID="0">')
        out.append('    <XForm>1 0 0 1 0 0</XForm>')
        out.append(f'    <VertList>{vlist}</VertList>')
        out.append(f'    <PrimList>{plist}</PrimList>')
        out.append('  </Shape>')

    for pl in sheet.placements:
        outline, holes, cuts = pl.transformed()
        write_path(outline, 0, closed=True)
        for h in holes:
            write_path(h, 0, closed=True)
        for seg in cuts:
            ci = 0 if seg.layer == "cut" else 1
            write_path(seg.points, ci, closed=False)

    out.append("</LightBurnProject>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Multi-sheet file writer helper
# ---------------------------------------------------------------------------

def export_layout(
    layout: LayoutResult,
    base_path: str,
    fmt: str,
    labels: bool = True,
    sheet_index: int | None = None,
) -> list[str]:
    """Write either one sheet (`sheet_index`) or all sheets (`sheet_index=None`). Returns written file paths."""
    root, ext = os.path.splitext(base_path)
    ext_map = {"dxf": ".dxf", "svg": ".svg", "lbrn2": ".lbrn2"}
    want_ext = ext_map.get(fmt.lower(), ext or ".dxf")
    if ext.lower() != want_ext:
        root = base_path
        ext = want_ext

    sheets = [layout.sheets[sheet_index]] if sheet_index is not None else layout.sheets
    written: list[str] = []
    for sh in sheets:
        if len(sheets) == 1:
            path = f"{root}{ext}"
        else:
            path = f"{root}-sheet{sh.index + 1}{ext}"
        if fmt.lower() == "svg":
            content = sheet_to_svg(sh, labels=labels, include_dims=True)
        elif fmt.lower() == "lbrn2":
            content = sheet_to_lightburn(sh, labels=labels)
        else:
            content = sheet_to_dxf(sh, labels=labels)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(path)
    return written


def export_single_part(part, path: str, fmt: str = "dxf", labels: bool = True) -> str:
    """Export one isolated replacement part to DXF, SVG, or LightBurn .lbrn2."""
    from .nesting import Placement, Sheet
    margin = 5.0
    sh = Sheet(
        index=0,
        w=part.bbox.w + 2 * margin,
        h=part.bbox.h + 2 * margin,
        placements=[Placement(part=part, x=margin, y=margin, w=part.bbox.w, h=part.bbox.h, rotated=False)],
    )
    if fmt.lower() == "svg":
        content = sheet_to_svg(sh, labels=labels, include_dims=True)
    elif fmt.lower() == "lbrn2":
        content = sheet_to_lightburn(sh, labels=labels)
    else:
        content = sheet_to_dxf(sh, labels=labels)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def export_cut_list_csv(result, layout: LayoutResult, path: str) -> str:
    """Export a Bill of Materials / Cut List CSV for workshop tracking."""
    import csv
    from .geom import part_cut_length, poly_area

    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Part ID", "Part Name", "Category", "Width (mm)", "Height (mm)", "Holes", "Cut Length (mm)", "Area (cm2)"])
        for pt in result.parts:
            area_cm2 = max(0.0, (poly_area(pt.outline) - sum(poly_area(h) for h in pt.holes)) / 100.0)
            w.writerow([
                pt.id, pt.name, pt.kind,
                f"{pt.bbox.w:.2f}", f"{pt.bbox.h:.2f}",
                len(pt.holes), f"{part_cut_length(pt):.1f}", f"{area_cm2:.2f}",
            ])
        w.writerow([])
        w.writerow(["Summary", f"{len(result.parts)} parts", f"{len(layout.sheets)} sheet(s)", "", "", "", f"{layout.cut_length:.1f}", f"{layout.used_area / 100.0:.2f}"])
    return path
