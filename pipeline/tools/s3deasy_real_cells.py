"""s3deasy_real_cells: the four real item-scan cells (kiwi and sweet potato in the two weighed scans of the midterm study) through the arms S_raw, S_ext, S_fuse, f and S_mid (docs/S3D_EASY.md 0.6, 0.9.13, 0.10.6).

    python -m tools.s3deasy_real_cells fit    --dataset more|base --views DIR --sam3d DIR --scans DIR --out FILE.json
    python -m tools.s3deasy_real_cells report --more FILE.json [--base FILE.json] --truth results/corrfit_real/real_cells.csv --out DIR

The real cells are the midterm's data and the midterm's code path, ported in `eval.s3deasy_fusion` / `eval.s3deasy_fit` (docs/S3D_EASY.md 0.9.13): no GPU is needed because the SAM 3D meshes of the midterm study still exist
on the cluster (`$P/data/sam3d_real_more` = the 12-frame outputs, `$P/data/sam3d_real` = the 2-3 frame outputs: views `<scan>__<item>__f<frame>.npz` with the table plane, `sam3d_out/<view>__pm.npz`) and the raw scans are in
`$S/real_alt/scans/<scan>` (frames.jsonl, masks/, depth/, lift.npz).  `fit` computes, per (scan, item): the per-view baseline rows (raw and extent-matched volume of every mesh at its pose in the ARKit frame of the scan, as
the midterm), S_raw = pm/raw median, S_ext = pm/ext median (method a), S_fuse = the SDF fusion of the extent-scaled meshes (method d), f = the hull of every valid frame x the LiDAR height map (method f; the midterm's own
rule: a frame is valid when its item mask has at least max(1500 px, 0.2 x the median mask area), the other item of the scan is "unknown" in the carving, voxels under its LiDAR top are excluded: `OTHER_TOL`,
`other_items_occ`, ids 1 and 2) and S_mid = (S_fuse + f) / 2 (method h).  The thresholds are the midterm's (1 mesh for a median, 2 for the fusion).  No truth is read (the leak guard of the SAM-mask arms wraps it).
S_hid is NOT computed: it needs the carve capture of a pipeline run on the real scans (the F7 wrapper `tools.voldial_real_f7` is the pattern: stored masks, `run_meal`, plus `eval.surfbias_run.install_capture`); reported as
not available (0.9.13).  `report` joins the true volumes of `results/corrfit_real/real_cells.csv` (kiwi 90.5 mL, sweet potato 252.0 mL: scoring only), prints the signed errors and compares them with the midterm's own
table (`results/sam3d_real/improvements/REPORT.md`, signed % per item-scan, integers): the identity check of the port on real data; for the 2-3 frame set the per-frame volumes are also compared with the committed
`results/sam3d_real/<scan>/volumes.json`.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from eval import s3deasy_fit as F
from eval import s3deasy_fusion as FU
from eval import s3deasy_leak as L
from eval.splat_c_fit import item_points
from eval.splat_s3d.s3d_common import Item

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])
OTHER_IDS = (1, 2)                       # fusion.py: the two items of a real scan carry ids 1 and 2
MIN_ABS_AREA = 1500                      # fusion.py: valid = area >= max(1500, 0.2 x median area)
MIN_REL_AREA = 0.2
SCANS = ("20261017_212836_scan", "20261017_213105_scan")
ITEMS = ("kiwi", "sweet_potato")
ORDER = (("20261017_213105_scan", "kiwi"), ("20261017_213105_scan", "sweet_potato"), ("20261017_212836_scan", "kiwi"), ("20261017_212836_scan", "sweet_potato"))
# results/sam3d_real/improvements/REPORT.md, main table: signed % error, order kiwi 213105 / sweet potato 213105 / kiwi 212836 / sweet potato 212836 (integers as printed there)
MIDTERM = {"more": {"S_raw": (60, -12, 52, 23), "S_ext": (-11, 2, 9, -4), "S_fuse": (-3, 0, 14, 0), "f": (8, 6, 5, 2), "S_mid": (3, 3, 9, 1)},
           "base": {"S_raw": (52, -3, 43, 15), "S_ext": (-7, 6, 11, 5), "S_fuse": (-2, 6, 21, 6), "f": (8, 6, 5, 2), "S_mid": (3, 6, 13, 4)}}
MIDTERM_NAMES = {"S_raw": "baseline pm/raw", "S_ext": "a pm/ext median", "S_fuse": "d pm/ext SDF fusion", "f": "f hull(f10) x LiDAR heightmap", "S_mid": "h mean(d, f)"}
ROUND_TOL = 0.6                          # a printed integer percent is within 0.5 of the value; 0.1 for the rounding of the true volume


def scan_frames(scan_dir: Path) -> list:
    """[(index, T_cw OpenCV 4x4, K for 960 px, item label map uint8 (720, 960), depth (m) or None)] for tracking=normal frames that have a mask (`scan_frames` of fusion.py)."""
    from eval.s3deasy_views import label_map960
    sd, out = Path(scan_dir), []
    for line in open(sd / "frames.jsonl"):
        if not line.strip():
            continue
        r = json.loads(line)
        mp = sd / "masks" / f"{r['index']:06d}.png"
        if r.get("trackingState") != "normal" or not mp.exists():
            continue
        K = np.array(r["intrinsics"], float) * (960 / r["imageWidth"])
        K[2, 2] = 1
        dp = sd / "depth" / f"{r['index']:06d}.f32"
        D = np.fromfile(dp, np.float32).reshape(r["depthHeight"], r["depthWidth"]) if dp.exists() else None
        out.append((r["index"], np.array(r["transform"], float) @ ARKIT_TO_CV, K, label_map960(mp), D))
    return out


def valid_frame_ids(area: dict, min_abs: int = MIN_ABS_AREA, min_rel: float = MIN_REL_AREA) -> set:
    """The midterm's valid hull frames: item mask area >= max(1500 px, 0.2 x the median area over the frames that have a non-empty mask) (`method` of fusion.py)."""
    pos = [a for a in area.values() if a > 0]
    med = float(np.median(pos)) if pos else 0.0
    return {i for i, a in area.items() if a >= max(min_abs, min_rel * med)}


