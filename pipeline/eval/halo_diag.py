"""Depth edge-halo diagnosis on the two real scans (read-only; needs eval.halo_prep first).

  OMP_NUM_THREADS=1 python -m eval.halo_diag SCAN          (from pipeline/)   -> results/error_budget/halo_diag/<scan>.halo.json, <scan>.frames.csv

Per frame, per item (kiwi / sweet potato), for raw ARKit and refined poses:
  step 1  fraction of native 256x192 depth pixels whose back-projected point is > t mm above the fitted table plane, versus signed distance
          (native depth pixels) from the RGB instance mask edge (mask 960x720 box-downsampled to the depth grid, >= 0.5 coverage = inside);
          halo excess width (px, mm) = sum over the outside ring (1..12 px) of (fraction above t - the same fraction far from any mask).
  step 2  ARKit confidence (conf/*.u8) versus distance, and ROC/AUC of confidence (and of local depth-edge strength) for 'bleed' pixels
          (1..3 px outside the mask and above the table by > t) against far table pixels.
  step 3  table-plane residual per view, scale/offset regression, between-view consistency of table heights in world cells, object height.
Neighbouring items / clutter (label 253) are excluded from an item's ring when closer than max(D+2, 4) px to them.
"""
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

os.environ.setdefault("EB_WORK", "/tmp/halo/work")
from eval import errbudget_real_run as R  # noqa: E402
from foodscan.loader import Scan  # noqa: E402

LABELS = {"20261017_212836_scan": {"kiwi": [1], "sweet potato": [2, 3]}, "20261017_213105_scan": {"sweet potato": [1], "kiwi": [2]}}
TS = (3, 5, 10)                       # mm
NB = np.arange(-4, 13)                # signed distance bins (px): <= 0 inside, 1..12 outside
OUT = Path(__file__).resolve().parents[2] / "results/error_budget/halo_diag"


class DF:
    """Minimal column store (the venv has no pandas): attribute columns are numpy arrays; df[bool mask] selects rows."""
    def __init__(self, rows=None, cols=None):
        if cols is None:
            keys = list(rows[0]) if rows else []
            cols = {k: np.array([r[k] for r in rows]) for k in keys}
        self.cols = cols

    def __getattr__(self, k):
        try:
            return self.__dict__["cols"][k]
        except KeyError:
            raise AttributeError(k)

    def __getitem__(self, m):
        if isinstance(m, str):
            return self.cols[m]
        return DF(cols={k: v[m] for k, v in self.cols.items()})

    def __len__(self):
        return len(next(iter(self.cols.values()))) if self.cols else 0

    def to_csv(self, path, extra=None):
        ks = list(self.cols) + list(extra or {})
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(ks)
            for i in range(len(self)):
                w.writerow([self.cols[k][i] if k in self.cols else extra[k] for k in ks])


def _q(a, q):
    return float(np.quantile(a, q))


def load_masks(scan, f):
    m = np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.index:06d}.png"))
    out = {"clutter": m == 253}
    out["any_food"] = (m > 0) & (m < 253)
    for name, ids in LABELS[scan].items():
        b = np.isin(m, ids).astype(np.uint8) * 255
        cov = np.asarray(Image.fromarray(b).resize((256, 192), Image.BOX), float) / 255
        out[name] = cov >= 0.5
    out["any_food"] = np.asarray(Image.fromarray(out["any_food"].astype(np.uint8) * 255).resize((256, 192), Image.BOX), float) >= 127
    out["clutter"] = np.asarray(Image.fromarray(out["clutter"].astype(np.uint8) * 255).resize((256, 192), Image.BOX), float) >= 127
    return out


def frame_geom(f, plane_n, plane_d):
    """Native-pixel geometry: height above plane h (m), observed depth z, predicted table depth zp, validity."""
    d = f.depth()
    K = f.K_depth
    v, u = np.mgrid[0:192, 0:256]
    ray = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones(u.shape)], -1)
    wray = ray @ f.T_cw[:3, :3].T
    slope = wray @ plane_n
    h0 = float(f.T_cw[:3, 3] @ plane_n + plane_d)
    h = h0 + d * slope
    ok_pred = slope < -1e-3
    zp = np.where(ok_pred, -h0 / np.where(ok_pred, slope, -1.0), np.nan)
    valid = np.isfinite(d) & (d > 0) & (d < 0.8)
    return d, h, zp, valid, h0, wray


