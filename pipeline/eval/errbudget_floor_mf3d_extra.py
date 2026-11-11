import json
import sys

import numpy as np

D = sys.argv[1]
rows = json.load(open(D + "/mf3d_objects.json"))
rows = [r for r in rows if not r["bowl"]]
W = [r for r in rows if r["watertight"]]
N = [r for r in rows if not r["watertight"]]
cb = 1.086
for lab, S in (("W", W), ("N", N)):
    v = np.array([r["vox_fill_ml"] / (cb * r["sheet"]) for r in S if r["vox_fill_ml"] is not None])
    print(lab, len(v), "median", np.median(v).round(3), ">5%", np.mean(abs(v - 1) > .05).round(2), ">10%", np.mean(abs(v - 1) > .10).round(2), ">20%", np.mean(abs(v - 1) > .20).round(2), ">30%", np.mean(abs(v - 1) > .30).round(2))
# APE of N vs mismatch flag
bad = [r for r in N if r["vox_fill_ml"] is not None and abs(r["vox_fill_ml"] / (cb * r["sheet"]) - 1) > 0.2]
ok = [r for r in N if r["vox_fill_ml"] is not None and abs(r["vox_fill_ml"] / (cb * r["sheet"]) - 1) <= 0.2]
print("N voxel-sheet mismatch>20%:", len(bad), "median APE", np.median([r["ape_sheet"] for r in bad]), "signed", np.median([r["sgn_sheet"] for r in bad]), "| agree<=20%:", len(ok), np.median([r["ape_sheet"] for r in ok]), np.median([r["sgn_sheet"] for r in ok]))
ok10 = [r for r in N if r["vox_fill_ml"] is not None and abs(r["vox_fill_ml"] / (cb * r["sheet"]) - 1) <= 0.10]
print("N voxel agrees within 10%:", len(ok10), "median APE", np.median([r["ape_sheet"] for r in ok10]), "signed", np.median([r["sgn_sheet"] for r in ok10]))
# 'est' vs voxel-fill volume as alternative truth for N
a = np.array([100 * abs(r["est"] / (r["vox_fill_ml"] / cb) - 1) for r in N if r["vox_fill_ml"]])
print("N: APE of default vs bias-corrected voxel volume: median", np.median(a))
# multi-component and boundary classes
for lab, f in (("open edges", lambda r: r["n_boundary_edges"] and r["n_boundary_edges"] > 0), ("nonmanifold", lambda r: r["n_nonmanifold_edges"] and r["n_nonmanifold_edges"] > 0), ("multicomp>1", lambda r: r["n_components"] and r["n_components"] > 1)):
    S = [r for r in N if f(r)]
    if S:
        print(lab, len(S), "median APE", round(float(np.median([r["ape_sheet"] for r in S])), 2), "signed", round(float(np.median([r["sgn_sheet"] for r in S])), 2))
S = [r for r in N if not (r["n_boundary_edges"] and r["n_boundary_edges"] > 0) and not (r["n_nonmanifold_edges"] and r["n_nonmanifold_edges"] > 0)]
print("N with neither open nor nonmanifold edges after weld:", len(S))
# multi-component in W and APE
for lab, S in (("W multi", [r for r in W if r["n_components"] > 1]), ("W single", [r for r in W if r["n_components"] == 1]), ("N multi", [r for r in N if r["n_components"] > 1]), ("N single", [r for r in N if r["n_components"] == 1])):
    print(lab, len(S), round(float(np.median([r["ape_sheet"] for r in S])), 2), round(float(np.median([r["sgn_sheet"] for r in S])), 2))
# W sheet-vs-mesh mismatches
for r in W:
    if abs(r["sheet"] / r["mesh"] - 1) > 0.02:
        print("W mismatch", r["key"], r["sheet"], round(r["mesh"], 2), "vox/1.086", round(r["vox_fill_ml"] / 1.086, 1), "est", round(r["est"], 1))
be = np.array([r["n_boundary_edges"] for r in N if r["n_boundary_edges"]])
print("N boundary edges (objects with any): median", np.median(be), "p90", np.percentile(be, 90), "max", be.max())
print("N inconsistent winding edges>0:", sum(1 for r in N if r["n_wind_inconsistent_edges"] and r["n_wind_inconsistent_edges"] > 0), "duplicate faces>0:", sum(1 for r in N if r["n_duplicate_faces"] and r["n_duplicate_faces"] > 0),
      "signed<0:", sum(1 for r in N if r["signed_vol_ml"] is not None and r["signed_vol_ml"] < 0), "comp_neg>0.5% comp_pos:", sum(1 for r in N if r["comp_neg_ml"] and r["comp_neg_ml"] > 0.005 * r["comp_pos_ml"]))