def fit_real_cell(scan_dir: Path, views_dir: Path, sam_dir: Path, item_stem: str) -> dict:
    """The arms of one real cell (see the module docstring)."""
    t0 = time.time()
    scan = Path(scan_dir).name
    vfiles = sorted(Path(views_dir).glob(f"{scan}__{item_stem}__f*.npz"))
    if not vfiles:
        return {"scan": scan, "item": item_stem, "error": "no views"}
    frames = F.make_frames(vfiles, sam_dir, None)                                    # the raw ARKit pose of the view, the table plane of the view file: the midterm's frame
    d0 = frames[0].d
    n, dd, iid = d0["plane_n"].astype(float), float(d0["plane_d"]), int(d0["item_id"])
    lz = np.load(Path(scan_dir) / "lift.npz")
    xyz, lab = lz["xyz"], lz["lift_label"]
    item = Item(scan, str(d0["name"]), 0.0, None, n, dd, item_points(xyz, lab, iid, n, dd))
    for f in frames:
        f.item = item
    grid = FU.Grid(item)
    sf = scan_frames(scan_dir)
    area = {i: int((lb == iid).sum()) for i, _, _, lb, _ in sf}
    valid = valid_frame_ids(area)
    others = [i for i in OTHER_IDS if i != iid]
    views = [(T, K, lb == iid, np.isin(lb, others), D) for i, T, K, lb, D in sf if i in valid]
    excl = FU.other_items_occ(grid, xyz[(lab > 0) & (lab != iid)].astype(float))
    fv, diag = FU.hull_x_heightmap(grid, item, views, excl=excl, other_tol=FU.OTHER_TOL)
    per, occs = F.mesh_pass(frames, item, grid)
    arms = F.sam_arms(per, occs, grid, fv, min_meshes=1, min_fuse=2)
    arms["f"] = {"volume_ml": float(fv), "n_views": len(views), **diag}
    return {"scan": scan, "item": item_stem, "item_id": iid, "arms": arms, "per_view": per, "frames": [f.id for f in frames], "n_item_points": int(len(item.P)), "n_scan_frames": len(sf), "n_valid_frames": len(valid),
            "seconds": round(time.time() - t0, 1)}


def cmd_fit(a) -> int:
    out = {"dataset": a.dataset, "cells": {}}
    for scan in a.scan.split(",") if a.scan else SCANS:
        for item in ITEMS:
            with L.LeakGuard("sam", f"{scan} {item}") as g:
                r = fit_real_cell(Path(a.scans) / scan, Path(a.views), Path(a.sam3d), item)
            r["leak"] = g.receipt()
            out["cells"][f"{scan}/{item}"] = r
            print(scan, item, r.get("error") or {k: (None if v.get("volume_ml") is None else round(v["volume_ml"], 1)) for k, v in r["arms"].items()}, f"{r.get('seconds')} s", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, default=float))
    return 0


def signed(v: float, truth: float) -> float:
    return 100.0 * (v - truth) / truth


