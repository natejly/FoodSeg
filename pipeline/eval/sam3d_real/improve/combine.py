"""Combination run: the candidate final methods side by side on one dataset (a priori fixed, no tuning on truth).
    python combine.py [base|more|more30|<dir under data/>] [max_frames]    # -> results/sam3d_real_improve/combine_<ds>/{results.json,results.md}
(a) pm/ext median  (b) pm/ext trim20  (c) mono/ext MAD  (d) pm/ext SDF fusion  (e) mono/ext re-seated per-frame (median of placed)
(f) hull(f10) x LiDAR heightmap (no SAM 3D)  (g) pm/ext3 median (scale_methods ext3: +height term)  (h) mean of (d) and (f)
Extra rows: pm/raw median (original baseline), mono/ext3 median. Render scale skipped (slow, ~15% MAPE in Exp. A).
max_frames: evenly subsample frames per item (time box). Summary stats: MAPE, median APE, bias, bootstrap 95% CI of MAPE over item-scans.
"""
import json, sys, time
import numpy as np
from common import load_items, root, DATASETS
from baseline import baseline_row
from frame_select import aggregate, SOURCES
import fusion
from scale_methods import mesh_init, extent_scales


def summ(errs, B=2000, seed=0):
    e = np.asarray(errs, float); a = np.abs(e); rng = np.random.default_rng(seed)
    bs = [rng.choice(a, len(a)).mean() for _ in range(B)]
    return dict(mape=float(a.mean()), median_ape=float(np.median(a)), bias=float(e.mean()), ci=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))])


def run(ds, max_frames=None):
    items = load_items(ds)
    if max_frames:
        for it in items:
            if len(it.frames) > max_frames:
                it.frames = [it.frames[i] for i in np.linspace(0, len(it.frames) - 1, max_frames).round().astype(int)]
    est = {}                                                       # variant -> item_key -> dict(est, spread, n)
    put = lambda v, it, x, sp=None, n=None: est.setdefault(v, {}).__setitem__(it.key, dict(est=float(x), spread=sp, n=n))
    spread = lambda v: float((max(v) - min(v)) / np.median(v) * 100)
    for it in items:
        t0 = time.time(); print("==", it.key, len(it.frames), "frames", flush=True)
        tab = {m: {} for m in ("pm", "mono")}
        for m in tab:
            for f in it.frames:
                r = baseline_row(f, it, m)
                if r:
                    tab[m][f.id] = r
        for var, m, src, agg in (("a_pm_ext_median", "pm", "ext", "median"), ("b_pm_ext_trim20", "pm", "ext", "trim20"),
                                 ("c_mono_ext_mad", "mono", "ext", "mad"), ("x_pm_raw_median", "pm", "raw", "median")):
            rows = tab[m]; ids = list(rows); v = [SOURCES[src](rows[i]) for i in ids]
            put(var, it, aggregate(rows, src, ids, agg, {i: 1.0 for i in ids}), spread(v), len(v))
        for m in ("pm", "mono"):                                    # ext3 (scale_methods): + height term
            v = []
            for f in it.frames:
                if f.sam(m) is None:
                    continue
                Qw, s0, lv = mesh_init(f, it, m); v.append(lv * (s0 * extent_scales(it, Qw)["ext3"]) ** 3)
            put({"pm": "g_pm_ext3_median", "mono": "x_mono_ext3_median"}[m], it, np.median(v), spread(v), len(v))
        fr = fusion.method(it)
        pf = list(fr["mono/ext/per_frame_placed"].values())
        put("d_pm_ext_sdf_fusion", it, fr["pm/ext/fused_sdf"]); put("e_mono_ext_reseated", it, np.median(pf), spread(pf), len(pf))
        put("f_hull_f10_x_heightmap", it, fr["hull_f10_x_heightmap"])
        put("h_mean_d_f", it, (fr["pm/ext/fused_sdf"] + fr["hull_f10_x_heightmap"]) / 2)
        print(f"   {time.time() - t0:.0f}s", flush=True)
    truth = {it.key: it.truth_ml for it in items}
    res = dict(dataset=ds, max_frames=max_frames, truth=truth, n_frames={it.key: len(it.frames) for it in items}, rows={}, summary={})
    for v, r in est.items():
        res["rows"][v] = {k: dict(**s, err_pct=(s["est"] - truth[k]) / truth[k] * 100) for k, s in r.items()}
        res["summary"][v] = summ([x["err_pct"] for x in res["rows"][v].values()])
    keys = list(truth)
    L = [f"# combine_{ds}" + (f" (<= {max_frames} frames/item)" if max_frames else ""), "",
         "signed err % per item-scan; spread = (max-min)/median of per-frame volumes (mean over items, '-' for whole-item estimates)", "",
         "| method | " + " | ".join(k[9:15] + "/" + k.split("/")[1] for k in keys) + " | spread % | MAPE | median APE | bias | MAPE 95% CI |", "|---|" + "---|" * (len(keys) + 5)]
    for v in sorted(est):
        rows = res["rows"][v]; sp = [x["spread"] for x in rows.values() if x["spread"] is not None]; s = res["summary"][v]
        L.append(f"| {v} | " + " | ".join(f"{rows[k]['err_pct']:+.1f}" for k in keys) + f" | {np.mean(sp):.0f}" if sp else
                 f"| {v} | " + " | ".join(f"{rows[k]['err_pct']:+.1f}" for k in keys) + " | -")
        L[-1] += f" | {s['mape']:.1f} | {s['median_ape']:.1f} | {s['bias']:+.1f} | {s['ci'][0]:.1f}-{s['ci'][1]:.1f} |"
    out = root() / "results/sam3d_real_improve" / f"combine_{ds}"; out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out / "results.json", "w"), indent=1); (out / "results.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "more"
    DATASETS.setdefault(ds, ds if ds.startswith("sam3d_") else f"sam3d_real_{ds}")
    run(ds, int(sys.argv[2]) if len(sys.argv) > 2 else None)
