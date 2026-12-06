"""s3f_q6: Q6 of amendment A1 item 5 (docs/S3D_FIT.md 0.13 (b)): the per-frame misalignment between the item mask and the silhouette of the TRUE shape projected with the poses of the run.  It uses the truth and is a
diagnostic only.

    python -u -m eval.s3f_q6 run    --cells results/s3deasy/inputs/cells_stock_T0.tsv --root ROOT --out DIR [--workers 4] [--only TAGS] [--scenes a,b] [--limit N]
    python -u -m eval.s3f_q6 tables --out DIR --item-rows results/s3deasy/item_rows.csv --rows-out results/s3dfit/stage2 [--B 10000]

`run`: one unit = one scene (its cells of the cells file; the true solid is built once per scene).  Per cell: the inputs (run, valid frames, masks) are read under the S-arm guard of the cell's mask source, the truth
(`gt/points.npz`, `gt.json`, the registration) under the oracle guard, in separate scopes; per frame the shift (dx, dy) that maximises the overlap of the true silhouette with the mask, the IoU before and after, the mean boundary
distance before and after (`s3f_core.frame_measures`); per cell the medians over the summarised frames (not touching the image border) and the common 3-D offset of Q6b.  Output `<out>/q6/<celltag>/<scene>.json`
(atomic; finished cells are skipped, so a run resumes).  `tables`: the per-frame and per-cell rows, the summary per (capture, sensor, rung, mask source) with category-clustered intervals and the paired differences
(pose = rung B minus the ground-truth-pose rung, the chain's masks minus the GT masks), and the check that rungs P and NP (the same poses and masks) agree.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_fit as F
from eval import s3dfit_data as D
from eval import s3f_core as K
from eval import voldial_stats as S

QUANT = ("mag", "iou0", "iou1", "bd0", "bd1", "tau_mm", "tau_resid")


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def q6_cell(c: dict, root, out, true_cache: dict) -> str:
    dst = Path(out) / "q6" / c["celltag"] / f"{c['scene']}.json"
    if dst.exists():
        return "skipped"
    K.check_dev(c)
    tdir = K.truth_dir(c, root)
    run_dir = K.stock_root(c, root) / "captures" / c["celltag"] / c["scene"] / "run1"
    if not (run_dir.parent / "DONE").exists():
        raise FileNotFoundError(f"no capture (no DONE): {run_dir.parent}")
    t0 = time.time()
    rec: dict = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "capture": c["capture"]}
    if c["capture"] == "T0":
        iid = K.item_id_of(c, root)
        g0 = None
    else:
        with K.scope("oracle", f"q6 item id {c['scene']}") as g0:
            iid = K.item_id_of(c, root, tdir)
    rec["iid"] = int(iid)
    with K.NoTruth(), K.scope(c["masks"], f"q6 inputs {c['celltag']} {c['scene']}") as g1:
        run = F.load_run(run_dir)
        views, used = K.cell_views(run, c["masks"], c["scan_dir"], iid)
    with K.scope("oracle", f"q6 truth {c['celltag']} {c['scene']}") as g2:
        if c["scene"] not in true_cache:
            true_cache[c["scene"]] = D.true_shape(tdir)
        true = true_cache[c["scene"]]
        R, t, info = K.registered(tdir, c["rung"], run_dir, run["n"], run["d"])
    Xr = (K.surface_voxel_points(true.occ, true.lo, true.pitch) - t) @ R
    X0 = ((true.voxel_points(100_000) - t) @ R).mean(0)
    frames = []
    for (T, Kc, mask), fid in zip(views, used):
        m = K.frame_measures(K.render_silhouette(Xr, T, Kc), mask)
        m["frame"] = int(fid)
        frames.append(m)
    ok = [i for i, f in enumerate(frames) if not f["border"] and np.isfinite(f["mag"])]
    cell: dict = {"n_frames": len(frames), "n_used": len(ok), "n_border": int(sum(f["border"] for f in frames)), "n_at_limit": int(sum(f["at_limit"] for f in frames)), "registration": info}
    if len(ok) >= K.MIN_FRAMES:
        med = lambda k: float(np.median([frames[i][k] for i in ok]))      # noqa: E731
        cell.update({k: med(k) for k in ("mag", "iou0", "iou1", "bd0", "bd1")})
        tau, res = K.common_translation(np.array([[frames[i]["dx"], frames[i]["dy"]] for i in ok]), [views[i][0] for i in ok], [views[i][1] for i in ok], X0)
        cell.update(tau_mm=float(np.linalg.norm(tau) * 1e3), tau_resid=float(np.median(res)))
        for i, r in zip(ok, res):
            frames[i]["tau_resid"] = float(r)
    else:
        cell["why"] = f"fewer than {K.MIN_FRAMES} summarised frames ({len(ok)} of {len(frames)})"
    rec.update(frames=frames, cell=cell, leak_inputs=g1.receipt(), leak_truth=g2.receipt(), seconds=round(time.time() - t0, 1))
    if g0 is not None:
        rec["leak_item_id"] = g0.receipt()
    K.write_json(dst, rec)
    return f"{c['celltag']} {c['scene']}: used {len(ok)}/{len(frames)} frames, median |shift| {cell.get('mag', float('nan')):.2f} px"


def work_scene(pl: dict) -> str:
    cache: dict = {}
    msgs = [q6_cell(c, pl["root"], pl["out"], cache) for c in pl["cells"]]
    return f"{pl['cells'][0]['scene']}: {sum(1 for m in msgs if m != 'skipped')} cells run, {sum(1 for m in msgs if m == 'skipped')} skipped"


# ------------------------------------------------------------------------------------------------------------------------------ the tables
def load_frames(out) -> tuple[pd.DataFrame, pd.DataFrame]:
    fr, ce = [], []
    for p in sorted((Path(out) / "q6").glob("*/*.json")):
        j = K.jload(p)
        base = {k: j[k] for k in ("celltag", "scene", "sensor", "rung", "masks", "capture")}
        for f in j["frames"]:
            fr.append({**base, **{k: v for k, v in f.items()}})
        ce.append({**base, **{k: v for k, v in j["cell"].items() if k != "registration"}, "register_resid_mm": (j["cell"].get("registration") or {}).get("register_resid_mm"), "leak_ok": bool(j["leak_truth"]["violations"] == 0 and j["leak_inputs"]["violations"] == 0)})
    return pd.DataFrame(fr), pd.DataFrame(ce)


def _ci(x: np.ndarray, cats: np.ndarray, B: int) -> tuple[float, float]:
    boot = S.Boot(sorted(set(cats.astype(str))), B=B)
    return S.interval(boot.median(x, boot.index(cats.astype(str))))


def summary(cells: pd.DataFrame, B: int) -> pd.DataFrame:
    out = []
    for (cap, sensor, rung, masks), g in cells.groupby(["capture", "sensor", "rung", "masks"]):
        for q in QUANT:
            if q not in g:
                continue
            gg = g[np.isfinite(g[q].astype(float))]
            if len(gg) == 0:
                continue
            x = gg[q].to_numpy(float)
            lo, hi = _ci(x, gg["category"].to_numpy(), B)
            out.append({"capture": cap, "sensor": sensor, "rung": rung, "masks": masks, "quantity": q, "n": int(len(gg)), "median": float(np.median(x)), "median_lo": lo, "median_hi": hi,
                        "p10": float(np.percentile(x, 10)), "p90": float(np.percentile(x, 90))})
    return pd.DataFrame(out)


def paired(cells: pd.DataFrame, B: int) -> pd.DataFrame:
    """Per item: pose = rung B minus the ground-truth-pose rung (P if present, else NP), GT masks, same sensor; chain = the chain's masks minus the GT masks at rung B, same sensor."""
    out = []
    for cap, gc in cells.groupby("capture"):
        for sensor, g in gc.groupby("sensor"):
            gt = g[g["masks"] == "gt"]
            ref_rung = "P" if (gt["rung"] == "P").any() else "NP"
            pairs = [("pose_B_minus_" + ref_rung, gt[gt["rung"] == "B"], gt[gt["rung"] == ref_rung]), ("chain_minus_gt_at_B", g[(g["masks"] == "sam") & (g["rung"] == "B")], gt[gt["rung"] == "B"])]
            for name, a, b in pairs:
                a, b = a.set_index("scene"), b.set_index("scene")
                both = a.index.intersection(b.index)
                for q in QUANT:
                    if q not in a or q not in b or len(both) == 0:
                        continue
                    x = (a.loc[both, q].astype(float) - b.loc[both, q].astype(float)).to_numpy()
                    cats = a.loc[both, "category"].astype(str).to_numpy()
                    m = np.isfinite(x)
                    if m.sum() == 0:
                        continue
                    lo, hi = _ci(x[m], cats[m], B)
                    out.append({"capture": cap, "sensor": sensor, "comparison": name, "quantity": q, "n": int(m.sum()), "median_diff": float(np.median(x[m])), "median_diff_lo": lo, "median_diff_hi": hi})
    return pd.DataFrame(out)


