"""s3deasy_fit: the CPU fits of the SAM 3D arms of docs/S3D_EASY.md (the reading 0.9.5 to 0.9.9 and the dated notes of 0.10).

Part 1 (stage 1, unchanged in behaviour): the frame of a run, the item, S_raw and S_ext.
Part 2 (stage 2a): S_fuse (method d), f (the hull x height-map estimate, method f; no SAM 3D), S_mid (method h) and S_hid (the completion of docs/SPLAT_FUSION.md stage C with raw-crop inputs), per cell.

The frame of an arm is the frame of that sensor's own stock run of the rung (eval.s3deasy_stock captures): the item points are the run's lift points of the item, the plane is the run's plane raised by the item's own
support offset (dz of the run's `support_local` record, `eval.splat_c_fit.dz_of`), the poses are the run's own (rung B: the in-run refined poses; P, NP: the ground-truth poses).  No truth enters: `Item.truth_ml` is set
to 0.0 and never read; `load_run` keeps only the pipeline's own item rows of `run.json` (its `gt_match` record, which holds true volumes, is dropped on load).

    load_run(run_dir)            -> dict(xyz, lab, n, d, poses {frame index: T_cw}, normal {frame index: bool}, items {id: row})
    make_item(run, iid, scene)   -> Item (points above the item plane, the plane)
    make_frames(view_files, sam_dir, run) -> [Frame] with the run's poses
    s_ext_item(frames, item)     -> per-view baseline rows and S_raw, S_ext (medians over the usable meshes, at least 3)
    extent_scale_rel(P, n, d, Qw)-> the extent-matching scale of baseline_row on world points Qw (also used by the oracle O_ext)
    hull_item(...)               -> f: hull (all valid frames of the scan, the arm's mask source) x LiDAR height map
    hid_view / hid_aggregate     -> one view's completion X and the arm's V_hid with the do-no-harm fallback
    fit_cell(...)                -> every arm of one (scene, sensor, rung, mask source) cell, one JSON-able dict (what eval.s3deasy_fit_run writes)
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from eval import s3deasy_fusion as FU
from eval.splat_c_fit import dz_of, grid_inside, item_points, unseen_x
from eval.splat_s3d.s3d_baseline import baseline_row
from eval.splat_s3d.s3d_common import Frame, Item

MIN_MESHES = 3
HID_R_MAX_MM = 4.0           # results/splat/frozen_C.json, condition R: fallback when the median alignment residual exceeds 4 mm (spread: no limit)
HID_MIN_MESHES = 2           # ... or when fewer than 2 meshes were aligned
HID_CLIP = 0.5               # X is clipped to [0, 0.5 x survivors] (docs/SPLAT_FUSION.md C.3)
HULL_MIN_REL_AREA = 0.2      # a hull frame's item mask has at least 0.2 x the median mask area over the frames that have one (fusion.py: max(1500, 0.2 x median); the floor of 1500 px is dropped, 0.9.8 item 3)
ARMS = ("S_raw", "S_ext", "S_fuse", "f", "S_mid", "S_hid")
W = FU.W


# ------------------------------------------------------------------------------------------------------------------------------ the run, the item, the frames (part 1)
def load_run(run_dir: Path) -> dict:
    """The captures of one run (eval.s3deasy_stock: run<n>/): lift, plane, poses, the run's items.  Only the pipeline's own item rows of run.json are kept (its `gt_match` record holds true volumes and is dropped)."""
    run_dir = Path(run_dir)
    z = np.load(run_dir / "lift.npz")
    c = np.load(run_dir / "cloud.npz")
    p = np.load(run_dir / "poses.npz")
    j = json.loads((run_dir / "run.json").read_text())
    normal = {int(i): bool(v) for i, v in zip(p["index"], p["normal"])} if "normal" in p.files else {int(i): True for i in p["index"]}
    return {"xyz": z["xyz"], "lab": z["lift_label"], "n": np.asarray(c["n"], float), "d": float(c["d"]), "poses": {int(i): T for i, T in zip(p["index"], p["T_cw"])}, "normal": normal,
            "items": {int(it["id"]): it for it in (j.get("items") or [])}, "dir": str(run_dir)}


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


# ------------------------------------------------------------------------------------------------------------------------------ the extent step on points (shared with the oracle O_ext)
def extent_scale_rel(P: np.ndarray, n: np.ndarray, d: float, Qw: np.ndarray) -> dict:
    """The extent matching of `eval.splat_s3d.s3d_baseline.baseline_row` (pm mode) on world points: the item's LiDAR points P (plane n, d) and the shape's world points Qw (any sampling of its surface):
    s_ext = sqrt((h_P / h_M) (L_P / L_M)), h_P = 99th percentile of the height of P above the plane, L_P = the 2nd to 98th percentile range of P along its long horizontal axis / 0.96, h_M and L_M the extents
    of Qw along the plane normal and along the same axis.  Verbatim arithmetic of `baseline_row`; a unit test compares the two on the same inputs."""
    hP = float(np.percentile(P @ n + d, 99))
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(n, u2)
    xy = np.stack([P @ u2, P @ v2], 1); ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    hM = float(np.ptp(Qw @ n)); LM = float(np.ptp(np.stack([Qw @ u2, Qw @ v2], 1) @ ax))
    s_ext = float(np.sqrt((hP / hM) * (LP / LM))) if hM > 0 and LM > 0 else 1.0
    return {"s_ext": s_ext, "hP": hP, "LP": LP, "hM": hM, "LM": LM}


# ------------------------------------------------------------------------------------------------------------------------------ the hull x height map (method f)
def scan_cameras(scan_dir: Path) -> dict[int, np.ndarray]:
    """K of every frame of a scan for 960 x 720 (`scan_frames` of fusion.py: the ARKit intrinsics x 960 / imageWidth, K[2, 2] = 1), from frames.jsonl."""
    out = {}
    for line in (Path(scan_dir) / "frames.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        K = np.array(r["intrinsics"], float) * (W / r["imageWidth"])
        K[2, 2] = 1.0
        out[int(r["index"])] = K
    return out


def item_masks(masks: str, scan_dir: Path, run_dir: Path, iid: int, indices) -> dict[int, np.ndarray]:
    """The item's silhouette (bool, 720 x 960) in every frame that has a mask file: masks 'gt' = `<scan>/gt/masks/<frame>.png` == the true item id (nearest-resized from 1920 x 1440), masks 'sam' = the run's replay of the
    chain's masks `<run>/masks_sam/<frame>.png` == the scored pipeline instance id.  Nothing else of the label maps is used (no other-item rule: one item per scene, 0.9.8 item 7)."""
    from eval.s3deasy_views import label_map960
    base = Path(scan_dir) / "gt" / "masks" if masks == "gt" else Path(run_dir) / "masks_sam"
    out = {}
    for idx in indices:
        p = base / f"{int(idx):06d}.png"
        if p.exists():
            out[int(idx)] = label_map960(p) == int(iid)
    return out


