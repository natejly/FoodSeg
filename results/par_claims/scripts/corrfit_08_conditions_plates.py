"""corrfit claims audit, script 8: robustness of the fitted corrections to sensing (CORRECTION_REFIT.md E.7) re-derived from the committed VAL-scene condition tables,
and the same on PLATE rows only.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_08_conditions_plates.py

Models are fitted on nightgen TRAIN under stock sensing (results/corrfit_dual/dual_gt_items.csv, split == train) with the repository's own eval.corrfit_dual_fit code and applied
unchanged to the VAL scenes re-run under NP (GT poses + clean depth), a_p70, NP + a_p70 (results/corrfit_dual/cond_{np,ap70,npap70}_items.csv).  Scene-clustered bootstrap B = 2000,
seed 0.  Compared with results/corrfit_dual/study/study_cond.json (all rows).  Plate-only = VAL rows whose container is a plate (227 items, 64 scenes).
Writes results/par_claims/corrfit_recompute/08_conditions_plates.json.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

REPO = K.REPO
sys.path.insert(0, str(REPO / "pipeline" / "eval"))
sys.path.insert(0, str(REPO / "pipeline"))
import corrfit_dual_fit as D  # noqa: E402
import corrfit_dual_study as S  # noqa: E402

R = K.RES
gt = S.load(R / "corrfit_dual/dual_gt_items.csv")
trn = gt[gt["split"] == "train"].reset_index(drop=True)
CN = ["none", "bias_global", "plane_only", "plane_bias", "carve_bias", "blend_stock", "blend_dual", "small_gbm:pred", "small_gbm_dual:pred", "refit", "refit_dual", "small_gbm:pred+guard", "refit_dual+guard"]
conds = {"B (stock sensing, VAL)": None, "NP": "corrfit_dual/cond_np_items.csv", "a_p70": "corrfit_dual/cond_ap70_items.csv", "NP+a_p70": "corrfit_dual/cond_npap70_items.csv"}
sc_json = json.loads((R / "corrfit_dual/study/study_cond.json").read_text())["cond"]
key = {"NP": "np", "a_p70": "ap70", "NP+a_p70": "npap70"}
out = {}
mx = 0.0
mx_by_model = {}
for tag, path in conds.items():
    cdf = gt[gt["split"] == "val"].reset_index(drop=True) if path is None else S.load(R / path)
    cv = cdf[cdf["split"] == "val"].reset_index(drop=True)
    yh = {n: D.fit_predict(n, trn, cv, None, {}) for n in CN}
    out[tag] = {}
    for scope in ("all", "plate", "bowl"):
        msk = np.ones(len(cv), bool) if scope == "all" else (cv["dish"] == scope).to_numpy()
        sub = cv[msk].reset_index(drop=True)
        A = {n: K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], yh[n][msk]) for n in CN}
        r = K.cluster_boot(A, sub["scene"], pairs=[(n, "bias_global") for n in CN if n not in ("none", "bias_global")], refs=("none",))
        for n in CN:
            r["models"][n]["signed_mean"] = float(K.signed(sub["geom_vol_ml"], sub["true_vol_ml"], yh[n][msk]).mean())
        out[tag][scope] = r
        if scope == "all" and tag in key:
            ref = [k for k in sc_json if k.startswith(key[tag])]
            if ref:
                st = sc_json[ref[0]]
                for n in CN:
                    for s_ in ("mean", "median"):
                        dd = max(abs(st["models"][n][s_] - r["models"][n][s_]), abs(st["models"][n][s_ + "_ci"][0] - r["models"][n][s_ + "_ci"][0]), abs(st["models"][n][s_ + "_ci"][1] - r["models"][n][s_ + "_ci"][1]))
                        mx_by_model[n] = max(mx_by_model.get(n, 0.0), dd)
                        mx = max(mx, dd)
    print(f"=== {tag}: VAL rows {len(cv)}, plate rows {out[tag]['plate']['n_items']} ({out[tag]['plate']['n_clusters']} scenes)", flush=True)
    for scope in ("all", "plate"):
        r = out[tag][scope]
        print(f"  [{scope}] none {r['models']['none']['mean']:.1f} (signed {r['models']['none']['signed_mean']:+.1f}) | " + " | ".join(
            f"{n} {K.fmt_pair(r['pairs'][f'{n} - none'], 'mean', 2)}" for n in ("bias_global", "plane_only", "small_gbm_dual:pred", "refit", "refit_dual", "blend_dual")), flush=True)
out["max_abs_diff_vs_committed_study_cond_json_all_rows"] = mx
out["max_abs_diff_by_model"] = mx_by_model
print("max abs diff vs committed study_cond.json (all rows, conditions NP / a_p70 / NP+a_p70):", mx)
print("  by model:", {k: round(v, 3) for k, v in mx_by_model.items()})
p = K.dump(out, "08_conditions_plates.json")
print("wrote", p)
