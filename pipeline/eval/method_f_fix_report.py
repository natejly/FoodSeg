"""python method_f_fix_report.py ROWS_DIR sam3d_bias.rows.json OUT.md  -- before/after tables for method f and h."""
import glob, json, sys
import numpy as np
rd, bias_p, out = sys.argv[1:4]
meta = {(r["scene"], r["item"]): r for r in json.load(open(bias_p))}
R = []
for f in sorted(glob.glob(f"{rd}/rows_*.json")):
    for r in json.load(open(f)):
        m = meta.get((r["scene"], r["item"]))
        if not m or "d_ml" not in (m.get("fusion") or {}):
            continue
        r.update(soft=m["soft"], stacked=m["stacked"], d_ml=m["fusion"]["d_ml"], f_stored=m["fusion"]["f_ml"], kind=m["kind"])
        R.append(r)
e = lambda est, r: 100 * (est / r["gt_ml"] - 1)                                        # noqa: E731
for r in R:
    r["e_f_old"], r["e_f_new"] = e(r["f_old_ml"], r), e(r["f_new_ml"], r)
    r["e_h_old"], r["e_h_new"] = e(.5 * (r["d_ml"] + r["f_old_ml"]), r), e(.5 * (r["d_ml"] + r["f_new_ml"]), r)
    r["e_f_ex"], r["e_h_ex"] = e(r["f_ex_ml"], r), e(.5 * (r["d_ml"] + r["f_ex_ml"]), r)
    r["e_hull_old"], r["e_hull_new"] = e(r["hull_old_ml"], r), e(r["hull_new_ml"], r)
    r["e_d"] = e(r["d_ml"], r)
G = {"all": R, "rigid": [r for r in R if not r["soft"]], "soft": [r for r in R if r["soft"]], "stacked": [r for r in R if r["stacked"]],
     "isolated": [r for r in R if not r["stacked"]], "rigid isolated": [r for r in R if not r["soft"] and not r["stacked"]],
     "rigid stacked": [r for r in R if not r["soft"] and r["stacked"]], "soft isolated": [r for r in R if r["soft"] and not r["stacked"]],
     "soft stacked": [r for r in R if r["soft"] and r["stacked"]], "n_food>=3": [r for r in R if r["n_food"] >= 3], "n_food<=2": [r for r in R if r["n_food"] <= 2]}
c = lambda rs, k: f"{np.median(np.abs([r[k] for r in rs])):.1f} / {np.median([r[k] for r in rs]):+.1f}"   # noqa: E731
L = ["| group | n | f old (APE / signed) | f depth | f depth+excl | h old | h depth | h depth+excl | hull/GT old | depth | depth+excl | d (unchanged) |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for g, rs in G.items():
    if rs:
        L.append(f"| {g} | {len(rs)} | {c(rs,'e_f_old')} | {c(rs,'e_f_new')} | {c(rs,'e_f_ex')} | {c(rs,'e_h_old')} | {c(rs,'e_h_new')} | {c(rs,'e_h_ex')} | "
                 f"{np.median([r['hull_old_ml']/r['gt_ml'] for r in rs]):.2f} | {np.median([r['hull_new_ml']/r['gt_ml'] for r in rs]):.2f} | {np.median([r['hull_ex_ml']/r['gt_ml'] for r in rs]):.2f} | {c(rs,'e_d')} |")
mean = lambda k: np.mean([r[k] for r in R])                                              # noqa: E731
chk = np.max([abs(r["f_old_ml"] - r["f_stored"]) / max(r["f_stored"], 1e-9) for r in R])
D = ["| hull volume by GT/why (median per item, mL) | old | depth | depth+excl |", "|---|---|---|---|"]
for k, t in (("in_gt", "inside GT item (+3 mm)"), ("out_in_other", "outside, inside a neighbour's GT"), ("out_free", "outside, free space/table"),
             ("out_seen_on_other", "outside & seen on another item's pixel in some view"), ("out_never_seen", "outside & never seen in any valid view"),
             ("out_silhouette", "outside & only silhouette-consistent (never on other food)")):
    D.append(f"| {t} | {np.median([r['old_'+k+'_ml'] for r in R]):.1f} | {np.median([r['new_'+k+'_ml'] for r in R]):.1f} | {np.median([r['ex_'+k+'_ml'] for r in R]):.1f} |")
D.append(f"| GT lost by carving (mL) | {np.median([r['old_gt_lost_ml'] for r in R]):.1f} | {np.median([r['new_gt_lost_ml'] for r in R]):.1f} | {np.median([r['ex_gt_lost_ml'] for r in R]):.1f} |")
D.append(f"| GT occupancy approx / gt_ml (sanity) | {np.median([r['gt_occ_ml']/r['gt_ml'] for r in R]):.2f} | | |")
tot = lambda k: 100 * (sum(r[k] for r in R) / sum(r["gt_ml"] for r in R) - 1)               # noqa: E731
open(out, "w").write("\n".join([f"n={len(R)} items. Reproduction check: max |f_old - stored f_ml| / f = {chk:.2e}.", "",
    "Cells: median APE % / median signed %.", "", *L, "", f"Total bias (sum/sum-1): f old {tot('f_old_ml'):+.1f}, f depth {tot('f_new_ml'):+.1f}, f depth+excl {tot('f_ex_ml'):+.1f}, "
    f"h old {100*(sum(.5*(r['d_ml']+r['f_old_ml']) for r in R)/sum(r['gt_ml'] for r in R)-1):+.1f}, h depth {100*(sum(.5*(r['d_ml']+r['f_new_ml']) for r in R)/sum(r['gt_ml'] for r in R)-1):+.1f}, h depth+excl {100*(sum(.5*(r['d_ml']+r['f_ex_ml']) for r in R)/sum(r['gt_ml'] for r in R)-1):+.1f}.", "",
    *D]) + "\n")
print(open(out).read())
