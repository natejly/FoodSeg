"""splatfuse stage C, CPU stage: align every SAM 3D mesh to the observed item points and turn it into (C.2) the old study's volume and (C.3) the blind-spot completion X.

    python -m eval.splat_c_fit --list LIST --views VIEWS --sam3d SAM3D_OUT --stock ROOT --out FITDIR [--shard i --nshards n] [--only a,b]

Per view (condition R / Idish / Iitem / Isam, captured frames and `canon`), per rung (B, NP), with the rung's own lift (`ROOT/stock/<rung>/segbench/<scene>.lift.npz`) as the observed item points:
  * the OLD recipe, unchanged (`splat_s3d`: baseline_row extent scale (scale locked to the LiDAR extent), rigid ICP onto the item points, fill_voxels + voxel_volume): `table_ml` = volume above the table plane
    (the frozen S1 clip), `flat_ml` above the dish-raised plane, `resid_mm` = median distance of the item points to the aligned mesh, `ext_scale`;
  * the NP rung re-uses the B-aligned filled voxel grid and a second rigid ICP started from it (the shape is the same, only the frame of the clean-depth run differs by a few mm);
  * the completion X (docs/SPLAT_FUSION.md C.3, `unseen_x`): carve survivors of the item (the stock run's capture) in a column the shape occupies, below the shape's lowest voxel of that column minus 2 mm,
    farther than 4 mm from every observed item point, in mL.  A variant `x_vox` = every survivor outside the 2 mm-dilated shape and farther than 4 mm from the observed points (sensitivity only).
Writes FITDIR/<scene>.json {item id: {cond: {frame tag: {B: {...}, NP: {...}}}}}.  Nothing here uses the ground truth.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from eval import splat_core as S
from eval.splat_s3d.s3d_baseline import baseline_row
from eval.splat_s3d.s3d_common import Frame, Item, fill_voxels, voxel_volume
from eval.splat_s3d.s3d_icp import icp
from eval.surfbias_budget import _floor_at
from eval.surfbias_run import load_caps

EPS_LAYERS_M = 0.002
DOBS_M = 0.004


def item_points(xyz: np.ndarray, lab: np.ndarray, iid: int, n: np.ndarray, d_flat: float) -> np.ndarray:
    P = xyz[lab == iid].astype(float)
    P = P[(P @ n + d_flat) > 0.002]
    if len(P) >= 50:
        P = P[np.linalg.norm(P - np.median(P, 0), axis=1) < 0.15]
    return P


def dz_of(row: dict | None) -> float:
    sl = (row or {}).get("mask_support") or {}
    for k in ("dish_dz_mm", "dz_mm"):
        if sl.get(k) is not None:
            return float(sl[k]) / 1000.0
    return 0.0


def grid_inside(vox, mat, pad: int = 3):
    """Membership test of world points in a fill_voxels result."""
    shp = np.array(mat.shape)

    def inside(Q):
        idx = vox.points_to_indices(np.asarray(Q, float)) + pad
        ok = ((idx >= 0) & (idx < shp)).all(1)
        out = np.zeros(len(Q), bool)
        out[ok] = mat[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
        return out
    return inside


def survivor_cells(cap: dict):
    """World centres (ncol, nh, 3), survivors (ncol, nh) bool of a carve capture."""
    vox, u, v, n, d = cap["vox"], cap["u"], cap["v"], cap["n"], cap["d"]
    uv0, m, fb = np.asarray(cap["uv0"], float), cap["m"], cap["floor_big"]
    ii, jj, nh = cap["ii"].astype(int), cap["jj"].astype(int), cap["nh"]
    sub = np.zeros(cap["cand"].shape, bool)
    sub[cap["cand"]] = cap["keep"]
    fl = _floor_at(fb, m, ii, jj)
    base = (uv0[0] + (ii + 0.5) * vox)[:, None] * u + (uv0[1] + (jj + 0.5) * vox)[:, None] * v
    h = (np.arange(nh)[None, :] + 0.5) * vox + fl[:, None]
    X = base[:, None, :] + (h - d)[..., None] * n
    return X, sub


def snap_inside(cap: dict, inside, Vr_pts: np.ndarray, P_obs: np.ndarray):
    """inside() of the vertically stretched shape (about the 99th-percentile height of the observed points) whose 2nd-percentile height reaches the median support floor under the item; None when the shape already
    reaches the floor within 1 mm (or is degenerate)."""
    n, d = cap["n"], cap["d"]
    fl = _floor_at(cap["floor_big"], cap["m"], cap["ii"].astype(int), cap["jj"].astype(int))
    hf = float(np.median(fl))
    hm = float(np.percentile(Vr_pts @ n + d, 2))
    ht = float(np.percentile(P_obs @ n + d, 99))
    if hm - hf <= 0.001 or ht - hm <= 0.005:
        return None
    sv = (ht - hf) / (ht - hm)

    def inside_snap(Q):
        Q = np.asarray(Q, float)
        h = Q @ n + d
        z = ht - (ht - h) / sv
        return inside(Q + np.outer(z - h, n))
    return inside_snap


def unseen_x(cap: dict, inside, P_obs: np.ndarray, eps: float = EPS_LAYERS_M, dobs: float = DOBS_M, inside_snap=None) -> dict:
    """The completion X (mL) and the voxel-wise variant for one item, one shape, one rung (see the module docstring)."""
    X, S = survivor_cells(cap)
    ncol, nh = S.shape
    vox = cap["vox"]
    ins = inside(X.reshape(-1, 3)).reshape(ncol, nh)
    has = ins.any(1)
    zlow = np.where(has, ins.argmax(1), nh)
    kk = np.arange(nh)[None, :]
    under = S & has[:, None] & (kk < (zlow - int(round(eps / vox)))[:, None])
    if inside_snap is not None:        # SENSITIVITY ONLY (amendment A3): the shape stretched vertically about the observed top so that its lowest points reach the support floor
        ins2 = inside_snap(X.reshape(-1, 3)).reshape(ncol, nh)
        has2 = ins2.any(1)
        zl2 = np.where(has2, ins2.argmax(1), nh)
        under_snap = S & has2[:, None] & (kk < (zl2 - int(round(eps / vox)))[:, None])
    tree = cKDTree(P_obs)
    out = {"surv_ml": float(S.sum() * vox ** 3 * 1e6), "shape_cols": int(has.sum()), "cols": int(ncol)}
    cell = vox ** 3 * 1e6
    cands = [("x", under), ("x_vox", S & (~ins))] + ([("x_snap", under_snap)] if inside_snap is not None else [])
    for name, cand in cands:
        idx = np.nonzero(cand)
        if len(idx[0]) == 0:
            out[name + "_ml"] = 0.0
            continue
        dist = tree.query(X[idx])[0]
        out[name + "_ml"] = float((dist > dobs).sum() * cell)
    return out


def gt_underside(sd: Path, rung: str, stock: Path) -> dict:
    """DIAGNOSTIC ONLY (synthetic GT, never an input of X): per GT item the true hidden-underside samples and the visible samples of the item in the PIPELINE frame of the rung (B: rigid trimmed ICP of the
    run's fused cloud onto the GT samples, eval.dishfit_gt.register; NP: identity, the cloud is built from GT poses).  {item id: (hidden (m,3), visible (k,3))}."""
    from eval import dishfit_gt as G
    from eval import surfbias_truth as T
    z = np.load(sd / "gt/points.npz")
    lab = z["label"]
    und = np.load(sd / "gt/underside.npz")
    A = np.array(json.loads((sd / "gt.json").read_text())["world_to_arkit"])
    if rung == "B":
        c = np.load(stock / "stock" / rung / "segbench" / f"{sd.name}.cloud.npz")

        class _P:
            normal, d = c["n"], float(c["d"])

            def height(self, P):
                return np.asarray(P) @ self.normal + self.d
        R, t, _ = G.register(c["xyz"].astype(float), _P(), sd)
        to_pipe = lambda X: (np.asarray(X, float) - t) @ R                    # noqa: E731
    else:
        to_pipe = lambda X: np.asarray(X, float)                              # noqa: E731
    out = {}
    for i in np.unique(lab):
        if i <= 0 or i >= 252:
            continue
        pts = z["xyz"][lab == i].astype(float)
        hid = T.world_to_arkit(und[f"hidden_{i}"], A) if f"hidden_{i}" in und.files else np.zeros((0, 3))
        con = T.world_to_arkit(und[f"contact_{i}"], A) if f"contact_{i}" in und.files else np.zeros((0, 3))
        out[int(i)] = (to_pipe(np.vstack([hid, con]) if len(hid) + len(con) else np.zeros((0, 3))), to_pipe(pts))
    return out


def align_one(vf: Path, sam_dir: Path, rungs: dict, name: str, scene: str, iid: int, T_cw: np.ndarray | None = None, gtu: dict | None = None) -> dict | None:
    """rungs: {'B': dict(xyz, lab, caps, row), 'NP': ...}.  -> {'B': {...}, 'NP': {...}} or None when SAM 3D produced no mesh."""
    f = Frame(vf.stem.split("__f")[-1], vf, sam_dir)
    if T_cw is not None:
        f.d["T_cw"] = np.asarray(T_cw, float)             # place the mesh with another pose of the same frame (Rref: the raw-frame crop with the REFINED pose)
    s = f.sam("pm")
    if s is None:
        return None
    n, d = f.d["plane_n"].astype(float), float(f.d["plane_d"])
    out: dict = {}
    first = None
    for rung in ("B", "NP"):
        R = rungs.get(rung)
        if R is None:
            continue
        dz = dz_of(R.get("row"))
        d_flat = d - dz
        P = item_points(R["xyz"], R["lab"], iid, n, d_flat)
        if len(P) < 50:
            continue
        if first is None:
            item = Item(scene, name, 0.0, None, n, d_flat, P)
            f.item = item
            b = baseline_row(f, item, "pm")
            Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
            Qw = f.sam_to_world(Qs, s, b["conv"])
            c = Qw.mean(0)
            Vw = (f.sam_to_world(s.mesh.vertices, s, b["conv"]) - c) * b["ext_scale_rel"] + c
            Qx = (Qw - c) * b["ext_scale_rel"] + c
            _, Ri, ti, resid = icp(Qx, None, P, n, d_flat)
            Va = Vw @ Ri.T + ti
            vox, mat = fill_voxels(trimesh.Trimesh(Va, s.mesh.faces, process=False))
            first = {"Va": Va, "Qa": Qx @ Ri.T + ti, "vox": vox, "mat": mat, "ext": b["ext_scale_rel"], "n": n}
            rec = {"ext_scale": float(b["ext_scale_rel"]), "resid_mm": float(resid * 1e3), "raw_ml": float(b["raw"]), "ext_ml": float(b["extent_matched"]),
                   "flat_ml": float(voxel_volume(vox, mat, n, d_flat) * 1e6), "table_ml": float(voxel_volume(vox, mat, n, d) * 1e6), "full_ml": float(voxel_volume(vox, mat) * 1e6),
                   "n_obs": int(len(P)), "dz_mm": 1e3 * dz}
            inside = grid_inside(vox, mat)
            Rm, tm = np.eye(3), np.zeros(3)
        else:
            # NP: rigid ICP started from the B-aligned shape; shape = the B voxel grid carried by the relative rigid motion
            _, Rm, tm, resid = icp(first["Qa"], None, P, n, d_flat)
            rec = {"resid_mm": float(resid * 1e3), "n_obs": int(len(P)), "dz_mm": 1e3 * dz, "rel_shift_mm": float(np.linalg.norm(tm) * 1e3)}
            vox, mat = first["vox"], first["mat"]
            inside0 = grid_inside(vox, mat)
            inside = (lambda Q, Rm=Rm, tm=tm, inside0=inside0: inside0((np.asarray(Q) - tm) @ Rm))
        if gtu is not None and rung in gtu and iid in gtu[rung]:
            hid, vis = gtu[rung][iid]
            Vr = first["Va"] if rung == "B" else first["Va"] @ Rm.T + tm
            surf = trimesh.Trimesh(Vr, s.mesh.faces, process=False)
            smp = np.asarray(trimesh.sample.sample_surface(surf, 40000, seed=0)[0])
            tr_ = cKDTree(smp)
            if len(hid):
                dh = tr_.query(hid[:: max(len(hid) // 3000, 1)])[0]
                rec["hid_med_mm"], rec["hid_p90_mm"], rec["n_hid"] = float(1e3 * np.median(dh)), float(1e3 * np.percentile(dh, 90)), int(len(hid))
            dv = tr_.query(vis[:: max(len(vis) // 3000, 1)])[0]
            rec["vis_med_mm"], rec["vis_p90_mm"] = float(1e3 * np.median(dv)), float(1e3 * np.percentile(dv, 90))
        cap = next((c for c in R["caps"] if c["id"] == iid), None)
        if cap is not None:
            Pall = R["xyz"][R["lab"] == iid].astype(float)
            Vr = first["Va"] if rung == "B" else first["Va"] @ Rm.T + tm
            rec.update(unseen_x(cap, inside, Pall, inside_snap=snap_inside(cap, inside, Vr, Pall)))
        out[rung] = rec
    return out or None


def load_rung(stock: Path, scene: str, rung: str) -> dict | None:
    d = stock / "stock" / rung / "segbench"
    if not (d / f"{scene}.lift.npz").exists():
        return None
    z = np.load(d / f"{scene}.lift.npz")
    j = json.loads((d / f"{scene}.json").read_text())
    caps = load_caps(d / f"{scene}.caps.npz") if (d / f"{scene}.caps.npz").exists() else []
    rows = {int(r["id"]): r for r in j.get("items", [])}
    return {"xyz": z["xyz"], "lab": z["lift_label"], "caps": caps, "rows": rows}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--sam3d", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--conds", default="R,Idish,Iitem,Isam")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    a.out.mkdir(parents=True, exist_ok=True)
    conds = a.conds.split(",")
    for sset, d in lines[a.shard::a.nshards]:
        sc = Path(d).name
        f = a.out / f"{sc}.json"
        if f.exists():
            continue
        t0 = time.time()
        rungs = {r: load_rung(a.stock, sc, r) for r in ("B", "NP")}
        poses = S.shipped_poses(Path(d), a.refit_dir)
        rows = [json.loads(ln) for ln in (Path(d) / "frames.jsonl").read_text().splitlines() if ln.strip()]
        pos_of = {int(r["index"]): k for k, r in enumerate(rows)}
        gtu = None
        if (Path(d) / "gt/underside.npz").exists():
            try:
                gtu = {r: gt_underside(Path(d), r, a.stock) for r, v in rungs.items() if v}
            except Exception:                                                                    # noqa: BLE001
                print("gt diagnostic unavailable for", sc, flush=True)
                traceback.print_exc()
        res: dict = {}
        for vf in sorted(list(a.views.glob(f"*__{sc}__i*__f*.npz")) + list(a.views.glob(f"R__R_{sc}__i*__f*.npz"))):      # the first raw build named its files R__R_<scene>__...
            cond = vf.stem.split("__")[0]
            if cond not in conds:
                continue
            iid, frame = int(vf.stem.split("__i")[1].split("__f")[0]), vf.stem.split("__f")[1]
            if not (a.sam3d / f"{vf.stem}__pm.npz").exists():
                continue
            rg = {r: ({**v, "row": v["rows"].get(iid)} if v else None) for r, v in rungs.items()}
            variants = [(cond, None)]
            if cond == "R" and frame != "canon":
                variants.append(("Rref", poses[pos_of[int(frame)]] @ S.C.CV))      # same SAM 3D mesh, placed with the refined pose
            for cname, T in variants:
                try:
                    name = str(np.load(vf, allow_pickle=True)["name"])
                    r = align_one(vf, a.sam3d, rg, name, sc, iid, T, gtu)
                except Exception:                                                          # noqa: BLE001
                    print("view fail", vf.stem, flush=True)
                    traceback.print_exc()
                    r = None
                if r:
                    res.setdefault(str(iid), {}).setdefault(cname, {})[frame] = r
        f.write_text(json.dumps(res))
        print(sc, {k: {c: len(v) for c, v in x.items()} for k, x in res.items()}, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