def edge_strength(d, valid):
    """max |depth difference| to the 4 neighbours (valid neighbours only), metres."""
    g = np.zeros_like(d)
    dd = np.where(valid, d, np.nan)
    for ax in (0, 1):
        for sh in (1, -1):
            nb = np.roll(dd, sh, ax)
            g = np.fmax(g, np.nan_to_num(np.abs(dd - nb), nan=0.0))
    return g


class Acc:
    def __init__(self):
        self.n = np.zeros((2, len(NB)))                       # [conf2-only, all valid]
        self.above = np.zeros((2, len(TS), len(NB)))
        self.hsum = np.zeros((2, len(NB)))
        self.conf = np.zeros((len(NB), 3))
        self.hvals = {k: [] for k in (1, 2, 3, 5, 8)}         # mm samples (all valid) for medians
        self.base_n = np.zeros(2)
        self.base_above = np.zeros((2, len(TS)))
        self.roc = {"bleed": [], "far": [], "bleed_edge": [], "far_edge": []}


def run_pose(scan, poses, n, d_pl, items, sc, frames):
    accs = {it: Acc() for it in items}
    rows = []
    tab = []                                                  # per-frame table residuals
    cell = []                                                 # (cell i, cell j, frame, h mm) rows of table pixels
    obj_h = {it: [] for it in items}
    rng = np.random.default_rng(0)
    for f in frames:
        f.T_cw = poses[f.index]
        d, h, zp, valid, h0, wray = frame_geom(f, n, d_pl)
        conf = f.confidence()
        c2 = valid & (conf >= 2)
        M = load_masks(scan, f)
        food_any = M["any_food"]
        occupied = food_any | M["clutter"] | (np.asarray(Image.open(R.MASKS / scan / "masks" / f"{f.index:06d}.png").resize((256, 192), Image.NEAREST)) > 0)
        dist_occ = ndimage.distance_transform_edt(~occupied)
        far = valid & (dist_occ > 15)
        # ---- step 3: table residual (labels==0, > 15 px from any mask, |res| < 30 mm to drop walls / plate rim)
        res = (d - zp)                                       # m along the ray
        hm = h
        sel = far & np.isfinite(zp) & (np.abs(res) < 0.03)
        if sel.sum() > 500:
            tab.append(dict(frame=f.index, cam_h=h0, n=int(sel.sum()), res_med_mm=1e3 * float(np.median(res[sel])), res_mean_mm=1e3 * float(res[sel].mean()),
                            res_sd_mm=1e3 * float(res[sel].std()), res_mad_mm=1e3 * 1.4826 * float(np.median(np.abs(res[sel] - np.median(res[sel])))),
                            h_med_mm=1e3 * float(np.median(hm[sel])), zmean=float(d[sel].mean()),
                            # slope of residual vs depth within the view (scale error)
                            slope=float(np.polyfit(d[sel], res[sel], 1)[0]) if sel.sum() > 1000 else np.nan))
            pw = (f.T_cw[:3, 3][None] + d[sel][:, None] * wray[sel])
            ci = np.floor((pw @ np.array([1.0, 0, 0])) / 0.01).astype(int)   # world x,z cells of 1 cm (y is ~up for ARKit gravity-aligned worlds)
            cj = np.floor((pw @ np.array([0, 0, 1.0])) / 0.01).astype(int)
            cell.append(np.stack([ci, cj, np.full(len(ci), f.index), 1e3 * hm[sel]], 1)[::3])
        edge = edge_strength(d, valid)
        # far baseline for the fraction-above statistics
        base_n = np.array([(far & (conf >= 2)).sum(), far.sum()], float)
        base_ab = np.array([[((far & (conf >= 2)) & (h > 1e-3 * t)).sum() for t in TS], [(far & (h > 1e-3 * t)).sum() for t in TS]], float)
        h_orig = h
        for it in items:
            h = h_orig
            m = M[it]
            if m.sum() < 30:
                continue
            others = np.zeros_like(m)
            for o in items:
                if o != it:
                    others |= M[o]
            Dout = ndimage.distance_transform_edt(~m)
            Din = ndimage.distance_transform_edt(m)
            Do = ndimage.distance_transform_edt(~others) if others.any() else np.full(m.shape, 1e3)
            kb = np.where(m, 1 - np.round(Din).astype(int), np.round(Dout).astype(int))     # inside: 0, -1, ... ; outside: 1, 2, ...
            kb = np.clip(kb, NB[0], NB[-1])
            excl = (~m) & (Do <= np.maximum(Dout + 2, 4))
            band = valid & ~m & ~excl & (Dout > 12) & (Dout <= 20)                # local support reference: 12..20 px outside this item (plate / towel / table)
            if band.sum() < 100:
                continue
            hs = float(np.median(h[band]))                                        # support height (m, above the table plane) around this item in this view
            hr = h - hs                                                           # height above the LOCAL support
            base_n = np.array([(band & (conf >= 2)).sum(), band.sum()], float)
            base_ab = np.array([[((band & (conf >= 2)) & (hr > 1e-3 * t)).sum() for t in TS], [(band & (hr > 1e-3 * t)).sum() for t in TS]], float)
            h_tab, h = h, hr                                                      # everything below is relative to the local support
            A = accs[it]
            for si, vm in enumerate((c2, valid)):
                use = vm & ~excl & (kb >= NB[0]) & (kb <= NB[-1])
                kk = kb[use] - NB[0]
                A.n[si] += np.bincount(kk, minlength=len(NB))
                A.hsum[si] += np.bincount(kk, weights=h[use] * 1e3, minlength=len(NB))
                for ti, t in enumerate(TS):
                    A.above[si, ti] += np.bincount(kk, weights=(h[use] > 1e-3 * t), minlength=len(NB))
            use = valid & ~excl
            for ci_ in range(3):
                A.conf[:, ci_] += np.bincount(kb[use & (conf == ci_)] - NB[0], minlength=len(NB))
            for k in A.hvals:
                s2 = use & (kb == k)
                A.hvals[k].extend((1e3 * h[s2]).tolist())
            A.base_n += base_n
            A.base_above += base_ab
            # ROC samples (sub-sampled): bleed = ring 1..3 above the local support by > 10 mm; negatives = the 12..20 px support band
            ring = use & (kb >= 1) & (kb <= 3)
            bl = ring & (h > 0.010)
            fr = band
            if bl.sum():
                A.roc["bleed"].extend(conf[bl].tolist()); A.roc["bleed_edge"].extend((1e3 * edge[bl]).tolist())
            if fr.sum():
                idx = np.flatnonzero(fr.ravel())
                idx = rng.choice(idx, min(len(idx), 400), replace=False)
                A.roc["far"].extend(conf.ravel()[idx].tolist()); A.roc["far_edge"].extend((1e3 * edge.ravel()[idx]).tolist())
            # per-frame summary
            pts_mask = m & valid
            cen = (f.T_cw[:3, :3] @ np.array([0, 0, 1.0]))  # unused placeholder to keep flake quiet
            zc = float(np.median(d[pts_mask])) if pts_mask.any() else np.nan
            pw = f.T_cw[:3, 3][None] + d[pts_mask][:, None] * wray[pts_mask]
            centre = pw.mean(0) if len(pw) else np.full(3, np.nan)
            rel = f.T_cw[:3, 3] - centre
            dist = float(np.linalg.norm(rel))
            elev = float(np.degrees(np.arcsin(np.clip((rel @ n) / dist, -1, 1))))
            fxd = f.K_depth[0, 0]
            row = dict(frame=f.index, item=it, elev_deg=elev, dist_m=dist, z_med=zc, foot_mm=1e3 * zc / fxd, mask_px=int(m.sum()))
            ringall = (kb >= 1) & (kb <= 12) & ~excl
            for si, (nm, vm) in enumerate((("c2", c2), ("all", valid))):
                bn = max(base_n[si], 1)
                for ti, t in enumerate(TS):
                    b = base_ab[si, ti] / bn
                    sel2 = ringall & vm
                    exc = float((((h > 1e-3 * t) & sel2).sum() - b * sel2.sum()))
                    # excess pixels per unit of boundary length -> equivalent width in px
                    per = max(float((ndimage.binary_dilation(m) & ~m).sum()), 1.0)
                    row[f"w{t}_{nm}_px"] = exc / per
                    row[f"w{t}_{nm}_mm"] = exc / per * 1e3 * zc / fxd
                    row[f"areaexc{t}_{nm}"] = exc / m.sum()
            row["support_h_mm"] = 1e3 * hs
            prof = [float(np.median(1e3 * h[valid & (kb == k) & ~excl])) if (valid & (kb == k) & ~excl).sum() > 10 else np.nan for k in range(1, 9)]
            for k, v in enumerate(prof, 1):
                row[f"hrel_med_k{k}_mm"] = v
            row["inside_frac_gt5"] = float(((h > 5e-3) & m & valid).sum() / max(m.sum(), 1))
            rows.append(row)
            # object height (top of the item): 95th percentile of h inside the mask, all valid
            if pts_mask.any():
                obj_h[it].append(dict(frame=f.index, p95_mm=1e3 * float(np.percentile(h_tab[pts_mask], 95)), max_mm=1e3 * float(h_tab[pts_mask].max()), elev=elev,
                                      above_support_max_mm=1e3 * float(h[pts_mask].max()), support_mm=1e3 * hs))
    return accs, rows, tab, cell, obj_h


