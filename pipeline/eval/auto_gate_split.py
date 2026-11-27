"""Auto-carve gate analysis on the v2/v3 B1 rows (offline, no cluster needed): per-item gate state, auto vs plane APE on
gated sets, and what-if sigma upper bounds. Usage: auto_gate_split.py ROWDIR_V2 ROWDIR_V3  (rows_{A,B1}* json, as sam3d_synth_report_v3.py)"""
import json, glob, sys, numpy as np
def load(d, tag):
    R = {}
    for p in sorted(glob.glob(f"{d}/rows_{tag}*.json")):
        for r in json.load(open(p)):
            if r["split"] in ("val", "test"): R[(r["scene"], r["item"])] = r
    return R
f = lambda r, k: float(r[k]) if isinstance(r.get(k), (int, float)) and np.isfinite(r[k]) else np.nan
ape = lambda e, g: abs(100 * (e / g - 1))
V = {}
for ver, d in (("v2", sys.argv[1]), ("v3", sys.argv[2])):
    V[ver] = (load(d, "A_"), load(d, "B1"))
ok = lambda r: f(r, "gt_ml") > 1 and not r["off_container"] and np.isfinite(f(r, "env_ml"))
keys = [k for k in V["v3"][0] if k in V["v3"][1] and k in V["v2"][0] and k in V["v2"][1] and ok(V["v3"][0][k]) and ok(V["v2"][0][k])]
print("n keys", len(keys))
def stat(ver, ks, fn):
    A, B = V[ver]; v = np.array([ape(fn(A[k], B[k]), f(A[k], "gt_ml")) for k in ks]); v = v[np.isfinite(v)]
    return (np.median(v) if len(v) else np.nan, len(v))
auto = lambda A, B: f(B, "auto1.0_ml"); plane = lambda A, B: f(B, "env_ml"); planeA = lambda A, B: f(A, "env_ml")
used = {ver: {k: bool(f(V[ver][1][k], "auto1.0_used")) for k in keys} for ver in V}
for ver in V: print(ver, "gate pass %.0f%%, fallback %.0f%%" % (100 * np.mean(list(used[ver].values())), 100 * (1 - np.mean(list(used[ver].values())))))
sets = {"all": keys, "pass v2 & v3": [k for k in keys if used["v2"][k] and used["v3"][k]],
        "pass v2 only": [k for k in keys if used["v2"][k] and not used["v3"][k]],
        "pass v3 (any v2)": [k for k in keys if used["v3"][k]], "fail v3 (any v2)": [k for k in keys if not used["v3"][k]],
        "fail v2 (any v3)": [k for k in keys if not used["v2"][k]]}
for nm, ks in sets.items():
    print(f"\n{nm} (n={len(ks)})")
    for ver in ("v2", "v3"):
        if ks: print("  ", ver, "auto %.1f (n=%d) | plane(B1) %.1f | plane(A) %.1f" % (*stat(ver, ks, auto), stat(ver, ks, plane)[0], stat(ver, ks, planeA)[0]))
# what-if upper sigma bound on v3 val+test (NOT for tuning; reporting only). auto k stored; recompute from 'pcarve' not possible, use per-k stored ml only when used.
print("\nsigma_hat per item (v3) vs |APE auto| when gate passes vs fails:")
for ver in V:
    s = np.array([f(V[ver][1][k], "pipe_sigma_mm") for k in keys]); e = np.array([ape(auto(V[ver][0][k], V[ver][1][k]), f(V[ver][0][k], "gt_ml")) for k in keys])
    for lo, hi in ((0, 4), (4, 6), (6, 8), (8, 10), (10, 99)):
        m = (s >= lo) & (s < hi)
        print(f"  {ver} sigma_hat [{lo},{hi}) n={m.sum()} median plane(B1) APE {np.nanmedian([ape(plane(V[ver][0][k], V[ver][1][k]), f(V[ver][0][k], 'gt_ml')) for k, mm in zip(keys, m) if mm]) if m.any() else np.nan:.1f}  carve k=1.0 forced? n/a")
