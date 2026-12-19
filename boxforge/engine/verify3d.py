"""Automated 2D integrity & 3D solid-interference verification engine (NumPy-accelerated)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .geom import point_in_poly, poly_area
from .types import BoxResult, Part


@dataclass
class VerifyReport:
    ok: bool
    overlap_samples: int
    issues: list[str]


def euler_xyz_matrix(rx: float, ry: float, rz: float) -> np.ndarray:
    """Intrinsic XYZ Euler rotation matrix matching Three.js Euler('XYZ')."""
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)
    return Rx @ Ry @ Rz


def _part_world_bbox(part: Part, t: float, R: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pts = np.array(part.outline, dtype=np.float64)
    pos = np.array(part.pos, dtype=np.float64)
    zs = np.array([0.0, t], dtype=np.float64)
    corners = []
    for z in zs:
        p3 = np.column_stack([pts, np.full(len(pts), z)])
        w = (p3 @ R.T) + pos
        corners.append(w)
    all_w = np.vstack(corners)
    return all_w.min(axis=0), all_w.max(axis=0)


def verify_box_result(result: BoxResult, t: float, step: float = 3.0, check_3d: bool = True) -> VerifyReport:
    """Validate 2D polygon health + optional 3D solid interference sampling."""
    issues: list[str] = []
    parts = result.parts

    if not parts:
        return VerifyReport(ok=False, overlap_samples=0, issues=["No parts generated"])

    # 1. 2D Polygon Integrity
    for p in parts:
        if len(p.outline) < 3:
            issues.append(f"{p.id}: outline has fewer than 3 vertices")
            continue
        if poly_area(p.outline) < 1.0:
            issues.append(f"{p.id}: degenerate outline area ({poly_area(p.outline):.2f} mm²)")
        for hi, h in enumerate(p.holes):
            if len(h) < 3 or poly_area(h) < 0.1:
                issues.append(f"{p.id}: hole #{hi} is degenerate")
                continue
            # Check hole centroid is strictly inside the parent outline
            cx = sum(pt[0] for pt in h) / len(h)
            cy = sum(pt[1] for pt in h) / len(h)
            if not point_in_poly(p.outline, cx, cy):
                issues.append(f"{p.id}: hole #{hi} centre ({cx:.1f},{cy:.1f}) is outside outline")

    overlaps = 0
    if check_3d and not issues:
        mats = [euler_xyz_matrix(*p.rot) for p in parts]
        poses = [np.array(p.pos, dtype=np.float64) for p in parts]
        bboxes = [_part_world_bbox(p, t, R) for p, R in zip(parts, mats)]

        def contains(idx: int, w: np.ndarray) -> bool:
            local = (w - poses[idx]) @ mats[idx]  # R^T @ (w - pos)
            if local[2] < 0.12 or local[2] > t - 0.12:
                return False
            part = parts[idx]
            if not point_in_poly(part.outline, float(local[0]), float(local[1])):
                return False
            for h in part.holes:
                if point_in_poly(h, float(local[0]), float(local[1])):
                    return False
            return True

        for i, p in enumerate(parts):
            R = mats[i]
            pos = poses[i]
            # Find candidate overlapping bboxes
            bmin_i, bmax_i = bboxes[i]
            cands = []
            for j in range(len(parts)):
                if j == i:
                    continue
                bmin_j, bmax_j = bboxes[j]
                if np.all(bmax_i >= bmin_j - 0.05) and np.all(bmax_j >= bmin_i - 0.05):
                    cands.append(j)
            if not cands:
                continue

            xs = np.arange(p.bbox.x0 + step * 0.5, p.bbox.x1, step)
            ys = np.arange(p.bbox.y0 + step * 0.5, p.bbox.y1, step)
            for z in (t * 0.35, t * 0.65):
                for u in xs:
                    for v in ys:
                        fu, fv = float(u), float(v)
                        if not point_in_poly(p.outline, fu, fv):
                            continue
                        if any(point_in_poly(h, fu, fv) for h in p.holes):
                            continue
                        w = R @ np.array([fu, fv, z]) + pos
                        for j in cands:
                            bmin_j, bmax_j = bboxes[j]
                            if (
                                w[0] < bmin_j[0] or w[0] > bmax_j[0]
                                or w[1] < bmin_j[1] or w[1] > bmax_j[1]
                                or w[2] < bmin_j[2] or w[2] > bmax_j[2]
                            ):
                                continue
                            if contains(j, w):
                                overlaps += 1
                                if len(issues) < 12:
                                    issues.append(
                                        f"3D overlap: {p.id} inside {parts[j].id} at ({w[0]:.1f}, {w[1]:.1f}, {w[2]:.1f})"
                                    )
                                break

    return VerifyReport(ok=(len(issues) == 0 and overlaps == 0), overlap_samples=overlaps, issues=issues)
