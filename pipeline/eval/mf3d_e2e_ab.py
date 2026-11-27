"""Paired A-vs-B comparison on the objects that are ok in both (run after mf3d_e2e_report): python3 -m eval.mf3d_e2e_ab DIR"""
import csv, sys
from pathlib import Path
import numpy as np
D = Path(sys.argv[1])
f = lambda x: float(x) if x not in ("", None) else np.nan
R = list(csv.DictReader(open(D / "per_object.csv")))
ms = {(r["key"], r["variant"]): r for r in csv.DictReader(open(D / "maskstats.csv"))}
by = {(r["mode"], r["variant"], r["key"]): r for r in R if not r["error"]}
cols = ["ape_vol_sheet", "ape_vols_sheet", "ape_mass_pipe", "ape_kcal_oraclename", "ape_kcal_predname"]
for var in ("orbit", "top1"):
    for bowl in ("False", "True"):
        keys = [k for (m, v, k), r in by.items() if m == "B" and v == var and r["bowl"] == bowl and ("A", var, k) in by]
        if not keys:
            continue
        print(f"\n{var} bowl={bowl}: {len(keys)} objects ok in both")
        for c in cols:
            a = np.array([f(by[("A", var, k)][c]) for k in keys]); b = np.array([f(by[("B", var, k)][c]) for k in keys])
            print(f"  {c:22s} A median {np.nanmedian(a):5.1f} mean {np.nanmean(a):5.1f} | B median {np.nanmedian(b):5.1f} mean {np.nanmean(b):5.1f} | B<A on {100*np.mean(b<a):.0f}% of objects")
        va = np.array([f(by[("A", var, k)]["vol_env_ml"]) for k in keys]); vb = np.array([f(by[("B", var, k)]["vol_env_ml"]) for k in keys])
        print(f"  vol_env A/B median ratio {np.median(va/vb):.3f}; A larger on {100*np.mean(va>vb):.0f}%")
        g = np.array([int(ms[(k, var)]["gt_px"]) for k in keys if (k, var) in ms]); s = np.array([int(ms[(k, var)]["sam_px"]) for k in keys if (k, var) in ms])
        i = np.array([int(ms[(k, var)]["inter_px"]) for k in keys if (k, var) in ms])
        print(f"  mask px GT/SAM median {np.median(g/np.maximum(s,1)):.3f}; SAM precision (inter/SAM) median {np.median(i/np.maximum(s,1)):.3f}; GT recall (inter/GT) median {np.median(i/g):.3f}")
        nm = [by[("B", var, k)] for k in keys]
        print(f"  B name_match {100*np.mean([r['name_match']=='True' for r in nm]):.0f}%, vlm_names empty->'food': {sum(r['pred_name']=='food' for r in nm)}")
# naming effect inside B: matched vs unmatched names
for var in ("orbit", "top1"):
    B = [r for (m, v, k), r in by.items() if m == "B" and v == var and r["bowl"] == "False"]
    for lab, sel in (("name match", [r for r in B if r["name_match"] == "True"]), ("name miss", [r for r in B if r["name_match"] != "True"])):
        print(f"{var} B {lab}: n={len(sel)} mass_pipe median APE {np.nanmedian([f(r['ape_mass_pipe']) for r in sel]):.1f}, density_pipe/true median {np.nanmedian([f(r['density_pipe'])/f(r['density_true']) for r in sel]):.2f}")
# compensating errors: signed volume bias (vs sheet) of A and B, split by B mask IoU
print()
for var in ("orbit", "top1"):
    keys = [k for (m, v, k), r in by.items() if m == "B" and v == var and r["bowl"] == "False" and ("A", var, k) in by]
    iou = np.array([f(by[("B", var, k)]["mask_iou"]) for k in keys])
    for lab, sel in (("IoU>=0.9", iou >= 0.9), ("IoU<0.9", iou < 0.9)):
        ks = [k for k, s in zip(keys, sel) if s]
        ba = np.array([f(by[("A", var, k)]["bias_vol_sheet"]) for k in ks]); bb = np.array([f(by[("B", var, k)]["bias_vol_sheet"]) for k in ks])
        print(f"{var} {lab}: n={len(ks)}  signed bias vs sheet  A {np.median(ba):+.1f}%  B {np.median(bb):+.1f}%   median APE A {np.median(abs(ba)):.1f} B {np.median(abs(bb)):.1f}")
    nv = sum(f(by[('B', var, k)]['vol_env_ml']) <= 0 or f(by[('B', var, k)]['vol_env_ml']) < 5 for k in keys)
    print(f"{var}: B objects with volume < 5 mL (non-positive / near-empty): {nv} of {len(keys)}")
