"""SAM 3D vs exact ground truth on the synthetic pilot scenes (CPU, thesis env; after sam3d_synth_prep + SAM 3D run).

    python -m eval.sam3d_synth_eval SPLIT [SCENE ...] --root ROOT [--gt NVPILOT_ROOT]      -> ROOT/rows_<split>[_k].json
    python -m eval.sam3d_synth_eval --refit --root ROOT [--gt ...]                          -> ROOT/refit_train.json

Per GT item (GT instance masks drive everything, so this isolates reconstruction error). Reconstructions, all in the pipeline's
world frame, registered to GT by one rigid ICP per scene (fused cloud -> GT surface points) before any distance:
  env      the TSDF envelope: top = fused item points, closed straight down to the fitted table plane (volume = run_meal's mesh prism)
  ellip    underside completion of foodscan.underside (clipped ellipsoid, shrink CHOSEN_SHRINK); volume + analytic surface
  sam      SAM 3D pm mesh, pose scale x extent matching (the real-scan eval's best single-view rule, baseline_row), then the rigid
           ICP of analyze_real.icp onto the item's fused points. Per view; items are summarised by the median over views.
  hybrid   hybrid_shape: LiDAR/TSDF top + SAM 3D underside (extent-scaled, ICP-aligned)
Metrics vs GT: volume (mL); Chamfer (mean of both directed mean distances, mm); F-score @3 mm; distance of the GT hidden /
contact points (gt/underside.npz) and of the visible rest to the reconstruction surface.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import trimesh
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
for p in (HERE / "sam3d_real", HERE / "sam3d_real/improve", HERE / "sam3d_test", HERE.parent, HERE.parent.parent):
    sys.path.insert(0, str(p))
import open3d as o3d                                                      # noqa: E402
from PIL import Image                                                     # noqa: E402
from scipy import ndimage as ndi                                          # noqa: E402,F811
from pipeline.foodscan.loader import Scan                                 # noqa: E402
from analyze_real import icp                                              # noqa: E402
from baseline import baseline_row                                         # noqa: E402
from common import Frame, Item                                            # noqa: E402
from pipeline.eval.hybrid_shape import raster, volumes                    # noqa: E402
from pipeline.foodscan import underside as U                              # noqa: E402
from pipeline.foodscan.density_table import ENVELOPE_RATIO, infer_kind    # noqa: E402
from pipeline.foodscan.volume import Plane                                # noqa: E402
from eval.sam3d_synth_prep import gt_support                              # noqa: E402

CELL, TAU, NAN = 0.002, 0.003, float("nan")
subs = lambda X, k=6000: X[np.random.default_rng(0).permutation(len(X))[:k]].astype(np.float32)



# ------------------------------------------------------------------ geometry helpers
def reg_icp(src, dst, iters=30, trim=0.8):
    """Rigid trimmed ICP src -> dst, (R, t) with x' = x R^T + t."""
    R, t, tree = np.eye(3), np.zeros(3), cKDTree(dst)
    for _ in range(iters):
        s = src @ R.T + t
        d, j = tree.query(s)
        k = d <= np.quantile(d, trim)
        a, b = s[k], dst[j[k]]
        ma, mb = a.mean(0), b.mean(0)
        u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
        Ri = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
        ti = mb - Ri @ ma
        R, t = Ri @ R, Ri @ t + ti
    return R, t


def metrics(Rp, G, tG, H, C, vis):
    """Rp recon surface samples; G GT surface samples (tree tG); H hidden, C contact GT points; vis = visible subset of G."""
    tR = cKDTree(Rp)
    dRG = tG.query(Rp)[0]
    dGR = tR.query(G)[0]
    dH, dC, dV = tR.query(H)[0], tR.query(C)[0], tR.query(vis)[0]
    p, r = (dRG < TAU).mean(), (dGR < TAU).mean()
    return dict(chamfer_mm=1e3 * 0.5 * (dRG.mean() + dGR.mean()), f3=2 * p * r / max(p + r, 1e-9),
                hid_mm=1e3 * dH.mean(), hid_med_mm=1e3 * np.median(dH), hid_in3=float((dH < TAU).mean()),
                con_mm=1e3 * dC.mean(), vis_mm=1e3 * dV.mean())