def hull_views(run: dict, sil: dict[int, np.ndarray], cams: dict[int, np.ndarray], min_rel: float = HULL_MIN_REL_AREA) -> tuple[list, list[int]]:
    """The views of the hull: frames with normal tracking, the run's pose, a camera, and an item mask of at least `min_rel` x the median mask area over the frames that have a non-empty mask."""
    area = {i: int(m.sum()) for i, m in sil.items()}
    pos = [a for a in area.values() if a > 0]
    if not pos:
        return [], []
    thr = min_rel * float(np.median(pos))
    use = [i for i in sorted(area) if area[i] > 0 and area[i] >= thr and run["normal"].get(i, False) and i in run["poses"] and i in cams]
    return [(np.asarray(run["poses"][i], float), cams[i], sil[i]) for i in use], use


def hull_item(run: dict, item: Item, grid, scan_dir: Path, masks: str, iid: int) -> dict:
    """Method f for one cell: the hull of every valid frame of the scan (the arm's mask source, the run's poses) x the LiDAR height map of the run's item points."""
    cams = scan_cameras(scan_dir)
    sil = item_masks(masks, scan_dir, run["dir"], iid, sorted(run["poses"]))
    views, used = hull_views(run, sil, cams)
    if len(views) < 2:
        return {"volume_ml": None, "n_views": len(views), "why": "fewer than 2 valid frames", "frames": used}
    vol, diag = FU.hull_x_heightmap(grid, item, views)
    return {"volume_ml": float(vol), "frames": used, **diag, "n_masks": len(sil)}


