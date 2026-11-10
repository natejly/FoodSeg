"""Method f (visual hull x LiDAR height map) on nvpilot_v3 val+test: old carve rule vs depth-aware rule, plus why-it-survives diagnostics.
    python method_f_fix_eval.py ROOT GT OUT.json [--shard k n] [--figs scene,scene] [--repo R]
Items rebuilt as in sam3d_bias_diag (same plane/support/Pit); f needs no SAM 3D, so d_ml for h is taken from the old diag rows."""
from __future__ import annotations
import argparse, json, sys, traceback
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path); ap.add_argument("gt", type=Path); ap.add_argument("out", type=Path)
ap.add_argument("--shard", type=int, nargs=2, default=(0, 1)); ap.add_argument("--figs", default="")
ap.add_argument("--only", default="")
ap.add_argument("--repo", type=Path, required=True)
A = ap.parse_args()
for p in (A.repo / "pipeline/eval/sam3d_real", A.repo / "pipeline/eval/sam3d_real/improve", A.repo / "pipeline", A.repo):
    sys.path.insert(0, str(p))
from pipeline.foodscan.volume import Plane          # noqa: E402
from common import Item                             # noqa: E402
from eval.sam3d_synth_prep import gt_support        # noqa: E402
import fusion as FU                                 # noqa: E402


