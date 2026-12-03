"""poolwide step 3: mesh-repair methods for open MetaFood3D scans, and the control experiment that calibrates them.

All methods share one signature  f(V, F, up=2) -> (V2, F2, info)  with V in metres (float64), F int (n,3).
`info` always has: method, closed (every edge in exactly two faces), volume_ml (|divergence volume| of the OUTPUT when it is
closed, else None), added_ml (volume the method added relative to the welded input: only defined for the cap methods and
measured with the origin on the lowest plane so that an open mesh has a meaningful divergence volume), seconds.

Methods
  weld_fill    1 um weld + trimesh fill_holes                       (what synth.assets / the index step do today)
  fan_cap      weld + one centroid fan per boundary loop group      (keeps every original face; texture-friendly)
  meshfix      weld + pymeshfix (MeshFix: remove non-manifold, fill holes)
  voxel_table  voxelise surface, close with a 'table' layer under the lowest point, flood-fill the exterior, marching cubes
  winding      generalised winding number (solid angles) on a grid, level 0.5, marching cubes
  ftetwild     pytetwild (fTetWild, MPL-2.0): tetrahedralise, boundary of the tets; winding-number inside test of the input
Also `hull_ml` (convex hull volume, an upper bound, not a repair).
"""
from __future__ import annotations

import time

import numpy as np

UM = 1e-6


# ---------------------------------------------------------------- basics
def weld(V: np.ndarray, F: np.ndarray, tol: float = UM) -> tuple[np.ndarray, np.ndarray]:
    """Merge vertices that coincide on a `tol` grid (OBJ duplicates every UV-seam vertex), drop degenerate and duplicate faces,
    drop unreferenced vertices."""
    V = np.asarray(V, float)
    q = np.round(V / tol).astype(np.int64)
    _, first, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    W = V[first]
    G = inv[np.asarray(F)]
    G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]
    key = np.sort(G, axis=1)
    _, ui = np.unique(key, axis=0, return_index=True)
    G = G[np.sort(ui)]
    used = np.unique(G)
    remap = -np.ones(len(W), np.int64)
    remap[used] = np.arange(len(used))
    return W[used], remap[G]


def edge_stats(F: np.ndarray) -> dict:
    """Edge multiplicity and orientation: n_boundary (1 face), n_nonmanifold (>2), n_inconsistent (an undirected edge whose two
    faces traverse it in the same direction)."""
    F = np.asarray(F)
    d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    u = np.sort(d, axis=1)
    _, inv, cnt = np.unique(u, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    fwd = (d[:, 0] < d[:, 1])
    nf = np.bincount(inv, weights=fwd, minlength=len(cnt))
    two = cnt == 2
    incons = int((two & ((nf == 0) | (nf == 2))).sum())
    return {"n_edges": int(len(cnt)), "n_boundary": int((cnt == 1).sum()), "n_nonmanifold": int((cnt > 2).sum()),
            "n_inconsistent": incons, "closed": bool((cnt == 2).all() and incons == 0)}


def divergence_volume(V: np.ndarray, F: np.ndarray, origin: np.ndarray | None = None) -> float:
    """Signed volume (m^3) by the divergence theorem about `origin` (exact for a closed consistently oriented mesh; for an open one it
    depends on the origin: use the centre of the lowest plane to make a bottom hole contribute ~0)."""
    V = np.asarray(V, float)
    o = np.zeros(3) if origin is None else np.asarray(origin, float)
    t = V[F] - o
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)


def abs_volume_ml(V, F) -> float:
    return abs(divergence_volume(V, F)) * 1e6


def bottom_origin(V: np.ndarray, up: int = 2) -> np.ndarray:
    o = V.mean(0)
    o[up] = V[:, up].min()
    return o


def components(F: np.ndarray, n: int) -> np.ndarray:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]]])
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    return connected_components(g, directed=False)[1]


def largest_component(V, F):
    lab = components(F, len(V))
    if lab.max() == 0:
        return V, F
    keep = np.bincount(lab[F[:, 0]]).argmax()
    G = F[lab[F[:, 0]] == keep]
    used = np.unique(G)
    rm = -np.ones(len(V), np.int64)
    rm[used] = np.arange(len(used))
    return V[used], rm[G]


def decimate(V, F, max_faces: int):
    if len(F) <= max_faces:
        return V, F
    import fast_simplification
    V2, F2 = fast_simplification.simplify(np.asarray(V, np.float64), np.asarray(F, np.int32), target_reduction=1 - max_faces / len(F))
    return weld(V2, F2)


def hull_ml(V) -> float:
    from scipy.spatial import ConvexHull
    return float(ConvexHull(V).volume) * 1e6


