"""Oracle references and the coverage metric of the low-ring / complete-coverage study (docs/LOW_RING.md amendment of 2026-12-03 evening, items (d) and (f)).  numpy / scipy only; GT only (never an input of
any estimator); `eval.surfbias_truth` is used read-only.

    python -m eval.lowring_oracle oracle --scan STOCK_SCAN_DIR --out DIR [--dirs 256] [--samples 8000]
    python -m eval.lowring_oracle coverage --oracle DIR/<scene>.npz --scan ARM_SCAN_DIR [--tol-mm 3] -> JSON on stdout

ORACLE (no rendering).  Frame: the GT (ARKit) frame of gt/points.npz (y up, table plane exact).  Scene occupancy on a PITCH grid: every GT item (`ItemTruth` solid, the closed solid of the dense surface
samples calibrated to the mesh volume) + the true inner dish height field (top envelope of the label-254 samples, gaps filled) + the table.  Item candidate prism = the columns of the item's plan footprint
(closed by one cell, holes filled) between the true dish surface and the per-column top of the item (the pipeline's own cell-max cap, with a perfect cloud).  A prism voxel is CARVED by a direction when it is
empty and the ray from its centre along that direction leaves the grid without meeting any solid cell (a camera on that ray with clean depth and exact pose would see past it).
  O_env    = V_true + the prism voxels (empty) that no upper-hemisphere direction (elevation >= 0, `--dirs` equal-area Fibonacci directions) carves  ( = the complete-coverage ceiling)
  O_env15  = the same with the directions of elevation >= 15 deg only (what a phone can reach)
  residual % = 100 (O_env - V_true) / V_true.   A finite direction set counts pockets narrower than its angular spacing (about 7 deg) as unseeable: the residual is an upper bound.
Surface samples (a fixed random subset per item, `--samples`) are SEEABLE when a ray from 1 mm outside them along a direction with n . d > 0.05 escapes (first 1.5 mm ignored); seeable0 (el >= 0), seeable15 (el >= 15).
Item classes: touching = another GT item's surface within 4 mm; stacked = the item's lowest 1 % of samples more than 6 mm above the true dish surface under them; isolated = neither.

COVERAGE.  A surface sample is OBSERVED in a frame when it projects inside the (256 x 192) image and the clean depth there is within `tol` (3 mm) of its depth (finalize.mark_visible, the carve's own visibility
convention with clean depth and GT poses, spec-based GT via eval.gsr_common).  coverage_i = observed share of the item's seeable samples (seeable15 and seeable0); per scan the pooled share.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

PITCH = 0.0014
STEP = 0.7                 # ray step in cells (< 1: thin walls are not skipped)
EL15 = np.sin(np.deg2rad(15.0))
TOUCH_M, STACK_M = 0.004, 0.006
SKIP_M = 0.0015
CHUNK = 3000


def fibonacci_hemisphere(n: int) -> np.ndarray:
    """(n, 3) unit directions (x, y, z), y up, equal-area on the upper hemisphere (y = (k + 0.5) / n), sorted by elevation descending."""
    k = np.arange(n)
    y = (k + 0.5) / n
    az = k * np.pi * (3.0 - np.sqrt(5.0))
    r = np.sqrt(1.0 - y * y)
    d = np.stack([r * np.cos(az), y, r * np.sin(az)], 1)
    return d[np.argsort(-d[:, 1], kind="stable")]


def scene_grid(items_pts, dish_pts, ty: float, pitch: float = PITCH, margin: float = 0.03, top_margin: float = 0.03):
    """-> (lo (3,), shape, dish top-envelope heights above the table (nx, nz) with NaN outside the dish, ymax)."""
    allp = np.concatenate([dish_pts] + list(items_pts))
    lo = np.array([allp[:, 0].min() - margin, ty - 2 * pitch, allp[:, 2].min() - margin])
    hi = np.array([allp[:, 0].max() + margin, allp[:, 1].max() + top_margin, allp[:, 2].max() + margin])
    shape = np.ceil((hi - lo) / pitch).astype(int) + 1
    return lo, shape


def dish_heightfield(dish_pts: np.ndarray, lo, shape, pitch: float = PITCH) -> np.ndarray:
    """(nx, nz) top envelope y (GT frame) of the dish samples per cell, gaps inside the dish footprint filled (maximum filter, then nearest); -inf outside the dish footprint."""
    nx, nz = shape[0], shape[2]
    ix = np.clip(np.floor((dish_pts[:, 0] - lo[0]) / pitch).astype(int), 0, nx - 1)
    iz = np.clip(np.floor((dish_pts[:, 2] - lo[2]) / pitch).astype(int), 0, nz - 1)
    H = np.full((nx, nz), -np.inf)
    np.maximum.at(H, (ix, iz), dish_pts[:, 1])
    have = np.isfinite(H)
    foot = ndimage.binary_fill_holes(ndimage.binary_closing(have, structure=np.ones((7, 7)), iterations=1))
    Hf = np.where(have, H, -np.inf)
    for _ in range(3):                                           # close sampling gaps: take the max of the neighbours
        m = ndimage.maximum_filter(Hf, size=3)
        Hf = np.where(np.isfinite(Hf), Hf, m)
    still = foot & ~np.isfinite(Hf)
    if still.any():
        idx = ndimage.distance_transform_edt(~np.isfinite(Hf), return_distances=False, return_indices=True)
        Hf = np.where(still, Hf[tuple(idx)], Hf)
    return np.where(foot, Hf, -np.inf)


def item_cells(truth, lo, shape, pitch: float = PITCH) -> np.ndarray:
    """bool (nx, ny, nz) coarse occupancy of one ItemTruth solid (2 x 2 x 2 sub-samples >= 4 inside)."""
    b0 = np.maximum(np.floor((truth.pts.min(0) - lo) / pitch).astype(int) - 1, 0)
    b1 = np.minimum(np.ceil((truth.pts.max(0) - lo) / pitch).astype(int) + 2, shape)
    ax = [np.arange(b0[i], b1[i]) for i in range(3)]
    I, J, K = np.meshgrid(*ax, indexing="ij")
    cen = lo + (np.stack([I.ravel(), J.ravel(), K.ravel()], 1) + 0.5) * pitch
    acc = np.zeros(len(cen), int)
    for sx in (-0.25, 0.25):
        for sy in (-0.25, 0.25):
            for sz in (-0.25, 0.25):
                acc += truth.inside(cen + pitch * np.array([sx, sy, sz]))
    out = np.zeros(tuple(shape), bool)
    out[b0[0]:b1[0], b0[1]:b1[1], b0[2]:b1[2]] = (acc >= 4).reshape(I.shape)
    return out


def escapes(points: np.ndarray, dirs: np.ndarray, occ: np.ndarray, lo, pitch: float = PITCH, skip: float = 0.0, normals: np.ndarray | None = None,
            n_dot_min: float = 0.05, el_min_sin: float = 0.0) -> np.ndarray:
    """bool (N,): the point has an unobstructed ray along some direction of `dirs` with y >= el_min_sin (and n . d > n_dot_min when normals are given) out of the grid `occ`.
    Rays leaving the grid laterally or over the top are free.  Directions are tried by decreasing elevation; resolved points are not tested again."""
    pts = np.asarray(points, float)
    nx, ny, nz = occ.shape
    alive = np.ones(len(pts), bool)
    out = np.zeros(len(pts), bool)
    hi = np.array([nx, ny, nz], float)
    for d in dirs:
        if d[1] < el_min_sin - 1e-12:
            continue
        sel = np.flatnonzero(alive)
        if len(sel) == 0:
            break
        if normals is not None:
            sel = sel[normals[sel] @ d > n_dot_min]
            if len(sel) == 0:
                continue
        for c0 in range(0, len(sel), CHUNK):
            sc = sel[c0:c0 + CHUNK]
            g = (pts[sc] - lo) / pitch
            with np.errstate(divide="ignore", invalid="ignore"):       # steps until the ray has left the grid for sure (top or lateral)
                t_top = np.where(d[1] > 1e-9, (hi[1] - g[:, 1]) / (d[1] * STEP), np.inf)
                tx = np.where(d[0] > 1e-9, (hi[0] - g[:, 0]) / (d[0] * STEP), np.where(d[0] < -1e-9, (0 - g[:, 0]) / (d[0] * STEP), np.inf))
                tz = np.where(d[2] > 1e-9, (hi[2] - g[:, 2]) / (d[2] * STEP), np.where(d[2] < -1e-9, (0 - g[:, 2]) / (d[2] * STEP), np.inf))
            K = int(np.ceil(np.minimum(np.minimum(t_top, tx), tz).max())) + 1
            K = max(min(K, 800), 1)
            s0 = int(np.ceil(skip / pitch / STEP)) if skip > 0 else 1
            st = np.arange(s0, K + 1)[None, :] * STEP                      # cells
            P = g[:, None, :] + st[..., None] * d[None, None, :]           # (A, K, 3) in cells
            ii = np.floor(P).astype(np.int64)
            ok = ((ii >= 0) & (ii < hi.astype(np.int64))).all(2)
            ic = np.clip(ii, 0, (hi - 1).astype(np.int64))
            hit = occ[ic[..., 0], ic[..., 1], ic[..., 2]] & ok
            free = ~hit.any(1)
            out[sc[free]] = True
            alive[sc[free]] = False
    return out


def scene_oracle(sd: Path, n_dirs: int = 256, n_samples: int = 8000, seed: int = 0, only_ids=None) -> tuple[dict, dict]:
    """-> (json record, arrays) of one scene (GT only)."""
    from eval import surfbias_truth as T
    sd = Path(sd)
    gj = json.loads((sd / "gt.json").read_text())
    A = np.array(gj["world_to_arkit"])
    z = np.load(sd / "gt/points.npz")
    xyz, lab = z["xyz"].astype(float), z["label"].astype(int)
    und = np.load(sd / "gt/underside.npz") if (sd / "gt/underside.npz").exists() else {}
    ty = float(np.median(xyz[lab == 252][:, 1]))
    dish = xyz[lab == 254]
    ids = [int(it["id"]) for it in gj["items"] if (only_ids is None or int(it["id"]) in only_ids)]
    all_ids = [int(it["id"]) for it in gj["items"]]
    vol = {int(it["id"]): float(it["volume_ml"]) for it in gj["items"]}
    name = {int(it["id"]): it["name"] for it in gj["items"]}
    truths = {i: T.ItemTruth(xyz[lab == i], vol[i], T.world_to_arkit(und[f"hidden_{i}"], A) if f"hidden_{i}" in und else None,
                             T.world_to_arkit(und[f"contact_{i}"], A) if f"contact_{i}" in und else None) for i in all_ids if (lab == i).any()}
    lo, shape = scene_grid([truths[i].pts for i in truths], dish, ty)
    H = dish_heightfield(dish, lo, shape)
    nx, ny, nz = shape
    yc = lo[1] + (np.arange(ny) + 0.5) * PITCH
    occ_dish = (yc[None, :, None] < H[:, None, :])
    occ_dish |= (yc < ty)[None, :, None]
    cells = {i: item_cells(truths[i], lo, shape) for i in truths}
    occ = occ_dish.copy()
    for i in truths:
        occ |= cells[i]
    dirs = fibonacci_hemisphere(n_dirs)
    rng = np.random.default_rng(seed)
    rec = {"scene": gj["scene_id"], "kind": gj["container"].get("kind"), "n_dirs": n_dirs, "n_dirs_el15": int((dirs[:, 1] >= EL15).sum()), "pitch_m": PITCH, "items": []}
    arrs: dict = {}
    for i in ids:
        if i not in truths:
            continue
        tr = truths[i]
        own = cells[i]
        # candidate prism: columns of the closed plan footprint, between the true dish surface and the column top of the item
        fp = own.any(1)
        fp = ndimage.binary_fill_holes(ndimage.binary_closing(fp, structure=np.ones((3, 3))))
        top = np.where(own.any(1), ny - 1 - np.argmax(own[:, ::-1, :], axis=1), -1)             # (nx, nz) index of the highest own cell
        floor_idx = np.floor((np.where(np.isfinite(H), H, ty) - lo[1]) / PITCH).astype(int)
        cand = fp[:, None, :] & (np.arange(ny)[None, :, None] > floor_idx[:, None, :]) & (np.arange(ny)[None, :, None] <= top[:, None, :])
        empty = cand & ~occ
        ii = np.argwhere(empty)
        cen = lo + (ii + 0.5) * PITCH
        res = {}
        for tag, smin in (("el15", EL15), ("el0", 0.0)):
            esc = escapes(cen, dirs, occ, lo, PITCH, 0.0, None, el_min_sin=smin)
            res[tag] = float((~esc).sum() * PITCH ** 3 * 1e6)
        # surface samples: seeable from the upper hemisphere
        P = tr.pts
        sel = rng.choice(len(P), size=min(n_samples, len(P)), replace=False)
        sel.sort()
        q = P[sel] + 1e-3 * tr.normals[sel]
        see0 = escapes(q, dirs, occ, lo, PITCH, SKIP_M, tr.normals[sel], el_min_sin=0.0)
        see15 = escapes(q, dirs, occ, lo, PITCH, SKIP_M, tr.normals[sel], el_min_sin=EL15)
        # classes
        others = np.concatenate([truths[j].pts for j in truths if j != i]) if len(truths) > 1 else np.zeros((0, 3))
        touch = bool(len(others) and cKDTree(others).query(P[sel], distance_upper_bound=TOUCH_M)[0].min() <= TOUCH_M)
        ixs = np.clip(np.floor((P[sel, 0] - lo[0]) / PITCH).astype(int), 0, nx - 1)
        izs = np.clip(np.floor((P[sel, 2] - lo[2]) / PITCH).astype(int), 0, nz - 1)
        Hs = np.where(np.isfinite(H[ixs, izs]), H[ixs, izs], ty)
        hmin = float(np.percentile(P[sel, 1] - Hs, 1))
        stacked = bool(hmin > STACK_M)
        v = vol[i]
        row = {"id": i, "name": name[i], "gt_ml": v, "env_el0_ml": v + res["el0"], "env_el15_ml": v + res["el15"],
               "residual_el0_pct": 100 * res["el0"] / v, "residual_el15_pct": 100 * res["el15"] / v,
               "seeable0_frac": float(see0.mean()), "seeable15_frac": float(see15.mean()), "touching": touch, "stacked": stacked,
               "cls": "stacked" if stacked else ("touching" if touch else "isolated"), "min_height_p1_mm": 1e3 * hmin, "n_cand_empty": int(len(ii)), "cal": tr.cal}
        rec["items"].append(row)
        arrs[f"xyz_{i}"] = P[sel].astype(np.float32)
        arrs[f"see0_{i}"] = see0
        arrs[f"see15_{i}"] = see15
        arrs[f"hidden_{i}"] = tr.hidden[sel]
    return rec, arrs


def coverage(oracle_npz: Path, sd: Path, tol_m: float = 0.003) -> dict:
    """Observed share of the seeable samples per item and pooled, for the scan `sd` (any arm): clean depth + spec-based GT poses."""
    from eval.gsr_common import spec_gt_poses
    from synth.finalize import mark_visible
    z = np.load(oracle_npz)
    ids = sorted({int(k.split("_")[1]) for k in z.files if k.startswith("xyz_")})
    sd = Path(sd)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    G = spec_gt_poses(sd)
    if G is None or len(G) != len(rows):
        raise RuntimeError(f"{sd}: GT poses unavailable / frame count mismatch")
    pts = {i: z[f"xyz_{i}"].astype(float) for i in ids}
    allp = np.concatenate([pts[i] for i in ids])
    seen = np.zeros(len(allp), bool)
    for r, T_ in zip(rows, G):
        K = np.array(r["intrinsics"], float)
        dw, dh = int(r["depthWidth"]), int(r["depthHeight"])
        Kd = np.diag([dw / r["imageWidth"], dh / r["imageHeight"], 1.0]) @ K
        d = np.fromfile(sd / "gt" / "depth_clean" / f"{int(r['index']):06d}.f32", dtype="<f4").reshape(dh, dw)
        mark_visible(seen, allp, np.asarray(T_, float), Kd, d, tol=tol_m)
    out = {"scan": sd.name, "n_frames": len(rows), "items": {}}
    k0 = 0
    pooled = {"see15": [0, 0], "see0": [0, 0], "all": [0, 0]}
    for i in ids:
        n = len(pts[i])
        o = seen[k0:k0 + n]
        k0 += n
        s15, s0 = z[f"see15_{i}"], z[f"see0_{i}"]
        out["items"][str(i)] = {"observed_all": float(o.mean()), "cov15": float(o[s15].mean()) if s15.any() else None, "cov0": float(o[s0].mean()) if s0.any() else None,
                                "seeable15_observed_n": int(o[s15].sum()), "seeable15_n": int(s15.sum()), "seeable0_n": int(s0.sum())}
        for key, m in (("see15", s15), ("see0", s0), ("all", np.ones(n, bool))):
            pooled[key][0] += int(o[m].sum())
            pooled[key][1] += int(m.sum())
    out["pooled"] = {k: (v[0] / v[1] if v[1] else None) for k, v in pooled.items()}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("oracle")
    a.add_argument("--scan", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--dirs", type=int, default=256)
    a.add_argument("--samples", type=int, default=8000)
    b = sub.add_parser("coverage")
    b.add_argument("--oracle", type=Path, required=True)
    b.add_argument("--scan", type=Path, required=True)
    b.add_argument("--tol-mm", type=float, default=3.0)
    args = ap.parse_args(argv)
    if args.cmd == "oracle":
        rec, arrs = scene_oracle(args.scan, args.dirs, args.samples)
        args.out.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(args.out / f"{args.scan.name}.npz", **arrs)
        (args.out / f"{args.scan.name}.json").write_text(json.dumps(rec, indent=1, default=float))
        print(args.scan.name, [(r["id"], round(r["residual_el0_pct"], 1), round(r["residual_el15_pct"], 1), r["cls"]) for r in rec["items"]])
    else:
        print(json.dumps(coverage(args.oracle, args.scan, args.tol_mm / 1e3)))


if __name__ == "__main__":
    main()
