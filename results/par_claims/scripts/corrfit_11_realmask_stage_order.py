"""corrfit claims audit, script 11: the stage-order finding of MAIN/realmask (docs/REAL_MASKS.md) applied to the real cells of CORRECTION_REFIT.md F.3.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/corrfit_11_realmask_stage_order.py

results/realmask/factor_table.csv holds, per mask configuration (`cell`) and per volume path (`vp`: 'stored' = masks supplied before the pose refinement, the condition of REAL_CHECK T2 / gate g1
and of corrfit's real-scan runner; 'live' = the shipped order, SAM 3 after the refinement), the four real item volumes (plate / towel scan x kiwi / sweet potato) and their error against the
handbook-density truth.  Here: the corrfit F.3 stock cells (results/corrfit_real/real_cells.csv, all frames) are compared with the 'stored' row, and the median absolute / mean signed error of the four
items is computed for both paths.  Writes results/par_claims/corrfit_recompute/11_realmask_stage_order.json.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

R = K.RES
ft = pd.read_csv(R / "realmask/factor_table.csv")
rc = pd.read_csv(R / "corrfit_real/real_cells.csv")
rc = rc[rc["n"].astype(str) == "all"]
cols = ["plate_kiwi", "plate_sweet potato", "towel_kiwi", "towel_sweet potato"]
truth = {"kiwi": 90.5, "sweet potato": 252.0}
out = {"truth_ml": truth}


def row(cell, vp):
    r = ft[(ft["cell"] == cell) & (ft["vp"] == vp)].iloc[0]
    vols = [float(r[c + "_ml"]) for c in cols]
    errs = [float(r[c + "_err"]) for c in cols]
    chk = [100 * (v / truth["kiwi" if "kiwi" in c else "sweet potato"] - 1) for v, c in zip(vols, cols)]
    assert np.allclose(errs, chk, atol=0.05), (errs, chk)
    return {"volumes_ml": [round(v, 2) for v in vols], "errors_pct": [round(e, 2) for e in errs], "median_abs_pct": float(np.median(np.abs(errs))), "mean_signed_pct": float(np.mean(errs)),
            "plate_refine": r["plate_refine"], "towel_refine": r["towel_refine"]}


out["masks_first_stored_path_REAL_CHECK_g1"] = row("STORED", "stored")
out["live_path_stored_masks"] = row("STORED", "live")
out["live_path_live_masks_BASE"] = row("O_live", "live")
# corrfit F.3 stock cells (all frames): kiwi / sweet potato on the plate scan, then the towel scan
pl = rc[rc["scan"].astype(str).str.startswith("20261017_212836")].set_index("item")
tw = rc[rc["scan"].astype(str).str.startswith("20261017_213105")].set_index("item")
f3 = [float(pl.loc["kiwi", "stock_ml"]), float(pl.loc["sweet potato", "stock_ml"]), float(tw.loc["kiwi", "stock_ml"]), float(tw.loc["sweet potato", "stock_ml"])]
out["corrfit_F3_stock_cells_ml"] = [round(v, 2) for v in f3]
out["max_abs_diff_F3_stock_vs_masks_first_row_ml"] = float(np.max(np.abs(np.array(f3) - np.array(out["masks_first_stored_path_REAL_CHECK_g1"]["volumes_ml"]))))
for k in ("masks_first_stored_path_REAL_CHECK_g1", "live_path_stored_masks", "live_path_live_masks_BASE"):
    e = out[k]
    print(f"{k:42s} volumes {e['volumes_ml']} errors {e['errors_pct']} median abs {e['median_abs_pct']:.1f} % mean signed {e['mean_signed_pct']:+.1f} % refine plate/towel {e['plate_refine']}/{e['towel_refine']}")
print("corrfit F.3 stock cells (all frames):", out["corrfit_F3_stock_cells_ml"], "max abs diff vs the masks-first row:", round(out["max_abs_diff_F3_stock_vs_masks_first_row_ml"], 3), "mL")
p = K.dump(out, "11_realmask_stage_order.json")
print("wrote", p)
