"""segbench anatomy: WHY is a lifted-cloud instance segmentation poor?  Per-item IoU-loss decomposition against GT.

    python -m eval.segbench_anatomy --runs RUNS/C0 --dump DUMP/food_stock --scenes LIST --manifest M.json --out OUT
        [--tol-mm 6] [--gt-full] [--sam-thresh 0.3] [--no-evidence]

Uses the scorer's own definition (eval.segbench_score.score_scene: GT points take the label of the nearest pred point within tol).
For every GT item i and its best-IoU pred j the loss 1-IoU = (|G\\A| + |A\\G|)/|G u A| (G = item GT points, A = GT points assigned to j) is
split exactly into
  FN (G\\A):  fn_uncov   no lifted point within tol (cloud coverage gap)
              fn_bg*     covered by a lifted point labelled background (raw lift label 0 / 254 container / 253 clutter)
              fn_other   covered by a point labelled with another instance
  FP (A\\G):  fp_252 table, fp_253 clutter, fp_254 container, fp_item another GT item
and, with the SAM 3 dump (evidence), each fn_bg*/fp_* term is split by whether the 2D masks already agree: ev = fraction of the frames
that see the lifted point (same depth gate as the lift) in which it falls inside the SAM union (name prompt + generic prompt >= sam-thresh)
of item i.  FN with ev < 0.5 = 2D miss, ev >= 0.5 = lift loss;  FP with ev >= 0.5 = 2D leak, ev < 0.5 = lift spill.
The same decomposition is computed for the ORACLE labelling (every lifted point takes the GT label of its nearest GT point within
`--oracle-tol-mm`), which is the ceiling set by the cloud + scorer tolerance, so (baseline - oracle) is the avoidable part.
Also: coverage vs tol, pred-domain precision (GT class under the item's own lifted points), scorer sensitivity to tol and to density
(random 50% of pred / of GT), a density-free voxel IoU and a coverage-normalised IoU, per-frame 2D mask IoU vs gt/masks.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from eval import segbench_score as SB

NAN = float("nan")
FN_BG = ("fn_bg0", "fn_bg254", "fn_bg253")
BASE_CATS = ("fn_uncov", "fn_bg0", "fn_bg254", "fn_bg253", "fn_other", "fp_252", "fp_253", "fp_254", "fp_item")
EV_CATS = tuple("%s_%s" % (c, s) for c in FN_BG for s in ("2dmiss", "lift", "noview")) + \
    tuple("%s_%s" % (c, s) for c in ("fp_252", "fp_253", "fp_254", "fp_item") for s in ("2dleak", "lift", "noview"))


# ---------------------------------------------------------------- geometry helpers
def load_lift_raw(npz):
    """-> xyz (N,3) float32, raw lift label (N,) int32 (0 bg, k>0 instance, 253 clutter, 254 container)."""
    z = np.load(npz, allow_pickle=False)
    return np.asarray(z["xyz"], np.float32), np.asarray(z["lift_label"]).astype(np.int32)


def seg_label(raw):
    return np.where((raw > 0) & (raw < 252), raw, 0).astype(np.int32)


def item_heights(gxyz, glab, ids):
    """Extent of each item along the table normal (m); table = GT label 252, plane by SVD.  NaN without table points."""
    t = gxyz[glab == 252]
    out = {i: NAN for i in ids}
    if len(t) < 50:
        return out
    c = t.mean(0)
    n = np.linalg.svd(t - c, full_matrices=False)[2][-1]
    for i in ids:
        p = gxyz[glab == i]
        if len(p) > 5:
            h = (p - c) @ n
            out[i] = float(np.percentile(h, 99) - np.percentile(h, 1))
    return out


def fit_shift(gxyz, glab, px, tree=None, iters=15, gate=0.02, per_class=2000, seed=0):
    """Translation-only ICP of the GT cloud onto the lifted cloud (GT used only for evaluation).  Every GT class (item / container / table)
    is weighted equally so the table plane does not dominate the lateral components.  -> shift (3,) m to ADD to the GT points."""
    rng = np.random.default_rng(seed)
    tree = tree if tree is not None else cKDTree(px)
    sel = np.concatenate([rng.choice(np.flatnonzero(glab == c), min(int((glab == c).sum()), per_class), replace=False) for c in np.unique(glab)])
    G = np.asarray(gxyz[sel], np.float64)
    cls = glab[sel]
    wc = np.zeros(len(sel))
    for c in np.unique(cls):
        wc[cls == c] = 1.0 / (cls == c).sum()
    sh = np.zeros(3)
    for _ in range(iters):
        dd, nn = tree.query(G + sh)
        m = dd < gate
        if m.sum() < 50:
            break
        step = ((px[nn[m]] - (G[m] + sh)) * wc[m, None]).sum(0) / wc[m].sum()
        sh = sh + step
        if np.linalg.norm(step) < 1e-5:
            break
    return sh


def decompose(gl, d, nn, plab, raw, tol, i, j, ev=None):
    """IoU-loss pieces (fractions of the union) for GT item id i vs pred id j (0 = none).  ev: per-lifted-point evidence array (NaN = no view) or None.
    Returns dict with iou, union, n_g, n_a and BASE_CATS (+EV_CATS when ev is given)."""
    cov = d <= tol
    assign = np.where(cov, plab[nn], 0)
    G = gl == i
    A = (assign == j) if j > 0 else np.zeros(len(gl), bool)
    inter = int((G & A).sum())
    union = int((G | A).sum())
    rawn = raw[nn]
    fn = G & ~A
    fp = A & ~G
    out = {"n_g": int(G.sum()), "n_a": int(A.sum()), "union": union, "iou": inter / max(union, 1)}
    cnt = {"fn_uncov": fn & ~cov, "fn_other": fn & cov & (assign > 0) & (assign != j),
           "fn_bg0": fn & cov & (assign == 0) & (rawn == 0), "fn_bg254": fn & cov & (assign == 0) & (rawn == 254),
           "fn_bg253": fn & cov & (assign == 0) & (rawn == 253),
           "fp_252": fp & (gl == 252), "fp_253": fp & (gl == 253), "fp_254": fp & (gl == 254),
           "fp_item": fp & (gl < 252) & (gl != i)}
    for k, m in cnt.items():
        out[k] = float(m.sum()) / max(union, 1)
    if ev is not None:
        e = ev[nn]
        for c in FN_BG + ("fp_252", "fp_253", "fp_254", "fp_item"):
            m = cnt[c]
            hi, lo, nv = (e >= 0.5), (e < 0.5), ~np.isfinite(e)
            a, b = ("2dmiss", "lift") if c in FN_BG else ("2dleak", "lift")
            if c in FN_BG:                                       # missing: evidence low -> 2D missed it
                out["%s_2dmiss" % c] = float((m & lo).sum()) / max(union, 1)
                out["%s_lift" % c] = float((m & hi).sum()) / max(union, 1)
            else:                                                # spill: evidence high -> 2D leaked it
                out["%s_2dleak" % c] = float((m & hi).sum()) / max(union, 1)
                out["%s_lift" % c] = float((m & lo).sum()) / max(union, 1)
            out["%s_noview" % c] = float((m & nv).sum()) / max(union, 1)
    return out


def sub_scene(gt, pred, tol_mm, rng, frac_pred=1.0, frac_gt=1.0):
    g = gt
    if frac_gt < 1:
        k = rng.random(len(gt["label"])) < frac_gt
        g = {**gt, "xyz": gt["xyz"][k], "label": gt["label"][k]}
    p = pred
    if frac_pred < 1:
        k = rng.random(len(pred["label"])) < frac_pred
        p = {**pred, "xyz": pred["xyz"][k], "label": pred["label"][k]}
    return SB.score_scene(g, p, tol_mm, auto_contacts=False)["scene"]["miou"]


def voxel_iou(gxyz, gl, i, pxyz, plab, j, vox):
    def keys(x):
        k = np.floor(np.asarray(x, np.float64) / vox).astype(np.int64)
        return set(map(tuple, np.unique(k, axis=0))) if len(k) else set()
    G = keys(gxyz[gl == i])
    P = keys(pxyz[plab == j]) if j > 0 else set()
    return len(G & P) / max(len(G | P), 1)


# ---------------------------------------------------------------- 2D evidence from the SAM dump
def sam_union(rb, fi, prompts, thresh, hw):
    m = np.zeros(hw, bool)
    for p in prompts:
        if p not in rb.pi:
            continue
        masks, sc = rb.detect(fi, p)
        if len(sc):
            sel = sc >= thresh
            if sel.any():
                m |= masks[sel].any(0)
    return m


def mask_ious(gtm, rb, fi, name, hw, thresh):
    """2D IoU of GT mask gtm (bool, hw) with SAM name-prompt detections: union >= thresh, top-score det, best det over all scores."""
    masks, sc = rb.detect(fi, name) if name in rb.pi else (np.zeros((0,) + tuple(hw), bool), np.zeros(0))
    g = gtm.sum()

    def iou(m):
        return float((m & gtm).sum()) / max(float((m | gtm).sum()), 1.0)
    if not len(sc):
        return dict(iou_union=0.0, iou_top=0.0, iou_best=0.0, rec_union=0.0, prec_union=NAN, n_det=0)
    sel = sc >= thresh
    u = masks[sel].any(0) if sel.any() else np.zeros(hw, bool)
    return dict(iou_union=iou(u), iou_top=iou(masks[int(np.argmax(sc))]), iou_best=max(iou(m) for m in masks),
                rec_union=float((u & gtm).sum()) / max(float(g), 1.0), prec_union=(float((u & gtm).sum()) / u.sum() if u.any() else NAN),
                n_det=int(sel.sum()))


def evidence(sd, dump_npz, pts, items, thresh, min_gt_px=100):
    """-> ev {item_id: (len(pts),) fraction in [0,1] / NaN}, gt_ev {item_id: ...} (same with the GT instance mask), rows2d [per item per frame dicts]."""
    from PIL import Image

    from foodscan.labels import visible_indices
    from foodscan.loader import Scan
    from foodscan.sam_replay import ReplayBackend
    scan = Scan(sd, poses="arkit")
    rb = ReplayBackend(dump_npz)
    ids = [int(it["id"]) for it in items]
    names = {int(it["id"]): it.get("name") for it in items}
    nv = np.zeros(len(pts))
    hit = {i: np.zeros(len(pts)) for i in ids}
    ghit = {i: np.zeros(len(pts)) for i in ids}
    rows2d = []
    for fi_k, fr in enumerate(scan.frames):
        f = rb.idx["frames"].get(str(fi_k))
        if f is None:
            continue
        hw = tuple(f["hw"])
        gpath = Path(sd) / "gt" / "masks" / ("%06d.png" % fr.index)
        gm = np.asarray(Image.open(gpath).resize((hw[1], hw[0]), Image.NEAREST)) if gpath.exists() else None
        if len(pts):
            idx, mu, mv, _ = visible_indices(fr, pts, hw)
            nv[idx] += 1
        for i in ids:
            nm = names[i]
            um = sam_union(rb, fi_k, [nm, "food"], thresh, hw)
            if len(pts) and len(idx):
                hit[i][idx] += um[mv, mu]
                if gm is not None:
                    ghit[i][idx] += (gm[mv, mu] == i)
            if gm is not None and (gm == i).sum() >= min_gt_px:
                r = mask_ious(gm == i, rb, fi_k, nm, hw, thresh)
                gtm = gm == i
                gen = sam_union(rb, fi_k, ["food"], thresh, hw)
                r.update(frame=fr.index, item_id=i, gt_px=int(gtm.sum()), rec_generic=float((gen & gtm).sum()) / max(float(gtm.sum()), 1.0))
                rows2d.append(r)
    with np.errstate(invalid="ignore", divide="ignore"):
        ev = {i: np.where(nv > 0, hit[i] / nv, np.nan) for i in ids}
        gev = {i: np.where(nv > 0, ghit[i] / nv, np.nan) for i in ids}
    return ev, gev, rows2d


# ---------------------------------------------------------------- per scene
def analyse_scene(scene, mrec, runs, dump_dir, tol_mm=6.0, oracle_tol_mm=6.0, gt_visible=True, sam_thresh=0.3, use_evidence=True, seed=0, align=False, write_aligned=None):
    sd = Path(mrec["scan_dir"])
    gt = SB.load_gt(sd, gt_visible)
    gfull = SB.load_gt(sd, False)
    p, kind = SB.find_pred(runs, scene)
    if p is None:
        print("WARN: no pred for", scene, file=sys.stderr)
        return [], {}, []
    px, raw = load_lift_raw(p) if kind == "lift" else (None, None)
    if px is None:
        raise SystemExit("anatomy needs <scene>.lift.npz runs (raw 253/254 labels)")
    plab = seg_label(raw)
    pred = {"xyz": px, "label": plab, "instances": {}}
    shift = np.zeros(3)
    if align:                                   # move GT into the lifted frame (removes the scene's rigid GT<->lift registration offset)
        shift = fit_shift(gfull["xyz"], gfull["label"], px)
        gt = {**gt, "xyz": gt["xyz"] + shift.astype(np.float32)}
        gfull = {**gfull, "xyz": gfull["xyz"] + shift.astype(np.float32)}
    if align and write_aligned:                 # lifted cloud moved by -shift = back into the (unshifted) GT frame, scorer-ready
        SB.save_seg(Path(write_aligned) / scene, {"xyz": (px - shift.astype(np.float32)), "label": plab, "instances": {}})
    tol = tol_mm / 1000
    gx, gl = gt["xyz"], gt["label"]
    ids = [int(it["id"]) for it in gt["items"]]
    rep = SB.score_scene(gt, pred, tol_mm, auto_contacts=False)
    rows_sc = {r["item_id"]: r for r in rep["items"]}

    d, nn = cKDTree(px).query(gx)
    # oracle labelling of the lifted cloud (GT labels transferred from the nearest FULL-GT point within oracle tol)
    do, no = cKDTree(gfull["xyz"]).query(px)
    gl_full = gfull["label"]
    olab_raw = np.where(do <= oracle_tol_mm / 1000, gl_full[no], 0).astype(np.int32)
    olab = seg_label(olab_raw)
    oraw = np.where(np.isin(olab_raw, (253, 254)), olab_raw, 0).astype(np.int32)
    opred = {"xyz": px, "label": olab, "instances": {}}
    orep = SB.score_scene(gt, opred, tol_mm, auto_contacts=False)
    orows = {r["item_id"]: r for r in orep["items"]}

    # evidence
    ev = gev = None
    rows2d = []
    dump_npz = Path(dump_dir) / (scene + ".npz") if dump_dir else None
    if use_evidence and dump_npz is not None and dump_npz.exists():
        # lifted points near any item GT point are the only ones that matter
        item_pts = gx[gl < 252]
        near = np.flatnonzero(cKDTree(item_pts).query(px, distance_upper_bound=0.03)[0] < np.inf) if len(item_pts) else np.zeros(0, int)
        evs, gevs, rows2d = evidence(sd, dump_npz, px[near], gt["items"], sam_thresh)
        ev, gev = {}, {}
        for i in ids:
            e = np.full(len(px), np.nan); e[near] = evs[i]; ev[i] = e
            g = np.full(len(px), np.nan); g[near] = gevs[i]; gev[i] = g

    hts = item_heights(gx, gl, ids)
    rng = np.random.default_rng(seed)
    sens = {"scene": scene, "kind": mrec.get("kind"), "stratum": mrec.get("stratum"), "shift_mm": float(np.linalg.norm(shift) * 1000)}
    for t in (4, 6, 10):
        sens["miou_t%d" % t] = SB.score_scene(gt, pred, t, auto_contacts=False)["scene"]["miou"]
        dt_, nt_ = cKDTree(gfull["xyz"]).query(px)
        ol = seg_label(np.where(dt_ <= t / 1000, gl_full[nt_], 0))
        sens["oracle_t%d" % t] = SB.score_scene(gt, {"xyz": px, "label": ol, "instances": {}}, t, auto_contacts=False)["scene"]["miou"]
    sens["miou_pred50"] = sub_scene(gt, pred, tol_mm, rng, 0.5, 1.0)
    sens["miou_gt50"] = sub_scene(gt, pred, tol_mm, rng, 1.0, 0.5)
    sens["oracle_pred50"] = sub_scene(gt, opred, tol_mm, rng, 0.5, 1.0)
    sens["oracle_gt50"] = sub_scene(gt, opred, tol_mm, rng, 1.0, 0.5)
    sens["n_lift_pts"] = len(px)
    sens["n_gt_item_pts"] = int((gl < 252).sum())
    sens["n_lift_item_pts"] = int(((plab > 0)).sum())

    # GT-point -> cloud distance for coverage
    rows = []
    gtree = cKDTree(gx)
    for it in gt["items"]:
        i = int(it["id"])
        sr = rows_sc[i]
        j = sr["best_pred"] if sr["best_pred"] != "" else 0
        j = int(j)
        G = gl == i
        r = {"scene": scene, "kind": mrec.get("kind"), "stratum": mrec.get("stratum"), "item_id": i, "name": it.get("name"),
             "volume_ml": it.get("volume_ml"), "height_m": hts[i], "outcome": sr["outcome"], "best_iou": sr["best_iou"],
             "miou_item": sr["iou"], "oracle_best_iou": orows[i]["best_iou"], "oracle_outcome": orows[i]["outcome"], "best_pred": j}
        for t in (4, 6, 10):
            r["cov_%dmm" % t] = float((d[G] <= t / 1000).mean()) if G.any() else NAN
        dec = decompose(gl, d, nn, plab, raw, tol, i, j, ev[i] if ev else None)
        r.update({k: v for k, v in dec.items()})
        jo = int(orows[i]["best_pred"]) if orows[i]["best_pred"] != "" else 0
        dec_o = decompose(gl, d, nn, olab, oraw, tol, i, jo)
        r.update({"o_" + k: v for k, v in dec_o.items()})
        # oracle labelling evaluated on the SAME cloud => keeps the same d/nn (cloud unchanged)
        # recall / precision in GT domain
        cov = d <= tol
        assign = np.where(cov, plab[nn], 0)
        A = (assign == j) if j > 0 else np.zeros(len(gl), bool)
        tp = float((G & A).sum())
        r["recall"] = tp / max(G.sum(), 1)
        r["precision"] = tp / max(A.sum(), 1) if A.any() else NAN
        r["recall_covered"] = tp / max((G & cov).sum(), 1)
        r["iou_covered"] = tp / max(((G & cov) | A).sum(), 1)
        r["iou_voxel"] = voxel_iou(gx, gl, i, px, plab, j, tol)
        # pred-domain: GT class under the item's own lifted points
        if j > 0:
            mine = plab == j
            dd, nr = gtree.query(px[mine], distance_upper_bound=tol)
            okk = np.isfinite(dd)
            cls = np.where(okk, gl[np.minimum(nr, len(gl) - 1)], -1)
            n = max(len(cls), 1)
            r.update(pd_n=len(cls), pd_item=float((cls == i).sum()) / n, pd_other_item=float(((cls > 0) & (cls < 252) & (cls != i)).sum()) / n,
                     pd_252=float((cls == 252).sum()) / n, pd_253=float((cls == 253).sum()) / n, pd_254=float((cls == 254).sum()) / n,
                     pd_none=float((cls == -1).sum()) / n)
            if ev:
                e = ev[i][mine]
                r["pd_ev_item"] = float(np.nanmean(e[cls == i])) if (cls == i).any() and np.isfinite(e[cls == i]).any() else NAN
                r["pd_ev_nonitem"] = float(np.nanmean(e[cls != i])) if (cls != i).any() and np.isfinite(e[cls != i]).any() else NAN
        # density: lifted pts vs GT pts near the item
        near_n = int(((cKDTree(gx[G]).query(px, distance_upper_bound=tol)[0] < np.inf)).sum()) if G.any() else 0
        r["lift_pts_near_item"] = near_n
        r["lift_per_gt"] = near_n / max(G.sum(), 1)
        if ev and G.any():
            msk = G & cov
            r["gt_ev_med"] = float(np.nanmedian(gev[i][nn[msk]])) if msk.any() else NAN
            r["sam_ev_med"] = float(np.nanmedian(ev[i][nn[msk]])) if msk.any() else NAN
        rows.append(r)
    for r2 in rows2d:
        r2.update(scene=scene, kind=mrec.get("kind"), stratum=mrec.get("stratum"))
    return rows, sens, rows2d


# ---------------------------------------------------------------- aggregation
def _ratio(rows, num_fn, den_fn, B=2000):
    """scene-clustered bootstrap of sum(num)/sum(den)."""
    sc = sorted({r["scene"] for r in rows})
    pos = {s: k for k, s in enumerate(sc)}
    n = np.zeros(len(sc)); dn = np.zeros(len(sc))
    for r in rows:
        a, b = num_fn(r), den_fn(r)
        if a == a and b == b:
            n[pos[r["scene"]]] += a; dn[pos[r["scene"]]] += b
    return SB.boot_ratio(n, dn, B)


def _fmt(t):
    return "%.3f [%.3f, %.3f]" % t if t[0] == t[0] else "n/a"


def loss_table(rows, B=2000, ev=True):
    """-> markdown + dict: share of total IoU loss per cause (ratio of sums over items, scene bootstrap CI), absolute mean contribution."""
    cats = list(BASE_CATS)
    out, md = {}, ["| cause | share of IoU loss [95% CI] | mean loss per item | oracle-floor share |", "|---|---|---|---|"]
    n_items = max(len(rows), 1)
    tot = lambda r: 1 - r["best_iou"]
    totoracle = sum(1 - r["oracle_best_iou"] for r in rows)
    base_tot = sum(tot(r) for r in rows)
    lst = []
    for c in cats:
        sh = _ratio(rows, lambda r, c=c: r[c], tot, B)
        mean = sum(r[c] for r in rows) / n_items
        fl = sum(r["o_" + c] for r in rows) / max(base_tot, 1e-12)
        lst.append((sh[0], c, sh, mean, fl))
    for _, c, sh, mean, fl in sorted(lst, key=lambda x: -(x[0] if x[0] == x[0] else -1)):
        md.append("| %s | %s | %.4f | %.3f |" % (c, _fmt(sh), mean, fl))
        out[c] = {"share": sh, "mean": mean, "oracle_floor_share": fl}
    md.append("| (sum of listed causes) | %.3f | %.4f | %.3f |" % (sum(x[0] for x in lst if x[0] == x[0]), sum(x[3] for x in lst), sum(x[4] for x in lst)))
    md.append("| total 1-best_iou | 1 | %.4f | oracle-labelling total loss %.4f (mean per item) |" % (base_tot / n_items, totoracle / n_items))
    if ev and rows and EV_CATS[0] in rows[0]:
        md += ["", "Evidence split (share of total IoU loss):", "", "| cause | share [95% CI] | mean loss per item |", "|---|---|---|"]
        lst2 = []
        for c in EV_CATS:
            sh = _ratio(rows, lambda r, c=c: r[c], tot, B)
            lst2.append((sh[0], c, sh, sum(r[c] for r in rows) / n_items))
        for _, c, sh, m in sorted(lst2, key=lambda x: -(x[0] if x[0] == x[0] else -1)):
            md.append("| %s | %s | %.4f |" % (c, _fmt(sh), m))
    return "\n".join(md), out


def group_md(rows, keyfn, B=1000):
    keys = sorted({keyfn(r) for r in rows}, key=str)
    md = ["| group | n items | mean best IoU [CI] | oracle best IoU | recall | precision | cov@6mm | fn_uncov | fn_bg* | fn_other | fp_* |", "|" + "---|" * 11]
    for k in keys:
        rs = [r for r in rows if keyfn(r) == k]
        m = lambda f: float(np.nanmean([r[f] for r in rs]))
        iou = _ratio(rs, lambda r: r["best_iou"], lambda r: 1.0, B)
        md.append("| %s | %d | %s | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f | %.3f |" % (
            k, len(rs), _fmt(iou), m("oracle_best_iou"), m("recall"), m("precision"), m("cov_6mm"), m("fn_uncov"),
            sum(np.mean([r[c] for r in rs]) for c in FN_BG), m("fn_other"), sum(np.mean([r[c] for r in rs]) for c in ("fp_252", "fp_253", "fp_254", "fp_item"))))
    return "\n".join(md)


def terciles(vals):
    v = np.array([x for x in vals if x == x])
    return (float(np.percentile(v, 33.3)), float(np.percentile(v, 66.7))) if len(v) >= 3 else (0, 0)


def summarize(rows, sens, rows2d, B=2000):
    md = ["# segbench anatomy", "", "items %d, scenes %d" % (len(rows), len({r["scene"] for r in rows})), ""]
    md += ["## IoU-loss decomposition (best-IoU pred per item; shares of sum(1-best_iou))", "", loss_table(rows, B)[0], ""]
    for title, fn in (("kind", lambda r: r["kind"]), ("outcome", lambda r: r["outcome"]), ("stratum", lambda r: r["stratum"]),
                      ("n_gt_items in scene", lambda r: str(sum(1 for x in rows if x["scene"] == r["scene"])))):
        md += ["## by " + title, "", group_md(rows, fn), ""]
    h1, h2 = terciles([r["height_m"] for r in rows])
    md += ["## by item height above table (terciles %.1f / %.1f mm)" % (h1 * 1000, h2 * 1000), "",
           group_md(rows, lambda r: "h<%.0fmm" % (h1 * 1000) if r["height_m"] < h1 else ("h<%.0fmm" % (h2 * 1000) if r["height_m"] < h2 else "h>=%.0fmm" % (h2 * 1000))), ""]
    s1, s2 = terciles([r["volume_ml"] for r in rows if r["volume_ml"]])
    md += ["## by item volume (terciles %.0f / %.0f ml)" % (s1, s2), "",
           group_md(rows, lambda r: "vol<%.0fml" % s1 if (r["volume_ml"] or 0) < s1 else ("vol<%.0fml" % s2 if (r["volume_ml"] or 0) < s2 else "vol>=%.0fml" % s2)), ""]
    if sens:
        md += ["## scorer sensitivity (scene-mean mIoU)", "", "| setting | baseline | oracle labelling |", "|---|---|---|"]
        mm = lambda k: float(np.nanmean([s[k] for s in sens]))
        for t in (4, 6, 10):
            md.append("| tol %d mm | %.3f | %.3f |" % (t, mm("miou_t%d" % t), mm("oracle_t%d" % t)))
        md.append("| tol 6, 50%% random lifted points | %.3f | %.3f |" % (mm("miou_pred50"), mm("oracle_pred50")))
        md.append("| tol 6, 50%% random GT points | %.3f | %.3f |" % (mm("miou_gt50"), mm("oracle_gt50")))
        md += ["", "cloud: median lifted pts %d, GT item pts %d, lifted pts labelled as instances %d (per scene)" % (
            np.median([s["n_lift_pts"] for s in sens]), np.median([s["n_gt_item_pts"] for s in sens]), np.median([s["n_lift_item_pts"] for s in sens])), ""]
    md += ["## coverage and alternative IoU definitions (item means)", "", "| quantity | mean |", "|---|---|"]
    for k in ("cov_4mm", "cov_6mm", "cov_10mm", "recall", "recall_covered", "precision", "best_iou", "iou_covered", "iou_voxel", "oracle_best_iou", "lift_per_gt",
              "pd_item", "pd_other_item", "pd_252", "pd_253", "pd_254", "pd_none", "sam_ev_med", "gt_ev_med", "pd_ev_item", "pd_ev_nonitem"):
        vals = [r[k] for r in rows if k in r and r[k] == r[k]]
        if vals:
            md.append("| %s | %.3f (n=%d) |" % (k, np.mean(vals), len(vals)))
    if rows2d:
        md += ["", "## 2D SAM 3 mask quality vs gt/masks (per item-frame, GT area >= 100 px, thresh = sam-thresh)", "", "| quantity | mean | median | frac < 0.5 |", "|---|---|---|---|"]
        for k in ("iou_union", "iou_top", "iou_best", "rec_union", "prec_union", "rec_generic"):
            v = np.array([r[k] for r in rows2d if r[k] == r[k]])
            if len(v):
                md.append("| %s | %.3f | %.3f | %.3f |" % (k, v.mean(), np.median(v), (v < 0.5).mean()))
        by = {}
        for r in rows2d:
            by.setdefault((r["scene"], r["item_id"]), []).append(r["iou_union"])
        v = np.array([np.median(x) for x in by.values()])
        md.append("| per-item median over frames of iou_union | %.3f | %.3f | %.3f |" % (v.mean(), np.median(v), (v < 0.5).mean()))
        for kd in sorted({r["kind"] for r in rows2d}, key=str):
            v = np.array([r["iou_union"] for r in rows2d if r["kind"] == kd])
            md.append("| iou_union, %s | %.3f | %.3f | %.3f |" % (kd, v.mean(), np.median(v), (v < 0.5).mean()))
    return "\n".join(md)


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader()
        for r in rows:
            w.writerow(r)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--runs", required=True, help="dir with <scene>.lift.npz (or one subdir level below)")
    ap.add_argument("--dump", default=None, help="dir with <scene>.npz SAM 3 dumps (for the 2D evidence)")
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tol-mm", type=float, default=6.0)
    ap.add_argument("--oracle-tol-mm", type=float, default=6.0)
    ap.add_argument("--gt-full", action="store_true", help="use full GT instead of visible-only")
    ap.add_argument("--sam-thresh", type=float, default=0.3)
    ap.add_argument("--no-evidence", action="store_true")
    ap.add_argument("--write-aligned", default=None, help="with --align: dir for <scene>.seg.npz of the lifted cloud shifted into the GT frame (for eval.segbench_score)")
    ap.add_argument("--align", action="store_true", help="diagnostic: translate GT by a per-scene ICP shift onto the lifted cloud first")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    man = SB.load_manifest(a.manifest)
    rows, sens, rows2d = [], [], []
    for s in SB.parse_scenes(a.scenes):
        r, se, r2 = analyse_scene(s, man[s], a.runs, a.dump, a.tol_mm, a.oracle_tol_mm, not a.gt_full, a.sam_thresh, not a.no_evidence, align=a.align, write_aligned=a.write_aligned)
        rows += r; rows2d += r2
        if se:
            sens.append(se)
        print("done", s, len(r), flush=True)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "items.csv", rows)
    write_csv(out / "scenes.csv", sens)
    if rows2d:
        write_csv(out / "frames2d.csv", rows2d)
    (out / "summary.md").write_text(summarize(rows, sens, rows2d, a.boot))
    print((out / "summary.md").read_text()[:3000])


if __name__ == "__main__":
    main()