def boundary_directed_edges(F: np.ndarray) -> np.ndarray:
    """Directed edges (a, b) of faces whose reverse (b, a) is in no face."""
    d = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = d[:, 0].astype(np.int64) * (int(F.max()) + 1) + d[:, 1]
    rev = d[:, 1].astype(np.int64) * (int(F.max()) + 1) + d[:, 0]
    return d[~np.isin(key, rev)]


# ---------------------------------------------------------------- methods
def _info(method, V, F, t0, **kw) -> dict:
    st = edge_stats(F) if len(F) else {"closed": False}
    vol = abs_volume_ml(V, F) if st.get("closed") else None
    return {"method": method, "closed": bool(st.get("closed")), "volume_ml": vol, "edge_stats": st, "seconds": time.time() - t0, **kw}


def weld_fill(V, F, up=2):
    import trimesh
    t0 = time.time()
    V, F = weld(V, F)
    m = trimesh.Trimesh(V, F, process=False)
    nb0 = edge_stats(F)["n_boundary"]
    trimesh.repair.fill_holes(m)
    trimesh.repair.fix_normals(m)
    out = _info("weld_fill", m.vertices, m.faces, t0, boundary_edges_before=nb0)
    if out["closed"]:
        out["added_ml"] = out["volume_ml"] - abs(divergence_volume(V, F, bottom_origin(V, up))) * 1e6
    return np.asarray(m.vertices), np.asarray(m.faces), out


def fan_cap(V, F, up=2):
    """One centroid vertex per connected group of boundary edges; a triangle (b, a, c) for each directed boundary edge (a, b) so the
    cap is consistently oriented with the surface. Original faces are untouched."""
    t0 = time.time()
    V, F = weld(V, F)
    be = boundary_directed_edges(F)
    if len(be) == 0:
        return V, F, _info("fan_cap", V, F, t0, n_loops=0, added_ml=0.0)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = len(V)
    g = coo_matrix((np.ones(len(be)), (be[:, 0], be[:, 1])), shape=(n, n))
    _, lab = connected_components(g, directed=False)
    grp = lab[be[:, 0]]
    ug, gi = np.unique(grp, return_inverse=True)
    cent = np.stack([np.bincount(gi, weights=V[be[:, 0], k]) / np.bincount(gi) for k in range(3)], 1)
    cidx = n + gi
    cap = np.stack([be[:, 1], be[:, 0], cidx], 1)
    V2 = np.vstack([V, cent])
    F2 = np.vstack([F, cap])
    o = bottom_origin(V, up)
    added = (divergence_volume(V2, F2, o) - divergence_volume(V, F, o)) * 1e6
    return V2, F2, _info("fan_cap", V2, F2, t0, n_loops=int(len(ug)), n_boundary_edges=int(len(be)),
                         added_ml=abs(added) if np.isfinite(added) else None)


def meshfix(V, F, up=2):
    import pymeshfix
    t0 = time.time()
    V, F = weld(V, F)
    mf = pymeshfix.MeshFix(np.asarray(V, np.float64), np.asarray(F, np.int32))
    mf.repair()
    if hasattr(mf, "points"):
        V2, F2 = np.asarray(mf.points, float), np.asarray(mf.faces, np.int64)
    else:                                                       # pymeshfix < 0.18
        V2, F2 = np.asarray(mf.v, float), np.asarray(mf.f, np.int64)
    if F2.ndim == 1:
        F2 = F2.reshape(-1, 4)[:, 1:] if F2.size % 4 == 0 and (F2.reshape(-1, 4)[:, 0] == 3).all() else F2.reshape(-1, 3)
    return V2, F2, _info("meshfix", V2, F2, t0, faces_in=int(len(F)))


def _voxel_surface(V, F, pitch):
    """Boolean surface occupancy: points sampled densely on every triangle (spacing < pitch/2), binned to the grid."""
    lo = V.min(0) - 3 * pitch
    hi = V.max(0) + 3 * pitch
    shape = np.ceil((hi - lo) / pitch).astype(int) + 1
    t = V[F]
    ea = np.linalg.norm(t[:, 1] - t[:, 0], axis=1)
    eb = np.linalg.norm(t[:, 2] - t[:, 0], axis=1)
    ec = np.linalg.norm(t[:, 2] - t[:, 1], axis=1)
    k = np.maximum(1, np.ceil(np.maximum(np.maximum(ea, eb), ec) / (pitch * 0.5))).astype(int)
    occ = np.zeros(shape, bool)
    for kk in np.unique(k):
        sel = t[k == kk]
        if kk == 1:
            pts = sel.mean(1)
            pts = np.vstack([pts, sel[:, 0], sel[:, 1], sel[:, 2]])
        else:
            u, v = np.meshgrid(np.arange(kk + 1), np.arange(kk + 1), indexing="ij")
            m = (u + v) <= kk
            u, v = u[m] / kk, v[m] / kk
            w = 1 - u - v
            pts = (sel[:, None, 0] * w[None, :, None] + sel[:, None, 1] * u[None, :, None] + sel[:, None, 2] * v[None, :, None]).reshape(-1, 3)
        ijk = np.floor((pts - lo) / pitch).astype(int)
        occ[ijk[:, 0], ijk[:, 1], ijk[:, 2]] = True
    return occ, lo


