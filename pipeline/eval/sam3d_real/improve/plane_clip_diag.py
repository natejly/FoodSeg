"""Summarise plane_clip diag.json vs per-frame error (ext/base and raw/base reconstructed from diag). python plane_clip_diag.py base|more"""
import json, sys
import numpy as np
from scipy.stats import spearmanr
ds = sys.argv[1]; d0 = f"results/sam3d_real_improve/plane_clip_{ds}"
D = json.load(open(f"{d0}/diag.json")); T = json.load(open(f"{d0}/results.json"))["truth"]
print("truth sample", list(T.items())[:2])
for mode in ("pm", "mono"):
    R = [x for x in D if x["mode"] == mode]
    for x in R:
        t = T[x["item"]]; t = t if np.isscalar(t) else (t.get("ml") or list(t.values())[0])
        x["e_ext"] = 100 * (x["s_ext_base"] ** 3 * x["mesh_ml"] / t - 1); x["e_raw"] = 100 * (x["mesh_ml"] / t - 1)
    q = lambda k: np.array([x[k] for x in R if k in x])
    print(f"\n[{ds}/{mode}] n={len(R)}")
    for k in ("pen_vol_fracG", "pen_depth_mmG", "gap_mmG", "min_h_mmG", "tilt_deg", "offset_mm"):
        v = q(k)
        if len(v): print(f"  {k}: med {np.median(v):.2f} p10 {np.percentile(v,10):.2f} p90 {np.percentile(v,90):.2f} max {v.max():.2f}")
    for k in ("pen_vol_fracG", "pen_depth_mmG", "gap_mmG", "tilt_deg"):
        xs = [x for x in R if k in x]
        if len(xs) > 4:
            a = np.array([x[k] for x in xs])
            for e in ("e_ext", "e_raw"):
                b = np.array([x[e] for x in xs])
                print(f"  spearman({k}, |{e}|)={spearmanr(a,np.abs(b))[0]:+.2f}  vs signed={spearmanr(a,b)[0]:+.2f}")
