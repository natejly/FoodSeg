"""s3e_test_identity: is the replay of the TEST stock cells (`eval.s3deasy_stock --split TEST`) the first event's run? (docs/S3D_EASY.md A3.w 3, A4.w 7; checked before any TEST fit)

    python -m tools.s3e_test_identity extract --cells results/s3deasy/test_inputs/cells_stock_T0_test.tsv --stock $S/s3deasy/test/stock --views $S/s3deasy/test/views --out $S/s3deasy/test/identity_extract.json     (cluster, CPU job)
    python -m tools.s3e_test_identity compare --extract identity_extract.json --first results/voldial/test/test_arm_volumes.csv --sam-items results/s3deasy/test_inputs/sam_items_T0_test.csv --out results/s3deasy/checks/test_replay_identity.json

`extract` reads, per cell, the pipeline's own item rows of the capture's `run1/run.json` (and `run2/run.json` when the stock gate chose plane closing): only `id`, `volume_ml`, `volume_plane_ml` and `volume_carved_ml`
of each item (the pipeline's volumes; the run's `gt_match` record, which holds true volumes, is never touched), and the item id of the cell's views.  The harness derives the first event's columns from the same fields
(`eval.voldial_run.assemble_rows`, `eval.corrfit_dual_run`): v_stock = run 1's `volume_ml`, v_plane = run 1's `volume_plane_ml`, v_carve = the forced run's (run 2's) `volume_carved_ml`, else run 1's.
`compare` (local) reads the first event's file WITHOUT its truth column and checks, for every (scene, sensor, mask source) cell at T0 / rung B: the views' item id equals the first event's `item_id` (and the id of
`sam_items_T0_test.csv` for the chain's masks), and v_stock, v_plane, v_carve agree within 1e-6 mL (NaN equals NaN).  Exit 0 iff all 112 cells are there and agree.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

TOL_ML = 1e-6
ITEM_FIELDS = ("volume_ml", "volume_plane_ml", "volume_carved_ml")
FIRST_COLS = ["scene", "item_id", "gt_id", "capture", "sensor", "rung", "masks", "v_plane", "v_carve", "v_stock"]      # no true_vol_ml


def read_cells(path: Path) -> list[dict]:
    out = []
    for ln in Path(path).read_text().splitlines():
        if ln.strip() and not ln.startswith("#"):
            p = ln.split("\t")
            out.append({"celltag": p[0], "scan_dir": p[2], "capture": p[3], "sensor": p[4], "rung": p[5], "masks": p[6], "split": p[-1], "scene": Path(p[2]).name})
    return out


def view_item_ids(views: Path, masks: str, scene: str) -> list[int]:
    return sorted({int(p.name.split("__i")[1].split("__f")[0]) for p in Path(views).glob(f"{masks}__{scene}__i*__f*.npz")})


def run_items(run_json: Path) -> dict[int, dict]:
    """The pipeline's own item rows of a run: id -> the three volumes.  Nothing else of the file is kept."""
    j = json.loads(Path(run_json).read_text())
    return {int(it["id"]): {k: it.get(k) for k in ITEM_FIELDS} for it in (j.get("items") or [])}


def _num(v) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return x if math.isfinite(x) else float("nan")


def extract(cells: list[dict], stock: Path, views: Path) -> dict:
    out = {"n_cells": len(cells), "cells": {}}
    for c in cells:
        cap = Path(stock) / "captures" / c["celltag"] / c["scene"]
        rec = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "masks": c["masks"], "done": (cap / "DONE").exists(), "has_run2": (cap / "run2" / "run.json").exists()}
        ids = view_item_ids(views, c["masks"], c["scene"])
        rec["view_item_ids"] = ids
        if rec["done"] and (cap / "run1" / "run.json").exists() and len(ids) == 1:
            r1 = run_items(cap / "run1" / "run.json")
            r2 = run_items(cap / "run2" / "run.json") if rec["has_run2"] else None
            it, carve = r1.get(ids[0]), (r2 or r1).get(ids[0])
            rec["n_items_run1"] = len(r1)
            if it is not None:
                rec.update(v_stock=float(it.get("volume_ml") or 0.0), v_plane=_num(it.get("volume_plane_ml")), v_carve=_num((carve or {}).get("volume_carved_ml")))
        out["cells"][f"{c['celltag']}/{c['scene']}"] = rec
    return out


