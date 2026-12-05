#!/usr/bin/env python3
"""voldial_round1_md.py: compact markdown of the round-1 score tables of docs/VOL_DIAL.md section 2 (read-only on the score dir; needs pandas).
usage: python3 pipeline/tools/voldial_round1_md.py SCORE_DIR OUT.md [--title TEXT] [--note TEXT]    (SCORE_DIR = the output of eval.voldial_score round1, e.g. results/voldial/round1/tables)
Every table names the file it comes from; no number is computed here except the "best combination" line (a min over a table column)."""
import argparse, os, sys
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("score_dir"); ap.add_argument("out")
ap.add_argument("--title", default="Round 1 (measurement, nothing tuned)")
ap.add_argument("--note", default="")
a = ap.parse_args()
D = a.score_dir.rstrip("/") + "/"
CAPS = ["T0", "T2", "T6"]; SENS = ["ip", "v3b"]; EST = ["stock", "carve", "plane"]
L = []

def rd(name):
    p = D + f"round1_{name}.csv"
    try:
        d = pd.read_csv(p)
    except Exception:
        return None
    return d if len(d) else None

def f1(x, k=1):
    return "" if pd.isna(x) else f"{x:.{k}f}"

def ci(m, lo, hi, k=1):
    return "" if pd.isna(m) else f"{m:.{k}f} [{lo:.{k}f}, {hi:.{k}f}]"

def table(headers, rows):
    L.append("| " + " | ".join(headers) + " |"); L.append("|" + "|".join(["---"] * len(headers)) + "|")
    for r in rows: L.append("| " + " | ".join(str(c) for c in r) + " |")
    L.append("")

def src(name): L.append(f"*(file: round1_{name}.csv)*"); L.append("")

L.append(f"# {a.title}"); L.append("")
if a.note: L.append(a.note); L.append("")

# ---- 1. baseline
b = rd("baseline")
if b is not None:
    for masks in ["gt", "sam"]:
        for rung in ["B", "P", "NP"]:
            x = b[(b.masks == masks) & (b.rung == rung) & (b.knob == "stock")]
            if not len(x): continue
            L.append(f"## 1. Baseline, masks {masks}, rung {rung} (median APE % [95% interval, clustered by category]; signed median %; p90 APE %)"); L.append("")
            rows = []
            for c in CAPS:
                for s in SENS:
                    r = x[(x.capture == c) & (x.sensor == s)]
                    if not len(r): continue
                    row = [c, s, int(r.iloc[0].n), int(r.iloc[0].scenes), int(r.iloc[0].categories)]
                    for e in EST:
                        q = r[r.estimator == e]
                        row += [ci(q.iloc[0].median_ape, q.iloc[0].med_lo, q.iloc[0].med_hi) if len(q) else ""]
                    for e in EST:
                        q = r[r.estimator == e]
                        row += [f"{f1(q.iloc[0].signed_median)} / {f1(q.iloc[0].p90_ape)}" if len(q) else ""]
                    row += [f1(r[r.estimator == "stock"].iloc[0].plane_path_share, 2) if len(r[r.estimator == "stock"]) else ""]
                    rows.append(row)
            table(["capture", "sensor", "items", "scenes", "cat", "stock: median", "carve: median", "plane: median",
                   "stock: signed / p90", "carve: signed / p90", "plane: signed / p90", "plane-path share"], rows)
            src("baseline")

# ---- 2. budget carriers
cr = rd("carriers")
if cr is not None:
    L.append("## 2. Component budget at rung B, ground-truth masks, stock knob: the components that carry the mean square error (top 4 per capture x sensor; median % of V_true / equivalent mm / share of the MSE)"); L.append("")
    rows = []
    for c in CAPS:
        for s in SENS:
            r = cr[(cr.capture == c) & (cr.sensor == s)].sort_values("rank").head(4)
            rows.append([c, s] + [f"{q.component}: {f1(q.median_pct)}% / {f1(q.median_offset_mm, 2)} mm / {f1(q.mse_share, 2)}" for q in r.itertuples()])
    table(["capture", "sensor", "1st", "2nd", "3rd", "4th"], rows)
    src("carriers")
