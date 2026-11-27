"""Dev analysis of the grouped items of `run_meal --partition nearest` on synth (GT per item): which groups are real piles, which variants of the pile rule / `frac` help.

    python -m eval.partition_pairs COLUMNS_DIR NEAREST_DIR DS [--csv out.csv]     # COLUMNS_DIR/*.json (rung R2), NEAREST_DIR/*.json (rung R2n from a code with the pair_stats record)

Per grouped item: GT volume, columns volume, nearest volume and the frac variants computed from the recorded columns hidden term
(`frac_all` = nearest x (1 - h/m), `frac_own` = the same fraction on the share of the item's voxels lying in columns whose visible top is the item itself).
Prints median APE / signed per variant, split by GT `stacked`, group size, and the pair features against GT stacked.  numpy only.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

GT_CSV = Path(__file__).resolve().parents[2] / "results/error_budget/synth/items.csv"


def load(d: Path) -> dict:
    return {f.stem: json.loads(f.read_text()) for f in sorted(Path(d).glob("*.json"))}


def gt_from_scenes(scans_dir: Path) -> dict:
    """{(scene, id): {name, source, gt, stacked}} from <scene>/gt.json (v3 train has no items.csv rows; `stacked` unknown -> 'False')."""
    out = {}
    for f in sorted(Path(scans_dir).glob("s*/gt.json")):
        for it in json.loads(f.read_text())["items"]:
            out[(f.parent.name, int(it["id"]))] = {"name": it["name"], "source": it.get("source", "?"), "gt": it["volume_ml"], "stacked": "False"}
    return out


def rows(cdir, ndir, ds, gt_csv=GT_CSV, gt_dir=None):
    gt = gt_from_scenes(gt_dir) if gt_dir else {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(gt_csv)) if r["ds"] == ds}
    C, N = load(cdir), load(ndir)
    out = []
    for sc, j in N.items():
        if "error" in j or sc not in C or "error" in C[sc]:
            continue
        cb = {it["id"]: it for it in C[sc]["items"]}
        groups = {tuple(g["ids"]): g for g in (j.get("partition") or {}).get("groups", [])}
        for it in j["items"]:
            p = it.get("partition")
            g = gt.get((sc, int(it.get("gt_id", it["id"]))))
            if not p or g is None or it["id"] not in cb:
                continue
            grp = groups.get(tuple(p["group"]), {})
            h, m = p.get("cols_hidden_ml"), p.get("cols_model_ml")
            fr = (h / m) if (h is not None and m) else 0.0
            own = p["n_own_col"] / max(p["n_vox"], 1)
            near = it["volume_ml"]
            out.append({"scene": sc, "id": it["id"], "name": g["name"], "src": g["source"], "stacked": g["stacked"] == "True", "gt": float(g["gt"]),
                        "gsize": len(p["group"]), "group": "-".join(map(str, p["group"])), "cols": cb[it["id"]]["volume_ml"], "near": near,
                        "frac_all": near * (1 - fr), "frac_own": near * (1 - fr * own), "fr": fr, "own": own, "gap_share": p["n_gap"] / max(p["n_vox"], 1),
                        "stats": grp.get("stats")})
    return out


def table(rs, keys=("cols", "near", "frac_all", "frac_own"), label=""):
    if not rs:
        return
    g = np.array([r["gt"] for r in rs])
    s = f"| {label} | {len(rs)} |"
    for k in keys:
        e = 100 * (np.array([r[k] for r in rs]) / g - 1)
        s += f" {np.median(np.abs(e)):.1f} / {np.median(e):+.1f} |"
    print(s)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("columns", type=Path)
    ap.add_argument("nearest", type=Path)
    ap.add_argument("ds")
    ap.add_argument("--csv", type=Path)
    ap.add_argument("--gt-dir", type=Path, help="scans dir whose <scene>/gt.json holds the GT (v3 train)")
    a = ap.parse_args(argv)
    rs = rows(a.columns, a.nearest, a.ds, gt_dir=a.gt_dir)
    print("| subset | n | cols APE/signed | near | frac_all | frac_own |\n|---|---|---|---|---|---|")
    table(rs, label="all grouped")
    for st in (True, False):
        table([r for r in rs if r["stacked"] == st], label=f"GT stacked={st}")
    for n in sorted({r["gsize"] for r in rs}):
        table([r for r in rs if r["gsize"] == n], label=f"group size {n}")
    for s in sorted({r["src"] for r in rs}):
        table([r for r in rs if r["src"] == s], label=s)
    if a.csv:
        flat = [{k: v for k, v in r.items() if k != "stats"} for r in rs]
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(flat[0]))
            w.writeheader()
            w.writerows(flat)


if __name__ == "__main__":
    main()