def voxel_table(V, F, up=2, pitch=0.0015):
    """Treat the scan as resting on a table: a one-voxel slab under the lowest point blocks the exterior flood fill, so a hole in the
    underside is closed by the slab; air connected to the outside above the slab stays outside (concave undersides stay concave)."""
    from scipy import ndimage
    from skimage import measure
    t0 = time.time()
    V, F = weld(V, F)
    P = np.roll(V, -(up + 1) % 3, axis=1) if up != 2 else V        # move the up axis to the last axis
    occ, lo = _voxel_surface(P, F, pitch)
    # slab: full layer at the lowest occupied z, extended by one voxel in x/y so it also reaches the rim
    zs = np.where(occ.any((0, 1)))[0]
    z0 = zs.min()
    slab = occ.copy()
    foot = ndimage.binary_dilation(occ.any(2), iterations=2)
    slab[:, :, z0] |= foot
    outside = ~slab
    lab, _ = ndimage.label(outside)
    ext = lab == lab[0, 0, -1]
    solid = ~ext
    solid[:, :, :z0] = False
    solid[:, :, z0] &= occ.any(2)
    # surface voxels straddle the true surface: count the strict interior fully and the surface layer by half
    interior = solid & ~occ
    vol = (interior.sum() + 0.5 * (solid & occ).sum()) * pitch ** 3 * 1e6
    verts = faces = None
    try:
        field = ndimage.gaussian_filter(np.pad(solid, 2).astype(np.float32), 1.0)
        vv, ff, _, _ = measure.marching_cubes(field, 0.5, spacing=(pitch,) * 3)
        verts = vv + lo - 2 * pitch
        faces = ff
        verts = np.roll(verts, (up + 1) % 3, axis=1) if up != 2 else verts
    except Exception:
        pass
    mc_vol = abs_volume_ml(verts, faces) if verts is not None and len(faces) else None
    info = {"method": "voxel_table", "closed": verts is not None, "volume_ml": float(vol), "mc_volume_ml": mc_vol,
            "voxel_count_ml": float(vol), "pitch_m": pitch, "seconds": time.time() - t0}
    return verts, faces, info


def winding_numbers(V, F, Q, chunk=2000):
    """Generalised winding number of the (possibly open) triangle soup at query points Q (Van Oosterom-Strackee solid angles)."""
    try:
        return _winding_numba(np.ascontiguousarray(V, np.float64), np.ascontiguousarray(F, np.int64), np.ascontiguousarray(Q, np.float64))
    except Exception:
        pass
    T = V[F]
    out = np.zeros(len(Q))
    for s in range(0, len(Q), chunk):
        q = Q[s:s + chunk, None, :]
        a, b, c = T[None, :, 0] - q, T[None, :, 1] - q, T[None, :, 2] - q
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        num = np.einsum("qfk,qfk->qf", a, np.cross(b, c))
        den = la * lb * lc + np.einsum("qfk,qfk->qf", a, b) * lc + np.einsum("qfk,qfk->qf", b, c) * la + np.einsum("qfk,qfk->qf", c, a) * lb
        out[s:s + chunk] = np.arctan2(num, den).sum(1) * 2 / (4 * np.pi)
    return out


def _winding_numba(V, F, Q):
    import numba as nb

    @nb.njit(parallel=True, fastmath=True, cache=False)
    def run(V, F, Q):
        out = np.zeros(len(Q))
        for i in nb.prange(len(Q)):
            s = 0.0
            for f in range(len(F)):
                ax, ay, az = V[F[f, 0], 0] - Q[i, 0], V[F[f, 0], 1] - Q[i, 1], V[F[f, 0], 2] - Q[i, 2]
                bx, by, bz = V[F[f, 1], 0] - Q[i, 0], V[F[f, 1], 1] - Q[i, 1], V[F[f, 1], 2] - Q[i, 2]
                cx, cy, cz = V[F[f, 2], 0] - Q[i, 0], V[F[f, 2], 1] - Q[i, 1], V[F[f, 2], 2] - Q[i, 2]
                la = np.sqrt(ax * ax + ay * ay + az * az)
                lb = np.sqrt(bx * bx + by * by + bz * bz)
                lc = np.sqrt(cx * cx + cy * cy + cz * cz)
                num = ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
                den = la * lb * lc + (ax * bx + ay * by + az * bz) * lc + (bx * cx + by * cy + bz * cz) * la + (cx * ax + cy * ay + cz * az) * lb
                s += np.arctan2(num, den)
            out[i] = s * 2.0 / (4.0 * np.pi)
        return out
    return run(V, F, Q)