# ------------------------------------------------------------------------------------------------------------------------------ S_hid (stage C completion, raw-crop inputs)
def hid_view(f: Frame, row: dict, item: Item, Pall: np.ndarray, cap: dict) -> dict:
    """One view's completion: `eval.splat_c_fit.align_one` for one rung (its B branch), with the run's item points, plane and carve capture.  The mesh is extent-scaled about the mean of its surface samples,
    rigidly aligned (`s3d_icp.icp`: 60 iterations, trim 0.85, scale fixed) onto the item points P, filled (`fill_voxels`), and X = `unseen_x(cap, inside, Pall)` (docs/SPLAT_FUSION.md C.3: survivors of the carve in a
    column the shape occupies, below the shape's lowest voxel of that column minus 2 mm, farther than 4 mm from every observed point)."""
    import trimesh

    from eval.splat_s3d.s3d_common import fill_voxels
    from eval.splat_s3d.s3d_icp import icp
    s = f.sam("pm")
    n, d_flat, P = item.n, item.d, item.P
    Qs = np.asarray(trimesh.sample.sample_surface(s.mesh, 6000, seed=0)[0])
    Qw = f.sam_to_world(Qs, s, row["conv"])
    c = Qw.mean(0)
    Vw = (f.sam_to_world(s.mesh.vertices, s, row["conv"]) - c) * row["ext_scale_rel"] + c
    Qx = (Qw - c) * row["ext_scale_rel"] + c
    _, Ri, ti, resid = icp(Qx, None, P, n, d_flat)
    Va = Vw @ Ri.T + ti
    vox, mat = fill_voxels(trimesh.Trimesh(Va, s.mesh.faces, process=False))
    x = unseen_x(cap, grid_inside(vox, mat), Pall)
    return {"x_ml": float(x["x_ml"]), "surv_ml": float(x["surv_ml"]), "resid_mm": float(resid * 1e3), "shape_cols": int(x["shape_cols"]), "ext_scale": float(row["ext_scale_rel"])}


def hid_aggregate(views: list[dict], v_carve: float | None, hidden_ml: float | None, r_max: float = HID_R_MAX_MM, min_meshes: int = HID_MIN_MESHES, clip: float = HID_CLIP) -> dict:
    """V_hid = v_carve + hidden_ml - X (0.9.9): X = the median over the views of the completion, clipped to [0, clip x survivors]; the do-no-harm fallback (frozen_C.json condition R: the median residual above
    r_max mm, or fewer than min_meshes aligned meshes) takes X := hidden_ml, i.e. V_hid = v_carve.  None when the carve volume does not exist."""
    if v_carve is None or not np.isfinite(v_carve):
        return {"volume_ml": None, "why": "no forced-carve volume for the item"}
    hid = 0.0 if hidden_ml is None or not np.isfinite(hidden_ml) else float(hidden_ml)
    xs = [v["x_ml"] for v in views if "x_ml" in v]
    out = {"n": len(xs), "v_carve_ml": float(v_carve), "hidden_ml": hid}
    if not xs:
        return {**out, "volume_ml": float(v_carve), "fallback": True, "why": "no completion (no meshes aligned or no carve capture of the item)", "x_used_ml": hid}
    x = float(np.median(xs))
    surv = float(np.median([v["surv_ml"] for v in views if "x_ml" in v]))
    resid = float(np.median([v["resid_mm"] for v in views if "x_ml" in v]))
    out.update(x_ml=x, surv_ml=surv, resid_mm=resid)
    if len(xs) < min_meshes or resid > r_max:
        return {**out, "volume_ml": float(v_carve), "fallback": True, "why": "fewer than %d meshes" % min_meshes if len(xs) < min_meshes else f"median residual {resid:.2f} mm above {r_max:g} mm", "x_used_ml": hid}
    xc = float(np.clip(x, 0.0, clip * surv))
    return {**out, "volume_ml": float(v_carve + hid - xc), "fallback": False, "why": "", "x_used_ml": xc}


