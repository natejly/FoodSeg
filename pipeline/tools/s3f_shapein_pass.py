"""s3f_shapein_pass: the validity rule of docs/S3D_FIT.md amendment A4 item 4 over every SAM 3D mesh of the 46 DEV scenes, truth-free and without a fit (stage 2d of track MAIN/s3dfit): the corrected single-wall shape of
each mesh from its CACHED SOLID by the fit runner's own function (`eval.s3f_fitrun.build_candidate`, the parameters of `results/s3dfit/stage2/shape_input.json`), the ratio of the library's volume of it to the solid's, and
whether the view is valid.  It reads only the cached solids of the mirror (read-only) and the list of meshes of `results/s3dfit/stage2/dw_meshes.csv` (file, masks, scene, frame, key: numbers and names); no mesh, no truth,
no scan is opened.  The output is one CSV row per distinct mesh (numbers only) and a summary on stdout: the counts of valid / invalid meshes, the same as views (cell x view: a mesh is a view of every cell of its group:
4 cells of a gt group, 2 of a sam group), the fewest valid views of any group, the ratio quantiles, the shares that gates (a) and (b) of A4 item 5 test.

    PYTHONPATH=pipeline:. python3 -m tools.s3f_shapein_pass --out results/s3dfit/stage2/shape_input_dev_pass.csv [--root MIRROR] [--workers 8] [--meshes results/s3dfit/stage2/dw_meshes.csv] [--split results/voldial/easy_split_v2.tsv]

The pass is a check BEFORE run 2 (a dry read of the rule on this machine's environment); the gates of run 2 judge the cell files of the cluster.  Heavy: run it as `flock /tmp/main_heavy.lock ...` (8 workers, about 1 GB each).
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

CELLS_PER_GROUP = {"gt": 4, "sam": 2}                  # cells of stage 2 per (scene, mask source): gt masks at rungs B and NP, both sensors; the chain's masks at rung B, both sensors
SI = None
ROOT = None


def _init(root: str, shape_input: str) -> None:
    global SI, ROOT
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = "1"
    from eval import s3f_fitrun as FR
    SI, ROOT = FR.load_shape_input(shape_input), root


def _one(a: tuple) -> dict:
    key, file = a
    from eval import s3dfit_data as D
    from eval import s3dfit_fit as FIT
    from eval import s3f_fitrun as FR
    t0 = time.time()
    ms = D.SolidCache(Path(ROOT) / "s3dfit" / "solidcache").load_key(key)
    r = FR.build_candidate(FIT, ms, SI)["record"]
    return {"file": file, "key": key, **r, "solid_volume_local": float(ms.vol_local_m3), "solid_pitch": float(ms.pitch), "seconds": round(time.time() - t0, 2)}


def run(meshes: Path, root: str, shape_input: Path, split: Path, workers: int):
    import pandas as pd
    d = pd.read_csv(meshes, usecols=["file", "masks", "scene", "frame", "key"])
    with get_context("spawn").Pool(workers, initializer=_init, initargs=(root, str(shape_input))) as pool:
        rows = pool.map(_one, list(zip(d["key"], d["file"])), chunksize=2)
    r = pd.DataFrame(rows)
    sp = pd.read_csv(split, sep="\t")
    sp = sp[sp["split"] == "DEV"]
    cat = dict(zip(sp["scene_id"], sp["category"]))
    out = d.merge(r.drop(columns=["file"]), on="key")
    out.insert(3, "category", out["scene"].map(cat))
    return out


def summary(out) -> dict:
    n = len(out)
    valid = out["valid"].astype(bool)
    ncell = out["masks"].map(CELLS_PER_GROUP)
    views, bad_views = int(ncell.sum()), int(ncell[~valid].sum())
    g = out.groupby(["masks", "scene"]).agg(n=("valid", "size"), valid=("valid", "sum"))
    ratio = out["ratio"].astype(float)
    return {"meshes": n, "valid": int(valid.sum()), "invalid": int((~valid).sum()), "views_cell_x_view": views, "invalid_views": bad_views, "share_invalid_views": bad_views / views, "groups": len(g),
            "fewest_valid_views_in_a_group": int(g["valid"].min()), "ratio_median": float(ratio.median()), "ratio_quantiles_0_1_5_50_95_99_100": [float(ratio.quantile(q)) for q in (0, 0.01, 0.05, 0.5, 0.95, 0.99, 1)],
            "share_in_band_0_97_1_03_meshes": float(((ratio >= 0.97) & (ratio <= 1.03)).mean()), "share_below_half_meshes": float((ratio < 0.5).mean()), "share_below_half_views": float(ncell[ratio < 0.5].sum() / views),
            "branches": {k: int(v) for k, v in out["branch"].value_counts().items()}, "invalid_meshes": [(r.file, r.category, round(float(r.ratio), 4)) for r in out[~valid].itertuples()]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--root", default="/home/nate/data/foodseg_main/mirror")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--meshes", type=Path, default=Path("results/s3dfit/stage2/dw_meshes.csv"))
    ap.add_argument("--shape-input", type=Path, default=Path("results/s3dfit/stage2/shape_input.json"))
    ap.add_argument("--split", type=Path, default=Path("results/voldial/easy_split_v2.tsv"))
    a = ap.parse_args(argv)
    out = run(a.meshes, a.root, a.shape_input, a.split, a.workers)
    cols = ["file", "masks", "scene", "category", "frame", "key", "ratio", "valid", "branch", "rescale", "level", "mesh_over_solid", "n_faces", "watertight", "reason", "solid_volume_local", "solid_pitch", "seconds"]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    out[cols].to_csv(a.out, index=False)
    s = summary(out)
    for k, v in s.items():
        print(f"{k}: {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