def p_np_check(frames: pd.DataFrame) -> dict:
    """Rungs P and NP have the same poses and masks: their per-frame measures must agree (max abs difference over the common frames)."""
    d = frames[frames["masks"] == "gt"]
    worst, n = 0.0, 0
    for (cap, sensor, scene), g in d.groupby(["capture", "sensor", "scene"]):
        a, b = g[g["rung"] == "P"].set_index("frame"), g[g["rung"] == "NP"].set_index("frame")
        both = a.index.intersection(b.index)
        if len(both):
            n += 1
            worst = max(worst, float(np.nanmax(np.abs(a.loc[both, "mag"].to_numpy(float) - b.loc[both, "mag"].to_numpy(float)))))
    return {"n_scene_sensor_pairs": n, "max_abs_mag_difference_px": worst}


def make_tables(out, item_rows, rows_out, B: int) -> dict:
    fr, ce = load_frames(out)
    meta = pd.read_csv(item_rows, usecols=["scene", "category", "true_vol_ml"], low_memory=False).drop_duplicates("scene")
    fr = fr.merge(meta, on="scene", how="left")
    ce = ce.merge(meta, on="scene", how="left")
    ro = Path(rows_out)
    ro.mkdir(parents=True, exist_ok=True)
    fr.round(6).to_csv(ro / "q6_frames.csv", index=False)
    ce.round(6).to_csv(ro / "q6_cells.csv", index=False)
    summary(ce, B).to_csv(ro / "q6_summary.csv", index=False)
    paired(ce, B).to_csv(ro / "q6_paired.csv", index=False)
    chk = {"n_cells": int(len(ce)), "n_cells_without_value": int(ce["mag"].isna().sum()), "leak_dirty": int((~ce["leak_ok"]).sum()), "p_np": p_np_check(fr), "n_at_limit_frames": int(fr["at_limit"].sum()), "n_frames": int(len(fr)), "n_border_frames": int(fr["border"].sum())}
    (ro / "q6_checks.json").write_text(json.dumps(chk, indent=1))
    return chk


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("run", "tables"))
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--root", default=None, help="mirror root (default: $S3F_ROOT or /home/nate/data/foodseg_main/mirror)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--nice", type=int, default=10)
    ap.add_argument("--only", default="", help="comma list of celltags")
    ap.add_argument("--scenes", default="", help="comma list of scenes, or a file with one scene per line")
    ap.add_argument("--limit", type=int, default=0, help="run at most this many units (scenes)")
    ap.add_argument("--shard", default="0/1", help="i/n: the scenes i, i + n, ... (one shard per task of a cluster array)")
    ap.add_argument("--item-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--rows-out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    if a.mode == "tables":
        print(json.dumps(make_tables(a.out, a.item_rows, a.rows_out, a.B)))
        return 0
    root = K.mirror_root(a.root)
    cells = K.read_cells(a.cells, root)
    for c in cells:
        K.check_dev(c)
    if a.only:
        cells = [c for c in cells if c["celltag"] in set(a.only.split(","))]
    if a.scenes:
        p = Path(a.scenes)
        keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
        cells = [c for c in cells if c["scene"] in keep]
    by: dict = {}
    for c in cells:
        by.setdefault(c["scene"], []).append(c)
    units = [(s, {"scene": s, "cells": sorted(v, key=lambda c: c["celltag"]), "root": str(root), "out": str(a.out)}) for s, v in sorted(by.items())]
    units = K.take_shard(units, a.shard)
    if a.limit:
        units = units[: a.limit]
    done, failed = K.run_units(units, work_scene, a.workers, a.out / "q6_log.txt", a.nice)
    print(f"q6: {done} scenes done, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
