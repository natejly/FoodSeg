"""s3deasy_fit: the CPU fits of the SAM 3D arms of docs/S3D_EASY.md (the reading 0.9.5 to 0.9.9).  Part 1 (this file as committed by the stage-1 worker): the frame of a run, the item, S_raw and S_ext.  The fusion
(S_fuse), the hull x height map (f, S_mid) and the completion (S_hid) are written by the next stage from the same reading, in this file.

The frame of an arm is the frame of that sensor's own stock run of the rung (eval.s3deasy_stock captures): the item points are the run's lift points of the item, the plane is the run's plane raised by the item's own
support offset (dz of the run's `support_local` record, `eval.splat_c_fit.dz_of`), the poses are the run's own (rung B: the in-run refined poses; P, NP: the ground-truth poses).  No truth enters: `Item.truth_ml` is
set to 0.0 and never read.

    load_run(run_dir)            -> dict(xyz, lab, n, d, poses {frame index: T_cw}, items {id: row})
    make_item(run, iid, scene)   -> Item (points above the item plane, the plane)
    make_frames(view_files, sam_dir, run) -> [Frame] with the run's poses
    s_ext_item(frames, item)     -> per-view baseline rows and S_raw, S_ext (medians over the usable meshes, at least 3)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eval.splat_c_fit import dz_of, item_points
from eval.splat_s3d.s3d_baseline import baseline_row
from eval.splat_s3d.s3d_common import Frame, Item

MIN_MESHES = 3


def load_run(run_dir: Path) -> dict:
    """The captures of one run (eval.s3deasy_stock: run<n>/): lift, plane, poses, the run's items."""
    run_dir = Path(run_dir)
    z = np.load(run_dir / "lift.npz")
    c = np.load(run_dir / "cloud.npz")
    p = np.load(run_dir / "poses.npz")
    j = json.loads((run_dir / "run.json").read_text())
    return {"xyz": z["xyz"], "lab": z["lift_label"], "n": np.asarray(c["n"], float), "d": float(c["d"]), "poses": {int(i): T for i, T in zip(p["index"], p["T_cw"])},
            "items": {int(it["id"]): it for it in (j.get("items") or [])}, "run_json": j}


def item_plane(run: dict, iid: int) -> tuple[np.ndarray, float, float]:
    """(n, d_item, dz): the run's plane raised by the item's own support offset (stage C: `d_flat = d - dz`)."""
    row = run["items"].get(int(iid)) or {}
    dz = dz_of({"mask_support": row.get("support_local")})
    return run["n"], run["d"] - dz, dz


def make_item(run: dict, iid: int, scene: str = "", name: str = "item") -> Item:
    n, d_item, _ = item_plane(run, iid)
    P = item_points(run["xyz"], run["lab"], int(iid), n, d_item)
    return Item(scene, name, 0.0, None, n, d_item, P)


def make_frames(view_files: list[Path], sam_dir: Path, run: dict | None = None) -> list[Frame]:
    """Frame objects of the view files; with `run`, the pose of each frame is replaced by the run's own pose of that frame index (stage C's `Rref` placement)."""
    out = []
    for vf in sorted(view_files):
        f = Frame(vf.stem.split("__f")[-1], Path(vf), Path(sam_dir))
        if run is not None:
            idx = int(f.d["frame"]) if "frame" in f.d else int(f.id)
            if idx in run["poses"]:
                f.d["T_cw"] = np.asarray(run["poses"][idx], float)
        out.append(f)
    return out


def s_ext_item(frames: list[Frame], item: Item) -> dict:
    """Per view the midterm's baseline row (`raw`, `extent_matched`, ...) and the medians over the usable meshes (S_raw = median of `raw`, S_ext = median of `extent_matched`; at least MIN_MESHES meshes, else None)."""
    rows = {}
    for f in frames:
        try:
            r = baseline_row(f, item, "pm")
        except Exception as e:                                                                  # noqa: BLE001
            rows[f.id] = {"error": repr(e)[:200]}
            continue
        if r is not None and all(np.isfinite(r[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
            rows[f.id] = {k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in r.items()}
    ok = {k: r for k, r in rows.items() if "extent_matched" in r}
    out = {"n_views": len(frames), "n_meshes": len(ok), "per_view": rows, "S_raw": None, "S_ext": None}
    if len(ok) >= MIN_MESHES:
        out["S_raw"] = float(np.median([r["raw"] for r in ok.values()]))
        out["S_ext"] = float(np.median([r["extent_matched"] for r in ok.values()]))
    return out
