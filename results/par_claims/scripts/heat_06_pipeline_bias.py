"""PAR/claims, study heat: "the frozen pipeline volume is biased on the held-out foods (median ln(GT / pipeline) -0.18, i.e. +20 % over-estimate, against -0.04 on
val and -0.05 on DEV)" (docs/HEATMAP_CONSENSUS.md lines 325 and 362).  No committed result file holds it; it is recomputed from the H6 sample pickles
(instance rows: `target` = GT volume (ml) of the GT item(s) the instance owns, `pipe` = frozen pipeline volume (ml); only instances that own a GT item;
the log ratio is ln(target / pipe), as the H6-I training target of the document, line 317).

    nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_06_pipeline_bias.py
Writes results/par_claims/heat_recompute/06_pipeline_bias.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(REPO / "pipeline"))
from eval import heat_h6_report as HR  # noqa: E402

H6 = Path("/tmp/heat/h6")
NG = Path("/tmp/heat/ng/h6")
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
res = {}
for label, specs in (("dev_single", [f"single={H6 / 'single.pkl'}"]), ("dev_food", [f"food={H6 / 'food.pkl'}"]), ("test29", [f"test={H6 / 'test.pkl'}"]),
                     ("ng_val_full", [f"ngval={NG / 'val.pkl'}"]), ("ng_heldout_full", [f"ngheld={NG / 'test.pkl'}"]), ("ng_train_full", [f"ngtrain={NG / 'train.pkl'}"])):
    recs = HR.load(specs)
    out = {}
    for sub, f in (("all", lambda r: True), ("plate", lambda r: r["meta"].get("container") == "plate"), ("bowl", lambda r: r["meta"].get("container") != "plate")):
        t = [float(np.log(float(x["target"]) / float(x["pipe"]))) for r in recs.values() if f(r) for x in r["inst"] if x.get("target") and float(x["target"]) > 0 and float(x["pipe"]) > 0]
        out[sub] = {"n_instances": len(t), "median_ln_gt_over_pipeline": float(np.median(t)) if t else None, "implied_median_pipeline_over_gt_pct": float((np.exp(-np.median(t)) - 1) * 100) if t else None,
                    "n_scenes": sum(1 for r in recs.values() if f(r))}
    res[label] = out
    print(label, {k: (v["n_scenes"], v["n_instances"], round(v["median_ln_gt_over_pipeline"], 3)) for k, v in out.items()})
json.dump(res, open(OUT / "06_pipeline_bias.json", "w"), indent=1)