def cmd_report(a) -> int:
    import pandas as pd
    truth = pd.read_csv(a.truth)
    t = {(r.scan, r.item): float(r.truth_ml) for r in truth.drop_duplicates(["scan", "item"]).itertuples()}
    res: dict = {"datasets": {}}
    lines = ["# s3deasy real cells (kiwi and sweet potato in the two weighed scans; the midterm's views, meshes and code path)", "",
             "Signed error in % against the true volume (kiwi 90.5 mL, sweet potato 252.0 mL: `results/corrfit_real/real_cells.csv`, used for scoring only), order kiwi 213105 / sweet potato 213105 / kiwi 212836 / sweet potato 212836; "
             "the last column is the midterm's own table (`results/sam3d_real/improvements/REPORT.md`, integers). S_hid is not available (it needs a carve capture of the pipeline on the real scans).", ""]
    ok_all = True
    for name, path in (("more", a.more), ("base", a.base)):
        if not path:
            continue
        cells = json.loads(Path(path).read_text())["cells"]
        lines += [f"## {name} ({'12' if name == 'more' else '2-3'} frames per item)", "", "| arm | " + " | ".join(f"{s[:15].split('_')[1][:6]}/{i}" for s, i in ORDER) + " | midterm table | max abs difference to it |", "|---|---|---|---|---|---|---|"]
        rec = {}
        for arm in ("S_raw", "S_ext", "S_fuse", "f", "S_mid"):
            vals = []
            for s, i in ORDER:
                c = cells.get(f"{s}/{i}") or {}
                v = (c.get("arms") or {}).get(arm, {}).get("volume_ml")
                tr = t.get((s.replace("_scan", ""), i.replace("_", " ")))
                vals.append(None if v is None or tr is None else signed(v, tr))
            mid = MIDTERM[name][arm]
            diffs = [abs(round(v) - m) if v is not None else None for v, m in zip(vals, mid)]
            dmax = max((abs(v - m) for v, m in zip(vals, mid) if v is not None), default=None)
            rec[arm] = {"signed": vals, "midterm": list(mid), "max_abs_diff": dmax}
            ok = dmax is not None and dmax <= ROUND_TOL
            ok_all &= bool(ok) or name == "base" and any(v is None for v in vals)
            lines.append(f"| {arm} ({MIDTERM_NAMES[arm]}) | " + " | ".join("n/a" if v is None else f"{v:+.1f}" for v in vals) + f" | {'/'.join(f'{m:+d}' for m in mid)} | {'n/a' if dmax is None else f'{dmax:.2f}'} |")
        res["datasets"][name] = rec
        lines.append("")
    if a.base and a.volumes:                                                    # per-frame identity of the baseline rows against the committed volumes.json (2-3 frame set)
        cells = json.loads(Path(a.base).read_text())["cells"]
        worst, n = 0.0, 0
        for s in SCANS:
            vj = json.loads((Path(a.volumes) / s / "volumes.json").read_text())
            for item in ITEMS:
                ref = vj[f"{item.replace('_', ' ')}/pm"]
                pv = cells.get(f"{s}/{item}", {}).get("per_view", {})
                for kind, key in (("raw", "raw"), ("extent_matched", "extent_matched")):
                    for fid, x in ref[kind]["per_frame"].items():
                        if fid in pv and key in pv[fid]:
                            worst, n = max(worst, abs(pv[fid][key] - x)), n + 1
        res["per_frame_check"] = {"n_compared": n, "max_abs_diff_ml": worst, "tolerance_ml": 0.06}
        lines += [f"Per-frame identity against `results/sam3d_real/<scan>/volumes.json` (raw and extent-matched volume of every mesh of the 2-3 frame set): {n} values, maximum absolute difference {worst:.3f} mL (the file is rounded to 0.1 mL).", ""]
    res["ok"] = bool(ok_all)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "real_cells.md").write_text("\n".join(lines) + "\n")
    (Path(a.out) / "real_cells.json").write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(lines))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fit")
    f.add_argument("--dataset", choices=("more", "base"), required=True)
    f.add_argument("--views", required=True)
    f.add_argument("--sam3d", required=True)
    f.add_argument("--scans", required=True)
    f.add_argument("--scan", default="")
    f.add_argument("--out", required=True)
    r = sub.add_parser("report")
    r.add_argument("--more", required=True)
    r.add_argument("--base", default="")
    r.add_argument("--truth", default="results/corrfit_real/real_cells.csv")
    r.add_argument("--volumes", default="results/sam3d_real")
    r.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return cmd_fit(a) if a.cmd == "fit" else cmd_report(a)


if __name__ == "__main__":
    raise SystemExit(main())
