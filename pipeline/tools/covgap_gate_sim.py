"""covgap_gate_sim: identity gate (b) of the coverage-gap track (docs/COV_GAP.md 0.8.9) and the read-out of the smoke cells.

    python -m tools.covgap_gate_sim --items COLLECT_items.csv --out results/covgap/gates/identity_sim.json [--r1-items results/voldial/round1/r1_items.csv] [--cells CELLS.tsv]
                                    [--expected-rows N] [--run-tree-before FILE --run-tree-after FILE]

Input: the items CSV that `eval.voldial_collect` wrote for the batch cvg_gate (cell tags COV_T0_<sensor>_<rung>_gt_stock_g<G>_p<j>).  Gate: every gap-0 row (rungs B and NP, both sensors, the four gate scenes) must equal the row of
round 1 (`r1_items.csv`: capture T0, GT masks, stock knob set, same scene / sensor / rung / item) in v_stock, v_carve and v_plane to 1e-6 mL (NaN equal NaN), with the same gate string and frame count, and in the truth and scoring columns
(true_vol_ml, touch, gt_id to 1e-9; scored, n_gt equal); the number of rows must be the number expected (16 for the gate batch).  The smoke cells (gap > 0) are listed: error cells, frames used, gate string, finite volumes.  With --run-tree-before / --run-tree-after (sha256 lists of the .py files of the deployed run tree
$S/voldial/code_387daffa taken before and after the batch) the gate also records that the run path was not modified.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

TOL_ML = 1e-6
TAG = re.compile(r"^COV_T0_(?P<sensor>[a-z0-9]+)_(?P<rung>[A-Z]+)_gt_stock_g(?P<gap>\d+)_p(?P<placement>\d+)$")
KEYS = ["scene", "sensor", "rung", "item_id"]
COLS = ["v_stock", "v_carve", "v_plane"]
TRUTH_COLS = ["true_vol_ml", "touch", "gt_id"]            # compared to 1e-9 (NaN equals NaN): a subset directory whose ground-truth matching degraded would show here
EXACT_COLS = ["scored", "n_gt"]                           # compared for equality


def parse_tag(tag: str) -> dict:
    m = TAG.match(tag)
    if not m:
        raise ValueError(f"not a covgap cell tag: {tag}")
    return {"sensor": m["sensor"], "rung": m["rung"], "gap_deg": int(m["gap"]), "placement": int(m["placement"])}


def same(a, b, tol=TOL_ML) -> bool:
    a, b = float(a), float(b)
    if np.isnan(a) and np.isnan(b):
        return True
    return bool(abs(a - b) <= tol)


def compare(items: pd.DataFrame, r1: pd.DataFrame, expected_rows: int = 16) -> dict:
    t = items.copy()
    meta = t["celltag"].map(parse_tag).apply(pd.Series)
    t = pd.concat([t.drop(columns=["sensor", "rung"], errors="ignore"), meta], axis=1)
    g0 = t[t["gap_deg"] == 0]
    base = r1[(r1["capture"] == "T0") & (r1["masks"] == "gt") & (r1["knob"] == "stock")]
    out = {"gate": "b: gap 0 through a subset scan directory reproduces v_stock, v_carve, v_plane of results/voldial/round1/r1_items.csv", "tolerance_ml": TOL_ML,
           "n_gap0_rows": int(len(g0)), "expected_rows": expected_rows, "numbers": [], "bad": [], "missing_in_round1": []}
    r1i = base.set_index(KEYS)
    for _, r in g0.iterrows():
        k = (r["scene"], r["sensor"], r["rung"], int(r["item_id"]))
        if k not in r1i.index:
            out["missing_in_round1"].append(list(k))
            continue
        b = r1i.loc[k]
        for c in COLS:
            ok = same(r[c], b[c])
            out["numbers"].append({"scene": k[0], "sensor": k[1], "rung": k[2], "key": c, "now": None if pd.isna(r[c]) else float(r[c]), "round1": None if pd.isna(b[c]) else float(b[c]),
                                   "abs_diff_ml": 0.0 if (pd.isna(r[c]) and pd.isna(b[c])) else abs(float(r[c]) - float(b[c]))})
            if not ok:
                out["bad"].append(f"{k} {c}: now {r[c]} round 1 {b[c]}")
        for c in TRUTH_COLS:
            if c in r.index and c in b.index and not same(r[c], b[c], 1e-9):
                out["bad"].append(f"{k} {c}: now {r[c]} round 1 {b[c]}")
        for c in EXACT_COLS:
            if c in r.index and c in b.index and str(r[c]) != str(b[c]):
                out["bad"].append(f"{k} {c}: now {r[c]} round 1 {b[c]}")
        if str(r["gate_why"]) != str(b["gate_why"]):
            out["bad"].append(f"{k} gate string: now {r['gate_why']!r} round 1 {b['gate_why']!r}")
        if int(r["n_frames"]) != int(b["n_frames"]):
            out["bad"].append(f"{k} frames: now {r['n_frames']} round 1 {b['n_frames']}")
    out["max_abs_diff_ml"] = max((n["abs_diff_ml"] for n in out["numbers"]), default=None)
    sm = t[t["gap_deg"] > 0]
    out["smoke"] = [{"celltag": r["celltag"], "scene": r["scene"], "n_frames": int(r["n_frames"]), "gate_used": bool(r["gate_used"]), "gate_why": r["gate_why"],
                     "finite_volumes": bool(np.isfinite([r["v_stock"], r["v_plane"]]).all()), "v_stock": float(r["v_stock"]), "v_plane": float(r["v_plane"])} for _, r in sm.iterrows()]
    out["status"] = "PASS" if (len(g0) == expected_rows and not out["bad"] and not out["missing_in_round1"]) else "STOP"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--r1-items", type=Path, default=Path("results/voldial/round1/r1_items.csv"))
    ap.add_argument("--report", type=Path, default=None, help="the collector's report json (error cells are listed from it)")
    ap.add_argument("--cells", type=Path, default=None, help="the cells file of the batch: cells without a row (error or missing) are listed")
    ap.add_argument("--expected-rows", type=int, default=16, help="number of gap-0 rows that must be compared: 16 for the gate batch, 184 (46 scenes x 2 sensors x rungs B and NP) for the full E-sim batch")
    ap.add_argument("--run-tree-before", type=Path, default=None)
    ap.add_argument("--run-tree-after", type=Path, default=None)
    a = ap.parse_args(argv)
    items = pd.read_csv(a.items)
    r1 = pd.read_csv(a.r1_items, usecols=["scene", "sensor", "rung", "item_id", "capture", "masks", "knob", "v_stock", "v_carve", "v_plane", "gate_why", "n_frames", *TRUTH_COLS, *EXACT_COLS])
    res = compare(items, r1, a.expected_rows)
    if a.cells:
        want = [ln.split("\t") for ln in a.cells.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        have = set(zip(items["celltag"], items["scene"]))
        res["cells_without_row"] = sorted(f"{w[0]}/{Path(w[2]).name}" for w in want if (w[0], Path(w[2]).name) not in have)
        if res["cells_without_row"]:
            res["status"] = "STOP" if any(c.split("/")[0].endswith("_g000_p0") for c in res["cells_without_row"]) else res["status"]
    if a.report and a.report.exists():
        rep = json.loads(a.report.read_text())
        res["collector_errors"] = rep.get("errors", {})
        res["collector_n_error_cells"] = rep.get("n_error_cells")
    if a.run_tree_before and a.run_tree_after:
        b, c = a.run_tree_before.read_text().split(), a.run_tree_after.read_text().split()
        res["run_tree"] = {"py_files": len(b) // 2, "identical_before_after": b == c}
        if b != c:
            res["status"] = "STOP"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(res["status"], "gap-0 rows", res["n_gap0_rows"], "max |diff| mL", res["max_abs_diff_ml"], "bad", res["bad"][:3], "smoke", len(res["smoke"]), "errors", len(res.get("collector_errors", {})))
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
