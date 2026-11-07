"""Experiment B: more frames + frame-quality selection + weighted aggregation of per-frame SAM 3D volumes.
    python frame_select.py [dataset=more] [out_name=frame_select_<dataset>]
(1) per-frame table (volumes + quality features, cached), (2) aggregators, (3) bootstrap over N, (4) feature/elevation vs error.
The quality rule is FIXED a priori (no truth used): see quality().
Another per-frame scale source: add to SOURCES a fn(row) -> mL and to VARIANTS (mode, name); row = table row of that frame.
"""
import json, sys
import numpy as np
from scipy import ndimage as ndi
from scipy.stats import spearmanr
from PIL import Image, ImageDraw
from common import load_items, evaluate, root, MODES
from baseline import baseline_row

N_LIST = (1, 2, 3, 5, 8, 12, 20, 30)
BOOT = 200
FEATS = ("sharp", "area", "lidar_frac", "elev", "dist", "iou", "score")
SOURCES = {"raw": lambda r: r["raw"], "ext": lambda r: r["extent_matched"], "render": lambda r: r["render"]}
VARIANTS = (("pm", "raw"), ("pm", "ext"), ("mono", "ext"), ("pm", "render"), ("mono", "render"))   # render = scale_methods.py 'render' (Exp. A)


def sil_iou(f, item, mode, row):
    """IoU of item mask vs silhouette of the reprojected mesh after extent scaling (about centroid, base height kept)."""
    s = f.sam(mode); W = f.sam_to_world(s.verts.astype(float), s, row["conv"])
    if mode == "mono":
        W = W - np.median(W, 0) + np.median(item.P, 0)
    n = item.n; h0 = (W @ n).min(); c = W.mean(0)
    W = c + row["ext_scale_rel"] * (W - c); W = W + n * (h0 - (W @ n).min())
    Pc = (W - f.T_cw[:3, 3]) @ f.T_cw[:3, :3]; z = Pc[:, 2]; K = f.K; zz = np.maximum(z, 1e-3)
    uv = np.stack([Pc[:, 0] / zz * K[0, 0] + K[0, 2], Pc[:, 1] / zz * K[1, 1] + K[1, 2]], 1)
    im = Image.new("1", (960, 720)); dr = ImageDraw.Draw(im)
    for t in s.faces:
        if (z[t] > 0.05).all():
            dr.polygon([tuple(uv[i]) for i in t], fill=1)
    sil = np.array(im, bool); m = f.mask
    return float((sil & m).sum() / max((sil | m).sum(), 1))


def features(f, item, mode, row):
    m = f.mask; ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    g = f.rgb[y0:y1, x0:x1].astype(float).mean(2)
    sharp = float(ndi.laplace(g)[m[y0:y1, x0:x1]].var())
    P = f.world_points(); c = np.median(P, 0) if len(P) else np.median(item.P, 0)
    v = f.T_cw[:3, 3] - c; dist = float(np.linalg.norm(v))
    valid = np.isfinite(f.depth) & (f.depth > 0)
    return dict(sharp=sharp, area=int(m.sum()), trunc=float(y0 == 0 or x0 == 0 or y1 == 720 or x1 == 960),
                lidar_frac=float((m & valid).sum() / m.sum()),    # depth NaN where conf<1 => also the confidence fraction
                elev=float(np.degrees(np.arcsin(np.clip(abs(v @ item.n) / dist, 0, 1)))), dist=dist, iou=sil_iou(f, item, mode, row))


def build_table(dataset):
    """tab[item_key][mode][frame_id] = baseline_row dict + features + local_ml; cached as JSON."""
    items = load_items(dataset); cache = root() / "results/sam3d_real_improve/frame_select" / f"table_{dataset}.json"
    if cache.exists():
        return json.load(open(cache)), {it.key: it for it in items}
    tab = {}
    for it in items:
        for mode in MODES:
            for f in it.frames:
                r = baseline_row(f, it, mode)
                if r:
                    r.update(features(f, it, mode, r)); r["local_ml"] = f.sam(mode).local_vol * 1e6
                    tab.setdefault(it.key, {}).setdefault(mode, {})[f.id] = r
        print("table", it.key, flush=True)
    cache.parent.mkdir(parents=True, exist_ok=True); json.dump(tab, open(cache, "w"))
    return tab, {it.key: it for it in items}


