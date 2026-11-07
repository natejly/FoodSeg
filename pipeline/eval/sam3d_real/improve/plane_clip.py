"""Idea 4: support-plane re-estimation, rest contact, clipping below the plane (closed by voxel fill) + penetration/gap stats.
    python plane_clip.py [base|more] [out_name]
Plane G = item.n/d (global table plane). Plane L = per-frame RANSAC plane on a depth ring (8..45 px) around the item mask.
Volumes: voxel-fill the placed full-size mesh once (world frame), then for any scale s / plane / rest shift the volume is
V * fraction of voxels with height >= 0 (the voxel fill is the cap). Scaling pivots: no-rest -> about the vertex mean (as the
baseline); rest -> about (xy mean, plane contact) so contact is preserved.
Variants <mode>/<raw|ext>/<v>:  base (=baseline), clipG/clipL (no rest, clip at plane), restG/restL (lowest 1% of mesh moved onto plane
before extent matching [ext: hM = top height above plane] and before clipping).
"""
import json, sys
import numpy as np
from scipy import ndimage as ndi
from common import evaluate, MODES, root


def local_plane(f, nG, dG, iters=400, thr=0.003, seed=0):
    """RANSAC plane on the depth ring around the mask. Returns (n, d, n_inliers, n_ring) or None. Oriented with n.nG > 0."""
    m = f.mask
    ring = ndi.binary_dilation(m, iterations=45) & ~ndi.binary_dilation(m, iterations=8)
    v, u = np.nonzero(ring & np.isfinite(f.depth) & (f.depth > 0))
    if len(v) < 200:
        return None
    z = f.depth[v, u].astype(float); K = f.K
    X = np.stack([(u + .5 - K[0, 2]) / K[0, 0] * z, (v + .5 - K[1, 2]) / K[1, 1] * z, z], 1) @ f.T_cw[:3, :3].T + f.T_cw[:3, 3]
    X = X[np.abs(X @ nG + dG) < 0.03]                    # near the table: drop other items / background
    if len(X) < 200:
        return None
    rng = np.random.default_rng(seed); best = (None, 0)
    for _ in range(iters):
        p = X[rng.choice(len(X), 3, replace=False)]
        nn = np.cross(p[1] - p[0], p[2] - p[0]); l = np.linalg.norm(nn)
        if l < 1e-9:
            continue
        nn /= l; inl = np.abs((X - p[0]) @ nn) < thr
        if inl.sum() > best[1]:
            best = (inl, inl.sum())
    inl = best[0]
    c = X[inl].mean(0); nn = np.linalg.svd(X[inl] - c, full_matrices=False)[2][2]
    if nn @ nG < 0:
        nn = -nn
    return nn, float(-c @ nn), int(inl.sum()), len(X)