def carve_ml(frames, mdir, iid, P1, sup, pitch=0.002, dil=2, kmin=2, tol=0.004):
    """Space carving from the scan's views: voxels above the support survive unless >= kmin views say empty. A view says empty when
    the voxel projects (a) onto a pixel that is neither this item nor another food item (GT mask, dilated by `dil` px: silhouette),
    or (b) in front of the observed depth by more than `tol` (LiDAR free space, confidence >= 1). Hidden underside stays solid
    (hull), so this is a carving estimate of the whole solid, not a height map."""
    lo, hi = P1.min(0) - 0.012, P1.max(0) + 0.012
    ax = [np.arange(lo[k], hi[k], pitch) + pitch / 2 for k in range(3)]
    X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    idx = np.flatnonzero(sup.relative_height(X) > 0.0)
    X = X[idx]
    votes = np.zeros(len(X), np.int16)
    for f in frames:
        R, t = f.T_cw[:3, :3], f.T_cw[:3, 3]
        Xc = (X - t) @ R
        z = Xc[:, 2]
        empty = np.zeros(len(X), bool)
        m = np.asarray(Image.open(mdir / f"{f.index:06d}.png"))
        bg = ~((m == iid) | ((m > 0) & (m < 252)))
        bg = ndi.binary_erosion(bg, iterations=dil)                         # a dilated item/food mask is not background
        K = f.K_rgb * 0.5
        with np.errstate(all="ignore"):
            u, v = np.floor(K[0, 0] * Xc[:, 0] / z + K[0, 2]).astype(int), np.floor(K[1, 1] * Xc[:, 1] / z + K[1, 2]).astype(int)
        ok = (z > 0.05) & (u >= 0) & (u < m.shape[1]) & (v >= 0) & (v < m.shape[0])
        empty[ok] |= bg[v[ok], u[ok]]
        D = f.masked_depth(min_conf=1)
        Kd = f.K_depth
        with np.errstate(all="ignore"):
            ud, vd = np.floor(Kd[0, 0] * Xc[:, 0] / z + Kd[0, 2]).astype(int), np.floor(Kd[1, 1] * Xc[:, 1] / z + Kd[1, 2]).astype(int)
        okd = (z > 0.05) & (ud >= 0) & (ud < D.shape[1]) & (vd >= 0) & (vd < D.shape[0])
        dz = D[vd[okd], ud[okd]]
        e = np.zeros(len(X), bool)
        e[okd] = (dz > 0) & (z[okd] < dz - tol)
        votes += (empty | e).astype(np.int16)
    solid = votes < kmin
    # keep the connected blob that overlaps the item's fused points
    sol = np.zeros(len(ax[0]) * len(ax[1]) * len(ax[2]), bool)
    sol[idx[solid]] = True
    sol = sol.reshape(len(ax[0]), len(ax[1]), len(ax[2]))
    lab, nl = ndi.label(sol)                                               # the blob holding the item's fused points (drops neighbours)
    ij = np.clip(((P1 - lo - 0.0) / pitch).astype(int), 0, np.array(sol.shape) - 1)
    cnt = np.bincount(lab[ij[:, 0], ij[:, 1], ij[:, 2]], minlength=nl + 1)
    cnt[0] = 0
    solid = lab == cnt.argmax()
    return float(solid.sum() * pitch ** 3 * 1e6)


def hs_grid(sup, plane, lo, shape, cell=CELL):
    """Support height (above the plane) at every cell of a (u, v) raster."""
    ub, vb = plane.basis()
    i, j = np.meshgrid(lo[0] + (np.arange(shape[0]) + .5) * cell, lo[1] + (np.arange(shape[1]) + .5) * cell, indexing="ij")
    X = i[..., None] * ub + j[..., None] * vb - plane.d * plane.normal
    return sup.height_at(X.reshape(-1, 3)).reshape(shape)