bu = rd("budget")
if bu is not None:
    x = bu[(bu.masks == "gt") & (bu.rung == "B") & (bu.knob == "stock")]
    if len(x):
        L.append("## 2b. Component budget at rung B, ground-truth masks, stock knob: median % of V_true (equivalent median mm) by component"); L.append("")
        comps = ["support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual", "total"]
        rows = []
        for comp in comps:
            row = [comp]
            for c in CAPS:
                for s in SENS:
                    q = x[(x.capture == c) & (x.sensor == s) & (x.component == comp)]
                    row.append(f"{f1(q.iloc[0].median_pct)} ({f1(q.iloc[0].median_offset_mm, 2)})" if len(q) else "")
            rows.append(row)
        table(["component"] + [f"{c} {s}" for c in CAPS for s in SENS], rows)
        src("budget")

# ---- 3. bands, strata, categories, paths
bd = rd("bands")
if bd is not None:
    x = bd[(bd.masks == "gt") & (bd.rung == "B") & (bd.knob == "stock")]
    L.append("## 3a. Size bands (mL), rung B, ground-truth masks, stock gate: median APE % (n); signed median %"); L.append("")
    rows = []
    order = ["[0,10)", "[10,20)", "[20,40)", "[40,80)", "[80,160)", "[160,inf)"]
    for band in [o for o in order if o in set(x.band)]:
        row = [band]
        for c in CAPS:
            for s in SENS:
                q = x[(x.capture == c) & (x.sensor == s) & (x.band == band)]
                row.append(f"{f1(q.iloc[0].median_ape)} ({int(q.iloc[0].n)}); {f1(q.iloc[0].signed_median)}" if len(q) else "")
        rows.append(row)
    table(["band"] + [f"{c} {s}" for c in CAPS for s in SENS], rows)
    src("bands")
st = rd("strata")
if st is not None:
    x = st[(st.masks == "gt") & (st.rung == "B") & (st.knob == "stock")]
    L.append("## 3b. Subsets (all items; 20 mL and above; below 20 mL; strata), rung B, ground-truth masks: median APE % per estimator, (items / categories)"); L.append("")
    rows = []
    for sub in [u for u in ["all", "ge20", "lt20", "stratum:produce", "stratum:meat_seafood", "stratum:bread_egg"] if u in set(x.subset)]:
        for e in EST:
            row = [sub, e]
            for c in CAPS:
                for s in SENS:
                    q = x[(x.subset == sub) & (x.capture == c) & (x.sensor == s) & (x.estimator == e)]
                    row.append(f"{f1(q.iloc[0].median_ape)} ({int(q.iloc[0].n)}/{int(q.iloc[0].categories)})" if len(q) else "")
            rows.append(row)
    table(["subset", "estimator"] + [f"{c} {s}" for c in CAPS for s in SENS], rows)
    src("strata")
    L.append("(The bread_egg stratum is ONE category in DEV (yeast bread): its interval is not meaningful.)"); L.append("")
wc = rd("worst_categories")
if wc is not None:
    L.append("## 3c. Five worst categories by median APE % (n items; signed median %), rung B, ground-truth masks, stock gate"); L.append("")
    rows = []
    for c in CAPS:
        for s in SENS:
            r = wc[(wc.capture == c) & (wc.sensor == s) & (wc.knob == "stock")].sort_values("rank").head(5)
            rows.append([c, s] + [f"{q.category} {f1(q.median_ape)} ({int(q.n)}; {f1(q.signed_median)})" for q in r.itertuples()])
    table(["capture", "sensor", "1", "2", "3", "4", "5"], rows)
    src("worst_categories")
pa = rd("paths")
if pa is not None:
    x = pa[pa.masks == "gt"]
    L.append("## 3d. Items on the plane-closing path of the stock gate (items; scenes with such an item)"); L.append("")
    rows = []
    for rung in ["B", "P", "NP"]:
        for c in CAPS:
            row = [rung, c]
            for s in SENS:
                q = x[(x.rung == rung) & (x.capture == c) & (x.sensor == s)]
                row.append(f"{int(q.iloc[0].n_plane_path)} of {int(q.iloc[0].n_items)} ({int(q.iloc[0].n_scenes_with_plane_item)} scenes)" if len(q) else "")
            rows.append(row)
    table(["rung", "capture", "ip", "v3b"], rows)
    src("paths")