def add_render(tab, items, dataset):
    """Adds r['render'] (scale_methods 'render' per-frame scaled volume, mL; cached) to every table row. Skips if scale_methods is missing."""
    cache = root() / "results/sam3d_real_improve/frame_select" / f"render_{dataset}.json"
    try:
        from scale_methods import scaled_volume
    except Exception as e:
        print("no scale_methods:", e); return
    c = json.load(open(cache)) if cache.exists() else {}
    for k, it in items.items():
        for mode in tab[k]:
            for f in it.frames:
                if f.id in tab[k][mode]:
                    key = f"{k}|{mode}|{f.id}"
                    if key not in c:
                        r = scaled_volume(f, it, mode, "render"); c[key] = r["vol_ml"] if r else None; print("render", key, c[key], flush=True)
                    tab[k][mode][f.id]["render"] = c[key]
    json.dump(c, open(cache, "w"))


def quality(rows):
    """{fid: row} -> {fid: score}. Fixed a-priori rule: score 0 (reject) if mask touches the image border, valid-LiDAR fraction < 0.5,
    or mesh-silhouette IoU < 0.5; else mean within-item percentile rank of sharpness, valid fraction, IoU, mask area."""
    ids = list(rows)
    rk = lambda k: (np.argsort(np.argsort([rows[i][k] for i in ids])) + 1) / len(ids)
    sc = np.mean([rk(k) for k in ("sharp", "lidar_frac", "iou", "area")], 0)
    return {i: (0.0 if rows[i]["trunc"] or rows[i]["lidar_frac"] < .5 or rows[i]["iou"] < .5 else float(s)) for i, s in zip(ids, sc)}


def good_ids(rows, q):
    """The 'qual' frame rule: passes the hard rejects AND score >= the item's median score (top half)."""
    med = np.median(list(q.values())); g = [i for i in rows if q[i] > 0 and q[i] >= med]
    return g or list(rows)


def wmedian(v, w):
    o = np.argsort(v); v, w = v[o], w[o]; c = np.cumsum(w); return float(v[np.searchsorted(c, c[-1] / 2)])


def aggregate(rows, src, ids, agg, q):
    """rows = tab[item][mode]; ids = frames used; agg in median|trim20|wmedian|mad|shared."""
    R = [rows[i] for i in ids]; v = np.array([SOURCES[src](r) for r in R], float); w = np.array([q[i] for i in ids]) + 1e-6
    if agg == "median": return float(np.median(v))
    if agg == "trim20": k = int(.2 * len(v)); return float(np.sort(v)[k:len(v) - k].mean())
    if agg == "wmedian": return wmedian(v, w)
    if agg == "mad":     # 3 robust sigmas in log space, sigma floored at 5% so tiny n does not over-reject
        l = np.log(v); m = np.median(l); s = max(1.4826 * np.median(abs(l - m)), .05); return float(np.median(v[abs(l - m) <= 3 * s]))
    if agg == "shared" and src == "render": return float(np.median(v))   # no shared-scale decomposition for this source
    if agg == "shared":  # S = median per-frame final scale; each frame's volume re-evaluated at S^3 * local volume
        S = np.median([r["pose_scale"] * (r["ext_scale_rel"] if src == "ext" else 1) for r in R])
        return float(np.median([S ** 3 * r["local_ml"] for r in R]))
    raise KeyError(agg)


AGGS = ("median", "trim20", "wmedian", "mad", "shared")