def load_hid_ctx(carve_dir: Path | None, iid: int) -> dict | None:
    """The carve run's inputs of S_hid: its own lift points, plane and poses (the frame of its carve capture), the item's forced-carve volume `volume_carved_ml` and hidden-volume model `hidden_ml` from the run's own
    item row (pipeline outputs, not truth), and the item's carve capture."""
    if carve_dir is None or not (Path(carve_dir) / "run.json").exists():
        return None
    from eval.surfbias_run import load_caps
    run = load_run(Path(carve_dir))
    row = run["items"].get(int(iid)) or {}
    caps = load_caps(Path(carve_dir) / "caps.npz") if (Path(carve_dir) / "caps.npz").exists() else []
    cap = next((c for c in caps if int(c["id"]) == int(iid)), None)
    return {"run": run, "item": make_item(run, iid), "Pall": run["xyz"][run["lab"] == int(iid)].astype(float), "cap": cap, "v_carve": row.get("volume_carved_ml"), "hidden_ml": row.get("hidden_ml"), "dir": str(carve_dir)}


# ------------------------------------------------------------------------------------------------------------------------------ mesh volume cache (identical numbers, computed once per mesh)
def _cached_local_volume(cache_dir: Path, orig):
    import trimesh

    from eval.splat_s3d import s3d_common as SC

    def local_volume(V, F):
        """`s3d_common.local_volume` with the filled volume cached by the content of the mesh (the fill is 4 voxelisations, about 8 s for a SAM 3D mesh; it depends on the mesh only)."""
        key = hashlib.md5(np.ascontiguousarray(V, np.float64).tobytes() + np.ascontiguousarray(F, np.int64).tobytes()).hexdigest()
        p = Path(cache_dir) / f"{key}.json"
        m = trimesh.Trimesh(V, F, process=True)
        m.merge_vertices(); m.remove_unreferenced_vertices()
        how = "watertight" if m.is_watertight else "not-watertight"
        if p.exists():
            try:
                return float(json.loads(p.read_text())["vol_m3"]), how + "+voxfill", m
            except Exception:                                                                    # noqa: BLE001  a torn file: recompute
                pass
        vox, mat = SC.fill_voxels(m)
        vol = SC.voxel_volume(vox, mat)
        tmp = Path(cache_dir) / f".{key}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps({"vol_m3": vol}))
        os.replace(tmp, p)
        return vol, how + "+voxfill", m
    return local_volume


@contextmanager
def volume_cache(cache_dir: Path | None):
    """While active, `Sam.local_vol` (hence raw / extent-matched volumes) reads and writes the per-mesh cache `cache_dir/<md5 of the mesh>.json`; the values are those of `s3d_common.local_volume`."""
    if cache_dir is None:
        yield
        return
    from eval.splat_s3d import s3d_common as SC
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    orig = SC.local_volume
    SC.local_volume = _cached_local_volume(Path(cache_dir), orig)
    try:
        yield
    finally:
        SC.local_volume = orig


# ------------------------------------------------------------------------------------------------------------------------------ one cell
def _release(f: Frame) -> None:
    f.__dict__.pop("_sam", None)
    f.d.clear()


def mesh_pass(frames: list[Frame], item: Item, grid, on_view=None) -> tuple[dict, list]:
    """The per-view pass of the SAM 3D arms: for each view the midterm's baseline row (`raw`, `extent_matched`, `ext_scale_rel`, ...), the extent-scaled mesh voxelised on the grid (method d's occupancy) and, if
    given, `on_view(frame, row, record)` (S_hid).  A view without a mesh or a finite volume keeps its error in the record and is skipped.  Returns ({frame id: record}, [occupancy of every placed mesh])."""
    per, occs = {}, []
    for f in frames:
        rec: dict = {}
        per[f.id] = rec
        try:
            r = baseline_row(f, item, "pm")
        except Exception as e:                                                                   # noqa: BLE001
            rec["error"] = repr(e)[:200]
            _release(f)
            continue
        if r is None or not all(np.isfinite(r[k]) for k in ("raw", "extent_matched", "ext_scale_rel")):
            rec["error"] = "no mesh" if r is None else "non-finite volume"
            _release(f)
            continue
        rec.update({k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in r.items()})
        try:
            V, Fc = FU.place_mesh(f, r)
            occ = FU.voxelise_mesh(grid, V, Fc)
            occs.append(occ)
            rec["placed_ml"] = grid.vol_ml(occ)
        except Exception as e:                                                                   # noqa: BLE001
            rec["fuse_error"] = repr(e)[:200]
        if on_view is not None:
            on_view(f, r, rec)
        _release(f)
    return per, occs