def auc(pos, neg):
    """P(score_pos > score_neg) + 0.5 ties, via ranks."""
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    r = allv.argsort().argsort().astype(float)
    # average ranks for ties
    from scipy.stats import rankdata
    r = rankdata(allv)
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def summarize(accs, rows, tab, cell, obj_h):
    out = {"items": {}, "table": {}}
    for it, A in accs.items():
        e = {"bins_px": NB.tolist()}
        for si, nm in enumerate(("conf2", "allvalid")):
            frac = A.above[si] / np.maximum(A.n[si][None], 1)
            e[nm] = {"n": A.n[si].tolist(), "median_free_mean_h_mm": (A.hsum[si] / np.maximum(A.n[si], 1)).round(2).tolist(),
                     **{f"frac_gt{t}": frac[ti].round(4).tolist() for ti, t in enumerate(TS)},
                     **{f"baseline_gt{t}": round(float(A.base_above[si, ti] / max(A.base_n[si], 1)), 4) for ti, t in enumerate(TS)}}
        e["conf_frac_by_bin"] = (A.conf / np.maximum(A.conf.sum(1, keepdims=True), 1)).round(3).tolist()
        e["median_h_mm_outside_ring"] = {str(k): (round(float(np.median(v)), 2), len(v)) if len(v) else None for k, v in A.hvals.items()}
        e["auc_low_conf_detects_bleed"] = auc(-np.array(A.roc["bleed"]), -np.array(A.roc["far"]))     # score = -conf
        e["auc_edge_strength_detects_bleed"] = auc(A.roc["bleed_edge"], A.roc["far_edge"])
        e["bleed_conf_dist"] = np.bincount(np.array(A.roc["bleed"], int), minlength=3).tolist() if len(A.roc["bleed"]) else None
        e["far_conf_dist"] = np.bincount(np.array(A.roc["far"], int), minlength=3).tolist() if len(A.roc["far"]) else None
        # ROC points for conf thresholds: pass-through = conf >= c
        pts = []
        b, fa = np.array(A.roc["bleed"]), np.array(A.roc["far"])
        for c in (1, 2):
            pts.append({"min_conf": c, "bleed_kept": float((b >= c).mean()) if len(b) else None, "far_kept": float((fa >= c).mean()) if len(fa) else None})
        e["conf_pass_rates"] = pts
        out["items"][it] = e
    # per-frame regressions
    df = DF(rows)
    out["frames"] = {}
    for it in accs:
        d = df[df.item == it]
        o = {"n_frames": int(len(d)), "foot_mm_median": float(np.median(d.foot_mm)), "dist_m_median": float(np.median(d.dist_m))}
        for key in ("w5_c2", "w10_c2", "w5_all", "w10_all", "w3_all"):
            o[key + "_px_median"] = float(np.median(d[key + "_px"])); o[key + "_mm_median"] = float(np.median(d[key + "_mm"]))
            o[key + "_px_iqr"] = [_q(d[key + "_px"], .25), _q(d[key + "_px"], .75)]
        for t in (5, 10):
            o[f"areaexc{t}_c2_median"] = float(np.median(d[f"areaexc{t}_c2"]))
        o["inside_frac_gt5_median"] = float(np.median(d.inside_frac_gt5))
        o["support_h_mm_median"] = float(np.median(d.support_h_mm))
        o["support_h_mm_p10_p90"] = [_q(d.support_h_mm, .1), _q(d.support_h_mm, .9)]
        o["hrel_profile_median_mm_k1_8"] = [float(np.nanmedian(d[f"hrel_med_k{k}_mm"])) for k in range(1, 9)]
        # elevation tertiles and correlations
        for col in ("elev_deg", "dist_m", "foot_mm", "mask_px"):
            o[f"corr_w5_c2_px_vs_{col}"] = float(np.corrcoef(d[col], d["w5_c2_px"])[0, 1])
            o[f"corr_w5_c2_mm_vs_{col}"] = float(np.corrcoef(d[col], d["w5_c2_mm"])[0, 1])
        bins = [(0, 25), (25, 45), (45, 65), (65, 91)]
        o["by_elev"] = {}
        for lo, hi in [(0, 25), (25, 45), (45, 65), (65, 91)]:
            q = d[(d.elev_deg >= lo) & (d.elev_deg < hi)]
            o["by_elev"][f"{lo}-{hi}"] = {"n": int(len(q))} | ({"w5_c2_px": float(np.median(q.w5_c2_px)), "w5_c2_mm": float(np.median(q.w5_c2_mm)), "w10_c2_px": float(np.median(q.w10_c2_px)),
                                                              "foot_mm": float(np.median(q.foot_mm))} if len(q) else {})
        out["frames"][it] = o
    # step 3 tables
    t = DF(tab)
    out["table"] = {"n_views": int(len(t)), "res_med_mm_mean": float(np.mean(t.res_med_mm)), "res_med_mm_sd_between_views": float(np.std(t.res_med_mm)),
                    "res_sd_mm_median": float(np.median(t.res_sd_mm)), "res_mad_mm_median": float(np.median(t.res_mad_mm)),
                    "slope_resid_vs_depth_mean": float(np.nanmean(t.slope)), "slope_resid_vs_depth_sd": float(np.nanstd(t.slope)),
                    "corr_view_offset_vs_cam_height": float(np.corrcoef(t.res_med_mm, t.cam_h)[0, 1]),
                    "offset_mm_per_m_cam_height": float(np.polyfit(t.cam_h, t.res_med_mm, 1)[0]),
                    "cam_h_range_m": [float(np.min(t.cam_h)), float(np.max(t.cam_h))]}
    # between-view consistency of table heights in 1 cm world cells
    c = np.concatenate(cell)
    key = (c[:, 0].astype(np.int64) * 100003 + c[:, 1].astype(np.int64)) * 1000 + c[:, 2].astype(np.int64)
    uk, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    mean = np.bincount(inv, weights=c[:, 3]) / cnt                       # mean height of each (cell, frame)
    ckey = uk // 1000
    keep = cnt >= 3
    ck, cinv = np.unique(ckey[keep], return_inverse=True)
    m = mean[keep]
    n_f = np.bincount(cinv)
    mu = np.bincount(cinv, weights=m) / n_f
    sdv = np.sqrt(np.bincount(cinv, weights=(m - mu[cinv]) ** 2) / np.maximum(n_f - 1, 1))
    sdv = sdv[n_f >= 5]
    out["table"]["between_view_cell_height_sd_mm"] = {"median": float(np.median(sdv)), "mean": float(np.mean(sdv)), "n_cells": int(len(sdv))}
    out["object_height_mm"] = {it: ({"p95_inside_mask_median": float(np.median([x["p95_mm"] for x in v])), "max_inside_mask_p90": float(np.percentile([x["max_mm"] for x in v], 90)),
                                     "max_inside_mask_median": float(np.median([x["max_mm"] for x in v])),
                                     "p95_top_views_elev>60_median": float(np.median([x["p95_mm"] for x in v if x["elev"] > 60])) if any(x["elev"] > 60 for x in v) else None,
                                     "support_height_above_table_mm_median": float(np.median([x["support_mm"] for x in v])),
                                     "max_above_local_support_mm_median": float(np.median([x["above_support_max_mm"] for x in v])),
                                     "max_above_local_support_mm_p10_p90": [float(np.percentile([x["above_support_max_mm"] for x in v], q)) for q in (10, 90)]})
                               for it, v in obj_h.items() if v}
    return out, df, t


if __name__ == "__main__":
    scan = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    prep = np.load(Path("/tmp/halo") / scan / "prep.npz")
    sc = Scan(R.scan_dir_for(scan, 0), poses="arkit")
    frames = sc.good_frames()
    items = list(LABELS[scan])
    res, allrows = {}, []
    for tag in ("raw", "ref"):
        P = {int(i): prep["P_" + tag][k] for k, i in enumerate(prep["idx"])}
        accs, rows, tab, cell, oh = run_pose(scan, P, prep["n_" + tag], float(prep["d_" + tag]), items, sc, frames)
        s, df, tdf = summarize(accs, rows, tab, cell, oh)
        res[tag] = s
        df.poses_tag = tag
        allrows.append(df)
        tdf.to_csv(OUT / f"{scan}.{tag}.table_views.csv")
        print(scan, tag, "done", flush=True)
    with open(OUT / f"{scan}.frames.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        ks = list(allrows[0].cols) + ["poses"]
        w.writerow(ks)
        for df in allrows:
            for i in range(len(df)):
                w.writerow([df.cols[k][i] if k in df.cols else df.poses_tag for k in ks])
    (OUT / f"{scan}.halo.json").write_text(json.dumps(res, indent=1, default=float))
