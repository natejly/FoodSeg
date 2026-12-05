#!/usr/bin/env python3
"""voldial_round1_hyp.py: mechanical grading of H1-H4 (docs/VOL_DIAL.md 0.9) and the F7 trigger (0.5) from the round-1 score tables (ground-truth masks, stock knob; needs pandas).
usage: python3 pipeline/tools/voldial_round1_hyp.py SCORE_DIR OUT.md
The grading RULES below were written before the final numbers were read (the 14-scene scratch score had been looked at); a rule is a statement about the tables, nothing is fitted."""
import sys
import pandas as pd

D = sys.argv[1].rstrip("/") + "/"; OUT = sys.argv[2]
CAPS = ["T0", "T2", "T6"]; SENS = ["ip", "v3b"]
L = []

def rd(n):
    try:
        d = pd.read_csv(D + f"round1_{n}.csv"); return d if len(d) else None
    except Exception:
        return None

def f(x, k=2): return "" if pd.isna(x) else f"{x:.{k}f}"
def table(h, rows):
    L.append("| " + " | ".join(h) + " |"); L.append("|" + "|".join(["---"] * len(h)) + "|")
    for r in rows: L.append("| " + " | ".join(str(c) for c in r) + " |")
    L.append("")
def verdict(k, n): return "supported" if k >= 2 * n / 3 else ("not supported" if k <= n / 3 else "mixed")

L.append("## 7. Hypotheses H1 to H4 and the F7 trigger (graded mechanically from the tables above; ground-truth masks, stock knob)"); L.append("")

# ---- H1
o = rd("offset_law")
if o is not None:
    o = o[(o.masks == "gt") & (o.knob == "stock")]
    L.append("**H1 (offset law).** Rule: in a cell (capture x sensor x rung) H1 holds if the through-origin offset-law regression explains more than the constant-bias one (R2 offset law > R2 constant bias), the interval of d* excludes 0, and the log-log slope is closer to 2/3 than to 1. H1 is supported when it holds in at least 2/3 of the cells, not supported when in at most 1/3, else mixed.")
    L.append("")
    rows = []; k_all = 0; n_all = 0
    for rung in ["B", "P", "NP"]:
        for c in CAPS:
            for s in SENS:
                q = o[(o.rung == rung) & (o.capture == c) & (o.sensor == s)]
                if not len(q): continue
                q = q.iloc[0]
                a = q.r2_offset_law > q.r2_const_bias; b = (q.d_lo > 0) or (q.d_hi < 0); cc = abs(q.loglog_slope - 2 / 3) < abs(q.loglog_slope - 1)
                holds = bool(a and b and cc); k_all += holds; n_all += 1
                rows.append([rung, c, s, int(q.n), f"{f(q.d_star_mm)} [{f(q.d_lo)}, {f(q.d_hi)}]", f(q.r2_offset_law), f(q.r2_const_bias), f(q.loglog_slope), f(q.d_required_mm), "yes" if holds else "no"])
    table(["rung", "capture", "sensor", "items", "d* mm [95%]", "R2 offset law", "R2 const bias", "log-log slope", "d_req mm", "H1 holds"], rows)
    L.append(f"H1: holds in {k_all} of {n_all} cells: **{verdict(k_all, n_all)}**. *(file: round1_offset_law.csv)*"); L.append("")

# ---- H2
g = rd("groups")
if g is not None:
    g = g[(g.masks == "gt") & (g.knob == "stock") & (g.group == "unseen") & (g.rung == "NP")]
    L.append("**H2 (coverage).** Rule: at rung NP the median of the unseen group (hidden + far, % of V_true) at T2 and at T6 is below its value at T0, for each sensor; supported when both sensors show it for both captures, not supported when neither does, else mixed.")
    L.append("")
    rows = []; k = 0; n = 0
    for s in SENS:
        v = {}
        for c in CAPS:
            q = g[(g.capture == c) & (g.sensor == s)]
            v[c] = q.iloc[0] if len(q) else None
        if all(v[c] is not None for c in CAPS):
            for c in ["T2", "T6"]:
                k += int(v[c].median_pct < v["T0"].median_pct); n += 1
            rows.append([s] + [f"{f(v[c].median_pct, 1)} [{f(v[c].lo, 1)}, {f(v[c].hi, 1)}]" for c in CAPS])
    table(["sensor", "T0", "T2", "T6"], rows)
    L.append(f"H2: below T0 in {k} of {n} comparisons: **{'supported' if (n and k == n) else ('not supported' if k == 0 else 'mixed')}**. *(file: round1_groups.csv)*"); L.append("")

