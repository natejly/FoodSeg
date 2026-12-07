"""Writes, on the three development roots (val, main, v3b_nom), the joined rows of the CONFIRM-2 arm scorer (`joined/items_<root>.csv`, `nonrow_<root>.csv`, `plates_<root>.csv`) by the arm
scorer's own functions, in the way its `score` command writes them (eval.c2_arms: stage1_join, stage2_arms, read_run_tables, kcal_root, joined_items, joined_nonrow, Joined.plates).  The output
is the development stand-in of the arm scorer's published output that the adapter eval.c2_s18_adapt is built against and tested on.

ONE column is not produced by the arm scorer's code here: the truth columns `asset_id` and `true_mass_g` that the arm scorer reads from the gt.json of the scan directories of a scene
list (a reading that cannot be exercised on this machine: those scan directories are not here).  They are taken from the collect tables that the builder of the rehearsal used
(eval.c2_s18_dev.truth_table) and handed to joined_items as its `truth` argument.  Without a `truth` the arm scorer writes them empty (`--no-truth` reproduces that case).
    PYTHONPATH=pipeline:. python3 -m eval.c2_s18_armdev --out DIR [--no-truth]        (DIR must not exist)"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from eval import c2_arms as C
from eval import c2_s18_dev as D

REPO = Path(__file__).resolve().parents[2]
RES = REPO / "results"
STAGE2 = RES / "fullplates" / "stage2"
PRIOR_PATH = RES / "fullplates" / "thin" / "prior_table.csv"
KCAL_RUNS = Path("/home/nate/data/foodseg_main/fullplates/stage5/runs")
DEV = {"main": ("confirm/main", "tv_rows_s1_main.csv"), "v3b_nom": ("confirm/v3b_nom", "tv_rows_s1_v3b.csv"), "val": ("frozen/val", "tv_rows_val.csv")}


def sha256_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def produce(out: Path, roots=("val", "main", "v3b_nom"), with_truth: bool = True, log=print) -> dict:
    if out.exists():
        raise SystemExit(f"REFUSED: {out} exists")
    prior = C.load_prior(PRIOR_PATH)
    jd = out / "joined"
    jd.mkdir(parents=True)
    modified = subprocess.run(["git", "diff", "--quiet", "--", "pipeline/eval/c2_arms.py"], cwd=REPO).returncode != 0
    rec = {"c2_arms_sha256": sha256_file(C.__file__), "c2_arms_differs_from_HEAD": modified, "with_truth": with_truth, "roots": {}}
    for root in roots:
        rdir, tvf = DEV[root]
        items = C.typed_items(C._read_str(RES / rdir / "rows_items.csv"))
        scenes = C.typed_scenes(C._read_str(RES / rdir / "rows_scenes.csv"))
        tv = C.typed_replay(C._read_str(STAGE2 / tvf))
        j2 = C.stage2_arms(C.stage1_join(root, items, scenes, tv), prior)
        runs = C.read_run_tables(KCAL_RUNS / root)[0]
        kept = C.kcal_root(j2, runs, [], 10, False)["kept"]
        truth = None
        if with_truth:
            df = pd.read_csv(D.TRUTH_SOURCE[root])
            tt, ndup = D.truth_table(df, {k: v for k, v in D.WHERE.items() if k in df.columns})
            truth = tt.rename(columns={"true_asset": "asset_id"})[["scene", "gid", "asset_id", "true_mass_g"]]
        it, nr = C.joined_items(j2, kept, truth), C.joined_nonrow(j2, kept)
        it.to_csv(jd / f"items_{root}.csv", index=False)
        nr.to_csv(jd / f"nonrow_{root}.csv", index=False)
        j2.plates.to_csv(jd / f"plates_{root}.csv", index=False)
        rec["roots"][root] = {"n_items": len(it), "n_found": int((it["found"] == 1).sum()), "n_nonrow": len(nr), "n_plates": len(j2.plates), "items_columns": list(it.columns),
                              "nonrow_columns": list(nr.columns), "plates_columns": list(j2.plates.columns),
                              "found_with_empty_asset_id": int(((it["found"] == 1) & (it["asset_id"].isna() | (it["asset_id"].astype(str) == ""))).sum())}
        log(f"{root}: {len(it)} scored items, {rec['roots'][root]['n_found']} found, {len(nr)} kept items that are no row, {len(j2.plates)} plates, found items without asset_id {rec['roots'][root]['found_with_empty_asset_id']}")
    (out / "producer.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--no-truth", action="store_true")
    a = ap.parse_args(argv)
    produce(a.out, with_truth=not a.no_truth)
    return 0


if __name__ == "__main__":
    sys.exit(main())
