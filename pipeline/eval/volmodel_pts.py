"""Per-item height-field features and point sets from saved run_meal outputs (JSON + lift.npz), for the learned volume model (docs/VOLUME_MODEL.md).

    python -m eval.volmodel_pts --runs DIR --label NAME --out OUTDIR [--shard i --nshards n]

DIR holds <scene>.json (run_meal result with items / plane_normal / support) and <scene>.lift.npz (xyz, lift_label; run_meal's fused cloud after the SAM lift).
Writes OUTDIR/<label>_<shard>.npz:
    keys        '<label>|<scene>|<item id>' per kept item
    feat_names, feat   float32 (n, F): cheap geometric statistics computed from the item's own fused points (no ground truth, no names)
    pts         float16 (n, N_ITEM+N_NBR+N_DISH, 8): channels x, y (plan, item-centred, mm/50), h_dish, h_table (mm/50), is_item, is_nbr, is_dish, |normal_z|
Frame: gravity-aligned (plane_normal from the run), height above the table = peak of the 1 mm histogram of the unlabelled points; height above the dish = that minus
the run's per-item dish_dz_mm.  Nothing here depends on the geometric volume estimate, the names or the ground truth.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

N_ITEM, N_NBR, N_DISH = 512, 256, 256
CTX_MM = 25.0
GRID_MM = 2.0
SC = 50.0                                                          # mm -> network units


def _frame(xyz, lab, n_up_in):
    n_up = np.asarray(n_up_in, float)
    n_up /= max(np.linalg.norm(n_up), 1e-9)
    food = (lab > 0) & (lab < 252)
    if food.any() and (xyz[food] @ n_up).mean() < np.percentile(xyz @ n_up, 5):
        n_up = -n_up
    e1 = np.cross(n_up, [1.0, 0.0, 0.0] if abs(n_up[0]) < 0.9 else [0.0, 1.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n_up, e1)
    return n_up, e1, e2


def _table_height(h_mm, lab):
    t = h_mm[lab == 0]
    if len(t) < 50:
        t = h_mm[lab >= 252]
    if len(t) < 50:
        return float(np.percentile(h_mm, 5))
    lo, hi = np.percentile(t, [2, 60])
    t = t[(t >= lo) & (t <= hi)]
    c, e = np.histogram(t, bins=np.arange(t.min(), t.max() + 1.0, 1.0)) if t.max() - t.min() > 2 else (np.array([1]), np.array([t.min(), t.min() + 1]))
    k = int(np.argmax(c))
    return float(0.5 * (e[k] + e[k + 1]))


def _knn_normals(p, k=12, cap=1500, rng=None):
    """|normal_z| and plane-fit residual std (mm) from kNN PCA on (at most `cap`) points; p in mm, (n, 3)."""
    from scipy.spatial import cKDTree
    n = len(p)
    idx = np.arange(n) if n <= cap else rng.choice(n, cap, replace=False)
    tree = cKDTree(p)
    _, nn = tree.query(p[idx], k=min(k, n))
    nb = p[nn] - p[nn].mean(1, keepdims=True)
    cov = np.einsum("nki,nkj->nij", nb, nb) / max(nb.shape[1] - 1, 1)
    w, v = np.linalg.eigh(cov)
    nz = np.abs(v[:, 2, 0])                                         # smallest-eigenvalue vector's z component
    res = np.sqrt(np.maximum(w[:, 0], 0.0))
    out_nz = np.full(n, np.nan)
    out_nz[idx] = nz
    if n > cap:                                                     # propagate to the rest by nearest sampled neighbour
        rest = np.setdiff1d(np.arange(n), idx)
        _, j = cKDTree(p[idx]).query(p[rest])
        out_nz[rest] = nz[j]
    return out_nz, float(np.median(res)), float(np.mean(res))


def item_features(P, nbr_P, dish_P, dz_dish, rng):
    """P, nbr_P, dish_P: points (mm) as columns [u, v, h_table]; returns (feature dict, point array (N,8))."""
    from scipy.spatial import ConvexHull, cKDTree
    f = {}
    h = P[:, 2] - dz_dish                                           # height above the dish
    f["p_n_pts"] = float(len(P))
    uv = P[:, :2]
    cell = np.floor((uv - uv.min(0)) / GRID_MM).astype(int)
    key = cell[:, 0] * 100003 + cell[:, 1]
    order = np.argsort(key)
    ks, hs = key[order], h[order]
    cut = np.r_[0, np.flatnonzero(np.diff(ks)) + 1]
    cell_max = np.maximum.reduceat(hs, cut)
    cell_min = np.minimum.reduceat(hs, cut)
    a_cell = GRID_MM ** 2 / 100.0                                   # cm2
    f["p_cells"] = float(len(cut))
    f["p_area_cm2"] = float(len(cut) * a_cell)
    f["p_hf_max_mm"] = float(cell_max.max())
    f["p_hf_mean_mm"] = float(cell_max.mean())
    f["p_hf_p50_mm"] = float(np.median(cell_max))
    f["p_hf_p90_mm"] = float(np.percentile(cell_max, 90))
    f["p_hf_std_mm"] = float(cell_max.std())
    f["p_hf_vol_ml"] = float(np.maximum(cell_max, 0.0).sum() * a_cell / 10.0)       # visible-top height-field volume (cm2 * mm / 10 = mL)
    f["p_h_min_mm"] = float(h.min())
    f["p_low_frac"] = float((h < 3.0).mean())
    f["p_cell_range_mean_mm"] = float((cell_max - cell_min).mean())
    try:
        hull2 = ConvexHull(uv)
        f["p_hull_area_cm2"] = float(hull2.volume / 100.0)
        f["p_solidity"] = f["p_area_cm2"] / max(f["p_hull_area_cm2"], 1e-6)
    except Exception:                                               # noqa: BLE001
        f["p_hull_area_cm2"], f["p_solidity"] = f["p_area_cm2"], 1.0
    try:
        base = np.c_[uv, np.full(len(uv), 0.0)]
        top = np.c_[uv, np.maximum(h, 0.0)]
        hv = ConvexHull(np.r_[top, base])
        f["p_hull_vol_ml"] = float(hv.volume / 1000.0)
        f["p_hfvol_over_hull"] = f["p_hf_vol_ml"] / max(f["p_hull_vol_ml"], 1e-6)
    except Exception:                                               # noqa: BLE001
        f["p_hull_vol_ml"], f["p_hfvol_over_hull"] = f["p_hf_vol_ml"], 1.0
    c = np.cov((uv - uv.mean(0)).T)
    w = np.sort(np.maximum(np.linalg.eigvalsh(c), 1e-9))[::-1]
    f["p_major_mm"], f["p_minor_mm"] = float(4 * np.sqrt(w[0])), float(4 * np.sqrt(w[1]))
    f["p_aspect"] = float(np.sqrt(w[1] / w[0]))
    f["p_fill"] = f["p_hf_vol_ml"] * 10.0 / max(f["p_hull_area_cm2"] * max(f["p_hf_max_mm"], 1.0), 1e-6)
    nz, res_med, res_mean = _knn_normals(P, rng=rng)
    f["p_nz_mean"] = float(np.nanmean(nz))
    f["p_noise_med_mm"], f["p_noise_mean_mm"] = res_med, res_mean
    # context: neighbours / dish within CTX_MM of the item's points (plan distance)
    tree = cKDTree(uv)
    def near(Q):
        if len(Q) == 0:
            return np.zeros(0, bool), np.zeros(0)
        d, _ = tree.query(Q[:, :2], distance_upper_bound=CTX_MM)
        return np.isfinite(d), d
    nm, nd = near(nbr_P)
    dm, dd = near(dish_P)
    f["p_nbr_pts_ctx"] = float(nm.sum())
    f["p_dish_pts_ctx"] = float(dm.sum())
    f["p_nbr_close_frac"] = float((nd[nm] < 6.0).sum() / max(len(P), 1)) if nm.any() else 0.0
    f["p_nbr_mean_dh_mm"] = float(np.mean(nbr_P[nm, 2] - dz_dish) - f["p_hf_mean_mm"]) if nm.any() else 0.0
    f["p_nbr_max_h_mm"] = float(np.max(nbr_P[nm, 2] - dz_dish)) if nm.any() else 0.0
    # perimeter contact: fraction of item boundary cells (in plan) with neighbour / dish points within 6 mm
    cu = np.unique(cell, axis=0)
    occ = set(map(tuple, cu))
    bnd = np.array([c for c in cu if any((c[0] + a, c[1] + b) not in occ for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))])
    f["p_perim_cells"] = float(len(bnd))
    if len(bnd):
        bxy = bnd * GRID_MM + uv.min(0) + GRID_MM / 2
        for nm_, Q in (("nbr", nbr_P), ("dish", dish_P)):
            if len(Q):
                d, _ = cKDTree(Q[:, :2]).query(bxy, distance_upper_bound=6.0)
                f[f"p_perim_{nm_}_frac"] = float(np.isfinite(d).mean())
            else:
                f[f"p_perim_{nm_}_frac"] = 0.0
    else:
        f["p_perim_nbr_frac"] = f["p_perim_dish_frac"] = 0.0
    # point set
    cen = uv.mean(0)
    def take(Q, n, sel=None):
        idx = np.arange(len(Q)) if sel is None else np.flatnonzero(sel)
        if len(idx) == 0:
            return None
        return Q[rng.choice(idx, n, replace=len(idx) < n)]
    out = np.zeros((N_ITEM + N_NBR + N_DISH, 8), np.float32)
    nz_all = nz
    ii = rng.choice(len(P), N_ITEM, replace=len(P) < N_ITEM)
    out[:N_ITEM, 0:2] = (uv[ii] - cen) / SC
    out[:N_ITEM, 2] = (P[ii, 2] - dz_dish) / SC
    out[:N_ITEM, 3] = P[ii, 2] / SC
    out[:N_ITEM, 4] = 1
    out[:N_ITEM, 7] = nz_all[ii]
    for off, Q, sel, fl, n in ((N_ITEM, nbr_P, nm, 5, N_NBR), (N_ITEM + N_NBR, dish_P, dm, 6, N_DISH)):
        s = take(Q, n, sel)
        if s is not None:
            out[off:off + n, 0:2] = (s[:, :2] - cen) / SC
            out[off:off + n, 2] = (s[:, 2] - dz_dish) / SC
            out[off:off + n, 3] = s[:, 2] / SC
            out[off:off + n, fl] = 1
    return f, out


def scene_items(res: dict, lift_path):
    z = np.load(lift_path)
    xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
    mp = {int(k): int(v) for k, v in (((res.get("support") or {}).get("merge") or {}).get("merged") or {}).items()}
    if mp:
        l0 = lab.copy()
        for s_, d_ in mp.items():
            lab[l0 == s_] = d_
    n_up, e1, e2 = _frame(xyz, lab, res.get("plane_normal", [0.0, 1.0, 0.0]))
    h = (xyz @ n_up) * 1e3
    z0 = _table_height(h, lab)
    P_all = np.c_[xyz @ e1 * 1e3, xyz @ e2 * 1e3, h - z0]
    ids = [int(it["id"]) for it in res.get("items", [])]
    food = (lab > 0) & (lab < 252)
    dish = lab >= 252
    by = {int(it["id"]): it for it in res.get("items", [])}
    ds = (res.get("support") or {}).get("dish_surface") or {}
    rng = np.random.default_rng(0)
    for i in ids:
        m = lab == i
        if m.sum() < 20:
            continue
        dz = float(((by[i].get("support_local") or {}).get("dish_dz_mm")) or ds.get("h_med_mm") or 0.0)
        nbr = food & ~m
        f, pts = item_features(P_all[m], P_all[nbr], P_all[dish], dz, rng)
        f["p_dz_dish_mm"] = dz
        f["p_table_z_ok"] = float((lab == 0).sum() >= 50)
        yield i, f, pts


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    files = sorted(a.runs.glob("*.json"))[a.shard::a.nshards]
    keys, feats, pts, names = [], [], [], None
    for fp in files:
        lp = fp.with_suffix(".lift.npz")
        res = json.loads(fp.read_text())
        if "error" in res or not lp.exists():
            continue
        sc = res.get("scene") or fp.stem
        try:
            for i, f, p in scene_items(res, lp):
                names = names or sorted(f)
                keys.append(f"{a.label}|{sc}|{i}")
                feats.append([f.get(k, np.nan) for k in names])
                pts.append(p.astype(np.float16))
        except Exception as e:                                       # noqa: BLE001
            print("FAIL", fp.name, repr(e)[:200], flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out / f"{a.label}_{a.shard}.npz", keys=np.array(keys), feat_names=np.array(names or []), feat=np.array(feats, np.float32), pts=np.array(pts, np.float16))
    print("wrote", a.label, a.shard, len(keys), "items from", len(files), "scenes", flush=True)


if __name__ == "__main__":
    main()
