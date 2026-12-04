"""corrfit claims audit, script 9: the SAM-mask replay of E.6 re-derived (label-free models only) and restricted to PLATE rows.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_09_sam_replay_plates.py

For the models that need no label predictor (none, bias_global, blend_stock, blend_dual, refit, refit_dual) the leave-one-family-out runs of the study are repeated with the
repository's own eval.corrfit_dual_fit.lofo on (a) SAM-mask rows trained and tested (LOFO on the SAM table) and (b) GT-mask rows (TRAIN+VAL) fitted, SAM rows predicted,
and compared with results/corrfit_dual/study/study.json.  Family-clustered bootstrap B = 2000, seed 0.  Plate-only = rows whose container is a plate.
Writes results/par_claims/corrfit_recompute/09_sam_replay_plates.json.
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
NAMES = ["none", "bias_global", "blend_stock", "blend_dual", "refit", "refit_dual"]
gt = S.trval(S.load(R / "corrfit_dual/dual_gt_items.csv"))
sam = S.trval(S.load(R / "corrfit_dual/dual_sam_items.csv"))
st = json.loads((R / "corrfit_dual/study/study.json").read_text())
out = {}
for mode, (train, test, key) in {"sam_trained": (sam, sam, "lofo_sam_trained"), "gt_trained_sam_deployed": (gt, sam, "lofo_gt_trained_sam_deployed")}.items():
    oof = D.lofo(train, NAMES, test=test, workers=1)
    out[mode] = {}
    mx = 0.0
    for scope in ("all", "plate"):
        msk = np.ones(len(test), bool) if scope == "all" else (test["dish"] == "plate").to_numpy()
        sub = test[msk].reset_index(drop=True)
        A = {n: K.ape(sub["geom_vol_ml"], sub["true_vol_ml"], oof[n][msk]) for n in NAMES}
        r = K.cluster_boot(A, sub["family"], pairs=[("blend_dual", "blend_stock"), ("refit_dual", "refit")], refs=("none", "bias_global"))
        for n in NAMES:
            r["models"][n]["signed_mean"] = float(K.signed(sub["geom_vol_ml"], sub["true_vol_ml"], oof[n][msk]).mean())
        out[mode][scope] = r
        if scope == "all":
            for n in NAMES:
                e = st[key]["models"][n]
                for s_ in ("mean", "median"):
                    mx = max(mx, abs(e[s_] - r["models"][n][s_]), abs(e[s_ + "_ci"][0] - r["models"][n][s_ + "_ci"][0]), abs(e[s_ + "_ci"][1] - r["models"][n][s_ + "_ci"][1]))
    out[mode]["max_abs_diff_vs_committed_study_json_all_rows"] = mx
    print(f"=== {mode}: max abs diff vs committed study.json {mx:.2e}", flush=True)
    for scope in ("all", "plate"):
        r = out[mode][scope]
        print(f"  [{scope}] N {r['n_items']}, families {r['n_clusters']}: " + " | ".join(f"{n} {K.fmt(r['models'][n])}" for n in NAMES), flush=True)
        print("      d vs bias_global: " + " | ".join(f"{n} {K.fmt_pair(r['pairs'][f'{n} - bias_global'], 'mean', 2)}" for n in ("blend_dual", "refit", "refit_dual")), flush=True)
sc = pd.read_csv(R / "corrfit_dual/dual_sam_scenes.csv")
out["miss"] = {"unmatched_gt_all": int(sc["n_unmatched"].sum()), "gt_scored_all": int(sc["n_gt_scored"].sum()), "orphans_all": int(sc["n_orphans"].sum())}
# loss of training on GT masks and deploying on SAM masks, per model, all rows and plate rows (point estimates)
loss = {}
for scope in ("all", "plate"):
    loss[scope] = {n: out["gt_trained_sam_deployed"][scope]["models"][n]["mean"] - out["sam_trained"][scope]["models"][n]["mean"] for n in NAMES}
out["gt_trained_minus_sam_trained_mean_ape"] = loss
print("GT-trained minus SAM-trained mean APE (pp):", {k: {n: round(v, 2) for n, v in d.items()} for k, d in loss.items()})
p = K.dump(out, "09_sam_replay_plates.json")
print("wrote", p)
