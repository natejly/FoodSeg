"""s3deasy_real_cells: the four real item-scan cells (kiwi and sweet potato in the two weighed scans of the midterm study) through the arms S_raw, S_ext, S_fuse, f and S_mid (docs/S3D_EASY.md 0.6, 0.9.13, 0.10.6).

    python -m tools.s3deasy_real_cells fit    --dataset more|base --views DIR --sam3d DIR --scans DIR [--masks-root DIR] [--lift-root DIR] --out FILE.json
    python -m tools.s3deasy_real_cells report --more FILE.json [--base FILE.json] --truth results/corrfit_real/real_cells.csv --out DIR

The real cells are the midterm's data and the midterm's code path, ported in `eval.s3deasy_fusion` / `eval.s3deasy_fit` (docs/S3D_EASY.md 0.9.13): no GPU is needed because the SAM 3D meshes of the midterm study still exist
on the cluster (`$P/data/sam3d_real_more` = the 12-frame outputs, `$P/data/sam3d_real` = the 2-3 frame outputs: views `<scan>__<item>__f<frame>.npz` with the table plane, `sam3d_out/<view>__pm.npz`).  The inputs of the midterm's
fusion code live in three places today: the raw scans `$S/real_alt/scans/<scan>` (frames.jsonl, depth/; its `masks/` holds only an empty `raw/`), the SAM 3 label maps `$P/geom_real/masks/<scan>/masks/<frame>.png` (960 x 720,
ids 1 / 2 / 254) and the lift the midterm's views were built from, `$P/data/sam3d_real/scans/<scan>/lift.npz` (the cluster mirror of the midterm's local `data/sam3d_real`; `real_alt/scans/<scan>/lift.npz` is NOT the same file: with it the
extent-matched volumes of scan 212836 differ by up to 20 %, found by the first run of this tool).  `--masks-root` and `--lift-root` name them.  `fit` computes, per (scan, item): the per-view baseline rows (raw and extent-matched volume of every mesh at its pose in the ARKit frame of the scan, as
the midterm), S_raw = pm/raw median, S_ext = pm/ext median (method a), S_fuse = the SDF fusion of the extent-scaled meshes (method d), f = the hull of every valid frame x the LiDAR height map (method f; the midterm's own
rule: a frame is valid when its item mask has at least max(1500 px, 0.2 x the median mask area), the other item of the scan (ids 1 and 2) is "unknown" in the carving) and S_mid = (S_fuse + f) / 2 (method h).
The thresholds are the midterm's (1 mesh for a median, 2 for the fusion).  Two carve rules are computed because the midterm has two: `f` / `S_mid` use the OLD rule (the other item's pixels are skipped; the rule of the midterm's
REPORTED numbers, the one the corrected-fill re-score was run with: S3D_OLD_CARVE=1), `f_other_tol` / `S_mid_other_tol` the code's later default (`OTHER_TOL` = 1 cm: free space in front of the other item's observed depth,
voxels under its LiDAR top excluded); only the first pair is compared with the midterm's rows.  No truth is read (the leak guard of the SAM-mask arms wraps it).
S_hid is NOT computed: it needs the carve capture of a pipeline run on the real scans (the F7 wrapper `tools.voldial_real_f7` is the pattern: stored masks, `run_meal`, plus `eval.surfbias_run.install_capture`); reported as
not available (0.9.13).  `report` joins the true volumes of `results/corrfit_real/real_cells.csv` (kiwi 90.5 mL, sweet potato 252.0 mL: scoring only), prints the signed errors and compares the VOLUMES of the arms with the midterm's own
rows, re-scored with the corrected `fill_voxels` (`results/sam3d_real/improvements/fill_fixed/combine_{more,base}/results.json`: pm/raw median, a pm/ext median, d SDF fusion, f hull x height map, h mean(d, f); the main table of
REPORT.md used the old fill for pm/raw and a, d / f / h are unchanged by the fix): the identity check of the port on real data; for the 2-3 frame set the per-frame volumes are also compared with the committed
`results/sam3d_real/<scan>/volumes.json` (old fill: those differ by the fill fix and are listed, not gated).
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
# the midterm's rows, re-scored with the corrected fill (results/sam3d_real/improvements/fill_fixed/combine_<set>/results.json: rows[variant][scan/item]["est"], mL)
MIDTERM_ROWS = {"S_raw": "x_pm_raw_median", "S_ext": "a_pm_ext_median", "S_fuse": "d_pm_ext_sdf_fusion", "f": "f_hull_f10_x_heightmap", "S_mid": "h_mean_d_f"}
MIDTERM_NAMES = {"S_raw": "baseline pm/raw median", "S_ext": "a pm/ext median", "S_fuse": "d pm/ext SDF fusion", "f": "f hull(f10) x LiDAR heightmap", "S_mid": "h mean(d, f)"}
MIDTERM_JSON = {"more": "results/sam3d_real/improvements/fill_fixed/combine_more/results.json", "base": "results/sam3d_real/improvements/fill_fixed/combine_base/results.json"}
REL_TOL = 0.005                          # identity: the volume of an arm within 0.5 % of the midterm's row (a voxel count on another trimesh / scipy version is not bit-identical)
ABS_TOL = 0.2                            # ... or within 0.2 mL


def scan_frames(scan_dir: Path, masks_dir: Path | None = None) -> list:
    """[(index, T_cw OpenCV 4x4, K for 960 px, item label map uint8 (720, 960), depth (m) or None)] for tracking=normal frames that have a mask (`scan_frames` of fusion.py); the label maps are
    `<masks_dir>/<frame>.png` (default `<scan_dir>/masks`)."""
    from eval.s3deasy_views import label_map960
    sd, out = Path(scan_dir), []
    md = Path(masks_dir) if masks_dir else sd / "masks"
    for line in open(sd / "frames.jsonl"):
        if not line.strip():
            continue
        r = json.loads(line)
        mp = md / f"{r['index']:06d}.png"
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


def fit_real_cell(scan_dir: Path, views_dir: Path, sam_dir: Path, item_stem: str, masks_dir: Path | None = None, lift_path: Path | None = None) -> dict:
    """The arms of one real cell (see the module docstring); `masks_dir` = the label maps (default `<scan_dir>/masks`), `lift_path` = the lift the midterm's views were built from (default `<scan_dir>/lift.npz`)."""
    t0 = time.time()
    scan = Path(scan_dir).name
    vfiles = sorted(Path(views_dir).glob(f"{scan}__{item_stem}__f*.npz"))
    if not vfiles:
        return {"scan": scan, "item": item_stem, "error": "no views"}
    frames = F.make_frames(vfiles, sam_dir, None)                                    # the raw ARKit pose of the view, the table plane of the view file: the midterm's frame
    d0 = frames[0].d
    n, dd, iid = d0["plane_n"].astype(float), float(d0["plane_d"]), int(d0["item_id"])
    lz = np.load(Path(lift_path) if lift_path else Path(scan_dir) / "lift.npz")
    xyz, lab = lz["xyz"], lz["lift_label"]
    item = Item(scan, str(d0["name"]), 0.0, None, n, dd, item_points(xyz, lab, iid, n, dd))
    for f in frames:
        f.item = item
    grid = FU.Grid(item)
    sf = scan_frames(scan_dir, masks_dir)
    area = {i: int((lb == iid).sum()) for i, _, _, lb, _ in sf}
    valid = valid_frame_ids(area)
    others = [i for i in OTHER_IDS if i != iid]
    views = [(T, K, lb == iid, np.isin(lb, others), D) for i, T, K, lb, D in sf if i in valid]
    if len(views) < 2:                                                          # no label maps (or no item in them): a hull of no views is the whole grid, a silent garbage number
        raise RuntimeError(f"{scan} {item_stem}: {len(views)} valid hull frames of {len(sf)} scan frames with a label map (masks dir {masks_dir or scan_dir / 'masks'}): are the label maps there?")
    # two carve rules.  OLD (S3D_OLD_CARVE=1: the pixels of the other item are skipped, nothing else): the rule of the midterm's REPORTED f and h (the fill-fix re-score was run with it "so only the fill differs");
    # OTHER_TOL (the code's default after a later change: a voxel in front of the other item's observed depth by more than 1 cm is free space, voxels under its LiDAR top are excluded)
    fv, diag = FU.hull_x_heightmap(grid, item, views)
    excl = FU.other_items_occ(grid, xyz[(lab > 0) & (lab != iid)].astype(float))
    fv_tol, diag_tol = FU.hull_x_heightmap(grid, item, views, excl=excl, other_tol=FU.OTHER_TOL)
    per, occs = F.mesh_pass(frames, item, grid)
    arms = F.sam_arms(per, occs, grid, fv, min_meshes=1, min_fuse=2)
    arms["f"] = {"volume_ml": float(fv), "n_views": len(views), "rule": "old", **diag}
    arms["f_other_tol"] = {"volume_ml": float(fv_tol), "n_views": len(views), "rule": "other_tol", **diag_tol}
    sv = arms["S_fuse"]["volume_ml"]
    arms["S_mid_other_tol"] = {"volume_ml": (float((sv + fv_tol) / 2.0) if sv is not None else None), "rule": "other_tol"}
    return {"scan": scan, "item": item_stem, "item_id": iid, "arms": arms, "per_view": per, "frames": [f.id for f in frames], "n_item_points": int(len(item.P)), "n_scan_frames": len(sf), "n_valid_frames": len(valid),
            "masks_dir": str(masks_dir) if masks_dir else None, "lift": str(lift_path) if lift_path else None, "seconds": round(time.time() - t0, 1)}


