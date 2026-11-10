"""Tables for the plane drift-correction study. Usage: drift_correct_report.py LABEL=rows_glob [LABEL=rows_glob ...]   (each glob -> rows json {rows, meta} of eval.drift_correct_synth)
Items: gt > 1 mL, on the dish, common to every label. est = carve k=1 (margin max(1 mm, sigma_hat)) when the gate passes else the plane envelope; gate at sigma <= 8 and <= 12 mm."""
import glob, json, sys
import numpy as np

conds = {}
for a in sys.argv[1:]:
    lab, g = a.split("=", 1); R, M = {}, {}
    for p in sorted(glob.glob(g)):
        d = json.load(open(p)); M.update(d["meta"])
        for r in d["rows"]:
            if r["gt_ml"] > 1 and not r["off_container"]: R[(r["scene"], r["item"])] = r
    conds[lab] = (R, M)
keys = sorted(set.intersection(*[set(R) for R, _ in conds.values()]))
scenes = sorted({k[0] for k in keys})
print(f"{len(keys)} common items, {len(scenes)} scenes\n")
def est(r, U):
    s = r["sigma_mm"]; ok = r["n_views"] >= 8 and r["gap_deg"] <= 210 and s is not None and 0.3 <= s <= U and "forced_k1.0_ml" in r
    return (r["forced_k1.0_ml"] if ok else r["plane_ml"]), ok
def stats(e): e = np.array(e); return f"{np.median(abs(e)):.1f} | {np.mean(abs(e)):.1f} | {np.median(e):+.1f}"
print("| cond | sigma_hat med (mm) | sigma_hat>8 scans | view-offset RMS med (mm) | gate pass 8 / 12 (% items) | plane APE med/mean/signed | auto@8 APE med/mean/signed | auto@12 APE med/mean/signed | forced carve k=1 (no gate) APE med/mean/signed |\n|---|---|---|---|---|---|---|---|---|")
for lab, (R, M) in conds.items():
    rs = [R[k] for k in keys]; sc = {r["scene"]: r for r in rs}
    sg = [r["sigma_mm"] for r in sc.values() if r["sigma_mm"] is not None]; off = [r["view_offset_rms_mm"] for r in sc.values() if r["view_offset_rms_mm"] is not None]
    e = lambda f: [100 * (f(r) / r["gt_ml"] - 1) for r in rs]
    p8, p12 = np.mean([est(r, 8)[1] for r in rs]) * 100, np.mean([est(r, 12)[1] for r in rs]) * 100
    print(f"| {lab} | {np.median(sg):.2f} | {sum(s > 8 for s in sg)}/{len(sg)} | {np.median(off):.2f} | {p8:.0f} / {p12:.0f} | {stats(e(lambda r: r['plane_ml']))} | {stats(e(lambda r: est(r, 8)[0]))} | {stats(e(lambda r: est(r, 12)[0]))} | {stats(e(lambda r: r.get('forced_k1.0_ml', r['plane_ml'])))} |")
print("\nWhole-scan pose error vs GT (mean over frames, median over scenes) and fused table plane vs exact table plane\n")
print("| cond | raw trans mm | raw rot deg | aligned trans mm | aligned rot deg | plane offset mm (abs med) | plane tilt deg (med) | views corrected (med) |\n|---|---|---|---|---|---|---|---|")
for lab, (R, M) in conds.items():
    ms = [M[s] for s in scenes if s in M and "err" in M[s]]
    f = lambda k: np.median([np.mean(m["err"][k]) for m in ms])
    po = np.median([abs(m["plane_off_mm"]) for m in ms if m.get("plane_off_mm") is not None] or [np.nan])
    pt = np.median([m["plane_tilt_deg"] for m in ms if m.get("plane_tilt_deg") is not None] or [np.nan])
    nc = np.median([m["n_corrected"] for m in ms if "n_corrected" in m] or [np.nan])
    print(f"| {lab} | {f('raw_t_mm'):.1f} | {f('raw_r_deg'):.2f} | {f('al_t_mm'):.1f} | {f('al_r_deg'):.2f} | {po:.2f} | {pt:.2f} | {nc} |")
