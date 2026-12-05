"""voldial_test_idcheck: identity of the batches run with the restricted F7 spec and budget-off cells (docs/VOL_DIAL.md A7, `results/voldial/test/inputs/hull_test.json`) against the committed round-2b rows of the same DEV cells.

  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_idcheck --new NEW_ITEMS.csv --old results/voldial/round2b/r2b_items.csv --out results/voldial/test/identity_restricted_spec_gt.json [--atol 1e-6]

Rows are matched on (celltag, scene, item_id); the numeric columns below must agree within `atol` (the gate of 0.8 is 1e-6 mL; the round-2b batches themselves reproduced round 1 to 0.0 mL), the string / flag columns exactly.  DEV scenes only
(the committed round-2b rows hold no other).  Rows of NEW that have no OLD row, and the reverse for the cells present in NEW, are counted and fail the check.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

NUM = ("true_vol_ml", "v_stock", "v_carve", "v_plane", "v_env", "h_on_carve_d8m8_ml", "h_only_d2m1_ml", "h_cand_ml", "h_carve_ml", "h_n_views", "h_n_views_used", "h_margin_mm", "h_min_votes", "sigma_mm", "margin_mm")
FLAG = ("gate_used", "scored", "n_gt", "name", "gt_id", "split", "category")
KEY = ["celltag", "scene", "item_id"]


def compare(new: pd.DataFrame, old: pd.DataFrame, atol: float, expected_cells: list[str] | None = None) -> dict:
    cells = set(new["celltag"].astype(str) + "/" + new["scene"].astype(str))
    o = old[(old["celltag"].astype(str) + "/" + old["scene"].astype(str)).isin(cells)]
    n, o = new.set_index(KEY), o.set_index(KEY)
    out = {"n_new": int(len(n)), "n_old_same_cells": int(len(o)), "dup_new": int(n.index.duplicated().sum()), "dup_old": int(o.index.duplicated().sum()), "only_new": int((~n.index.isin(o.index)).sum()), "only_old": int((~o.index.isin(n.index)).sum()), "columns": {}}
    common = n.index.intersection(o.index)
    out["n_compared"] = int(len(common))
    for c in NUM:
        if c in n.columns and c in o.columns:
            a, b = pd.to_numeric(n.loc[common, c], errors="coerce").to_numpy(float), pd.to_numeric(o.loc[common, c], errors="coerce").to_numpy(float)
            both = np.isfinite(a) & np.isfinite(b)
            nan_mismatch = int((np.isfinite(a) != np.isfinite(b)).sum())
            out["columns"][c] = {"max_abs_diff": float(np.abs(a[both] - b[both]).max()) if both.any() else None, "n_finite_both": int(both.sum()), "finite_mismatch": nan_mismatch}
        else:
            out["columns"][c] = {"missing_in": [k for k, d in (("new", n), ("old", o)) if c not in d.columns]}
    for c in FLAG:
        if c in n.columns and c in o.columns:
            a, b = n.loc[common, c], o.loc[common, c]
            an, bn = pd.to_numeric(a, errors="coerce"), pd.to_numeric(b, errors="coerce")
            if an.notna().equals(a.notna()) and bn.notna().equals(b.notna()) and an.notna().any():       # numeric flags (gt_id: 1 and 1.0 are the same id; NaN equals NaN)
                x, y = an.to_numpy(float), bn.to_numpy(float)
                diff = int((~((x == y) | (np.isnan(x) & np.isnan(y)))).sum())
            else:
                diff = int((a.astype(str).to_numpy() != b.astype(str).to_numpy()).sum())
            out["columns"][c] = {"n_different": diff}
    bad = []
    for c, v in out["columns"].items():
        if "missing_in" in v:
            if c.startswith("h_on_carve") or c.startswith("h_only") or c in ("v_stock", "v_carve", "v_plane", "true_vol_ml"):
                bad.append(f"{c}: missing in {v['missing_in']}")
        elif v.get("max_abs_diff") is not None and (v["max_abs_diff"] > atol or v["finite_mismatch"]):
            bad.append(f"{c}: max abs diff {v['max_abs_diff']}, finite mismatch {v['finite_mismatch']}")
        elif v.get("n_different"):
            bad.append(f"{c}: {v['n_different']} different")
    if out["dup_new"] or out["dup_old"] or out["only_new"] or out["only_old"] or not out["n_compared"]:
        bad.append(f"row sets differ: {out['only_new']} only in new, {out['only_old']} only in old, {out['dup_new']} / {out['dup_old']} duplicates, {out['n_compared']} compared")
    if expected_cells is not None:
        missing = sorted(set(expected_cells) - cells)
        out["cells_expected"], out["cells_missing"] = len(set(expected_cells)), missing[:20]
        if missing:
            bad.append(f"{len(missing)} cells of the cells file have no row in the new items (an error cell or a cell that did not run), e.g. {missing[:3]}")
    out["atol"], out["problems"], out["pass"] = atol, bad, not bad
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new", type=Path, required=True)
    ap.add_argument("--old", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--atol", type=float, default=1e-6)
    ap.add_argument("--cells", type=Path, default=None, help="the cells file of the batch: every cell of it must have rows in NEW")
    a = ap.parse_args(argv)
    new, old = pd.read_csv(a.new, low_memory=False), pd.read_csv(a.old, low_memory=False)
    if "split" in new.columns and (new["split"] == "TEST").any():
        raise SystemExit("TEST rows in the new items: this check is for DEV scenes only")
    exp = None
    if a.cells is not None:
        exp = [f"{ln.split(chr(9))[0]}/{Path(ln.split(chr(9))[2].strip()).name}" for ln in a.cells.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    res = compare(new, old, a.atol, exp)
    res.update({"new": str(a.new), "old": str(a.old)})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("pass", "n_compared", "only_new", "only_old", "problems")}))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
