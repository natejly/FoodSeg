"""s3deasy_test_items: which pipeline instance is the item of each TEST scene when the chain's masks are used (docs/S3D_EASY.md A3.w 3).

    python -m tools.s3deasy_test_items --scenes scenes_test.txt --cells-dir ROOT/cells/EASY_T0_ip_B_sam_stock --scan-root $S/mf3d/gen/scans --out sam_items_T0_test.csv --check sam_items_check.json

The convention of the DEV chain-mask views (0.9.2): the item = the pipeline instance that the harness's matching scores as the scene's one true item, i.e. the row of the replay's cell file with `scored` true, `n_gt` = 1 and a finite stock volume
(`eval.voldial_score.prepare`).  Only that row's `item_id` (an integer instance id) is read and written, with counts; no true volume, no ground-truth id or name, no volume of any arm is read, printed or stored by this tool.
Per scene one of: ok (exactly one such row), no_scored_item (the chain found no matching instance: the scene has no chain-mask item, counted and reported), several_scored (stop), error (the cell crashed: stop), missing (no cell file: stop).
The CSV (scene,item_id,scan_dir) has the scenes with status ok; the exit code is 1 when any scene is missing / error / several_scored.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def pick_item(cell: dict) -> tuple[str, int | None, dict]:
    """(status, item id or None, counts) of one replay cell file."""
    if cell.get("error"):
        return "error", None, {}
    rows = cell.get("rows") or []

    def finite(v) -> bool:
        try:
            return math.isfinite(float(v))
        except (TypeError, ValueError):
            return False
    ok = [r for r in rows if r.get("scored") and r.get("n_gt") == 1 and finite(r.get("v_stock"))]
    counts = {"n_rows": len(rows), "n_scored": len(ok)}
    if len(ok) == 1:
        return "ok", int(ok[0]["item_id"]), counts
    return ("no_scored_item" if not ok else "several_scored"), None, counts


def build(scenes: list[str], cells_dir: Path, scan_root: str) -> tuple[list[dict], dict]:
    items, per = [], {}
    for sc in scenes:
        f = cells_dir / f"{sc}.json"
        if not f.exists():
            per[sc] = {"status": "missing"}
            continue
        status, iid, counts = pick_item(json.loads(f.read_text()))
        per[sc] = {"status": status, "item_id": iid, **counts}
        if status == "ok":
            items.append({"scene": sc, "item_id": iid, "scan_dir": f"{scan_root}/{sc}"})
    tally: dict[str, int] = {}
    for v in per.values():
        tally[v["status"]] = tally.get(v["status"], 0) + 1
    return items, {"n_scenes": len(scenes), "tally": tally, "per_scene": per}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", type=Path, required=True)
    ap.add_argument("--cells-dir", type=Path, required=True)
    ap.add_argument("--scan-root", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--check", type=Path, required=True)
    a = ap.parse_args(argv)
    scenes = [ln.strip() for ln in a.scenes.read_text().splitlines() if ln.strip()]
    items, rep = build(scenes, a.cells_dir, a.scan_root)
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["scene", "item_id", "scan_dir"])
        for it in items:
            w.writerow([it["scene"], it["item_id"], it["scan_dir"]])
    a.check.write_text(json.dumps(rep, indent=1) + "\n")
    print("items:", rep["tally"])
    stop = sum(rep["tally"].get(k, 0) for k in ("missing", "error", "several_scored"))
    return 1 if stop else 0


if __name__ == "__main__":
    raise SystemExit(main())