# ---- H3
b = rd("baseline")
if b is not None:
    b = b[(b.masks == "gt") & (b.knob == "stock") & (b.estimator == "stock")]
    L.append("**H3 (pose cost of long scans).** Rule: per sensor, H3 holds if at rung B the median APE of T6 is not below that of T2 AND at rung P it is below; supported when both sensors show it, not supported when neither does, else mixed (stock gate).")
    L.append("")
    rows = []; k = 0
    for s in SENS:
        def m(r, c):
            q = b[(b.rung == r) & (b.capture == c) & (b.sensor == s)]; return q.iloc[0].median_ape if len(q) else float("nan")
        bt2, bt6, pt2, pt6 = m("B", "T2"), m("B", "T6"), m("P", "T2"), m("P", "T6")
        h = bool(bt6 >= bt2 and pt6 < pt2); k += h
        rows.append([s, f(bt2, 1), f(bt6, 1), f(pt2, 1), f(pt6, 1), "yes" if h else "no"])
    table(["sensor", "B T2", "B T6", "P T2", "P T6", "H3 holds"], rows)
    L.append(f"H3: holds for {k} of 2 sensors: **{'supported' if k == 2 else ('not supported' if k == 0 else 'mixed')}**. *(file: round1_baseline.csv)*"); L.append("")

# ---- H4
bu = rd("budget")
if bu is not None:
    bu = bu[(bu.masks == "gt") & (bu.knob == "stock") & (bu.component != "total")]
    surf = {"top", "side", "bottom_vis", "shell"}
    L.append("**H4 (what carries the error).** Rule: at rung NP H4 holds in a cell (capture x sensor) if hidden and shell are both among the three components with the largest share of the mean square error; at rung B if the two largest are both in {top, side, bottom_vis, shell, far} (surface and far groups). Supported when it holds in at least 2/3 of the 6 cells of that rung.")
    L.append("")
    out = {}
    for rung in ["NP", "B"]:
        rows = []; k = 0; n = 0
        for c in CAPS:
            for s in SENS:
                q = bu[(bu.rung == rung) & (bu.capture == c) & (bu.sensor == s)].sort_values("mse_share", ascending=False)
                if not len(q): continue
                top = list(q.component)[:3]
                h = (("hidden" in top and "shell" in top) if rung == "NP" else all(t in surf | {"far"} for t in top[:2]))
                k += bool(h); n += 1
                rows.append([rung, c, s] + [f"{r.component} {f(r.mse_share)}" for r in q.head(3).itertuples()] + ["yes" if h else "no"])
        table(["rung", "capture", "sensor", "1st (share)", "2nd", "3rd", "H4 holds"], rows)
        out[rung] = (k, n)
    L.append(f"H4 at NP: holds in {out['NP'][0]} of {out['NP'][1]} cells: **{verdict(*out['NP'])}**; at B: {out['B'][0]} of {out['B'][1]}: **{verdict(*out['B'])}**. *(file: round1_budget.csv)*"); L.append("")

# ---- F7
f7 = rd("f7_trigger")
if f7 is not None:
    L.append("**F7 trigger (0.5).** Rule fixed in docs/VOL_DIAL.md 0.5: F7 is built only if, at rung B with ground-truth masks, T2 or T6, either sensor, the median of |side| or of |hidden + hidden_model| is at least 1.0 % of V_true.")
    L.append("")
    rows = [[r.capture, r.sensor, int(r.n), f(r.median_abs_side_pct), f(r.median_abs_hidden_net_pct), r.trigger] for r in f7.itertuples()]
    table(["capture", "sensor", "items", "median |side| %", "median |hidden + hidden_model| %", "trigger"], rows)
    L.append(f"F7 trigger: **{'FIRED' if bool(f7.trigger.any()) else 'not fired'}** ({int(f7.trigger.sum())} of {len(f7)} capture x sensor cells). *(file: round1_f7_trigger.csv)*"); L.append("")

open(OUT, "w").write("\n".join(L) + "\n")
print("wrote", OUT, len(L), "lines")