def winding(V, F, up=2, n_grid=56, max_faces=4000, level=0.5):
    from skimage import measure
    t0 = time.time()
    V, F = weld(V, F)
    Vd, Fd = decimate(V, F, max_faces)
    lo, hi = Vd.min(0), Vd.max(0)
    pitch = float((hi - lo).max() / n_grid)
    lo = lo - 2 * pitch
    shape = np.ceil((hi + 2 * pitch - lo) / pitch).astype(int) + 1
    ax = [lo[k] + pitch * (np.arange(shape[k]) + 0.5) for k in range(3)]
    Q = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    w = winding_numbers(Vd, Fd, Q).reshape(shape)
    # the sign of w depends on the orientation of the input: use |w| of the majority sign
    if (w > 0.5).sum() < (w < -0.5).sum():
        w = -w
    inside = w > level
    vol = inside.sum() * pitch ** 3 * 1e6
    verts = faces = None
    mc = None
    try:
        vv, ff, _, _ = measure.marching_cubes(np.pad(w, 1, constant_values=0).astype(np.float32), level, spacing=(pitch,) * 3)
        verts, faces = vv + lo - pitch + pitch * 0.5, ff
        mc = abs_volume_ml(verts, faces)
    except Exception:
        pass
    info = {"method": "winding", "closed": verts is not None, "volume_ml": mc if mc is not None else float(vol), "voxel_count_ml": float(vol),
            "pitch_m": pitch, "seconds": time.time() - t0}
    return verts, faces, info


def ftetwild(V, F, up=2, max_faces=20000, epsilon=1e-3, edge_length_fac=0.05, coarsen=True, optimize=False):
    """fTetWild via pytetwild: output volume = sum of tet volumes (the tets kept are those whose winding number w.r.t. the input
    is > 0.5), output surface = faces that belong to exactly one tet."""
    import pytetwild
    t0 = time.time()
    V, F = weld(V, F)
    V, F = decimate(V, F, max_faces)
    P, T = pytetwild.tetrahedralize(np.ascontiguousarray(V, np.float64), np.ascontiguousarray(F, np.int32), edge_length_fac=edge_length_fac,
                                    epsilon=epsilon, coarsen=coarsen, optimize=optimize, quiet=True)
    a, b, c, d = (P[T[:, i]] for i in range(4))
    vol = float(np.abs(np.einsum("ij,ij->i", a - d, np.cross(b - d, c - d))).sum() / 6) * 1e6
    fc = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
    key = np.sort(fc, axis=1)
    u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    surf = fc[cnt[inv] == 1]
    used = np.unique(surf)
    rm = -np.ones(len(P), np.int64)
    rm[used] = np.arange(len(used))
    V2, F2 = P[used], rm[surf]
    # orient outward: flip faces whose normal points to the centroid of their tet is costly; fix with signed volume sign
    from trimesh import Trimesh, repair
    m = Trimesh(V2, F2, process=False)
    repair.fix_normals(m)
    st = edge_stats(m.faces)
    info = {"method": "ftetwild", "closed": st["closed"], "volume_ml": vol, "surface_volume_ml": abs_volume_ml(m.vertices, m.faces) if st["closed"] else None,
            "n_tets": int(len(T)), "edge_stats": st, "seconds": time.time() - t0}
    return np.asarray(m.vertices), np.asarray(m.faces), info


METHODS = {"weld_fill": weld_fill, "fan_cap": fan_cap, "meshfix": meshfix, "voxel_table": voxel_table, "winding": winding, "ftetwild": ftetwild}


# ---------------------------------------------------------------- controls (synthetic holes on watertight meshes)
def punch_bottom(V, F, h: float, up: int = 2):
    """Remove faces whose centroid lies in the lowest fraction h of the height: the open-underside scan."""
    z = V[:, up]
    c = V[F][:, :, up].mean(1)
    thr = z.min() + h * (z.max() - z.min())
    return _keep(V, F, c >= thr)


def punch_patches(V, F, k: int, radius_frac: float, rng: np.random.Generator):
    """Remove faces within radius_frac * bbox-diagonal of k random surface points (random missing patches)."""
    cen = V[F].mean(1)
    diag = np.linalg.norm(V.max(0) - V.min(0))
    keep = np.ones(len(F), bool)
    for i in rng.choice(len(F), size=k, replace=False):
        keep &= np.linalg.norm(cen - cen[i], axis=1) > radius_frac * diag
    return _keep(V, F, keep)


def _keep(V, F, mask):
    G = F[mask]
    used = np.unique(G)
    rm = -np.ones(len(V), np.int64)
    rm[used] = np.arange(len(used))
    return V[used], rm[G]


def true_volume_ml(V, F) -> float:
    return abs_volume_ml(*weld(V, F))