def frame_row(f, item, mode, pl_cache):
    s = f.sam(mode)
    if s is None:
        return None
    import trimesh
    P, nG, dG = item.P, item.n, item.d
    m = s.mesh; V0 = np.asarray(m.vertices, float); F0 = np.asarray(m.faces)
    Q = trimesh.sample.sample_surface(m, 6000, seed=0)[0]
    conv = f.best_conv(s, Q, P)
    Qw = f.sam_to_world(Q, s, conv); Vw = f.sam_to_world(V0, s, conv)
    if mode == "mono":
        sh = np.median(P, 0) - np.median(Qw, 0); Qw = Qw + sh; Vw = Vw + sh
    mw = trimesh.Trimesh(Vw, F0, process=False)
    vox = mw.voxelized(float(mw.extents.max()) / 160).fill()
    C = vox.points
    Vfull = s.local_vol * 1e6
    u2 = np.cross(nG, [1, 0, 0] if abs(nG[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(nG, u2)
    xy = np.stack([P @ u2, P @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    LM = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ax))
    out = {}; diag = dict(frame=f.id, mode=mode, vox_ml=vox.volume * 1e6 / (s.scale ** 3) * s.scale ** 3, mesh_ml=s.scale ** 3 * Vfull)
    planes = {"G": (nG, dG)}
    if f.id not in pl_cache:
        pl_cache[f.id] = local_plane(f, nG, dG)
    lp = pl_cache[f.id]
    if lp is not None:
        planes["L"] = (lp[0], lp[1])
        c = np.median(P, 0); cg = c - (c @ nG + dG) * nG
        diag.update(tilt_deg=float(np.degrees(np.arccos(np.clip(lp[0] @ nG, -1, 1)))), offset_mm=float((cg @ lp[0] + lp[1]) * 1e3),
                    ring_inlier_frac=lp[2] / lp[3])
    for pn, (n, d) in planes.items():
        h = Qw @ n + d; hv = C @ n + d; zm = float(Vw.mean(0) @ n + d)
        hP = float(np.percentile(P @ n + d, 99))
        p1, hmin, hmax = float(np.percentile(Vw @ n + d, 1)), float((Vw @ n + d).min()), float((Vw @ n + d).max())
        n_all = len(hv)
        def sc(hM):
            return float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0
        if pn == "G":
            s_base = sc(float(np.ptp(h)))
            diag.update(h_ratio_base=hP / float(np.ptp(h)), s_ext_base=s_base)
        # no rest: pivot = vertex mean height
        for kind, sv in (("raw", 1.0), ("ext", s_base if pn == "G" else sc(float(np.ptp(h))))):
            z = zm + sv * (hv - zm)
            out[f"{kind}/clip{pn}"] = (sv * s.scale) ** 3 * Vfull * float((z >= 0).sum()) / n_all
        # rest: lowest 1% onto plane, then scale about contact
        sh0 = -p1
        for kind in ("raw", "ext"):
            sv = 1.0 if kind == "raw" else sc(hmax - p1)
            z = sv * (hv + sh0)
            out[f"{kind}/rest{pn}"] = (sv * s.scale) ** 3 * Vfull * float((z >= 0).sum()) / n_all
            if kind == "ext":
                diag[f"h_ratio_rest{pn}"] = hP / (hmax - p1); diag[f"s_ext_rest{pn}"] = sv
        # penetration / gap (unscaled mesh as placed, pm raw geometry)
        diag.update({f"pen_vol_frac{pn}": float((hv < 0).sum()) / n_all, f"min_h_mm{pn}": hmin * 1e3, f"p1_h_mm{pn}": p1 * 1e3,
                     f"pen_depth_mm{pn}": max(0.0, -hmin) * 1e3, f"gap_mm{pn}": max(0.0, p1) * 1e3, f"top_mm{pn}": hmax * 1e3,
                     f"lidar_h_mm{pn}": hP * 1e3})
    out["raw/base"] = s.scale ** 3 * Vfull
    out["ext/base"] = (s_base * s.scale) ** 3 * Vfull
    return out, diag


DIAG = []


def method(item):
    res, cache = {}, {}
    for mode in MODES:
        for f in item.frames:
            r = frame_row(f, item, mode, cache)
            if r is None:
                continue
            o, dg = r
            for k, v in o.items():
                kind, var = k.split("/")
                res.setdefault(f"{mode}/{'raw' if kind == 'raw' else 'extent_matched'}/{var}", {})[f.id] = v
            DIAG.append(dict(item=item.key, **dg))
            print(f"  {item.key} f{f.id} {mode}: " + " ".join(f"{k}={v:.1f}" for k, v in o.items()), flush=True)
    return res


if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "base"
    name = sys.argv[2] if len(sys.argv) > 2 else f"plane_clip_{ds}"
    r = evaluate(method, name, dataset=ds)
    out = root() / "results" / "sam3d_real_improve" / name
    json.dump(DIAG, open(out / "diag.json", "w"), indent=1)
    d = [x for x in DIAG if "tilt_deg" in x]
    if d:
        g = lambda k, ds=d: np.array([x[k] for x in ds if k in x])
        print("\nlocal-vs-global plane: tilt deg med/max %.2f/%.2f, offset mm med/absmax %.2f/%.2f" % (
            np.median(g("tilt_deg")), g("tilt_deg").max(), np.median(g("offset_mm")), np.abs(g("offset_mm")).max()))