def main(dataset="more", name=None):
    name = name or f"frame_select_{dataset}"
    tab, items = build_table(dataset); keys = list(tab); add_render(tab, items, dataset); rng = np.random.default_rng(0)
    out = root() / "results/sam3d_real_improve" / name; out.mkdir(parents=True, exist_ok=True)
    Q = {k: {m: quality(tab[k][m]) for m in tab[k]} for k in keys}
    T = {k: items[k].truth_ml for k in keys}; res = dict(full={}, boot={}, corr={}, elev={})
    nfr = {k: {m: len(tab[k][m]) for m in tab[k]} for k in keys}
    L = [f"# frame_select ({dataset})", "", "frames per item: " + ", ".join(f"{k}={nfr[k].get('pm')}" for k in keys), "",
         "## All frames of each item, by aggregator: signed err % of the item estimate", "",
         "| variant | frames | agg | " + " | ".join(keys) + " | MAPE |", "|---|---|---|" + "---|" * (len(keys) + 1)]
    for mode, src in VARIANTS:
        for rule in ("all", "qual"):
            for agg in AGGS:
                e = []
                for k in keys:
                    ids = list(tab[k][mode]) if rule == "all" else good_ids(tab[k][mode], Q[k][mode])
                    e.append((aggregate(tab[k][mode], src, ids, agg, Q[k][mode]) - T[k]) / T[k] * 100)
                res["full"][f"{mode}/{src}|{rule}|{agg}"] = e
                L.append(f"| {mode}/{src} | {rule} | {agg} | " + " | ".join(f"{x:+.1f}" for x in e) + f" | {np.mean(abs(np.array(e))):.1f} |")
    L += ["", f"## Bootstrap vs N ({BOOT} subsets/item; cell = mean |err|% / spread% (std of estimates / truth), averaged over items)",
          "random = N frames drawn from all frames; topq = N drawn from the 2N best-scoring frames (a-priori score)", "",
          "| variant | agg | pool | " + " | ".join(f"N={n}" for n in N_LIST) + " |", "|---|---|---|" + "---|" * len(N_LIST)]
    for mode, src in VARIANTS:
        for agg in ("median", "wmedian", "mad", "shared"):
            for sel in ("random", "topq"):
                row = []
                for n in N_LIST:
                    ma, sd = [], []
                    for k in keys:
                        rows, q = tab[k][mode], Q[k][mode]; ids = list(rows)
                        if n > len(ids): continue
                        pool = sorted(ids, key=lambda i: -q[i])[:min(len(ids), 2 * n)] if sel == "topq" else ids
                        es = np.array([aggregate(rows, src, list(rng.choice(pool, n, replace=False)), agg, q) for _ in range(BOOT)])
                        ma.append(np.mean(abs(es - T[k]) / T[k] * 100)); sd.append(es.std() / T[k] * 100)
                    row.append((float(np.mean(ma)), float(np.mean(sd))) if ma else None)
                res["boot"][f"{mode}/{src}|{agg}|{sel}"] = row
                L.append(f"| {mode}/{src} | {agg} | {sel} | " + " | ".join(f"{r[0]:.1f} / {r[1]:.1f}" if r else "-" for r in row) + " |")
    L += ["", "## Spearman rho: feature vs per-frame |err|% (within item, mean over item-scans; descriptive only, 4 items)", "",
          "| variant | " + " | ".join(FEATS) + " |", "|---|" + "---|" * len(FEATS)]
    for mode, src in VARIANTS:
        rs = {f: [] for f in FEATS}
        for k in keys:
            ids = list(tab[k][mode]); err = [abs(SOURCES[src](tab[k][mode][i]) - T[k]) / T[k] * 100 for i in ids]
            for f in FEATS:
                x = [Q[k][mode][i] if f == "score" else tab[k][mode][i][f] for i in ids]
                if np.std(x) > 0: rs[f].append(spearmanr(x, err)[0])
        res["corr"][f"{mode}/{src}"] = {f: (float(np.mean(v)) if v else None) for f, v in rs.items()}
        L.append(f"| {mode}/{src} | " + " | ".join(f"{np.mean(v):+.2f}" if v else "n/a" for v in rs.values()) + " |")
    L += ["", "## Elevation bins: median signed err % (n frames)", "", "| item | variant | <35 | 35-50 | 50-65 | 65+ |", "|---|---|---|---|---|---|"]
    ed = [0, 35, 50, 65, 91]
    for k in keys:
        for mode, src in VARIANTS:
            ids = list(tab[k][mode]); e = np.array([tab[k][mode][i]["elev"] for i in ids])
            er = np.array([(SOURCES[src](tab[k][mode][i]) - T[k]) / T[k] * 100 for i in ids]); c = []
            for a, b in zip(ed[:-1], ed[1:]):
                s = (e >= a) & (e < b); c.append(f"{np.median(er[s]):+.0f} ({s.sum()})" if s.any() else "-")
            res["elev"][f"{k}|{mode}/{src}"] = c; L.append(f"| {k} | {mode}/{src} | " + " | ".join(c) + " |")

    def method(item):
        o = {}
        for mode, src in VARIANTS:
            rows, q = tab[item.key][mode], Q[item.key][mode]
            for agg in AGGS:
                o[f"{mode}/{src}/all/{agg}"] = aggregate(rows, src, list(rows), agg, q)
                o[f"{mode}/{src}/qual/{agg}"] = aggregate(rows, src, good_ids(rows, q), agg, q)
        return o
    evaluate(method, name + "_harness", dataset=dataset)
    (out / "analysis.md").write_text("\n".join(L) + "\n"); json.dump(res, open(out / "analysis.json", "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "more", sys.argv[2] if len(sys.argv) > 2 else None)
