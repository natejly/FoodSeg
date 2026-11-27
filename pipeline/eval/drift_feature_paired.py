"""Paired per-item |APE| change (auto k=1, gate 8 mm) B - A. Usage: drift_feature_paired.py A_glob B_glob  (rows json of drift_correct_synth / drift_feature_synth)"""
import glob, json, sys
import numpy as np
def load(g):
    R = {}
    for p in glob.glob(g):
        for r in json.load(open(p))["rows"]:
            if r["gt_ml"] > 1 and not r["off_container"]: R[(r["scene"], r["item"])] = r
    return R
def est(r):
    s = r["sigma_mm"]; ok = r["n_views"] >= 8 and r["gap_deg"] <= 210 and s is not None and 0.3 <= s <= 8 and "forced_k1.0_ml" in r
    return r["forced_k1.0_ml"] if ok else r["plane_ml"]
A, B = load(sys.argv[1]), load(sys.argv[2]); ks = sorted(set(A) & set(B))
d = np.array([abs(100 * (est(B[k]) / B[k]["gt_ml"] - 1)) - abs(100 * (est(A[k]) / A[k]["gt_ml"] - 1)) for k in ks])
print(f"{len(ks)} items: paired |APE| change median {np.median(d):+.2f} pp, mean {d.mean():+.2f} pp, better by >2pp {(d<-2).sum()}, worse by >2pp {(d>2).sum()}")
