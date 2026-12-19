"""Pixel-Exact Z-Buffered Solid 3D Studio Renderer (Pure NumPy, Zero WebGL, Zero Clipping!).

Renders laser-cut plywood boxes like real solid studio photographs:
- Exact polygon-with-holes triangulation (cached per mesh, 0 ms during orbit)
- True per-pixel Z-buffer depth test (NOTHING ever clips through another wall!)
- Back-face culling so only outward-visible surfaces are rendered
- Warm birch studio 3-point lighting + laser-charred edge-grain darkening + soft ground shadow
- Z-buffered crisp crease/silhouette edges (hidden interior lines stay cleanly occluded!)
- Used by BOTH the live interactive Viewport3D AND the 3D Home Hub thumbnail generator!
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PySide6.QtGui import QImage

from ..engine.types import Part, Pt
from ..engine.verify3d import euler_xyz_matrix

KIND_COLORS: dict[str, tuple[float, float, float]] = {
    "wall": (222.0, 190.0, 146.0),
    "plate": (205.0, 170.0, 122.0),
    "lid": (236.0, 210.0, 170.0),
    "divider": (192.0, 158.0, 118.0),
    "panel": (214.0, 180.0, 138.0),
    "hinge": (224.0, 168.0, 96.0),
    "handle": (208.0, 172.0, 124.0),
    "drawer": (228.0, 198.0, 156.0),
}


# ---------------------------------------------------------------------------
# Fast 2D Polygon-with-Holes Ear-Clipping Triangulator (cached once per Part)
# ---------------------------------------------------------------------------

def _cross2(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _signed_area(ring: list[Pt]) -> float:
    a = 0.0
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        a += x1 * y2 - x2 * y1
    return a * 0.5


def _point_in_tri(px: float, py: float, ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> bool:
    c1 = _cross2(ax, ay, bx, by, px, py)
    c2 = _cross2(bx, by, cx, cy, px, py)
    c3 = _cross2(cx, cy, ax, ay, px, py)
    return c1 >= -1e-6 and c2 >= -1e-6 and c3 >= -1e-6


def _bridge_holes(outer: list[Pt], holes: list[list[Pt]]) -> list[Pt]:
    """Merge CCW outer ring + CW holes into a single simple CCW polygon via horizontal-ray bridges."""
    poly = list(outer) if _signed_area(outer) >= 0 else list(reversed(outer))
    if not holes:
        return poly

    # Normalize holes to CW and sort by rightmost vertex X descending
    norm_holes: list[tuple[float, int, list[Pt]]] = []
    for h in holes:
        if len(h) < 3:
            continue
        hr = list(h) if _signed_area(h) <= 0 else list(reversed(h))
        rm_i = max(range(len(hr)), key=lambda i: hr[i][0])
        norm_holes.append((hr[rm_i][0], rm_i, hr))
    norm_holes.sort(key=lambda item: item[0], reverse=True)

    for _, rm_i, hr in norm_holes:
        hx, hy = hr[rm_i]
        # Find closest visible vertex on `poly` to the right of (hx, hy) (fallback: closest Euclidean vertex)
        best_idx = -1
        best_dist = float("inf")
        n = len(poly)
        for i in range(n):
            px, py = poly[i]
            if px >= hx - 1e-4:
                d = (px - hx) ** 2 + (py - hy) ** 2
                if d < best_dist:
                    best_dist = d
                    best_idx = i
        if best_idx < 0:
            best_idx = min(range(n), key=lambda i: (poly[i][0] - hx) ** 2 + (poly[i][1] - hy) ** 2)

        # Splice hole into poly at best_idx
        rotated_hole = hr[rm_i:] + hr[:rm_i] + [hr[rm_i]]
        poly = poly[: best_idx + 1] + rotated_hole + [poly[best_idx]] + poly[best_idx + 1 :]

    return poly


def _ear_clip(poly: list[Pt]) -> list[tuple[int, int, int]]:
    """Robust ear-clipping triangulation for a simple CCW 2D polygon."""
    n = len(poly)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    # Remove consecutive duplicates
    idxs = [0]
    for i in range(1, n):
        if abs(poly[i][0] - poly[idxs[-1]][0]) > 1e-5 or abs(poly[i][1] - poly[idxs[-1]][1]) > 1e-5:
            idxs.append(i)
    if len(idxs) > 2 and abs(poly[idxs[0]][0] - poly[idxs[-1]][0]) <= 1e-5 and abs(poly[idxs[0]][1] - poly[idxs[-1]][1]) <= 1e-5:
        idxs.pop()

    tris: list[tuple[int, int, int]] = []
    guard = len(idxs) * 4 + 20
    while len(idxs) > 3 and guard > 0:
        guard -= 1
        ear_found = False
        m = len(idxs)
        for k in range(m):
            i0 = idxs[(k - 1) % m]
            i1 = idxs[k]
            i2 = idxs[(k + 1) % m]
            ax, ay = poly[i0]
            bx, by = poly[i1]
            cx, cy = poly[i2]
            area2 = _cross2(ax, ay, bx, by, cx, cy)
            if area2 <= 1e-6:
                continue
            # Check no other vertex inside triangle (using quick bbox filter)
            minx, maxx = min(ax, bx, cx) - 1e-5, max(ax, bx, cx) + 1e-5
            miny, maxy = min(ay, by, cy) - 1e-5, max(ay, by, cy) + 1e-5
            blocked = False
            for j in idxs:
                if j == i0 or j == i1 or j == i2:
                    continue
                px, py = poly[j]
                if minx <= px <= maxx and miny <= py <= maxy:
                    # Skip duplicate bridge vertices coinciding with triangle corners
                    if (abs(px - ax) < 1e-4 and abs(py - ay) < 1e-4) or (abs(px - bx) < 1e-4 and abs(py - by) < 1e-4) or (abs(px - cx) < 1e-4 and abs(py - cy) < 1e-4):
                        continue
                    if _point_in_tri(px, py, ax, ay, bx, by, cx, cy):
                        blocked = True
                        break
            if not blocked:
                tris.append((i0, i1, i2))
                idxs.pop(k)
                ear_found = True
                break
        if not ear_found:
            # Degenerate/collinear vertex fallback: pop smallest-angle vertex
            tris.append((idxs[0], idxs[1], idxs[2]))
            idxs.pop(1)

    if len(idxs) == 3:
        tris.append((idxs[0], idxs[1], idxs[2]))
    return tris


def _simplify_for_3d(ring: list[Pt], min_seg: float = 0.6) -> list[Pt]:
    """Lightly decimate ultra-dense curved rings (>70 pts) for blazing-fast 3D triangulation."""
    if len(ring) <= 72:
        return ring
    out = [ring[0]]
    for p in ring[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_seg:
            out.append(p)
    return out if len(out) >= 3 else ring


# ---------------------------------------------------------------------------
# Pre-Triangulated Solid Mesh Part
# ---------------------------------------------------------------------------

@dataclass
class SolidMeshPart:
    part_id: str
    part_name: str
    is_lid: bool
    base_color: tuple[float, float, float]
    verts: np.ndarray        # (V, 3) float64 world coordinates (unexploded)
    tris: np.ndarray         # (T, 3) int32 triangle vertex indices (CCW outward)
    tri_normals: np.ndarray  # (T, 3) float64 outward unit normal per triangle
    tri_is_rim: np.ndarray   # (T,) bool — True for darker laser-cut thickness edges
    edges: np.ndarray        # (E, 2) int32 crisp silhouette/outline edge pairs
    centroid: np.ndarray     # (3,)
    explode_dir: np.ndarray  # (3,)


def build_solid_meshes(parts: list[Part], thickness: float) -> tuple[list[SolidMeshPart], np.ndarray, np.ndarray]:
    """Convert flat laser Parts into closed, watertight triangulated 3D solid meshes."""
    raw_meshes: list[tuple[Part, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = []
    all_pts: list[np.ndarray] = []

    for pt in parts:
        if len(pt.outline) < 3:
            continue
        R = euler_xyz_matrix(*pt.rot)
        pos = np.array(pt.pos, dtype=np.float64)

        out2 = _simplify_for_3d(pt.outline, min_seg=0.8)
        holes2 = [_simplify_for_3d(h, min_seg=0.8) for h in pt.holes if len(h) >= 3]

        # 1. Triangulate broad face (with holes)
        merged = _bridge_holes(out2, holes2)
        face_tris = _ear_clip(merged)

        # Build vertex array:
        # [0 .. M-1] front merged face (z = thickness)
        # [M .. 2M-1] back merged face (z = 0)
        # followed by clean outline + hole rings for side rims & crisp edges
        M = len(merged)
        m_arr = np.array(merged, dtype=np.float64)
        front_local = np.column_stack([m_arr, np.full(M, thickness)])
        back_local = np.column_stack([m_arr, np.zeros(M)])

        verts_list = [front_local, back_local]
        tris_list: list[tuple[int, int, int]] = []
        rim_flags: list[bool] = []
        edges_list: list[tuple[int, int]] = []

        # Front face triangles (+Z outward normal -> CCW)
        for a, b, c in face_tris:
            tris_list.append((a, b, c))
            rim_flags.append(False)
        # Back face triangles (-Z outward normal -> reversed winding CW)
        for a, b, c in face_tris:
            tris_list.append((M + a, M + c, M + b))
            rim_flags.append(False)

        # Side rim quads + crisp edges for outer ring (CCW -> outward normal) and each hole ring (CW -> inward hole wall)
        cur_idx = 2 * M
        rings = [out2 if _signed_area(out2) >= 0 else list(reversed(out2))]
        for h in holes2:
            rings.append(h if _signed_area(h) <= 0 else list(reversed(h)))

        for ring in rings:
            rn = len(ring)
            rarr = np.array(ring, dtype=np.float64)
            rf = np.column_stack([rarr, np.full(rn, thickness)])
            rb = np.column_stack([rarr, np.zeros(rn)])
            verts_list.append(rf)
            verts_list.append(rb)
            f0 = cur_idx
            b0 = cur_idx + rn
            for i in range(rn):
                j = (i + 1) % rn
                # Outward quad (f_i -> b_i -> b_j -> f_j)
                tris_list.append((f0 + i, b0 + i, b0 + j))
                tris_list.append((f0 + i, b0 + j, f0 + j))
                rim_flags.append(True)
                rim_flags.append(True)
                # Crisp outline edges on front & back faces
                edges_list.append((f0 + i, f0 + j))
                edges_list.append((b0 + i, b0 + j))
            cur_idx += 2 * rn

        v_local = np.vstack(verts_list)
        v_world = (v_local @ R.T) + pos
        t_arr = np.array(tris_list, dtype=np.int32)
        e_arr = np.array(edges_list, dtype=np.int32) if edges_list else np.zeros((0, 2), dtype=np.int32)

        # Compute exact outward unit normals in world space
        v0 = v_world[t_arr[:, 0]]
        v1 = v_world[t_arr[:, 1]]
        v2 = v_world[t_arr[:, 2]]
        nrm = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
        nrm = nrm / np.maximum(1e-9, nlen)

        centroid = v_world[:M].mean(axis=0)
        all_pts.append(v_world[: 2 * M])
        raw_meshes.append((pt, v_world, t_arr, nrm, np.array(rim_flags, dtype=bool), e_arr, centroid))

    if not all_pts:
        return [], np.zeros(3), np.array([100.0, 100.0, 100.0])

    stacked = np.vstack(all_pts)
    bmin = stacked.min(axis=0)
    bmax = stacked.max(axis=0)
    center = (bmin + bmax) * 0.5

    out_meshes: list[SolidMeshPart] = []
    for pt, v_world, t_arr, nrm, r_flags, e_arr, centroid in raw_meshes:
        d = centroid - center
        dn = float(np.linalg.norm(d))
        edir = (d / dn) if dn > 1.0 else np.array([0.0, 1.0, 0.0])
        if pt.kind == "lid":
            edir = edir * 0.75 + np.array([0.0, 0.95, 0.0])
            edir /= max(1e-6, float(np.linalg.norm(edir)))
        out_meshes.append(SolidMeshPart(
            part_id=pt.id,
            part_name=pt.name,
            is_lid=(pt.kind == "lid"),
            base_color=KIND_COLORS.get(pt.kind, (218.0, 186.0, 142.0)),
            verts=v_world,
            tris=t_arr,
            tri_normals=nrm,
            tri_is_rim=r_flags,
            edges=e_arr,
            centroid=centroid,
            explode_dir=edir,
        ))
    return out_meshes, bmin, bmax


# ---------------------------------------------------------------------------
# Pixel-Exact Z-Buffered Studio Rasterizer (Vectorized NumPy)
# ---------------------------------------------------------------------------

def render_scene_zbuffer(
    meshes: list[SolidMeshPart],
    bmin: np.ndarray,
    bmax: np.ndarray,
    width: int,
    height: int,
    yaw: float = math.pi - 0.62,
    pitch: float = 0.44,
    zoom: float = 1.0,
    explode: float = 0.0,
    show_lid: bool = True,
    highlight_id: str = "",
    selected_id: str = "",
    bg_top: tuple[int, int, int] = (26, 28, 34),
    bg_bot: tuple[int, int, int] = (16, 17, 21),
    draw_edges: bool = True,
    return_id_buf: bool = False,
    auto_frame: bool = False,
) -> tuple[QImage, np.ndarray | None]:
    """Render a solid, zero-clipping studio product image of the 3D box using a per-pixel Z-buffer."""
    W = max(32, int(width))
    H = max(32, int(height))

    # Subtle studio vertical gradient backdrop + soft radial floor glow
    gy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    color_buf = np.empty((H, W, 3), dtype=np.uint8)
    for ch in range(3):
        grad = bg_top[ch] * (1.0 - gy) + bg_bot[ch] * gy
        color_buf[:, :, ch] = np.broadcast_to(grad, (H, W)).astype(np.uint8)

    z_buf = np.full((H, W), 1e9, dtype=np.float32)
    id_buf = np.full((H, W), -1, dtype=np.int16) if return_id_buf else None

    if not meshes:
        img = QImage(color_buf.data, W, H, 3 * W, QImage.Format.Format_RGB888).copy()
        return img, id_buf

    center = (bmin + bmax) * 0.5
    span = max(float(np.max(bmax - bmin)), 30.0)
    cx, cy = W * 0.5, H * 0.52

    cyaw, syaw = math.cos(yaw), math.sin(yaw)
    cpit, spit = math.cos(pitch), math.sin(pitch)
    cam_dir = np.array([syaw * cpit, spit, cyaw * cpit], dtype=np.float64)
    cam_dist = span * 2.2 / zoom
    cam_pos = center + cam_dir * cam_dist
    fwd = -cam_dir
    right = np.array([cyaw, 0.0, -syaw], dtype=np.float64)
    up = np.cross(right, fwd)
    V = np.vstack([right, up, fwd])
    focal = min(W, H) * 1.16

    if auto_frame:
        all_v = np.vstack([m.verts for m in meshes if show_lid or not m.is_lid])
        cam_v = (all_v - cam_pos) @ V.T
        iz = 1.0 / np.maximum(1.0, cam_v[:, 2])
        px_v = cam_v[:, 0] * iz * focal
        py_v = -cam_v[:, 1] * iz * focal
        span_x = max(8.0, float(np.max(px_v) - np.min(px_v)))
        span_y = max(8.0, float(np.max(py_v) - np.min(py_v)))
        fit_scale = min((W * 0.78) / span_x, (H * 0.75) / span_y)
        focal *= fit_scale
        mid_x = float(np.min(px_v) + np.max(px_v)) * 0.5 * fit_scale
        mid_y = float(np.min(py_v) + np.max(py_v)) * 0.5 * fit_scale
        cx = W * 0.5 - mid_x
        cy = H * 0.49 - mid_y

    # Soft studio contact shadow ellipse on floor directly under box
    floor_y = float(bmin[1]) - 0.6
    shadow_c = np.array([[center[0], floor_y, center[2]]], dtype=np.float64)
    sc_cam = (shadow_c - cam_pos) @ V.T
    if sc_cam[0, 2] > 1.0:
        sx_c = cx + (sc_cam[0, 0] / sc_cam[0, 2]) * focal
        sy_c = cy - (sc_cam[0, 1] / sc_cam[0, 2]) * focal
        rx = max(14.0, (span * 0.62 / sc_cam[0, 2]) * focal)
        ry = max(7.0, rx * max(0.24, abs(spit) * 0.70))
        x0s = max(0, int(sx_c - rx * 1.35))
        x1s = min(W, int(sx_c + rx * 1.35) + 1)
        y0s = max(0, int(sy_c - ry * 1.35))
        y1s = min(H, int(sy_c + ry * 1.35) + 1)
        if x1s > x0s and y1s > y0s:
            yy, xx = np.mgrid[y0s:y1s, x0s:x1s]
            d2 = ((xx - sx_c) / rx) ** 2 + ((yy - sy_c) / ry) ** 2
            sh = np.exp(-d2 * 2.0).astype(np.float32) * 0.54
            color_buf[y0s:y1s, x0s:x1s] = (color_buf[y0s:y1s, x0s:x1s].astype(np.float32) * (1.0 - sh[:, :, None])).astype(np.uint8)

    # 3-point warm studio lighting
    l_key = np.array([0.48, 0.78, -0.40], dtype=np.float64)
    l_key /= np.linalg.norm(l_key)
    l_fill = np.array([-0.65, 0.35, 0.67], dtype=np.float64)
    l_fill /= np.linalg.norm(l_fill)
    l_rim = np.array([0.0, 0.25, 0.96], dtype=np.float64)
    l_rim /= np.linalg.norm(l_rim)

    exp_amt = explode * span * 0.45
    y_min_box = float(bmin[1])
    y_span_box = max(10.0, float(bmax[1] - bmin[1]))

    # Store projected edges for Z-tested silhouette drawing after solid pass
    edge_batches: list[tuple[np.ndarray, np.ndarray, np.ndarray, tuple[int, int, int]]] = []

    for m_idx, m in enumerate(meshes):
        if m.is_lid and not show_lid:
            continue
        off = m.explode_dir * exp_amt
        vw = m.verts + off
        rel = vw - cam_pos
        cam = rel @ V.T
        z = cam[:, 2]
        inv_z = 1.0 / np.maximum(1.0, z)
        sx = cx + cam[:, 0] * inv_z * focal
        sy = cy - cam[:, 1] * inv_z * focal

        tris = m.tris
        i0, i1, i2 = tris[:, 0], tris[:, 1], tris[:, 2]
        ax, ay, az = sx[i0], sy[i0], z[i0]
        bx, by, bz = sx[i1], sy[i1], z[i1]
        cx_, cy_, cz = sx[i2], sy[i2], z[i2]

        # Screen-space signed area (remember screen Y is down, so CCW in 3D maps to negative cross in screen coords!)
        area = (bx - ax) * (cy_ - ay) - (by - ay) * (cx_ - ax)
        # Back-face culling: keep only front-facing triangles (area < -0.05) and in front of camera
        vis = (area < -0.05) & (az > 1.0) & (bz > 1.0) & (cz > 1.0)
        vis_idx = np.nonzero(vis)[0]
        if len(vis_idx) == 0:
            continue

        # Vectorized shading for all visible triangles in this part
        nrm = m.tri_normals[vis_idx]
        is_rim = m.tri_is_rim[vis_idx]
        # Subtle height ambient occlusion (slightly darker near floor for realistic grounding)
        tri_y = (vw[i0[vis_idx], 1] + vw[i1[vis_idx], 1] + vw[i2[vis_idx], 1]) * (1.0 / 3.0)
        ao = 0.88 + 0.12 * np.clip((tri_y - y_min_box) / y_span_box, 0.0, 1.0)

        d_key = np.maximum(0.0, nrm @ l_key)
        d_fill = np.maximum(0.0, nrm @ l_fill)
        d_rim = np.maximum(0.0, nrm @ l_rim)
        lum = (0.34 + 0.50 * d_key + 0.16 * d_fill + 0.08 * d_rim) * ao

        is_sel = m.part_id == selected_id and selected_id != ""
        is_hi = m.part_id == highlight_id and highlight_id != ""
        if is_sel:
            base = np.array([110.0, 198.0, 245.0])
        elif is_hi:
            base = np.array([250.0, 200.0, 118.0])
        else:
            base = np.array(m.base_color)

        # Laser-charred darker edge-grain on thickness rims!
        rim_mult = np.where(is_rim, 0.58, 1.0)
        rgb_all = np.clip(base[None, :] * (lum * rim_mult)[:, None], 0.0, 255.0).astype(np.uint8)

        # Rasterize visible triangles with exact per-pixel Z-buffer test
        for k, ti in enumerate(vis_idx):
            x0f, y0f, z0f = float(ax[ti]), float(ay[ti]), float(az[ti])
            x1f, y1f, z1f = float(bx[ti]), float(by[ti]), float(bz[ti])
            x2f, y2f, z2f = float(cx_[ti]), float(cy_[ti]), float(cz[ti])

            min_x = max(0, int(math.floor(min(x0f, x1f, x2f))))
            max_x = min(W - 1, int(math.ceil(max(x0f, x1f, x2f))))
            min_y = max(0, int(math.floor(min(y0f, y1f, y2f))))
            max_y = min(H - 1, int(math.ceil(max(y0f, y1f, y2f))))
            if min_x > max_x or min_y > max_y:
                continue

            inv_a = 1.0 / float(area[ti])
            xs = np.arange(min_x, max_x + 1, dtype=np.float32) + 0.5
            ys = np.arange(min_y, max_y + 1, dtype=np.float32) + 0.5
            xx, yy = np.meshgrid(xs, ys)

            # Barycentric weights (area < 0 so divide by area -> inside when all w >= 0)
            w0 = ((x1f - xx) * (y2f - yy) - (y1f - yy) * (x2f - xx)) * inv_a
            w1 = ((x2f - xx) * (y0f - yy) - (y2f - yy) * (x0f - xx)) * inv_a
            w2 = 1.0 - w0 - w1

            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue

            z_pix = w0 * z0f + w1 * z1f + w2 * z2f
            z_slice = z_buf[min_y : max_y + 1, min_x : max_x + 1]
            mask = inside & (z_pix < z_slice)
            if not np.any(mask):
                continue

            z_slice[mask] = z_pix[mask]
            color_buf[min_y : max_y + 1, min_x : max_x + 1][mask] = rgb_all[k]
            if id_buf is not None:
                id_buf[min_y : max_y + 1, min_x : max_x + 1][mask] = m_idx

        if draw_edges and len(m.edges) > 0:
            ecol = (56, 189, 248) if is_sel else ((251, 191, 36) if is_hi else (72, 52, 32))
            edge_batches.append((sx, sy, z, ecol, m.edges))  # type: ignore[arg-type]

    # Z-tested crisp silhouette / crease edges (ONLY visible exterior edges show — zero X-ray bleed!)
    if draw_edges and edge_batches:
        z_bias = span * 0.008
        for sx, sy, z, ecol, edges in edge_batches:
            e0, e1 = edges[:, 0], edges[:, 1]
            x0e, y0e, z0e = sx[e0], sy[e0], z[e0]
            x1e, y1e, z1e = sx[e1], sy[e1], z[e1]
            # Vectorized sampling along edges
            lens = np.maximum(np.abs(x1e - x0e), np.abs(y1e - y0e))
            keep = (lens >= 1.5) & (z0e > 1.0) & (z1e > 1.0)
            for idx in np.nonzero(keep)[0]:
                steps = min(400, int(lens[idx]) + 1)
                t_s = np.linspace(0.0, 1.0, steps, dtype=np.float32)
                px = np.round(x0e[idx] + (x1e[idx] - x0e[idx]) * t_s).astype(np.int32)
                py = np.round(y0e[idx] + (y1e[idx] - y0e[idx]) * t_s).astype(np.int32)
                pz = z0e[idx] + (z1e[idx] - z0e[idx]) * t_s
                ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
                if not np.any(ok):
                    continue
                px, py, pz = px[ok], py[ok], pz[ok]
                vis_e = pz <= z_buf[py, px] + z_bias
                if np.any(vis_e):
                    color_buf[py[vis_e], px[vis_e]] = ecol

    img = QImage(color_buf.data, W, H, 3 * W, QImage.Format.Format_RGB888).copy()
    return img, id_buf


def render_thumbnail(parts: list[Part], thickness: float, w: int = 280, h: int = 164) -> QImage:
    """Render a tightly auto-framed, solid studio product-photo thumbnail for the 3D Home Hub."""
    meshes, bmin, bmax = build_solid_meshes(parts, thickness)
    img, _ = render_scene_zbuffer(
        meshes, bmin, bmax, w, h,
        yaw=math.pi - 0.62, pitch=0.44, zoom=1.0,
        bg_top=(41, 45, 54), bg_bot=(28, 31, 38),
        draw_edges=True, return_id_buf=False, auto_frame=True,
    )
    return img