def gt_occ(grid, Gp, cell=0.003, tol=0.002):
    """Approximate GT solid on the grid: per 3 mm (u,v) cell [min h, max h] of the GT surface points, footprint closed/filled."""
    uvh = grid.to_uvh(Gp); k = int(round(cell / grid.p))
    sh = tuple(int(np.ceil(s / k)) for s in grid.shape[:2])
    ij = np.floor((uvh[:, :2] - grid.o[:2]) / cell).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < sh[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < sh[1])
    top = np.full(sh, -np.inf); bot = np.full(sh, np.inf)
    np.maximum.at(top, tuple(ij[ok].T), uvh[ok, 2]); np.minimum.at(bot, tuple(ij[ok].T), uvh[ok, 2])
    has = np.isfinite(top)
    foot = ndi.binary_fill_holes(ndi.binary_closing(has, iterations=2))
    _, (ni, nj) = ndi.distance_transform_edt(~has, return_indices=True)
    top, bot = top[ni, nj], bot[ni, nj]
    ci = (np.arange(grid.shape[0]) // k).clip(0, sh[0] - 1); cj = (np.arange(grid.shape[1]) // k).clip(0, sh[1] - 1)
    T_, B_, F_ = (a[np.ix_(ci, cj)] for a in (top, bot, foot))
    H = (np.arange(grid.shape[2]) + .5) * grid.p + grid.o[2]
    return F_[:, :, None] & (H[None, None, :] >= B_[:, :, None] - tol) & (H[None, None, :] <= T_[:, :, None] + tol)


def one_scene(scene, split):
    sd, cl = A.gt / split / "scans" / scene, A.root / "scans" / scene
    gt, res = json.loads((sd / "gt.json").read_text()), json.loads((cl / "result.json").read_text())
    lift = np.load(cl / "lift.npz"); xyz, lab = lift["xyz"].astype(float), lift["lift_label"]
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"])); n, d = plane.normal, plane.d
    z = np.load(sd / "gt/points.npz"); Gall, Glab = z["xyz"].astype(float), z["label"]
    R0, t0 = np.array(res["reg_R"]), np.array(res["reg_t"]); Gp_all = (Gall - t0) @ R0
    sup = gt_support(sd, plane, (R0, t0))
    env_by_id = {it["id"]: it for it in res["items"]}
    food_ids = sorted(int(i) for i in np.unique(Glab) if 0 < i < 252)
    frames = []
    for line in open(cl / "frames.jsonl"):
        r = json.loads(line)
        if r.get("trackingState") != "normal" or not (cl / "masks" / f"{r['index']:06d}.png").exists():
            continue
        K = np.array(r["intrinsics"], float) * 0.5; K[2, 2] = 1
        dp = cl / "depth" / f"{r['index']:06d}.f32"
        D = np.fromfile(dp, np.float32).reshape(r["depthHeight"], r["depthWidth"]) if dp.exists() else None
        frames.append((r["index"], np.array(r["transform"], float) @ FU.ARKIT_TO_CV, K, np.array(Image.open(cl / "masks" / f"{r['index']:06d}.png")), D))
    rows, items = [], {}
    for it in gt["items"]:
        iid = int(it["id"])
        if iid not in env_by_id or (Glab == iid).sum() < 100:
            continue
        P1 = sup.points_above(xyz[lab == iid], min_height=0.001)
        hs_med = float(np.median(sup.height_at(P1))) if len(P1) else 0.0
        pl_h = lambda X: X @ n + d - hs_med                                      # noqa: E731
        Pit = P1[pl_h(P1) > 0.002]
        if len(Pit) >= 50:
            Pit = Pit[np.linalg.norm(Pit - np.median(Pit, 0), axis=1) < 0.15]
        if len(Pit) < 50:
            continue
        item = Item(scene, f"i{iid}", it["volume_ml"], None, n, d - hs_med, Pit)
        grid = FU.Grid(item); N = len(grid.world)
        areas = {f[0]: int((f[3] == iid).sum()) for f in frames}
        am = np.median([a for a in areas.values() if a > 0])
        valid = {i for i, a in areas.items() if a >= max(500, 0.2 * am)}
        others = [i for i in food_ids if i != iid]
        V = {m: np.zeros(N, np.uint16) for m in ("old", "new")}; S = {m: np.zeros(N, np.uint16) for m in V}
        noth = np.zeros(N, np.uint16)
        for idx, T, K, labm, depth in frames:
            if idx not in valid:
                continue
            for m, tol in (("old", None), ("new", 0.01)):
                FU.OTHER_TOL = tol
                ok, dist, oth = FU.view_carve(grid.world, T, K, labm, iid, others, depth)
                S[m] += ok; V[m] += ok & (dist > FU.DEF_D)
            noth += oth
        FU.OTHER_TOL = 0.01
        ext = FU.extrude_occ(grid, item)
        hull = {m: FU.largest_cc(FU.hull_occ(grid, {FU.DEF_D: V[m]}, S[m], FU.DEF_D, frac=FU.FRAC)) for m in V}
        P_oth = xyz[np.isin(lab, others)].astype(float)
        excl = FU.other_items_occ(grid, P_oth)
        hull["ex"] = FU.largest_cc(FU.hull_occ(grid, {FU.DEF_D: V["new"]}, S["new"], FU.DEF_D, frac=FU.FRAC) & ~excl)
        row = dict(scene=scene, split=split, item=iid, name=it["name"], gt_ml=it["volume_ml"], n_food=len(food_ids), n_valid=len(valid),
                   hull_old_ml=grid.vol_ml(hull["old"]), hull_new_ml=grid.vol_ml(hull["new"]), hull_ex_ml=grid.vol_ml(hull["ex"]), f_ex_ml=grid.vol_ml(hull["ex"] & ext),
                   f_old_ml=grid.vol_ml(hull["old"] & ext), f_new_ml=grid.vol_ml(hull["new"] & ext), hm_ml=FU.hm_volume(grid, item))
        # diagnostics: GT occupancy of this item / the other items, why do hull voxels outside the GT item survive
        own = gt_occ(grid, Gp_all[Glab == iid]); row["gt_occ_ml"] = grid.vol_ml(own)
        own_t = ndi.binary_dilation(own, iterations=2)
        oth_occ = np.zeros(grid.shape, bool)
        for j in others:
            if (Glab == j).sum() >= 100:
                oth_occ |= gt_occ(grid, Gp_all[Glab == j])
        cat = {}
        for m in ("old", "new", "ex"):
            h = hull[m]; out = h & ~own_t
            nf = noth.reshape(grid.shape); sn = S["old"].reshape(grid.shape)
            row[f"{m}_in_gt_ml"] = grid.vol_ml(h & own_t)
            row[f"{m}_out_in_other_ml"] = grid.vol_ml(out & oth_occ)
            row[f"{m}_out_free_ml"] = grid.vol_ml(out & ~oth_occ)
            row[f"{m}_out_seen_on_other_ml"] = grid.vol_ml(out & (nf > 0))
            row[f"{m}_out_never_seen_ml"] = grid.vol_ml(out & (nf == 0) & (sn == 0))
            row[f"{m}_out_silhouette_ml"] = grid.vol_ml(out & (nf == 0) & (sn > 0))
        # new hull: GT-inside voxels wrongly carved
        row["new_gt_lost_ml"] = grid.vol_ml(own & ~hull["new"]); row["ex_gt_lost_ml"] = grid.vol_ml(own & ~hull["ex"]); row["old_gt_lost_ml"] = grid.vol_ml(own & ~hull["old"])
        rows.append(row)
        print(scene, iid, it["name"], {k: round(row[k], 1) for k in ("gt_ml", "hull_old_ml", "hull_new_ml", "f_old_ml", "f_new_ml", "f_ex_ml")}, flush=True)
        if scene in A.figs.split(","):
            items[iid] = (grid, hull, own, oth_occ, noth.reshape(grid.shape), it["name"])
    if items:
        figure(scene, items)
    return rows


def figure(scene, items):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cols = ["#2ca02c", "#d62728", "#ff7f0e", "#7f7f7f", "#1f77b4", "#9467bd"]
    names = ["GT item (kept)", "in neighbour's GT (survived)", "outside GT, seen on other food, survives both rules", "outside GT, other", "carved only by depth rule", "carved only by other-item exclusion"]
    fig, ax = plt.subplots(len(items), 3, figsize=(13, 4.2 * len(items)), squeeze=False)
    for r, (iid, (g, hull, own, oth_occ, noth, name)) in enumerate(items.items()):
        o, nw = hull["old"], hull["new"]
        c = np.full(o.shape, -1, np.int8)
        own_t = ndi.binary_dilation(own, iterations=2)
        c[o & ~own_t & ~oth_occ] = 3
        c[o & ~own_t & oth_occ] = 1
        c[o & ~own_t & ~nw & (noth > 0)] = 4
        c[o & ~own_t & nw & ~hull["ex"]] = 5
        c[o & ~own_t & nw & (noth > 0)] = 2
        c[o & ~own_t & nw & ~hull["ex"]] = 5
        c[o & own_t] = 0
        for a, (ax_, nm) in zip(ax[r], ((2, "top (u,v)"), (1, "side (u,h)"), (0, "side (v,h)"))):
            prio = np.where(c >= 0, 1, 0)
            # show the worst category along the projection axis: order of display priority
            order = [0, 3, 4, 5, 2, 1]
            img = np.full([s for i, s in enumerate(o.shape) if i != ax_], -1, np.int8)
            for k in order:
                img = np.where((c == k).any(ax_), k, img)
            rgb = np.ones(img.shape + (3,))
            for k in range(6):
                rgb[img == k] = matplotlib.colors.to_rgb(cols[k])
            a.imshow(np.transpose(rgb, (1, 0, 2)), origin="lower"); a.set_title(f"item {iid} {name}: {nm}", fontsize=8); a.axis("off")
    for k in range(6):
        ax[0, 0].plot([], [], "s", c=cols[k], label=names[k])
    ax[0, 0].legend(fontsize=6, loc="upper left")
    fig.suptitle(f"{scene}: old-rule hull voxels (hull_f10) coloured by GT / why they survive; blue = removed by depth rule, purple = by other-item exclusion", fontsize=9)
    fig.tight_layout(); A.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(A.out.parent / f"fig_{scene}.png", dpi=80); plt.close(fig)


def main():
    splits = json.loads((A.root / "split.json").read_text())
    scenes = sorted(s for s, sp in splits.items() if sp in ("val", "test"))
    if A.only:
        scenes = [s for s in scenes if s in A.only.split(",")]
    k, nsh = A.shard; rows = []
    for s in scenes[k::nsh]:
        try:
            rows += one_scene(s, splits[s])
        except Exception:                                                            # noqa: BLE001
            print("scene fail", s); traceback.print_exc()
        A.out.write_text(json.dumps(rows, default=float))


if __name__ == "__main__":
    main()