ca = rd("captures")
if ca is not None:
    L.append("## 3e. Paired differences of the median APE (percentage points) on the same objects, ground-truth masks, stock gate: later minus earlier capture [95% interval] (n objects)"); L.append("")
    rows = []
    for m in ["gt", "sam"]:
        for rung in ["B", "P", "NP"]:
            for s in SENS:
                q = ca[(ca.masks == m) & (ca.rung == rung) & (ca.sensor == s)]
                if not len(q): continue
                q = q.iloc[0]
                rows.append([m, rung, s] + [f"{ci(q[k], q[k + '_lo'], q[k + '_hi'])} ({int(q[k + '_n'])})" for k in ["T2-T0", "T6-T0", "T6-T2"]])
    table(["masks", "rung", "sensor", "T2 - T0", "T6 - T0", "T6 - T2"], rows)
    src("captures")
rg = rd("rung_gaps")
if rg is not None:
    L.append("## 3f. What better poses and clean depth would buy (percentage points of median APE, stock gate): B - P (poses), P - NP (depth), [95% interval]"); L.append("")
    rows = []
    for _, q in rg.iterrows():
        rows.append([q["masks"], q["capture"], q["sensor"], f1(q["B_median_ape"]), f1(q["P_median_ape"]), f1(q["NP_median_ape"]),
                     ci(q["B-P"], q["B-P_lo"], q["B-P_hi"]), ci(q["P-NP"], q["P-NP_lo"], q["P-NP_hi"])])
    table(["masks", "capture", "sensor", "B", "P", "NP", "B - P", "P - NP"], rows)
    src("rung_gaps")

# ---- 4. target
tg = rd("target")
if tg is not None:
    L.append("## 4. Distance to the 5 % target (the worse sensor's median APE; gap = worse median - 5 or - 3 percentage points; both sensors' signed medians)"); L.append("")
    for sub in ["all", "ge20"]:
        x = tg[(tg["subset"] == sub) & (tg.rung == "B")]
        if not len(x): continue
        L.append(f"### subset {sub}, rung B"); L.append("")
        rows = []
        for _, q in x.sort_values("worst_median_ape").iterrows():
            rows.append([q["masks"], q["capture"], q["estimator"], f"{f1(q['median_ape_ip'])} ({int(q['n_ip'])})", f"{f1(q['median_ape_v3b'])} ({int(q['n_v3b'])})",
                         f1(q["worst_median_ape"]), f1(q["gap_to_5"]), f"{f1(q['signed_ip'])} / {f1(q['signed_v3b'])}", f"{q['meets_target']}", f"{int(q['rank'])}"])
        table(["masks", "capture", "estimator", "ip median (n)", "v3b median (n)", "worse", "gap to 5", "signed ip / v3b", "meets 5%", "rank"], rows[:9])
    src("target")
    for sub in ["all", "ge20"]:
        x = tg[(tg["subset"] == sub) & (tg.rung == "B")]
        if len(x):
            q = x.sort_values("worst_median_ape").iloc[0]
            L.append(f"Best existing combination, subset {sub}, rung B ({q['masks']} masks): capture {q['capture']}, estimator {q['estimator']}, worse sensor {f1(q['worst_median_ape'])} % (gap to 5 %: {f1(q['gap_to_5'])} points).")
    L.append("")

# ---- 5. SAM recall, F7 trigger
sr = rd("sam_recall")
if sr is not None:
    L.append("## 5. SAM masks: recall of the ground-truth items (items found / missed)"); L.append("")
    table(list(sr.columns), [[f1(v, 2) if isinstance(v, float) else v for v in r] for r in sr.itertuples(index=False)])
    src("sam_recall")
f7 = rd("f7_trigger")
if f7 is not None:
    L.append("## 6. F7 trigger (declared threshold 0.5)"); L.append("")
    table(list(f7.columns), [[f1(v, 2) if isinstance(v, float) else v for v in r] for r in f7.itertuples(index=False)])
    src("f7_trigger")

open(a.out, "w").write("\n".join(L) + "\n")
print("wrote", a.out, len(L), "lines")