def same(a: float, b: float, tol: float = TOL_ML) -> bool:
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol


def compare(ex: dict, first, sam_items: dict[str, int], tol: float = TOL_ML) -> dict:
    """`first` = the first event's rows (pandas frame, columns FIRST_COLS) at any capture / rung; only T0 / rung B is used."""
    f = first[(first["capture"] == "T0") & (first["rung"] == "B")]
    rows = {(r.scene, r.sensor, r.masks): r for r in f.itertuples(index=False)}
    out = {"n_cells": len(ex["cells"]), "n_first_rows": len(rows), "missing_in_extract": [], "not_done": [], "id_mismatch": [], "no_item_row": [], "volume_mismatch": [], "max_abs_diff_ml": 0.0, "cells_with_run2": 0, "tolerance_ml": tol}
    seen = set()
    for key, c in sorted(ex["cells"].items()):
        k = (c["scene"], c["sensor"], c["masks"])
        seen.add(k)
        r = rows.get(k)
        if r is None:
            out["missing_in_extract"].append(f"{key}: no row in the first event's file")
            continue
        out["cells_with_run2"] += int(bool(c.get("has_run2")))
        if not c["done"]:
            out["not_done"].append(key)
            continue
        ids = c["view_item_ids"]
        want = int(r.item_id)
        if ids != [want] or (c["masks"] == "sam" and sam_items.get(c["scene"]) != want) or (c["masks"] == "gt" and int(r.gt_id) != want):
            out["id_mismatch"].append([key, ids, want, sam_items.get(c["scene"])])
            continue
        if "v_stock" not in c:
            out["no_item_row"].append(key)
            continue
        d = {}
        for name, mine, theirs in (("v_stock", c["v_stock"], float(r.v_stock)), ("v_plane", c["v_plane"], float(r.v_plane)), ("v_carve", c["v_carve"], float(r.v_carve))):
            d[name] = abs(mine - theirs) if not (math.isnan(mine) or math.isnan(theirs)) else (0.0 if (math.isnan(mine) and math.isnan(theirs)) else float("inf"))
            if math.isfinite(d[name]):
                out["max_abs_diff_ml"] = max(out["max_abs_diff_ml"], d[name])
            if not same(mine, theirs, tol):
                out["volume_mismatch"].append([key, name, mine, theirs])
    out["first_rows_without_cell"] = [list(k) for k in rows if k not in seen]
    out["ok"] = bool(out["n_cells"] == len(rows) and out["n_cells"] > 0 and not any(out[k] for k in ("missing_in_extract", "not_done", "id_mismatch", "no_item_row", "volume_mismatch", "first_rows_without_cell")))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--cells", type=Path, required=True)
    e.add_argument("--stock", type=Path, required=True)
    e.add_argument("--views", type=Path, required=True)
    e.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("compare")
    c.add_argument("--extract", type=Path, required=True)
    c.add_argument("--first", type=Path, default=Path("results/voldial/test/test_arm_volumes.csv"))
    c.add_argument("--sam-items", type=Path, default=Path("results/s3deasy/test_inputs/sam_items_T0_test.csv"))
    c.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "extract":
        cells = read_cells(a.cells)
        for x in cells:
            if x["split"] != "TEST" or x["rung"] != "B":
                raise PermissionError(f"unexpected cell {x['celltag']} {x['scene']} ({x['split']}, rung {x['rung']})")
        res = extract(cells, a.stock, a.views)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(f"extracted {res['n_cells']} cells -> {a.out}; done {sum(1 for v in res['cells'].values() if v['done'])}, with run2 {sum(1 for v in res['cells'].values() if v['has_run2'])}")
        return 0
    import pandas as pd
    sam = {r.scene: int(r.item_id) for r in pd.read_csv(a.sam_items).itertuples()}
    res = compare(json.loads(a.extract.read_text()), pd.read_csv(a.first, usecols=FIRST_COLS), sam)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in res.items()}))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