def sam_arms(per: dict, occs: list, grid, f_volume: float | None, min_meshes: int = MIN_MESHES, min_fuse: int = MIN_MESHES) -> dict:
    """S_raw and S_ext (medians over the usable meshes), S_fuse (SDF fusion of the voxelised meshes) and S_mid = (S_fuse + f) / 2 from a `mesh_pass`.  The thresholds are those of 0.9.5 / 0.9.6 (3 meshes); the real
    cells use the midterm's own (1 mesh, 2 for the fusion)."""
    ok = {k: v for k, v in per.items() if "extent_matched" in v}
    arms: dict = {}
    if len(ok) < min_meshes:
        return {a: {"volume_ml": None, "n": len(ok), "why": f"fewer than {min_meshes} usable meshes"} for a in ("S_raw", "S_ext", "S_fuse", "S_mid")}
    arms["S_raw"] = {"volume_ml": float(np.median([v["raw"] for v in ok.values()])), "n": len(ok)}
    arms["S_ext"] = {"volume_ml": float(np.median([v["extent_matched"] for v in ok.values()])), "n": len(ok)}
    if len(occs) >= min_fuse:
        arms["S_fuse"] = {"volume_ml": float(grid.vol_ml(FU.fuse_sdf(occs))), "n": len(occs)}
    else:
        arms["S_fuse"] = {"volume_ml": None, "n": len(occs), "why": f"fewer than {min_fuse} voxelised meshes"}
    sv = arms["S_fuse"]["volume_ml"]
    arms["S_mid"] = {"volume_ml": (float((sv + f_volume) / 2.0) if f_volume is not None and sv is not None else None), "n": len(occs)}
    return arms


PER_VIEW_NEVER_WRITTEN_ON_TEST = ("raw", "extent_matched", "aligned")      # the per-view volumes S_raw and S_ext are the medians of (docs/S3D_EASY.md A4.w 6; `aligned` equals `raw` in pm mode)


def restrict_outputs(out: dict, needed) -> dict:
    """TEST mode of the second TEST event (docs/S3D_EASY.md A4.w 6): keep in the cell's JSON only the arms the freeze needs (`needed` = `fit_outputs_needed` of results/s3deasy/frozen_s3d.json: S_fuse, f, S_hid; S_mid =
    (S_fuse + f) / 2 is derived from two of them and kept), and drop the per-view `raw`, `extent_matched` and `aligned` volumes, from which S_raw and S_ext are computed.  Each view keeps a `usable` flag (the view counted
    as a usable mesh in `n_meshes`).  Applied in place and returned; `fit_cell` calls it only when `needed` is given, so the DEV output is untouched."""
    keep = set(needed)
    if {"S_fuse", "f"} <= keep:
        keep.add("S_mid")
    out["arms"] = {k: v for k, v in (out.get("arms") or {}).items() if k in keep}
    for rec in (out.get("per_view") or {}).values():
        rec["usable"] = "extent_matched" in rec
        for k in PER_VIEW_NEVER_WRITTEN_ON_TEST:
            rec.pop(k, None)
    out["needed"] = sorted(needed)
    return out


