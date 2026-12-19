"""Comprehensive BoxForge V3 Verification Suite:
- All 45 generators across 3mm nominal, 6mm thick, and 3mm kerf-compensated
- Universal VBox Outer-Connector & T-Slot Joinery Matrix across every compatible box
- DXF, SVG (positive viewBox!), LightBurn .lbrn2, and BOM CSV export checks
- AppStorage (.boxforge project save/load, materials, user presets) round-trip test
"""
from __future__ import annotations

import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from boxforge.app_storage import AppStorage, MaterialProfile
from boxforge.engine import BoxParams, layout_parts, sheet_to_dxf, sheet_to_lightburn, sheet_to_svg, verify_box_result
from boxforge.engine.export import export_cut_list_csv, export_single_part
from boxforge.generators import GENERATORS


def params_for(gen, **overrides) -> BoxParams:
    p = BoxParams(generator=gen.id)
    for k, v in gen.defaults.items():
        if hasattr(p, k):
            setattr(p, k, v)
        else:
            p.extra[k] = v
    for k, v in overrides.items():
        if hasattr(p, k):
            setattr(p, k, v)
        else:
            p.extra[k] = v
    return p


def check_exports(gen_id: str, layout) -> list[str]:
    errs: list[str] = []
    sh = layout.sheets[0]
    svg = sheet_to_svg(sh, labels=True, include_dims=True)
    try:
        root = ET.fromstring(svg)
        vb = [float(x) for x in root.attrib["viewBox"].split()]
        if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0:
            errs.append(f"{gen_id}: invalid SVG viewBox {root.attrib['viewBox']}")
    except Exception as ex:
        errs.append(f"{gen_id}: SVG parse failed: {ex}")

    dxf = sheet_to_dxf(sh, labels=True)
    for token in ("AC1009", "ENTITIES", "POLYLINE", "EOF"):
        if token not in dxf:
            errs.append(f"{gen_id}: DXF missing {token}")

    lbrn = sheet_to_lightburn(sh, labels=True)
    try:
        ET.fromstring(lbrn)
    except Exception as ex:
        errs.append(f"{gen_id}: LightBurn XML parse failed: {ex}")
    return errs


def test_storage_and_csv() -> int:
    with tempfile.TemporaryDirectory() as td:
        st = AppStorage(Path(td))
        mats = st.load_materials()
        assert len(mats) >= 5, "Default materials missing"
        st.save_material(MaterialProfile("", "Test Walnut", 4.0, 0.15, 0.05, 12.0, False))
        assert any(m.name == "Test Walnut" for m in st.load_materials())

        p = BoxParams(generator="closed_box", W=200, D=150, H=80, joinery="vbox_scallop")
        proj = str(Path(td) / "demo.boxforge")
        st.save_project_file(proj, p, {"box-bottom": {"sheet": 0, "x": 12.0, "y": 14.0, "w": 210.0, "h": 160.0, "rotated": False}})
        loaded_p, loaded_m = st.load_project_file(proj)
        assert loaded_p["joinery"] == "vbox_scallop"
        assert "box-bottom" in loaded_m

        st.save_preset("My VBox Closed", p)
        assert len(st.load_presets()) == 1

        # Test single-part + BOM CSV export
        gen = next(g for g in GENERATORS if g.id == "closed_box")
        res = gen.builder(p)
        lay = layout_parts(res.parts, p.sheet_w, p.sheet_h, p.part_gap)
        export_single_part(res.parts[0], str(Path(td) / "part0.dxf"), "dxf")
        export_cut_list_csv(res, lay, str(Path(td) / "bom.csv"))
        assert (Path(td) / "part0.dxf").exists()
        assert (Path(td) / "bom.csv").exists()
    print("[PASS] AppStorage + Single-Part + BOM CSV round-trip")
    return 0


def main() -> int:
    failures = 0
    total_cases = 0
    print(f"Testing {len(GENERATORS)} generators + universal joinery matrix...\n")

    for gen in GENERATORS:
        for label, ov in [
            ("3mm-nom", {"t": 3.0, "kerf": 0.0, "clearance": 0.1, "crush_ribs": False, "vbox_crush_ribs": False}),
            ("6mm-nom", {"t": 6.0, "finger": 16.0, "kerf": 0.0, "clearance": 0.1, "crush_ribs": False, "vbox_crush_ribs": False}),
            ("3mm-kerf", {"t": 3.0, "kerf": 0.14, "clearance": 0.05}),
        ]:
            total_cases += 1
            p = params_for(gen, **ov)
            res = gen.builder(p)
            rep = verify_box_result(res, p.t, step=4.0, check_3d=label.endswith("-nom"))
            lay = layout_parts(res.parts, p.sheet_w, p.sheet_h, p.part_gap, allow_rotate=True)
            exp_errs = check_exports(gen.id, lay)
            if not (rep.ok and not exp_errs):
                failures += 1
                print(f"[FAIL] {gen.id:18s} ({label:8s}) overlaps={rep.overlap_samples}")
                for iss in rep.issues[:5]:
                    print(f"       ! {iss}")
                for e in exp_errs:
                    print(f"       ! {e}")

        # Universal Joinery Matrix (test every non-default supported joinery mode!)
        for jstyle in gen.supported_joinery:
            if jstyle == gen.defaults.get("joinery", "finger"):
                continue
            total_cases += 1
            p = params_for(gen, joinery=jstyle, t=3.0, kerf=0.0, clearance=0.1, crush_ribs=False, vbox_crush_ribs=False)
            res = gen.builder(p)
            rep = verify_box_result(res, p.t, step=4.0, check_3d=True)
            if not rep.ok:
                failures += 1
                print(f"[FAIL] {gen.id:18s} (join={jstyle:12s}) overlaps={rep.overlap_samples}")
                for iss in rep.issues[:5]:
                    print(f"       ! {iss}")

    failures += test_storage_and_csv()
    print(f"\nRan {total_cases} geometry/joinery/export test cases across {len(GENERATORS)} generators.")
    print("ALL PASSED!" if failures == 0 else f"FAILED: {failures} test case(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
