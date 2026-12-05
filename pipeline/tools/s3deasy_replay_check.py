"""s3deasy_replay_check: does a replay of the harness cells (eval.s3deasy_stock) reproduce the committed round-1 rows?  numpy / pandas only; run locally on the fetched cell JSONs.

    python -m tools.s3deasy_replay_check --cells-dir DIR_WITH_<scene>.json [--r1 results/voldial/round1/r1_items.csv] [--celltag EASY_T0_ip_B_sam_stock] [--tol 1e-6] [--out FILE.json]

For every item row of every cell JSON the volumes (v_stock, v_carve, v_plane, v_env), the true volume and the matching ids (gt_ids, scored) are compared with the row of `r1_items.csv` with the same celltag-defining fields
(scene, item_id, capture, sensor, rung, masks, knob).  Exit 0 iff every row matches within `tol` mL and no row is missing on either side (for the scored items; unscored phantom rows are compared too when present).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COLS = ("v_stock", "v_carve", "v_plane", "v_env", "true_vol_ml")


def compare(cells_dir: Path, r1: pd.DataFrame, tol: float = 1e-6) -> dict:
    out = {"cells": 0, "rows": 0, "max_abs_diff_ml": 0.0, "mismatch": [], "missing_in_round1": [], "missing_in_replay": [], "id_mismatch": []}
    seen = set()
    for f in sorted(Path(cells_dir).glob("*.json")):
        j = json.loads(f.read_text())
        if "error" in j:
            out["mismatch"].append({"cell": f.name, "why": "error cell: " + str(j["error"])[:200]})
            continue
        out["cells"] += 1
        sel = r1[(r1["scene"] == j["scene"]) & (r1["capture"] == j["capture"]) & (r1["sensor"] == j["sensor"]) & (r1["rung"] == j["rung"]) & (r1["masks"] == j["masks"]) & (r1["knob"] == j["knob"])]
        by_id = {int(r.item_id): r for r in sel.itertuples()}
        for row in j["rows"]:
            iid = int(row["item_id"])
            seen.add((j["scene"], iid))
            ref = by_id.get(iid)
            if ref is None:
                out["missing_in_round1"].append([j["scene"], iid])
                continue
            out["rows"] += 1
            d = {c: abs(float(row.get(c) if row.get(c) is not None else np.nan) - float(getattr(ref, c))) for c in COLS}
            worst = max(v for v in d.values() if np.isfinite(v)) if any(np.isfinite(v) for v in d.values()) else float("nan")
            nan_mismatch = [c for c in COLS if np.isnan(float(row.get(c) if row.get(c) is not None else np.nan)) != np.isnan(float(getattr(ref, c)))]
            out["max_abs_diff_ml"] = max(out["max_abs_diff_ml"], worst if np.isfinite(worst) else 0.0)
            if (np.isfinite(worst) and worst > tol) or nan_mismatch:
                out["mismatch"].append({"scene": j["scene"], "item_id": iid, "diff": d, "nan_mismatch": nan_mismatch})
            if bool(row.get("scored")) != bool(ref.scored) or [int(x) for x in row.get("gt_ids", [])] != ([int(ref.gt_id)] if bool(ref.scored) and np.isfinite(ref.gt_id) else [int(x) for x in row.get("gt_ids", [])]):
                out["id_mismatch"].append({"scene": j["scene"], "item_id": iid, "replay": {"scored": row.get("scored"), "gt_ids": row.get("gt_ids")}, "round1": {"scored": bool(ref.scored), "gt_id": None if not np.isfinite(ref.gt_id) else int(ref.gt_id)}})
        for iid in by_id:
            if (j["scene"], iid) not in {(j["scene"], int(r["item_id"])) for r in j["rows"]}:
                out["missing_in_replay"].append([j["scene"], int(iid)])
    out["ok"] = bool(out["cells"] > 0 and not out["mismatch"] and not out["missing_in_round1"] and not out["missing_in_replay"] and not out["id_mismatch"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells-dir", type=Path, required=True)
    ap.add_argument("--r1", type=Path, default=Path("results/voldial/round1/r1_items.csv"))
    ap.add_argument("--tol", type=float, default=1e-6)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    res = compare(a.cells_dir, pd.read_csv(a.r1, low_memory=False), a.tol)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in res.items()}))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
