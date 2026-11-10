"""Why is SAM 3D volume biased low on nvpilot_v3? Per-item / per-view diagnostics (CPU, thesis env, analysis only).

    python sam3d_bias_diag.py ROOT GT_ROOT OUT.json [--shard k n] [--repo REPO]
    (ROOT = data/sam3d_synth_v3, GT_ROOT = data/synth/nvpilot_v3; REPO = code tree, default s3d_repoA that produced rows_A)

Per GT item (val+test): H1 coverage of the GT footprint by the fused cloud, stacked fraction, fused-vs-GT extents, and the pm/ext
volume re-scaled with GT extents (gt_ext2 / gt_ext3) and with the GT convex hull (gthull); H2 mesh solidity vs GT solidity; H3 ICP
pose correction and the fraction of the (ext-scaled) mesh below the support; H4 mask pixel area and visible/amodal area; H5 the
real-sprint variants pm raw, pm/ext (a), SDF fusion (d), hull_f10 x heightmap (f), mean(d, f) (h) with the fusion.py code.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull, cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path); ap.add_argument("gt", type=Path); ap.add_argument("out", type=Path)
ap.add_argument("--shard", type=int, nargs=2, default=(0, 1))
ap.add_argument("--repo", type=Path, default=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36/s3d_repoA"))
A = ap.parse_args()
R_ = A.repo / "pipeline"
for p in (R_ / "eval/sam3d_real", R_ / "eval/sam3d_real/improve", R_ / "eval/sam3d_test", R_, A.repo):
    sys.path.insert(0, str(p))
from pipeline.foodscan.loader import Scan                      # noqa: E402
from pipeline.foodscan.volume import Plane                     # noqa: E402
from analyze_real import icp                                   # noqa: E402
from baseline import baseline_row                              # noqa: E402
from common import Frame, Item                                 # noqa: E402
from eval.sam3d_synth_prep import gt_support                   # noqa: E402
import fusion as FU                                            # noqa: E402

NAN = float("nan")
CELL = 0.002


def fusion_variants(cl, item, frames_meta, iid, food_ids):
    """Real-sprint variants (fusion.method) on a synth item: hull_f10 x heightmap (f), SDF fusion of re-seated pm/ext meshes (d), h."""
    out = {}
    grid = FU.Grid(item)
    labs = {}
    for idx, T, K in frames_meta:
        labs[idx] = np.array(Image.open(cl / "masks" / f"{idx:06d}.png"))
    areas = {i: int((labs[i] == iid).sum()) for i in labs}
    am = np.median([a for a in areas.values() if a > 0])
    valid = {i for i, a in areas.items() if a >= max(500, 0.2 * am)}
    out["n_valid_fr"] = len(valid)
    others = [i for i in food_ids if i != iid]
    N = len(grid.world)
    viol = np.zeros(N, np.uint16); seen = np.zeros(N, np.uint16)
    for idx, T, K in frames_meta:
        if idx not in valid:
            continue
        dp = cl / "depth" / f"{idx:06d}.f32"
        depth = np.fromfile(dp, np.float32).reshape(192, 256) if dp.exists() else None
        ok, dist, _ = FU.view_carve(grid.world, T, K, labs[idx], iid, others, depth)
        seen += ok; viol += ok & (dist > FU.DEF_D)
    V = {FU.DEF_D: viol}; S = seen
    hull10 = FU.largest_cc(FU.hull_occ(grid, V, S, FU.DEF_D, frac=FU.FRAC))
    hullk2 = FU.largest_cc(FU.hull_occ(grid, V, S, FU.DEF_D, FU.DEF_K))
    ext = FU.extrude_occ(grid, item)
    out["hull_f10_ml"] = grid.vol_ml(hull10); out["hull_k2_ml"] = grid.vol_ml(hullk2)
    out["heightmap_lidar_ml"] = FU.hm_volume(grid, item)
    out["f_ml"] = grid.vol_ml(hull10 & ext)
    occs = []
    for f in item.frames:
        try:
            pm = FU.place_mesh(f, item, "pm", "ext")
            if pm is not None:
                occs.append(FU.voxelise_mesh(grid, *pm))
        except Exception:                                                    # noqa: BLE001
            traceback.print_exc()
    out["n_fused_meshes"] = len(occs)
    if occs:
        pf = [grid.vol_ml(o) for o in occs]
        out["placed_median_ml"] = float(np.median(pf))
        if len(occs) >= 2:
            out["d_ml"] = grid.vol_ml(FU.fuse(occs, "sdf")); out["vote50_ml"] = grid.vol_ml(FU.fuse(occs, "vote50"))
            out["h_ml"] = 0.5 * (out["d_ml"] + out["f_ml"])
        out["f_ml_hull_only_ml"] = None
    return out


def cell_tops(Xp, hrel, lo, shape):
    """max support-relative height per 2 mm (u,v) cell (-inf where empty)."""
    t = np.full(shape, -np.inf)
    ij = np.floor((Xp - lo) / CELL).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < shape[1])
    np.maximum.at(t, (ij[ok, 0], ij[ok, 1]), hrel[ok])
    return t


def one_scene(scene, split):
    sd, cl = A.gt / split / "scans" / scene, A.root / "scans" / scene
    views, sam_dir = A.root / "views", A.root / "sam3d_out"
    gt, res = json.loads((sd / "gt.json").read_text()), json.loads((cl / "result.json").read_text())
    lift = np.load(cl / "lift.npz")
    xyz, lab = lift["xyz"].astype(float), lift["lift_label"]
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    n, d = plane.normal, plane.d
    ub, vb = plane.basis()
    z = np.load(sd / "gt/points.npz"); Gall, Glab = z["xyz"].astype(float), z["label"]
    R0, t0 = np.array(res["reg_R"]), np.array(res["reg_t"])
    Gp_all = (Gall - t0) @ R0                                             # GT world -> pipeline world
    sup = gt_support(sd, plane, (R0, t0))
    env_by_id = {it["id"]: it for it in res["items"]}
    food_ids = sorted(int(i) for i in np.unique(Glab) if 0 < i < 252)
    # per-item GT cell tops on one scene raster (stacking)
    foodm = (Glab > 0) & (Glab < 252)
    uv_all = np.c_[Gp_all @ ub, Gp_all @ vb]
    lo = uv_all[foodm].min(0) - 0.02
    shape = tuple(np.ceil((uv_all[foodm].max(0) + 0.02 - lo) / CELL).astype(int))
    hrel_all = sup.relative_height(Gp_all)
    tops = {i: cell_tops(uv_all[Glab == i], hrel_all[Glab == i], lo, shape) for i in food_ids}
    scan = Scan(cl, poses="arkit")
    frames_meta = []
    for line in open(cl / "frames.jsonl"):
        r = json.loads(line)
        if r.get("trackingState") != "normal" or not (cl / "masks" / f"{r['index']:06d}.png").exists():
            continue
        K = np.array(r["intrinsics"], float) * 0.5; K[2, 2] = 1
        frames_meta.append((r["index"], np.array(r["transform"], float) @ FU.ARKIT_TO_CV, K))
    rows = []
    for it in gt["items"]:
        iid = int(it["id"])
        if iid not in env_by_id:
            continue
        G = Gall[Glab == iid]
        if len(G) < 100:
            continue
        Gp = Gp_all[Glab == iid]
        row = dict(scene=scene, split=split, item=iid, name=it["name"], gt_ml=it["volume_ml"], gt_hull_json_ml=it.get("hull_volume_ml"),
                   gt_env_ml=it.get("volume_envelope_ml"), kind=(it.get("shape") or {}).get("kind"), vsf=it.get("visible_surface_frac"),
                   off_container=bool(it["off_container"]), n_food_items=len(food_ids))
        P1 = sup.points_above(xyz[lab == iid], min_height=0.001)
        hs_med = float(np.median(sup.height_at(P1))) if len(P1) else 0.0
        # ---------------- H1: coverage / stacking (support-relative cells)
        hg = hrel_all[Glab == iid]
        gtop = tops[iid]
        foot = gtop > 0.001
        row["gt_hm_cells"] = int(foot.sum())
        if len(P1):
            ft = cell_tops(np.c_[P1 @ ub, P1 @ vb], sup.relative_height(P1), lo, shape)
            fcov = ndi.binary_dilation(np.isfinite(ft), iterations=1)
            row["cov_cells"] = float((foot & fcov).sum() / max(foot.sum(), 1))
            w = np.where(foot, gtop, 0.0)
            row["cov_vol"] = float(w[fcov].sum() / max(w.sum(), 1e-12))
            both = foot & np.isfinite(ft) & (ft > 0)
            row["fused_top_over_gt_top"] = float(np.median(ft[both] / gtop[both])) if both.any() else NAN
            row["fused_nofill_hm_ml"] = float(np.where(both, ft, 0).sum() * CELL ** 2 * 1e6)
        oth = np.max([np.where(np.isfinite(tops[j]), tops[j], -1) for j in food_ids if j != iid], 0) if len(food_ids) > 1 else np.full(shape, -1.0)
        stk = foot & (oth > gtop + 0.001)
        row["stk_cell_frac"] = float(stk.sum() / max(foot.sum(), 1))
        row["stk_vol_frac"] = float(np.where(stk, gtop, 0).sum() / max(np.where(foot, gtop, 0).sum(), 1e-12))
        # ---------------- extents (flat support plane at the item's support level, like baseline_row)
        pl_h = lambda X: X @ n + d - hs_med                                      # noqa: E731
        Pit = P1[pl_h(P1) > 0.002]
        if len(Pit) >= 50:
            Pit = Pit[np.linalg.norm(Pit - np.median(Pit, 0), axis=1) < 0.15]
        if len(Pit) < 50:
            row["skip"] = "few points"; rows.append(row); continue
        Gt = Gp[pl_h(Gp) > 0.001]
        u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)

        def axis(X):
            xy = np.stack([X @ u2, X @ v2], 1)
            return np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
        axP, axG = axis(Pit), axis(Gt)
        ext1 = lambda X, a: float(np.ptp(np.percentile(np.stack([X @ u2, X @ v2], 1) @ a, [2, 98])) / 0.96)   # noqa: E731
        row.update(hP_cm=100 * float(np.percentile(pl_h(Pit), 99)), hG_cm=100 * float(np.percentile(pl_h(Gt), 99)),
                   LP_cm=100 * ext1(Pit, axP[0]), LG_cm=100 * ext1(Gt, axG[0]), LP2_cm=100 * ext1(Pit, axP[1]), LG2_cm=100 * ext1(Gt, axG[1]))
        # hull of the GT solid (surface pts) for the shape test
        try:
            hullG = ConvexHull(Gp).volume * 1e6
        except Exception:                                                           # noqa: BLE001
            hullG = NAN
        row["gt_hull_ml"] = hullG
        item = Item(scene, f"i{iid}", it["volume_ml"], None, n, d - hs_med, Pit)
        vfs = sorted(views.glob(f"{scene}__i{iid}__f*.npz"))
        row["n_views"] = len(vfs)
        # amodal data
        per = []
        for vf in vfs:
            if not (sam_dir / f"{vf.stem}__pm.npz").exists():
                continue
            f = Frame(vf.stem.split("__f")[-1], vf, sam_dir)
            f.item = item
            item.frames.append(f)
            rec = dict(frame=int(f.id), mask_px=int(f.mask.sum()))
            try:
                am = sd / "gt/amodal" / f"{int(f.id):06d}.npz"
                if am.exists():
                    a = np.load(am); ids = list(a["ids"])
                    if iid in ids:
                        k = ids.index(iid); w = int(a["width"])
                        full = np.unpackbits(a["masks"][k], axis=1)[:, :w].sum()
                        vis = (np.array(Image.open(sd / "gt/masks" / f"{int(f.id):06d}.png")) == iid).sum()
                        rec["amodal_px_full"], rec["vis_px_full"] = int(full), int(vis)
                        rec["vis_over_amodal"] = float(vis / max(full, 1))
                s = f.sam("pm")
                b = baseline_row(f, item, "pm")
                Vm = np.asarray(s.mesh.vertices)
                Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
                Qw = f.sam_to_world(Qs, s, b["conv"]); c = Qw.mean(0)
                Vraw = f.sam_to_world(Vm, s, b["conv"])
                lv = s.local_vol * 1e6
                rec.update(raw_ml=b["raw"], ext_ml=b["extent_matched"], ext_scale=b["ext_scale_rel"], pose_scale=s.scale, lidar_h_cm=b["lidar_h_cm"],
                           lidar_len_cm=b["lidar_len_cm"], mesh_h_cm=b["mesh_h_cm"], mesh_len_cm=b["mesh_len_cm"])
                hM = float(np.ptp(Qw @ n))
                # GT-extent rescales (same formula as baseline_row but with the GT solid's extents)
                hG = float(np.percentile(pl_h(Gt), 99)); hP = float(np.percentile(pl_h(Pit), 99))
                LMg = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ axG[0]))
                LG = ext1(Gt, axG[0])
                rec["s_gt2"] = float(np.sqrt(hG / hM * LG / LMg))
                rp = [ext1(Gt, axG[i]) / float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ axG[i])) for i in range(2)]
                rec["s_gt3"] = float((rp[0] * rp[1] * hG / hM) ** (1 / 3))
                rec["gt_ext2_ml"] = lv * (s.scale * rec["s_gt2"]) ** 3
                rec["gt_ext3_ml"] = lv * (s.scale * rec["s_gt3"]) ** 3
                rec["raw_h_ratio"] = hM / hG; rec["raw_L_ratio"] = LMg / LG
                rec["ext_h_ratio"] = hM * b["ext_scale_rel"] / hG; rec["ext_L_ratio"] = LMg * b["ext_scale_rel"] / LG
                # GT-hull match: scale the pm mesh so its convex hull equals the GT hull; solidity comparison
                hullM = ConvexHull(Vraw).volume * 1e6
                rec["mesh_hull_raw_ml"] = hullM
                rec["gthull_ml"] = b["raw"] * hullG / hullM
                rec["mesh_solidity"] = b["raw"] / hullM
                # H3: ICP correction + clipping of the ext-scaled mesh
                Vw = (Vraw - c) * b["ext_scale_rel"] + c; Qx = (Qw - c) * b["ext_scale_rel"] + c
                _, Ri, ti, resid = icp(Qx, None, Pit, n, d - hs_med)
                Va = Vw @ Ri.T + ti
                rec["icp_rot_deg"] = float(np.degrees(np.arccos(np.clip((np.trace(Ri) - 1) / 2, -1, 1))))
                rec["icp_shift_mm"] = float(1e3 * np.linalg.norm(ti)); rec["icp_shift_up_mm"] = float(1e3 * ti @ n); rec["icp_resid_mm"] = float(resid * 1e3)
                mesh = trimesh.Trimesh(Va, s.mesh.faces, process=False)
                vox = mesh.voxelized(0.002).fill()
                pts = vox.points
                rec["vox_ml"] = float(len(pts) * 0.002 ** 3 * 1e6)
                rec["clip_frac_flat"] = float((pl_h(pts) < 0).mean())
                rec["clip_frac_sup"] = float((sup.relative_height(pts) < -0.001).mean())
                # mesh xy footprint overlap with GT footprint (pose correctness)
                gtc = Gt[:, :]; mxy = np.stack([pts @ u2, pts @ v2], 1); gxy = np.stack([gtc @ u2, gtc @ v2], 1)
                rec["mesh_c_off_mm"] = float(1e3 * np.linalg.norm(mxy.mean(0) - gxy.mean(0)))
                per.append(rec)
            except Exception:                                                        # noqa: BLE001
                print("view fail", vf.stem); traceback.print_exc()
        row["n_sam_ok"] = len(per); row["views"] = per
        if per:
            for k in sorted({k for r in per for k in r if k not in ("frame",)}):
                v = [r[k] for r in per if k in r and r[k] is not None and np.isfinite(r[k])]
                if v:
                    row[f"med_{k}"] = float(np.median(v))
        try:
            if len(item.frames) >= 1:
                row["fusion"] = fusion_variants(cl, item, frames_meta, iid, food_ids)
        except Exception:                                                            # noqa: BLE001
            traceback.print_exc()
        rows.append(row)
        print(scene, iid, row["name"], {k: round(row[k], 2) for k in ("gt_ml", "med_ext_ml", "med_raw_ml", "cov_vol", "stk_cell_frac") if k in row}, flush=True)
    return rows


def main():
    splits = json.loads((A.root / "split.json").read_text())
    scenes = sorted(s for s, sp in splits.items() if sp in ("val", "test"))
    k, nsh = A.shard
    rows = []
    for s in scenes[k::nsh]:
        try:
            rows += one_scene(s, splits[s])
        except Exception:                                                            # noqa: BLE001
            print("scene fail", s); traceback.print_exc()
        A.out.write_text(json.dumps(rows, default=float))
    A.out.write_text(json.dumps(rows, default=float))


if __name__ == "__main__":
    main()
