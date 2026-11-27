"""Score gate / margin candidates from auto_gate_whatif.py rows. Pick on TRAIN, report VAL+TEST once. Usage: auto_gate_report.py train.json valtest.json"""
import json, sys, numpy as np
L = lambda p: [r for r in json.load(open(p)) if r["gt_ml"] > 1 and not r["off_container"]]
ape = lambda e, g: abs(100 * (e / g - 1))
def cands(r):
    s, si = r["sigma_mm"], r["sigma_in_mm"]; P = r["plane_ml"]; ok = lambda k: r.get(k, P)
    c = {"plane": P, "gate now (k=1, sigma<=8)": ok("forced_k1.0_ml") if r["gate_used"] else P}
    for U in (10, 12, 15, 99):
        c[f"k=1 forced, sigma<={U}"] = ok("forced_k1.0_ml") if s is not None and 0.3 <= s <= U else P
    for cap in (4, 6, 8):
        c[f"k=1, margin cap {cap} mm, no sigma bound"] = ok(f"cap{cap}_k1.0_ml")
    c["k=1.5, margin cap 8 mm"] = ok("cap8_k1.5_ml")
    c["within-view sigma, k=1.0 (gate 0.3-8 on it)"] = ok("within_k1.0_ml") if si is not None and 0.3 <= si <= 8 else P
    c["within-view sigma, k=1.5"] = ok("within_k1.5_ml") if si is not None and 0.3 <= si <= 8 else P
    for m in ("2", "3", "4", "6"): c[f"fixed margin {m} mm"] = r["fixed"][m]
    return c
out = []
for tag, p in (("TRAIN (arkit poses, 59 scans)", sys.argv[1]), ("VAL+TEST (confirmation only)", sys.argv[2])):
    R = L(p); sc = {r["scene"]: r for r in R}
    hi = [r for r in R if r["sigma_mm"] is not None and r["sigma_mm"] > 8]
    out.append(f"\n### {tag}: {len(R)} items, {len(sc)} scans, gate fallback now {100*np.mean([not r['gate_used'] for r in R]):.0f}% of items (sigma_hat>8: {len(hi)} items)\n")
    out.append("| candidate | median APE all | mean APE all | signed med all | median APE on sigma_hat>8 items | signed med on those |\n|---|---|---|---|---|---|")
    names = list(cands(R[0]))
    for n in names:
        e = np.array([100 * (cands(r)[n] / r["gt_ml"] - 1) for r in R]); eh = np.array([100 * (cands(r)[n] / r["gt_ml"] - 1) for r in hi])
        out.append(f"| {n} | {np.median(abs(e)):.1f} | {np.mean(abs(e)):.1f} | {np.median(e):+.1f} | {np.median(abs(eh)):.1f} | {np.median(eh):+.1f} |")
print("\n".join(out))
