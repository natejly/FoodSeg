"""s3dfit_ceil_identities: the identities (3) of docs/S3D_FIT.md 0.9 and (I3) to (I5) of 0.12 (f), the oracle cells of stage 1a against the committed budget rows of round 1 (`results/voldial/round1/r1_items.csv`, DEV rows).

    PYTHONPATH=pipeline:. python3 -m tools.s3dfit_ceil_identities --ceil DIR --cells results/s3deasy/inputs/cells_stock_T0.tsv --r1 results/voldial/round1/r1_items.csv --out results/s3dfit/ceil

Per cell (T0, stock knob set; the budget rows b2_* are those of the forced-carve run, the run whose capture the cell uses):
  (I3) survivors: the capture's `surv_ml` against `b2_survivors_ml`; `v_carve` against `v_carve`, `hidden_ml` against `-b2_hidden_model`;
  (I4) V_tight(TRUE) against `b2_survivors_ml` minus the sum of the eight `b2_fp_*` components (the budget's own `frac`: survivors that the true solid lacks), as a difference in mL and relative to the true volume;
  (I5) X_TRUE (raw and clipped) against the unseen components of the budget: `b2_fp_hidden + b2_fp_far` (survivors the truth lacks in the hidden and far classes), `b2_hidden + b2_far` (the signed unseen volume U that O_hid1 subtracts,
       positive part minus negative part), `b2_fn_hidden + b2_fn_far` (truth voxels the carve removed there), and the other fp classes (survivors the truth lacks under the seen-face classes);
and V_close(TRUE) against O_hid1 = v_carve + hidden_ml - U.  Writes `identities.csv` (one row per cell) and `identities.json` (summary).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3dfit_ceil_run as RUN
from eval import s3dfit_data as D
from eval import voldial_score as VS

FP = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep")


def build(ceil: Path, cells_file: Path, r1: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    r1 = r1[(r1["knob"] == "stock") & (r1["capture"] == "T0")]
    out = []
    for c in RUN.t0_cells(D.read_cells(cells_file)):
        p = Path(ceil) / "cells" / c["celltag"] / f"{c['scene']}.json"
        rec = json.loads(p.read_text())
        comps = rec.get("comps") or {}
        if "TRUE" not in comps:
            continue
        d, _ = VS.prepare(r1[(r1["masks"] == c["masks"]) & (r1["rung"] == c["rung"]) & (r1["sensor"] == c["sensor"]) & (r1["scene"] == c["scene"])], "DEV")
        if len(d) != 1:
            out.append({"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "masks": c["masks"], "rung": c["rung"], "why": f"{len(d)} round-1 rows"})
            continue
        b = d.iloc[0]
        fp = {k: float(b[f"b2_fp_{k}"]) for k in FP}
        fn_unseen = float(b["b2_fn_hidden"]) + float(b["b2_fn_far"])
        fp_unseen = fp["hidden"] + fp["far"]
        u = float(b["b2_hidden"]) + float(b["b2_far"])
        t = comps["TRUE"]
        idn = comps["identities"]
        row = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "masks": c["masks"], "rung": c["rung"], "true_vol_ml": float(b["true_vol_ml"]),
               "surv_ml": comps["surv_ml"], "b2_survivors_ml": float(b["b2_survivors_ml"]), "surv_diff": comps["surv_ml"] - float(b["b2_survivors_ml"]),
               "v_carve_diff": idn["v_carve"] - float(b["v_carve"]), "hidden_ml_diff": idn["hidden_ml"] + float(b["b2_hidden_model"]),
               "vtight_true": t["V_tight"], "budget_vtight": float(b["b2_survivors_ml"]) - sum(fp.values()), "register_resid_mm": (comps.get("registration") or {}).get("register_resid_mm")}
        row["vtight_diff"] = row["vtight_true"] - row["budget_vtight"]
        row["vtight_diff_rel_true"] = row["vtight_diff"] / row["true_vol_ml"]
        row.update(x_true_raw=t["X_raw_ml"], x_true_clip=t["X_ml"], fp_unseen=fp_unseen, u_signed=u, fn_unseen=fn_unseen, fp_other=sum(v for k, v in fp.items() if k not in ("hidden", "far")),
                   v_close_true=t["V_close"], o_hid1=idn["v_carve"] + idn["hidden_ml"] - u)
        row["x_minus_fp_unseen"] = row["x_true_raw"] - fp_unseen
        row["x_minus_u"] = row["x_true_raw"] - u
        row["v_close_minus_o_hid1"] = row["v_close_true"] - row["o_hid1"]
        out.append(row)
    df = pd.DataFrame(out)
    if "surv_ml" not in df or df["surv_ml"].notna().sum() == 0:                                  # no cell found its round-1 row
        return df, {"n_cells": int(len(df)), "n_without_round1_row": int(len(df))}
    ok = df[df["surv_ml"].notna()]
    s = {"n_cells": int(len(df)), "n_without_round1_row": int(df["surv_ml"].isna().sum()),
         "max_abs_surv_diff": float(ok["surv_diff"].abs().max()), "max_abs_v_carve_diff": float(ok["v_carve_diff"].abs().max()), "max_abs_hidden_ml_diff": float(ok["hidden_ml_diff"].abs().max()),
         "vtight_diff_rel_true_median_abs": float(ok["vtight_diff_rel_true"].abs().median()), "vtight_diff_rel_true_p90_abs": float(ok["vtight_diff_rel_true"].abs().quantile(0.9)), "vtight_diff_rel_true_max_abs": float(ok["vtight_diff_rel_true"].abs().max()),
         "x_minus_fp_unseen_median": float(ok["x_minus_fp_unseen"].median()), "x_minus_u_median": float(ok["x_minus_u"].median()), "fn_unseen_median": float(ok["fn_unseen"].median()), "fp_other_median": float(ok["fp_other"].median()),
         "v_close_minus_o_hid1_median": float(ok["v_close_minus_o_hid1"].median())}
    for rung in sorted(set(ok["rung"])):
        g = ok[ok["rung"] == rung]
        s[f"vtight_diff_rel_true_median_abs_rung_{rung}"] = float(g["vtight_diff_rel_true"].abs().median())
    return df, s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ceil", type=Path, required=True)
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--r1", type=Path, default=Path("results/voldial/round1/r1_items.csv"))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    df, s = build(a.ceil, a.cells, pd.read_csv(a.r1, low_memory=False))
    a.out.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out / "identities.csv", index=False)
    (a.out / "identities.json").write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))
    return 0 if s["n_without_round1_row"] == 0 and s.get("max_abs_surv_diff", 1.0) < 1e-6 and s.get("max_abs_v_carve_diff", 1.0) < 1e-6 else 1


if __name__ == "__main__":
    sys.exit(main())