def cmd_fit(a) -> int:
    out = {"dataset": a.dataset, "cells": {}}
    for scan in a.scan.split(",") if a.scan else SCANS:
        for item in ITEMS:
            md = Path(a.masks_root) / scan / "masks" if a.masks_root else None
            lp = Path(a.lift_root) / scan / "lift.npz" if a.lift_root else None
            with L.LeakGuard("sam", f"{scan} {item}") as g:
                r = fit_real_cell(Path(a.scans) / scan, Path(a.views), Path(a.sam3d), item, md, lp)
            r["leak"] = g.receipt()
            out["cells"][f"{scan}/{item}"] = r
            print(scan, item, r.get("error") or {k: (None if v.get("volume_ml") is None else round(v["volume_ml"], 1)) for k, v in r["arms"].items()}, f"{r.get('seconds')} s", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, default=float))
    return 0


def signed(v: float, truth: float) -> float:
    return 100.0 * (v - truth) / truth


def matches(v: float | None, m: float | None) -> bool:
    return v is not None and m is not None and (abs(v - m) <= ABS_TOL or abs(v - m) <= REL_TOL * abs(m))


def cmd_report(a) -> int:
    import pandas as pd
    truth = pd.read_csv(a.truth)
    t = {(r.scan, r.item): float(r.truth_ml) for r in truth.drop_duplicates(["scan", "item"]).itertuples()}
    res: dict = {"datasets": {}}
    lines = ["# s3deasy real cells (kiwi and sweet potato in the two weighed scans; the midterm's views, meshes and code path)", "",
             "Volume of every arm in mL, its signed error in % against the true volume (kiwi 90.5 mL, sweet potato 252.0 mL: `results/corrfit_real/real_cells.csv`, used for scoring only) and the midterm's own row for the same item-scan "
             "(`results/sam3d_real/improvements/fill_fixed/combine_<set>/results.json`: the midterm's rows re-scored with the corrected fill; d, f, h are unchanged by that fix). `match` = within "
             f"{REL_TOL * 100:g} % or {ABS_TOL:g} mL of the midterm's row: the identity check of the port on real data. S_hid is not available (it needs a carve capture of the pipeline on the real scans).", ""]
    ok_all, n_cmp = True, 0
    for name, path, mpath in (("more", a.more, a.midterm_more), ("base", a.base, a.midterm_base)):
        if not path:
            continue
        cells = json.loads(Path(path).read_text())["cells"]
        mid = json.loads(Path(mpath).read_text())["rows"]
        lines += [f"## {name} ({'12' if name == 'more' else '2-3'} frames per item)", "", "| arm (midterm row) | item-scan | volume mL | signed error % | midterm row mL | difference mL | match |", "|---|---|---|---|---|---|---|"]
        rec = {}
        for arm, variant in MIDTERM_ROWS.items():
            for s_, i in ORDER:
                key = f"{s_}/{i.replace('_', ' ')}"
                v = ((cells.get(f"{s_}/{i}") or {}).get("arms") or {}).get(arm, {}).get("volume_ml")
                m = ((mid.get(variant) or {}).get(key) or {}).get("est")
                tr = t.get((s_.replace("_scan", ""), i.replace("_", " ")))
                ok = matches(v, m)
                ok_all &= ok
                n_cmp += 1
                rec[f"{arm}/{key}"] = {"volume_ml": v, "midterm_ml": m, "diff_ml": None if v is None or m is None else v - m, "signed_pct": None if v is None or tr is None else signed(v, tr), "match": bool(ok)}
                lines.append(f"| {arm} ({variant}) | {s_[:15].split('_')[1]} {i.replace('_', ' ')} | {'n/a' if v is None else f'{v:.1f}'} | {'n/a' if v is None or tr is None else f'{signed(v, tr):+.1f}'} | {'n/a' if m is None else f'{m:.1f}'} | "
                             f"{'n/a' if v is None or m is None else f'{v - m:+.2f}'} | {'yes' if ok else 'NO'} |")
        res["datasets"][name] = rec
        lines += ["", "For information (no midterm row to compare with): the same cells under the code's later carve rule (`OTHER_TOL`):", "", "| arm | item-scan | volume mL | signed error % |", "|---|---|---|---|"]
        for arm in ("f_other_tol", "S_mid_other_tol"):
            for s_, i in ORDER:
                v = ((cells.get(f"{s_}/{i}") or {}).get("arms") or {}).get(arm, {}).get("volume_ml")
                tr = t.get((s_.replace("_scan", ""), i.replace("_", " ")))
                rec[f"{arm}/{s_}/{i.replace('_', ' ')}"] = {"volume_ml": v, "signed_pct": None if v is None or tr is None else signed(v, tr)}
                lines.append(f"| {arm} | {s_[:15].split('_')[1]} {i.replace('_', ' ')} | {'n/a' if v is None else f'{v:.1f}'} | {'n/a' if v is None or tr is None else f'{signed(v, tr):+.1f}'} |")
        lines.append("")
    if a.base and a.volumes:                                                    # the committed per-frame volumes.json is the OLD fill: listed for information
        cells = json.loads(Path(a.base).read_text())["cells"]
        ratios = []
        for s_ in SCANS:
            vj = json.loads((Path(a.volumes) / s_ / "volumes.json").read_text())
            for item in ITEMS:
                ref = vj[f"{item.replace('_', ' ')}/pm"]
                pv = cells.get(f"{s_}/{item}", {}).get("per_view", {})
                for fid, x in ref["raw"]["per_frame"].items():
                    if fid in pv and "raw" in pv[fid] and x > 0:
                        ratios.append(pv[fid]["raw"] / x)
        if ratios:
            res["per_frame_raw_ratio_vs_old_fill"] = {"n": len(ratios), "median": float(np.median(ratios)), "min": float(np.min(ratios)), "max": float(np.max(ratios))}
            lines += [f"For information: the per-frame raw volumes of the 2-3 frame set against the committed `results/sam3d_real/<scan>/volumes.json` (the OLD fill) have a median ratio {np.median(ratios):.3f} "
                      f"(min {np.min(ratios):.3f}, max {np.max(ratios):.3f}, {len(ratios)} meshes); FILL_FIX.md reports a median of 0.968 for the corrected fill against the old one.", ""]
    res["ok"] = bool(ok_all and n_cmp > 0)
    res["n_compared"] = n_cmp
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "real_cells.md").write_text("\n".join(lines) + "\n")
    (Path(a.out) / "real_cells.json").write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(lines))
    print(f"identity check: {'PASS' if res['ok'] else 'FAIL'} ({n_cmp} arm x item-scan values compared)")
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
    f.add_argument("--masks-root", default="", help="directory with <scan>/masks/<frame>.png (default: <scans>/<scan>/masks)")
    f.add_argument("--lift-root", default="", help="directory with <scan>/lift.npz (default: <scans>/<scan>/lift.npz)")
    f.add_argument("--out", required=True)
    r = sub.add_parser("report")
    r.add_argument("--more", required=True)
    r.add_argument("--base", default="")
    r.add_argument("--truth", default="results/corrfit_real/real_cells.csv")
    r.add_argument("--midterm-more", default=MIDTERM_JSON["more"])
    r.add_argument("--midterm-base", default=MIDTERM_JSON["base"])
    r.add_argument("--volumes", default="results/sam3d_real")
    r.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return cmd_fit(a) if a.cmd == "fit" else cmd_report(a)


if __name__ == "__main__":
    raise SystemExit(main())