def fit_cell(*, scene: str, masks: str, iid: int, run_dir: Path, carve_dir: Path | None, views_dir: Path, sam_dir: Path, scan_dir: Path, with_hid: bool = True, needed=None) -> dict:
    """Every arm of one cell (scene x sensor x rung x mask source): S_raw, S_ext, S_fuse, f, S_mid, S_hid, per 0.9.5 to 0.9.9.  `run_dir` = the stock run (run1) of the cell, `carve_dir` = the run that produced the
    forced-carve volume (run2 when the stock gate chose plane closing, else run1).  Returns a JSON-able dict; an arm that cannot be computed is None with a reason.  No truth is read.
    `needed` (TEST mode only; None = every arm, as in the DEV run): the outputs to keep, see `restrict_outputs`."""
    t0 = time.time()
    out: dict = {"scene": scene, "masks": masks, "iid": int(iid), "arms": {}, "per_view": {}, "diag": {}}
    run = load_run(Path(run_dir))
    item = make_item(run, iid, scene)
    out["diag"].update(n_item_points=int(len(item.P)), plane_d_item=float(item.d), run_dir=str(run_dir), carve_dir=str(carve_dir) if carve_dir else None)
    vfiles = sorted(Path(views_dir).glob(f"{masks}__{scene}__i{iid}__f*.npz"))
    out["frames_picked"] = [int(v.stem.split("__f")[-1]) for v in vfiles]
    out["n_views"] = len(vfiles)
    if len(item.P) < 50 or not vfiles:
        out["diag"]["why"] = "fewer than 50 item points" if len(item.P) < 50 else "no views"
        return out
    grid = FU.Grid(item)
    out["diag"]["grid_shape"] = [int(s) for s in grid.shape]
    # f: no SAM 3D
    try:
        out["arms"]["f"] = hull_item(run, item, grid, scan_dir, masks, iid)
    except Exception as e:                                                                       # noqa: BLE001
        out["arms"]["f"] = {"volume_ml": None, "why": "error " + repr(e)[:200]}
    hid = load_hid_ctx(carve_dir, iid) if with_hid else None
    same_run = hid is not None and Path(hid["dir"]).resolve() == Path(run_dir).resolve()
    if hid is not None and not same_run:                        # diagnostics only: the forced run's frame against the stock run's (expected equal: the in-run refinement is deterministic)
        common = sorted(set(run["poses"]) & set(hid["run"]["poses"]))
        out["diag"]["carve_run_pose_maxdiff"] = float(max((np.abs(run["poses"][i] - hid["run"]["poses"][i]).max() for i in common), default=0.0))
        out["diag"]["carve_run_lift_equal"] = bool(run["xyz"].shape == hid["run"]["xyz"].shape and np.array_equal(run["xyz"], hid["run"]["xyz"]) and np.array_equal(run["lab"], hid["run"]["lab"]))
    frames = make_frames(vfiles, sam_dir, run)
    hviews: list = []

    def hid_hook(f: Frame, r: dict, rec: dict) -> None:
        if hid is None or hid["cap"] is None:
            return
        try:
            if same_run:
                rh, itm = r, item
            else:                                                                               # the carve run's own item points, plane and pose for this frame
                idx = int(f.d["frame"]) if "frame" in f.d else int(f.id)
                T_keep = f.d["T_cw"]
                if idx in hid["run"]["poses"]:
                    f.d["T_cw"] = np.asarray(hid["run"]["poses"][idx], float)
                itm = hid["item"]
                rh = baseline_row(f, itm, "pm")
                f.d["T_cw"] = T_keep
            v = hid_view(f, rh, itm, hid["Pall"], hid["cap"])
            rec["hid"] = v
            hviews.append(v)
        except Exception as e:                                                                   # noqa: BLE001
            rec["hid_error"] = repr(e)[:200]

    out["per_view"], occs = mesh_pass(frames, item, grid, hid_hook)
    ok = {k: v for k, v in out["per_view"].items() if "extent_matched" in v}
    out["n_meshes"] = len(ok)
    arms = out["arms"]
    fv = (arms.get("f") or {}).get("volume_ml")
    arms.update(sam_arms(out["per_view"], occs, grid, fv))
    if len(ok) < MIN_MESHES:
        arms["S_hid"] = {"volume_ml": None, "n": len(ok), "why": f"fewer than {MIN_MESHES} usable meshes"}
    elif hid is None:
        arms["S_hid"] = {"volume_ml": None, "why": "no carve run" if with_hid else "S_hid not requested"}
    else:
        arms["S_hid"] = hid_aggregate(hviews, hid["v_carve"], hid["hidden_ml"])
        arms["S_hid"].update(carve_run=Path(hid["dir"]).name, has_cap=hid["cap"] is not None)
    if needed is not None:
        restrict_outputs(out, needed)
    out["seconds"] = round(time.time() - t0, 1)
    return out