def hf_points(top, bot, foot, lo, plane, hs, cell=CELL):
    """Surface samples of a height-field solid (top, bottom, boundary walls) given on the (u, v) raster, -> world."""
    foot = foot & np.isfinite(top)
    top, bot = top + hs, bot + hs                                          # back from support-relative to plane heights
    edge = foot & ~ndi.binary_erosion(foot)
    ij = np.argwhere(foot)
    uv = lo + (ij + .5) * cell
    pts = [np.c_[uv, top[foot]], np.c_[uv, bot[foot]]]
    for (i, j) in np.argwhere(edge):
        h = np.arange(bot[i, j], top[i, j], cell)
        if len(h):
            pts.append(np.c_[np.tile(lo + (np.array([i, j]) + .5) * cell, (len(h), 1)), h])
    X = np.vstack(pts)
    ub, vb = plane.basis()
    return X[:, 0:1] * ub + X[:, 1:2] * vb + (X[:, 2:3] - plane.d) * plane.normal


def ellipsoid_points(e, plane, shrink, n=40000, seed=0):
    rng = np.random.default_rng(seed)
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    a, b, c = max(e["a"] - shrink, 1e-3), max(e["b"] - shrink, 1e-3), max(e["c"] - shrink, 1e-3)
    xr, yr, h = a * d[:, 0], b * d[:, 1], e["z0"] + c * d[:, 2]
    th = e["theta"]
    u = e["c_xy"][0] + np.cos(th) * xr - np.sin(th) * yr
    v = e["c_xy"][1] + np.sin(th) * xr + np.cos(th) * yr
    # clipped bottom: the disc where the ellipsoid crosses the table
    k = h >= 0
    zc = -e["z0"] / c
    pts = [np.c_[u[k], v[k], h[k]]]
    if abs(zc) < 1:
        s = np.sqrt(1 - zc ** 2)
        r = np.sqrt(rng.uniform(size=n // 4)) * s; ph = rng.uniform(0, 2 * np.pi, n // 4)
        xr, yr = a * r * np.cos(ph), b * r * np.sin(ph)
        pts.append(np.c_[e["c_xy"][0] + np.cos(th) * xr - np.sin(th) * yr, e["c_xy"][1] + np.sin(th) * xr + np.cos(th) * yr, np.zeros(len(xr))])
    X = np.vstack(pts)
    ub, vb = plane.basis()
    return X[:, 0:1] * ub + X[:, 1:2] * vb + (X[:, 2:3] - plane.d) * plane.normal


def voxel_surface(m: trimesh.Trimesh, pitch=0.001):
    """Outer surface samples of the filled solid (SAM 3D meshes have inner shells that sampling the triangles would include)."""
    vox = m.voxelized(pitch).fill()
    mat = vox.matrix
    surf = mat & ~ndi.binary_erosion(np.pad(mat, 1))[1:-1, 1:-1, 1:-1]
    return vox.indices_to_points(np.argwhere(surf))


# ------------------------------------------------------------------ one scene
def one_scene(scene: str, split: str, gt_root: Path, root: Path, sam_root: Path | None, max_views: int = 0) -> list[dict]:
    sd, cl = gt_root / split / "scans" / scene, root / "scans" / scene
    views, sam_dir = (sam_root / "views", sam_root / "sam3d_out") if sam_root else (root / "views", root / "sam3d_out")
    gt, res = json.loads((sd / "gt.json").read_text()), json.loads((cl / "result.json").read_text())
    lift = np.load(cl / "lift.npz")
    xyz, lab = lift["xyz"].astype(float), lift["lift_label"]
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    n, d = plane.normal, plane.d
    ub, vb = plane.basis()
    A = np.array(gt["world_to_arkit"]); RA, tA = A[:3, :3], A[:3, 3]
    z = np.load(sd / "gt/points.npz"); Gall, Glab = z["xyz"].astype(float), z["label"]
    und = np.load(sd / "gt/underside.npz")
    food = (lab > 0) & (lab < 252)
    if res.get("reg_R"):                                                   # v2: the prep's registration (all fused points above the plane -> all GT)
        R0, t0 = np.array(res["reg_R"]), np.array(res["reg_t"])
    else:
        R0, t0 = reg_icp(xyz[food][::3], Gall[(Glab > 0) & (Glab < 252)][::3])
    reg = lambda X: X @ R0.T + t0                                          # pipeline world -> GT world
    shift_mm = float(1e3 * np.linalg.norm(t0))
    sup = gt_support(sd, plane, (R0, t0) if res.get("reg_R") else None)
    scan = Scan(cl, poses="arkit")
    env_by_id = {it["id"]: it for it in res["items"]}
    nv = res.get("env_by_nviews", {})
    cont = gt["container"]["kind"]
    rows = []
    for it in gt["items"]:
        iid = int(it["id"])
        G = Gall[Glab == iid]
        if len(G) < 100:
            continue
        tG = cKDTree(G)
        H = und[f"hidden_{iid}"].astype(float) @ RA.T + tA
        C = und[f"contact_{iid}"].astype(float) @ RA.T + tA
        near = cKDTree(np.vstack([H, C])).query(G)[0]
        vis = G[near > 0.001]
        row = dict(scene=scene, split=split, item=iid, name=it["name"], category=it["category"], source=it["source"],
                   kind=(it.get("shape") or {}).get("kind"), container=cont, off_container=bool(it["off_container"]),
                   vsf=it.get("visible_surface_frac"), sigma_true_mm=res.get("sigma_true_mm"), sigma_bias_mm=res.get("sigma_bias_mm"), plane_off_mm=res.get("plane_off_mm"), plane_tilt_deg=res.get("plane_tilt_deg"), gt_ml=it["volume_ml"], gt_env_ml=it.get("volume_envelope_ml"),
                   gt_above_table_ml=it.get("volume_above_table_ml"), gt_above_cont_ml=it.get("volume_above_container_ml"), icp_shift_mm=shift_mm,
                   gt_hidden_pts=len(H), gt_vis_pts=len(vis), pipe_kind=infer_kind(it["name"], None)[0])
        fig = {}
        P1 = xyz[lab == iid]
        P1 = sup.points_above(P1, min_height=0.001)
        r = env_by_id.get(iid)
        row["env_ml"] = r["volume_envelope_ml"] if r else NAN
        if r:
            row["pipe_sigma_mm"] = r.get("carve_sigma_mm")
            for k, v in (r.get("auto") or {}).items():
                row[f"auto{k}_ml"], row[f"auto{k}_used"], row[f"auto{k}_margin_mm"] = v["ml"], float(v["used"]), v["margin_mm"]
            for m, v in (r.get("carve_ml_by_margin_mm") or {}).items():
                row[f"pcarve{m}_ml"] = v
        for k in ("1", "4"):
            row[f"env_n{k}_ml"] = nv.get(k, {}).get(str(iid), NAN)
        hs_med = float(np.median(sup.height_at(P1))) if len(P1) else 0.0
        pl2 = Plane(n, d - hs_med)                                         # flat plane at the support level under this item
        row["support_h_mm"] = hs_med * 1e3
        row["n_fused_pts"] = len(P1)
        # --- envelope (+ raster) and underside completion
        if len(P1) >= 50:
            try:
                row["carve_ml"] = carve_ml(scan.frames, cl / "masks", iid, P1, sup)
            except Exception:                                                  # noqa: BLE001
                traceback.print_exc()
            uvh = np.c_[P1 @ ub, P1 @ vb, P1 @ n + d]
            lo = uvh[:, :2].min(0) - 0.01
            shape = tuple(np.ceil((uvh[:, :2].max(0) + 0.01 - lo) / CELL).astype(int))
            lt = np.full(shape, -np.inf)
            ij = ((uvh[:, :2] - lo) / CELL).astype(int)
            np.maximum.at(lt, (ij[:, 0], ij[:, 1]), uvh[:, 2])
            lt = np.where(np.isfinite(lt), lt, NAN)
            hs = hs_grid(sup, plane, lo, shape)
            lt = lt - hs
            zero = np.full(shape, NAN)
            vols, top, bot, env = volumes(lt, zero, zero, cell=CELL)
            row["env_raster_ml"] = vols["envelope"]
            foot = env > 0
            try:
                Pe = reg(hf_points(env, np.zeros(shape), foot, lo, plane, hs)); fig["env"] = subs(Pe)
                row.update({f"env_{k}": v for k, v in metrics(Pe, G, tG, H, C, vis).items()})
            except Exception:                                                  # noqa: BLE001
                pass
            try:
                e = U.ellipsoid_fit(P1, pl2, "clip")
                row["ellip_ml"] = U._clipped_volume(e, U.CHOSEN_SHRINK)
                Pq = reg(ellipsoid_points(e, pl2, U.CHOSEN_SHRINK)); fig["ellip"] = subs(Pq)
                row.update({f"ellip_{k}": v for k, v in metrics(Pq, G, tG, H, C, vis).items()})
            except Exception:                                                  # noqa: BLE001
                traceback.print_exc()
        # --- SAM 3D, per view
        vfs = [] if sam_root is False else sorted(views.glob(f"{scene}__i{iid}__f*.npz"))
        row["n_views"] = len(vfs)
        if max_views and len(vfs) > max_views:                                 # evenly spaced subset (eval cost: ~5 s per view)
            vfs = [vfs[k] for k in sorted({int(round(x)) for x in np.linspace(0, len(vfs) - 1, max_views)})]
        Pit = P1[(P1 @ n + d - hs_med) > 0.002]
        if len(Pit) >= 50:
            Pit = Pit[np.linalg.norm(Pit - np.median(Pit, 0), axis=1) < 0.15]
        item = Item(scene, f"i{iid}", it["volume_ml"], None, n, d - hs_med, Pit)
        per = []
        for vf in vfs:
            if not (sam_dir / f"{vf.stem}__pm.npz").exists() or len(Pit) < 50:
                continue
            f = Frame(vf.stem.split("__f")[-1], vf, sam_dir)
            f.item = item
            try:
                s = f.sam("pm")
                b = baseline_row(f, item, "pm")
                Vm = s.mesh.vertices
                Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
                Qw = f.sam_to_world(Qs, s, b["conv"]); c = Qw.mean(0)
                Vw = (f.sam_to_world(Vm, s, b["conv"]) - c) * b["ext_scale_rel"] + c
                Qx = (Qw - c) * b["ext_scale_rel"] + c
                _, Ri, ti, resid = icp(Qx, None, Pit, n, d - hs_med)
                Va = Vw @ Ri.T + ti
                mesh = trimesh.Trimesh(Va, s.mesh.faces, process=False)
                rec = dict(raw_ml=b["raw"], ext_ml=b["extent_matched"], ext_scale=b["ext_scale_rel"], icp_resid_mm=resid * 1e3)
                Ps = reg(voxel_surface(mesh)); rec["_pts_sam"] = subs(Ps)
                rec.update({f"sam_{k}": v for k, v in metrics(Ps, G, tG, H, C, vis).items()})
                # hybrid: TSDF top + SAM 3D underside
                if len(P1) >= 50:
                    Vt = np.c_[Va @ ub, Va @ vb, Va @ n + d]
                    lo2 = np.minimum(uvh[:, :2].min(0), Vt[:, :2].min(0)) - 0.01
                    sh2 = tuple(np.ceil((np.maximum(uvh[:, :2].max(0), Vt[:, :2].max(0)) + 0.01 - lo2) / CELL).astype(int))
                    lt2 = np.full(sh2, -np.inf); ij2 = ((uvh[:, :2] - lo2) / CELL).astype(int)
                    np.maximum.at(lt2, (ij2[:, 0], ij2[:, 1]), uvh[:, 2]); lt2 = np.where(np.isfinite(lt2), lt2, NAN)
                    hs2 = hs_grid(sup, plane, lo2, sh2); lt2 = lt2 - hs2
                    sm = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(Vt), o3d.utility.Vector3iVector(s.mesh.faces.astype(np.int32)))
                    st, sb = raster(sm, lo2, sh2, CELL); st, sb = st - hs2, sb - hs2
                    vh, top2, bot2, _ = volumes(lt2, st, sb, cell=CELL)
                    rec["hyb_ml"] = vh["hybrid"]
                    hf = np.isfinite(top2) & (top2 - bot2 > 0)
                    Ph = reg(hf_points(top2, bot2, hf, lo2, plane, hs2)); rec["_pts_hyb"] = subs(Ph)
                    rec.update({f"hyb_{k}": v for k, v in metrics(Ph, G, tG, H, C, vis).items()})
                per.append(rec)
            except Exception:                                                  # noqa: BLE001
                print("view fail", vf.stem); traceback.print_exc()
        row["n_sam_ok"] = len(per)
        if per:
            med = np.median([rr["ext_ml"] for rr in per])
            rep = min(per, key=lambda rr: abs(rr["ext_ml"] - med))             # the view whose volume is the item's median
            for k in ("_pts_sam", "_pts_hyb"):
                if k in rep:
                    fig[k[5:]] = rep[k]
        for rr in per:
            rr.pop("_pts_sam", None); rr.pop("_pts_hyb", None)
        (root / "fig").mkdir(exist_ok=True)
        np.savez_compressed(root / "fig" / f"{scene}_i{iid}.npz", gt=subs(G, 8000), hid=subs(H, 4000), con=subs(C, 3000), **fig)
        for k in sorted({k for rr in per for k in rr}):
            row[k] = float(np.median([rr[k] for rr in per if k in rr]))
        if per:
            row["ext_ml_min"] = float(min(rr["ext_ml"] for rr in per)); row["ext_ml_max"] = float(max(rr["ext_ml"] for rr in per))
        rows.append(row)
        print(scene, iid, row["name"], {k: round(v, 2) for k, v in row.items() if isinstance(v, float) and k in ("gt_ml", "env_ml", "ext_ml", "ellip_ml", "hyb_ml", "sam_chamfer_mm", "sam_hid_mm", "env_hid_mm")}, flush=True)
    return rows


def refit_train(gt_root: Path, root: Path) -> None:
    from pipeline.synth.envelope_refit import refit
    scans = sorted(p for p in (gt_root / "train/scans").iterdir() if (p / "gt.json").exists())
    out = refit(scans)
    (root / "refit_train.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(f"{k:<14} n={v['n']:<4} weighted {v['weighted']:.3f} median {v['median']:.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("split", nargs="?")
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--gt", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/data/synth/nvpilot"))
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--sam-root", type=Path, default=None, help="root holding views/ and sam3d_out/ (default: --root)")
    ap.add_argument("--no-sam", action="store_true")
    ap.add_argument("--max-views", type=int, default=0)
    a = ap.parse_args()
    if a.refit:
        return refit_train(a.gt, a.root)
    splits = json.loads((a.root / "split.json").read_text())
    scenes = a.scenes or sorted(s for s, sp in splits.items() if sp == a.split)
    rows = []
    for s in scenes:
        try:
            rows += one_scene(s, splits[s], a.gt, a.root, False if a.no_sam else a.sam_root, a.max_views)
        except Exception:                                                      # noqa: BLE001
            print("scene fail", s); traceback.print_exc()
    (a.root / f"rows_{a.split}{a.tag}.json").write_text(json.dumps(rows, indent=1, default=float))


if __name__ == "__main__":
    main()
