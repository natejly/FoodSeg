"""Lift cross-labelling on the synthetic pilot, direct measurement (pose condition G = exact GT poses, GT 2D instance masks).

    python -m eval.sam3d_synth_leakage ROOT_G SYNTH_ROOT OUT_DIR [--worst 3]

ROOT_G = a sam3d_synth_drift root of condition G (scans/<scene>/{lift.npz,result.json,masks}), SYNTH_ROOT = nvpilot_v3 (split/scans/<scene>).
Masks: sam3d_synth_drift.setup() downscales the GT instance masks (gt/masks, visible-only) to 960x720 and foodscan.labels.lift_for_meal
(stock call, repair + cos weights) consumes those, so 2D segmentation error is excluded by construction.
Per item i, over fused points whose nearest GT surface point (<= 3 mm, after the scene ICP into the pipeline frame) belongs to i:
  out_food = fraction labelled another food item, out_bg = labelled 0/table/container/clutter; and
  in_food  = fraction of points labelled i whose nearest GT point is another food item.
Stacking: over i's 2 mm footprint cells, the fraction where another item's GT surface reaches higher than i's (neighbour above the victim).
Also re-derives diag9's returned_label_not_item bucket and splits it by what labels the fused points in the cell actually carry.
Writes OUT_DIR/leakage.json (+ worst-item figures: per view RGB, lift-consumed GT mask, GT amodal mask of the victim, lift labels projected).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from foodscan.labels import project
from foodscan.loader import Scan
from foodscan.volume import Plane
from eval.sam3d_synth_prep import gt_support

CELL = 0.002
food = lambda a: (np.asarray(a) > 0) & (np.asarray(a) < 252)                              # noqa: E731


def cellkey(P, ub, vb):
    return [tuple(k) for k in np.floor(np.c_[P @ ub, P @ vb] / CELL).astype(int)]


def seen_in_clean(p, scan, clean):
    """number of views in which GT point p is visible in the noise-free depth."""
    n = 0
    for fr, c in zip(scan.frames, clean):
        u, v, zc = project(p[None], fr.K_depth, fr.T_wc)
        ui, vi = int(np.floor(u[0] + .5)), int(np.floor(v[0] + .5))
        if zc[0] > .05 and 0 <= ui < 256 and 0 <= vi < 192 and abs(c[vi, ui] - zc[0]) < .012:
            n += 1
    return n


def scene(root, sdroot, sc, split):
    sd = sdroot / split / "scans" / sc
    cl = root / "scans" / sc
    res = json.loads((cl / "result.json").read_text()); lz = np.load(cl / "lift.npz")
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"]); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    sup = gt_support(sd, pl, (R, t)); ub, vb = pl.basis()
    z = np.load(sd / "gt/points.npz"); X, L = (z["xyz"].astype(float) - t) @ R, z["label"].astype(int)
    xyz, lab = lz["xyz"], lz["lift_label"].astype(int)
    ids = [it["id"] for it in res["items"]]
    d, j = cKDTree(X).query(xyz)
    ngt = np.where(d <= 0.003, L[j], -1)
    H = pl.height(X) - sup.height_at(X)
    cellmax, cells_i = {}, {}                                                             # per cell: max height per food item
    for k, h, l in zip(cellkey(X, ub, vb), H, L):
        if 0 < l < 252:
            m = cellmax.setdefault(k, {}); m[l] = max(m.get(l, -9), h)
    for k, m in cellmax.items():
        for l in m:
            cells_i.setdefault(l, []).append(k)
    items = []
    for i in ids:
        mi, li = ngt == i, lab == i
        row = dict(scene=sc, split=split, id=i, n_pts=int(mi.sum()), n_lab=int(li.sum()))
        if mi.any():
            lm = lab[mi]
            row["out_food"] = float((food(lm) & (lm != i)).mean()); row["out_bg"] = float((~food(lm)).mean()); row["own"] = float((lm == i).mean())
            vals, cnt = np.unique(lm[food(lm) & (lm != i)], return_counts=True)
            row["leak_to"] = {int(a): int(b) for a, b in zip(vals, cnt)}
        if li.any():
            row["in_food"] = float((food(ngt[li]) & (ngt[li] != i)).mean())
        cs = cells_i.get(i, [])
        over = [{l for l, hm in cellmax[k].items() if l != i and hm > cellmax[k][i] + 0.001} for k in cs]
        row["footprint_cells"] = len(cs)
        row["stack_frac_any"] = float(sum(bool(o) for o in over) / max(len(cs), 1))
        by = {}
        for o in over:
            for l in o:
                by[int(l)] = by.get(int(l), 0) + 1
        row["stack_by"] = {l: n / max(len(cs), 1) for l, n in by.items()}
        items.append(row)
    # diag9 returned_label_not_item bucket, split by the labels of the fused points near the missing cell's height
    scan = Scan(cl, poses="arkit")
    clean = [np.fromfile(sd / "gt/depth_clean" / f"{f.index:06d}.f32", dtype="<f4").reshape(192, 256) for f in scan.frames]
    obs = [f.masked_depth(min_conf=1) for f in scan.frames]
    ha = pl.height(xyz) - sup.height_at(xyz); keep = np.nonzero(ha > 0.001)[0]
    kx = cellkey(xyz[keep], ub, vb); af = {}
    for k, h, l in zip(kx, ha[keep], lab[keep]):
        af.setdefault(k, []).append((h, l))
    b = dict(vol=0.0, other_food=0.0, bg_or_zero=0.0, gt_nbr_above=0.0, cells=0,
             lost_total=0.0, lost_stacked=0.0, lost_never_visible=0.0, lost_cross_label=0.0, lost_edge_sampling=0.0, lost_other=0.0)
    for i in ids:
        Gi = X[L == i]
        hG = pl.height(Gi) - sup.height_at(Gi); top = {}
        for k, h, idx in zip(cellkey(Gi, ub, vb), hG, range(len(Gi))):
            if k not in top or h > top[k][0]:
                top[k] = (h, idx)
        F = sup.points_above(xyz[lab == i], 0.001); tf = set(cellkey(F, ub, vb))
        for k, (h, idx) in top.items():
            if h <= 0.001 or k in tf:
                continue
            v = h * CELL * CELL * 1e6; b["lost_total"] += v
            stacked = (
                any(l != i and hm > cellmax[k][i] + 0.001 for l, hm in cellmax[k].items()))
            if stacked:                       # a neighbour's GT surface lies above the victim in this cell: no visible top
                b["lost_stacked"] += v
            p = Gi[idx]; s_clean = s_obs = False
            for fr, c, o in zip(scan.frames, clean, obs):
                u, v_, zc = project(p[None], fr.K_depth, fr.T_wc)
                ui, vi = int(np.floor(u[0] + .5)), int(np.floor(v_[0] + .5))
                if zc[0] > .05 and 0 <= ui < 256 and 0 <= vi < 192:
                    if abs(c[vi, ui] - zc[0]) < .012: s_clean = True
                    if s_clean and o[vi, ui] > 0 and abs(o[vi, ui] - zc[0]) < .012: s_obs = True
            near = [ll for hh, ll in af.get(k, []) if abs(hh - h) < .01]
            if s_clean and s_obs and near:    # diag9 returned_label_not_item, split by what the labels really are
                b["vol"] += v; b["cells"] += 1
                if any(food([ll])[0] and ll != i for ll in near): b["other_food"] += v
                else: b["bg_or_zero"] += v
                if stacked: b["gt_nbr_above"] += v
            if stacked:
                continue
            if not s_clean: b["lost_never_visible"] += v
            elif s_obs and near and any(food([ll])[0] and ll != i for ll in near): b["lost_cross_label"] += v
            elif s_obs and not near: b["lost_edge_sampling"] += v
            else: b["lost_other"] += v         # clean-visible but never returned (LiDAR dropout), or the returned points carry label 0 / non-food
    return items, b, dict(pl=pl, sup=sup, X=X, L=L, xyz=xyz, lab=lab, ngt=ngt, scan=scan, clean=clean, sd=sd, cl=cl)


def diagnose(row, ctx):
    """For a worst item: cause split of its leaked points (stacking / sparse-view / other)."""
    i = row["id"]; xyz, lab, ngt, X, L, pl, sup = ctx["xyz"], ctx["lab"], ctx["ngt"], ctx["X"], ctx["L"], ctx["pl"], ctx["sup"]
    ub, vb = pl.basis()
    sel = np.nonzero((ngt == i) & (lab != i) & food(lab))[0]
    if not len(sel):
        return {}
    H = pl.height(X) - sup.height_at(X); cm = {}
    for k, h, l in zip(cellkey(X, ub, vb), H, L):
        if 0 < l < 252:
            m = cm.setdefault(k, {}); m[l] = max(m.get(l, -9), h)
    hp = pl.height(xyz[sel]) - sup.height_at(xyz[sel])      # stacking: a GT point of the labelling item j, same 2 mm cell, lies above the point
    under = np.array([cm.get(k, {}).get(int(l), -9) > h + 0.002 for k, h, l in zip(cellkey(xyz[sel], ub, vb), hp, lab[sel])])
    gts = X[L == i]; tg = cKDTree(gts)
    sub = np.random.default_rng(0).permutation(len(sel))[:150]
    nviews = np.array([seen_in_clean(gts[tg.query(xyz[sel[q]])[1]], ctx["scan"], ctx["clean"]) for q in sub])
    return dict(n_leaked=int(len(sel)), frac_under_neighbour=float(under.mean()), frac_seen_le1_views=float((nviews <= 1).mean()),
                median_views_seen=float(np.median(nviews)), frac_not_under_and_seen_ge2=float((~under[sub] & (nviews >= 2)).mean()))


def figure(row, ctx, out, nview=3):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    i, sd, cl, scan = row["id"], ctx["sd"], ctx["cl"], ctx["scan"]
    am = {int(p.stem): p for p in (sd / "gt/amodal").glob("*.npz")}
    cand = []
    for f in scan.frames:
        if f.index in am:
            ids = list(np.load(am[f.index])["ids"])
            if i in ids:
                cand.append((int(np.unpackbits(np.load(am[f.index])["masks"][ids.index(i)], -1).sum()), f.index))
    frames = [fi for _, fi in sorted(cand, reverse=True)[:nview]] or [f.index for f in scan.frames[:nview]]
    xyz, lab, ngt = ctx["xyz"], ctx["lab"], ctx["ngt"]
    cmap = plt.get_cmap("tab10"); show = np.nonzero((ngt == i) | (lab == i))[0]
    fig, ax = plt.subplots(len(frames), 4, figsize=(17, 3.9 * len(frames)), squeeze=False)
    for r, fi in enumerate(frames):
        fr = next(f for f in scan.frames if f.index == fi)
        rgb = np.asarray(Image.fromarray(fr.rgb()).resize((960, 720)))
        m = np.asarray(Image.open(cl / "masks" / f"{fi:06d}.png"))
        vis = np.zeros((*m.shape, 3), np.uint8)
        for l in np.unique(m[m > 0]):
            vis[m == l] = (np.array(cmap(int(l) % 10)[:3]) * 255).astype(np.uint8)
        vis[m == i] = (255, 255, 0)
        a = np.zeros((720, 960), bool)
        if fi in am:
            z = np.load(am[fi]); ids = list(z["ids"])
            if i in ids:
                a = np.asarray(Image.fromarray(np.unpackbits(z["masks"][ids.index(i)], -1)[:, :1920].astype(np.uint8) * 255).resize((960, 720), Image.NEAREST)) > 0
        ov = rgb.copy(); ov[a] = (0.5 * ov[a] + 0.5 * np.array([255, 0, 0])).astype(np.uint8)
        u, v, zc = project(xyz[show], fr.K_depth, fr.T_wc); u, v = u * 960 / 256, v * 720 / 192
        o = np.argsort(-zc); o = o[zc[o] > 0.05]; ls = lab[show][o]
        cols = [(.1, .8, .1) if l == i else (1, 0, 0) if 0 < l < 252 else (.5, .5, .5) for l in ls]
        ax[r, 0].imshow(rgb); ax[r, 1].imshow(vis); ax[r, 2].imshow(ov)
        ax[r, 3].imshow((rgb * 0.4).astype(np.uint8)); ax[r, 3].scatter(u[o], v[o], s=1.5, c=cols, marker="s", linewidths=0)
        for c, t in enumerate((f"f{fi} RGB", "2D masks fed to lift (GT, victim yellow)", "GT amodal mask of victim (red)", "lift labels: pts near victim GT or labelled victim (green own, red other food, grey bg)")):
            ax[r, c].set_title(t, fontsize=8); ax[r, c].axis("off")
    fig.suptitle(f"{row['scene']} item {i}: out_food {row.get('out_food', 0):.2f}, stack_frac {row['stack_frac_any']:.2f}, leak_to {row.get('leak_to')}", fontsize=10)
    fig.tight_layout(); fig.savefig(out / f"{row['scene']}_i{i}.png", dpi=90); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path); ap.add_argument("synth", type=Path); ap.add_argument("out", type=Path)
    ap.add_argument("--worst", type=int, default=3); ap.add_argument("--min-pts", type=int, default=150)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    rows, B, ctxs = [], {}, {}
    for sc in sorted(p.name for p in (a.root / "scans").iterdir() if (p / "lift.npz").exists()):
        split = next(s for s in ("val", "test") if (a.synth / s / "scans" / sc).exists())
        it, b, ctx = scene(a.root, a.synth, sc, split)
        rows += it; ctxs[sc] = ctx
        for k, v in b.items(): B[k] = B.get(k, 0.0) + v
        print(sc, len(it), flush=True)
    ok = [r for r in rows if r["n_pts"] >= a.min_pts and "out_food" in r]
    worst = sorted(ok, key=lambda r: -r["out_food"])[:a.worst]
    for w in worst:
        w["diagnosis"] = diagnose(w, ctxs[w["scene"]]); figure(w, ctxs[w["scene"]], a.out)
    q = lambda k, f: float(f([r[k] for r in ok if k in r]))                               # noqa: E731
    tot = sum(r["n_pts"] for r in ok)
    summ = dict(n_items=len(ok), out_food_median=q("out_food", np.median), out_food_mean=q("out_food", np.mean), out_food_max=q("out_food", np.max),
                out_food_p90=float(np.percentile([r["out_food"] for r in ok], 90)),
                pooled_out_food=sum(r["out_food"] * r["n_pts"] for r in ok) / tot, pooled_out_bg=sum(r["out_bg"] * r["n_pts"] for r in ok) / tot,
                in_food_median=q("in_food", np.median), in_food_mean=q("in_food", np.mean), in_food_max=q("in_food", np.max),
                frac_items_stacked_gt10pct=float(np.mean([r["stack_frac_any"] > 0.10 for r in ok])),
                n_items_out_food_gt5pct=int(sum(r["out_food"] > .05 for r in ok)), diag9_returned_label_not_item_split_ml=B)
    (a.out / "leakage.json").write_text(json.dumps(dict(summary=summ, worst=worst, items=rows), indent=1, default=float))
    print(json.dumps(summ, indent=1)); print(json.dumps(worst, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
