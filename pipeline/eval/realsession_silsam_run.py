"""Cluster side of amendment A11 (docs/REAL_SESSION_PREREG.md; track MAIN/realsession A11): the tasks that need the session's scans, the saved masks and the python environment `$P/envs/thesis` (open3d and trimesh together).
New file: nothing sealed, nothing under foodscan/ and no existing module is edited.

    python -m eval.realsession_silsam_run cell    --plan PLAN --root ROOT --scans-root DIR --out OUT [--poses arkit] [--work DIR] [--shard i --nshards n] [--retry-errors]
    python -m eval.realsession_silsam_run sil     --plan PLAN --root ROOT --scans-root DIR --out OUT [--shard i --nshards n]
    python -m eval.realsession_silsam_run sam     --plan PLAN --root ROOT --scans-root DIR --out OUT --sam3d DIR [--shard i --nshards n]
    python -m eval.realsession_silsam_run collect --out OUT
    python -m eval.realsession_silsam_run identity --out OUT.json [--which sarms|f7|all]       (the replay of the midterm's stored inputs, rehearsal (i))

`cell`: for each cell of the plan (scan, arm, scored pipeline items, measured plate height) the masks-first run of A9 (`famm_run.run_main_masks` under `forced_carve()`, the saved masks of the automatic run given first) at shift 0 and at each
measured shift, with the F7 hull run of `eval.voldial_hull` (H5, H6) and captures of the refined poses, the lift and the plane of each item's carve call; then the SAM 3D views of every scored item (`eval.s3deasy_views`, the midterm's rule).
`sil`: F_old and F against the plane of each run.  `sam`: S_raw, S_ext, S_fuse from the SAM 3D meshes (`--sam3d` = the output folder of `run_sam3d.py`).  `collect`: the small result files into OUT/fetch_a11 and a DONE marker.
Every task runs under a read audit: no sheet and no file named like a truth file may be opened (reading point 13); the number of files opened per directory is stored in the result file.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

from eval import realsession_silsam as SS
from eval import realsession_threevol as TV

FORBIDDEN_NAMES = frozenset({"items.csv", "scans.csv", "plates.csv", "plate_floor.csv", "regions.csv", "parts.csv", "three_volumes.csv", "gt.json", "demo_truth.json", "real_cells.csv"})
LIBRARY_HINTS = ("site-packages", "/usr/lib/", "/usr/share/", "__pycache__", "/proc/", "/sys/", "/dev/", ".pyc", "/etc/")
CODE_SUFFIXES = (".py", ".pyc", ".pyo", ".so", ".pyd", ".dll", ".dylib", ".pth", ".typed", ".pyi")   # = eval.s3deasy_leak.CODE_SUFFIXES: "Python and library files are not data".  The source of a module is opened at its FIRST import: a tree
# deployed without compiled files opens `surfbias_truth.py` (imported through splat_c_fit by make_item) inside the first task, and the file is named like a truth file


# ------------------------------------------------------------------------------------------------------------------------------ the read audit (reading point 13)
class ReadAudit:
    """While active, an `open` of a sheet, of a file under a `gt` directory or of a file whose name contains `truth` raises PermissionError; the data files opened are counted per directory (`receipt`).  Code files (CODE_SUFFIXES) and library paths (LIBRARY_HINTS) are not data: neither refused nor counted.
    The hook is installed once per process (Python cannot remove an audit hook) and does nothing while no audit is active."""
    _active: list = []
    _installed = False

    def __init__(self):
        self.by_dir: dict = {}
        self.refused: list = []

    @staticmethod
    def forbidden(path) -> bool:
        p = Path(str(path))
        return p.name in FORBIDDEN_NAMES or "gt" in p.parts or "truth" in p.name.lower()

    @classmethod
    def _hook(cls, event, args):
        if event != "open" or not cls._active or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = os.fsdecode(args[0])
        if path.endswith(CODE_SUFFIXES) or any(h in path for h in LIBRARY_HINTS):
            return
        for a in cls._active:
            if cls.forbidden(path):
                a.refused.append(path)
                raise PermissionError(f"read audit: {path} is a sheet or a truth file; no arm of A11 may read it")
            d = str(Path(path).parent)
            a.by_dir[d] = a.by_dir.get(d, 0) + 1

    def __enter__(self):
        if not ReadAudit._installed:
            sys.addaudithook(ReadAudit._hook)
            ReadAudit._installed = True
        ReadAudit._active.append(self)
        return self

    def __exit__(self, *exc):
        ReadAudit._active.remove(self)
        return False

    def receipt(self) -> dict:
        return {"files_opened_by_directory": dict(sorted(self.by_dir.items())), "refused": list(self.refused)}


# ------------------------------------------------------------------------------------------------------------------------------ one run
@contextlib.contextmanager
def capture_poses():
    """The refined poses of every frame and the tracking flags, as `eval.s3deasy_stock` captures them: the poses as the carve views are built (`foodscan.run_meal.depth_views`).  Pure addition; restored on exit."""
    import foodscan.run_meal as RM
    rec: dict = {"poses": None}
    orig = RM.depth_views

    def dviews(scan, *a, **k):
        views = orig(scan, *a, **k)
        if rec["poses"] is None:
            rec["poses"] = (np.array([f.index for f in scan.frames]), np.array([f.T_cw for f in scan.frames]), np.array([f.tracking_state == "normal" for f in scan.frames]))
        return views

    RM.depth_views = dviews
    try:
        yield rec
    finally:
        RM.depth_views = orig


def run_record(raw: dict, hrun, calls: int, scan: str, arm: str, shift_mm: float, seconds: float) -> dict:
    """The JSON record of one run (reading point 2): per item its raw labels and the other items', the base the pipeline used (A9's kinds), the plane of its carve call, E1, E2, the envelope, the F7 entry; the guard (the planes
    built through `base_shift` must equal the number of items whose base is shiftable)."""
    from eval import realsession_support as RSUP
    from eval import voldial_hull as HU
    ds = (raw.get("support") or {}).get("dish_surface") or {}
    curved = bool(ds.get("curved"))
    items = []
    for it in raw.get("items") or []:
        iid = it.get("id")
        sl = it.get("support_local") or {}
        base = RSUP.base_height({"dish_dz_mm": sl.get("dish_dz_mm"), "dz_mm": sl.get("dz_mm")}, curved)
        call = hrun.match(it)
        plane = None if call is None else {"n": [float(x) for x in np.asarray(call["plane"].normal, float)], "d": float(call["plane"].d)}
        items.append({"id": iid, "name": it.get("name"), "label_ids": SS.item_label_ids(iid, raw), "other_ids": SS.other_label_ids(iid, raw), "mask_ids": it.get("mask_ids"), "base": base, "ring_status": sl.get("status"), "plane": plane,
                      **{k: it.get(k) for k in ("volume_ml", "volume_plane_ml", "volume_envelope_ml", "carve_raw_ml", "n_points", "height_med_mm")}, "f7": HU.f7_row(hrun, iid)})
    n_shiftable = sum(1 for it in items if it["base"]["shiftable"])
    return {"scan": scan, "arm": arm, "order": SS.ORDER, "shift_mm": float(shift_mm), "seconds": round(seconds, 1), "dish_surface": {k: ds.get(k) for k in ("mode", "status", "h_med_mm", "deg", "n_band", "curved")},
            "guard": {"calls": calls, "shiftable_items": n_shiftable, "n_items": len(items), "ok": calls == n_shiftable}, "hull_error": hrun.error, "hull_seconds": hrun.seconds, "items": items}


def one_run(scan: str, arm: str, sset: str, scans_root, root, poses: str, work_root, shift_mm: float, lift_to=None) -> dict:
    """One run of a cell at one shift: the masks-first run of A9 under the forced carve with the F7 hull run installed and the captures of this module; `lift_to` (a folder) receives lift.npz and poses.npz."""
    from eval import famm_run as FAMM
    from eval import realsession_support as RSUP
    from eval import voldial_hull as HU
    from eval.covgap_support import base_shift
    sd = Path(scans_root) / scan
    work = Path(work_root) / f"{scan}__{arm}__s{RSUP.shift_tag(shift_mm)}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    t0 = time.time()
    hrun = HU.HullRun(HU.load_cfg(json.dumps(SS.HULL_SPEC)))
    hrestore = None
    try:
        stage = RSUP._stage_root(Path(root), Path(root), arm, sset, scan, work / "stage")
        auto, msrc, why = FAMM.load_auto(stage, arm, sset, sd)
        if why is not None:
            raise RuntimeError(why)
        hrestore = hrun.install()
        with TV.forced_carve(), RSUP.capture_support(), base_shift(shift_mm) as bs, capture_poses() as pc:
            _, raw = FAMM.run_main_masks(sd, work / "scan", work / "out", poses, msrc, auto.get("prompt_names"))
        calls = bs["calls"]
        if lift_to is not None:
            z = np.load(work / "scan" / "lift.npz")
            Path(lift_to).mkdir(parents=True, exist_ok=True)
            np.savez_compressed(Path(lift_to) / "lift.npz", xyz=np.asarray(z["xyz"], np.float32), lift_label=np.asarray(z["lift_label"], np.int16))
            idx, T, normal = pc["poses"]
            np.savez_compressed(Path(lift_to) / "poses.npz", index=idx, T_cw=T, normal=normal)
    finally:
        if hrestore is not None:
            hrestore()
        shutil.rmtree(work, ignore_errors=True)
    hrun.compute(raw)
    rec = run_record(raw, hrun, calls, scan, arm, shift_mm, time.time() - t0)
    if shift_mm != 0.0 and not rec["guard"]["ok"]:
        raise RuntimeError(f"base-shift guard failed (the shift was not applied once to each item whose base is shiftable): {rec['guard']}")
    return rec


def ensure_run(cdir: Path, shift_mm: float, retry: bool, make) -> dict:
    """The run record at `shift_mm` (read when its file exists and is not an error record unless `retry`), else made by `make()` and written; an exception becomes an error record (kept until --retry-errors)."""
    f = Path(cdir) / f"run_s{SS.tag_of(shift_mm)}.json"
    old = TV._read_json(f)
    if old is not None and not (retry and "error" in old):
        return old
    try:
        rec = make()
    except Exception as e:                                                                  # noqa: BLE001
        rec = {"shift_mm": float(shift_mm), "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    TV._atomic_json(f, rec)
    return rec


def planned_shifts(cell: dict, run0: dict) -> dict:
    """{pipeline item id: shift in mm or None}: the shift of the `s` variants of each scored item (reading point 8)."""
    return {int(it["pred_item_id"]): SS.item_shift(SS.item_of(run0, it["pred_item_id"]), cell.get("measured_mm")) for it in cell["items"]}


# ------------------------------------------------------------------------------------------------------------------------------ the SAM 3D views
def build_item_views(scan_dir, scan: str, pid: int, name: str, label_ids: list, other_ids: list, masks_dir, views_dir, k: int = SS.K_VIEWS) -> dict:
    """The views of one item (reading point 4 (c)): `eval.s3deasy_views.build_item_views` with the item's silhouette from the saved label maps, a frame whose neighbour filter (build_views.py, --nbr-px 20) fires having no usable
    silhouette.  Files `ss__<scan>__i<id>__f<frame>.npz` in `views_dir`."""
    from eval import s3deasy_views as V
    ids, oth = np.asarray(label_ids, dtype=np.int64), np.asarray(other_ids, dtype=np.int64)

    def mask_fn(idx):
        p = Path(masks_dir) / f"{int(idx):06d}.png"
        if not p.exists():
            return None
        lm = V.label_map960(p)
        m = np.isin(lm, ids)
        if m.any() and SS.neighbour_blocks(m, np.isin(lm, oth)):
            return None
        return m

    r = V.build_item_views(Path(scan_dir), scan, int(pid), name, mask_fn, Path(views_dir), "ss", "chain", k)
    return {"n_candidates": r["n_candidates"], "tier": r["tier"], "n_picked": r["n_picked"], "picks": [p["idx"] for p in r["picks"]], "max_az_gap_deg": r["max_az_gap_deg"]}


# ------------------------------------------------------------------------------------------------------------------------------ the tasks
def _cells(plan_path, shard: int, nshards: int) -> list:
    plan = json.loads(Path(plan_path).read_text())
    return plan["cells"][shard::nshards]


def cell_task(cell: dict, root, scans_root, out, poses: str = "arkit", work=None, retry: bool = False, log=print) -> dict:
    from eval import realsession_support as RSUP
    scan, arm = cell["scan"], cell["arm"]
    cdir = Path(out) / "cells" / f"{scan}__{arm}"
    cdir.mkdir(parents=True, exist_ok=True)
    work = Path(work or (Path(out) / "work"))
    sset = RSUP.find_set(Path(root), arm, scan)
    t0 = time.time()
    with ReadAudit() as audit:
        if sset is None:
            rec = {"scan": scan, "arm": arm, "error": f"no automatic result file for {scan} ({arm}) under {root}"}
            TV._atomic_json(cdir / "cell.json", rec)
            return rec
        run0 = ensure_run(cdir, 0.0, retry, lambda: one_run(scan, arm, sset, scans_root, root, poses, work, 0.0, lift_to=cdir))
        log(f"a11 cell {scan} {arm} shift +0.000 {'ERROR ' + str(run0['error'])[:100] if 'error' in run0 else 'ok'}")
        shifts = {} if "error" in run0 else planned_shifts(cell, run0)
        runs = {"+0.000": "error" not in run0}
        for s in sorted({v for v in shifts.values() if v not in (None, 0.0)}):
            rs = ensure_run(cdir, s, retry, lambda s=s: one_run(scan, arm, sset, scans_root, root, poses, work, s))
            runs[SS.tag_of(s)] = "error" not in rs
            log(f"a11 cell {scan} {arm} shift {SS.tag_of(s)} {'ERROR ' + str(rs['error'])[:100] if 'error' in rs else 'ok'}")
        views, masks_dir = {}, Path(root) / "runs" / arm / sset / f"{scan}.masks"
        for it in ([] if "error" in run0 else cell["items"]):
            pid = int(it["pred_item_id"])
            vf = cdir / f"views_i{pid}.json"
            it0 = SS.item_of(run0, pid)
            if TV._read_json(vf) is not None:
                views[str(pid)] = TV._read_json(vf)
            elif it0 is not None:
                try:
                    v = build_item_views(Path(scans_root) / scan, scan, pid, str(it.get("pred_name") or "item"), it0["label_ids"], it0["other_ids"], masks_dir, Path(out) / "views", SS.K_VIEWS)
                except Exception as e:                                                         # noqa: BLE001
                    v = {"error": repr(e), "trace": traceback.format_exc()[-800:], "n_picked": 0}
                TV._atomic_json(vf, v)
                views[str(pid)] = v
    rec = {"scan": scan, "arm": arm, "plate_id": cell.get("plate_id"), "mode": cell.get("mode"), "set": sset, "measured_mm": cell.get("measured_mm"), "shifts": {str(k): v for k, v in shifts.items()}, "runs": runs, "views": views,
           "seconds": round(time.time() - t0, 1), "audit": audit.receipt()}
    TV._atomic_json(cdir / "cell.json", rec)
    return rec


def _item_shifts(cell_rec: dict, pid: int) -> list:
    s = (cell_rec.get("shifts") or {}).get(str(int(pid)))
    return [0.0] + ([s] if s not in (None, 0.0) else [])


def sil_task(cell: dict, root, scans_root, out, log=print) -> dict:
    """F_old and F of every scored item of a cell against the plane of each of its runs (reading points 4 (a), 5, 6)."""
    from eval import realsession_support as RSUP
    from eval import s3deasy_fusion as FU  # noqa: F401
    scan, arm = cell["scan"], cell["arm"]
    cdir = Path(out) / "cells" / f"{scan}__{arm}"
    rec = TV._read_json(cdir / "cell.json") or {}
    res: dict = {"scan": scan, "arm": arm, "items": {}}
    run0 = TV._read_json(cdir / "run_s+0.000.json")
    if not rec or rec.get("error") or run0 is None or "error" in run0:
        res["error"] = "no usable cell record"
        TV._atomic_json(Path(out) / "sil" / f"{scan}__{arm}.json", res)
        return res
    t0 = time.time()
    with ReadAudit() as audit:
        z, p = np.load(cdir / "lift.npz"), np.load(cdir / "poses.npz")
        xyz, lab = z["xyz"], z["lift_label"]
        poses, normal = {int(i): T for i, T in zip(p["index"], p["T_cw"])}, {int(i): bool(v) for i, v in zip(p["index"], p["normal"])}
        masks_dir = Path(root) / "runs" / arm / rec["set"] / f"{scan}.masks"
        for it in cell["items"]:
            pid = int(it["pred_item_id"])
            it0 = SS.item_of(run0, pid)
            if it0 is None or it0.get("plane") is None:
                res["items"][str(pid)] = {"why": "no item plane (no carve call in the run)"}
                continue
            frames, _ = SS.hull_frame_list(Path(scans_root) / scan, masks_dir, poses, normal, it0["label_ids"])
            views = SS.HullViews(frames, masks_dir, it0["label_ids"], it0["other_ids"])
            opts = SS.other_points(xyz, lab, it0["other_ids"])
            entry = {}
            for s in _item_shifts(rec, pid):
                run_s = run0 if s == 0.0 else TV._read_json(cdir / f"run_s{SS.tag_of(s)}.json")
                it_s = SS.item_of(run_s, pid)
                if it_s is None or it_s.get("plane") is None:
                    entry[f"s{SS.tag_of(s)}"] = {"why": "run at this shift missing, failed or without the item"}
                    continue
                item = SS.make_item(xyz, lab, it0["label_ids"], pid, it_s["plane"]["n"], it_s["plane"]["d"], scan, str(it0.get("name")))
                t1 = time.time()
                entry[f"s{SS.tag_of(s)}"] = {**SS.fit_core(item, views, opts, [], with_hull=True, with_sam=False), "seconds": round(time.time() - t1, 1)}
                log(f"a11 sil {scan} {arm} item {pid} shift {SS.tag_of(s)}: F {entry[f's{SS.tag_of(s)}'].get('f')} F_old {entry[f's{SS.tag_of(s)}'].get('f_old')}")
            res["items"][str(pid)] = entry
    res["seconds"], res["audit"] = round(time.time() - t0, 1), audit.receipt()
    TV._atomic_json(Path(out) / "sil" / f"{scan}__{arm}.json", res)
    return res


def sam_task(cell: dict, root, scans_root, out, sam3d, log=print) -> dict:
    """S_raw, S_ext and S_fuse of every scored item of a cell from its SAM 3D meshes, against the plane of each of its runs (reading points 5, 9, 10).  An item with fewer than 3 usable meshes has no value (counted)."""
    from eval import s3deasy_fit as FIT
    scan, arm = cell["scan"], cell["arm"]
    cdir = Path(out) / "cells" / f"{scan}__{arm}"
    rec = TV._read_json(cdir / "cell.json") or {}
    res: dict = {"scan": scan, "arm": arm, "items": {}}
    run0 = TV._read_json(cdir / "run_s+0.000.json")
    if not rec or rec.get("error") or run0 is None or "error" in run0:
        res["error"] = "no usable cell record"
        TV._atomic_json(Path(out) / "sam" / f"{scan}__{arm}.json", res)
        return res
    t0 = time.time()
    with ReadAudit() as audit:
        z, p = np.load(cdir / "lift.npz"), np.load(cdir / "poses.npz")
        xyz, lab = z["xyz"], z["lift_label"]
        run = {"poses": {int(i): T for i, T in zip(p["index"], p["T_cw"])}}
        for it in cell["items"]:
            pid = int(it["pred_item_id"])
            it0 = SS.item_of(run0, pid)
            vfiles = sorted((Path(out) / "views").glob(f"ss__{scan}__i{pid}__f*.npz"))
            if it0 is None or it0.get("plane") is None or not vfiles:
                res["items"][str(pid)] = {"why": "no item plane" if (it0 is None or it0.get("plane") is None) else "no views", "n_views": len(vfiles), "n_meshes": 0}
                continue
            entry = {}
            for s in _item_shifts(rec, pid):
                run_s = run0 if s == 0.0 else TV._read_json(cdir / f"run_s{SS.tag_of(s)}.json")
                it_s = SS.item_of(run_s, pid)
                if it_s is None or it_s.get("plane") is None:
                    entry[f"s{SS.tag_of(s)}"] = {"why": "run at this shift missing, failed or without the item"}
                    continue
                item = SS.make_item(xyz, lab, it0["label_ids"], pid, it_s["plane"]["n"], it_s["plane"]["d"], scan, str(it0.get("name")))
                frames = FIT.make_frames(vfiles, Path(sam3d), run)
                t1 = time.time()
                entry[f"s{SS.tag_of(s)}"] = {**SS.fit_core(item, None, None, frames, with_hull=False, with_sam=True, cache_dir=Path(out) / "mesh_cache"), "seconds": round(time.time() - t1, 1)}
                e = entry[f"s{SS.tag_of(s)}"]
                log(f"a11 sam {scan} {arm} item {pid} shift {SS.tag_of(s)}: meshes {e.get('n_meshes')} S_ext {e.get('s_ext')} S_fuse {e.get('s_fuse')}")
            res["items"][str(pid)] = entry
    res["seconds"], res["audit"] = round(time.time() - t0, 1), audit.receipt()
    TV._atomic_json(Path(out) / "sam" / f"{scan}__{arm}.json", res)
    return res


def collect_task(out) -> dict:
    """The small result files (cell.json, run_s*.json, sil/*.json, sam/*.json; not the lift, poses, views or meshes) into OUT/fetch_a11 and a DONE marker written last."""
    out = Path(out)
    dest = out / "fetch_a11"
    shutil.rmtree(dest, ignore_errors=True)
    n = 0
    for pat in ("cells/*/cell.json", "cells/*/run_s*.json", "cells/*/views_i*.json", "sil/*.json", "sam/*.json"):
        for f in sorted(out.glob(pat)):
            t = dest / f.relative_to(out)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, t)
            n += 1
    errs = [str(f.relative_to(out)) for f in sorted(out.glob("cells/*/run_s*.json")) if "error" in (TV._read_json(f) or {})]
    errs += [str(f.relative_to(out)) for pat in ("sil/*.json", "sam/*.json") for f in sorted(out.glob(pat)) if "error" in (TV._read_json(f) or {})]
    summary = {"files": n, "error_records": errs, "finished": time.strftime("%Y-%m-%dT%H:%M:%S")}
    TV._atomic_json(dest / "COLLECT.json", summary)
    (dest / "DONE").write_text(json.dumps(summary))
    return summary


# ------------------------------------------------------------------------------------------------------------------------------ rehearsal (i): the replay of the midterm's stored inputs
def replay_midterm_cell(scan_dir, views_dir, sam_dir, item_stem: str, masks_dir=None, lift_path=None) -> dict:
    """The four real cells' arms through THIS module's fits (`fit_core`, `derive_arms`), on the midterm's stored inputs in the midterm's layout (the raw ARKit frame of the views, the table plane of the view files, the midterm's lift,
    label maps with ids 1 / 2 / 254, the midterm's thresholds: 1 mesh for a median, 2 for the fusion).  The other-item convention is the midterm's (pixels of the other of ids 1 and 2; the points of every label above 0 other than the
    item's).  Same inputs as `tools.s3deasy_real_cells.fit_real_cell`, which is used for the layout only (its `scan_frames`, its ids)."""
    from eval import s3deasy_fit as FIT
    from eval.splat_c_fit import item_points
    from eval.splat_s3d.s3d_common import Item
    from tools import s3deasy_real_cells as RC
    scan = Path(scan_dir).name
    vfiles = sorted(Path(views_dir).glob(f"{scan}__{item_stem}__f*.npz"))
    if not vfiles:
        return {"scan": scan, "item": item_stem, "error": "no views"}
    frames = FIT.make_frames(vfiles, sam_dir, None)
    d0 = frames[0].d
    n, dd, iid = d0["plane_n"].astype(float), float(d0["plane_d"]), int(d0["item_id"])
    lz = np.load(Path(lift_path) if lift_path else Path(scan_dir) / "lift.npz")
    xyz, lab = lz["xyz"], lz["lift_label"]
    item = Item(scan, str(d0["name"]), 0.0, None, n, dd, item_points(xyz, lab, iid, n, dd))
    for f in frames:
        f.item = item
    sf = RC.scan_frames(scan_dir, masks_dir)
    area = {i: int((lb == iid).sum()) for i, _, _, lb, _ in sf}
    valid = SS.valid_frame_ids(area)
    others = [i for i in RC.OTHER_IDS if i != iid]
    views = [(T, K, lb == iid, np.isin(lb, others), D) for i, T, K, lb, D in sf if i in valid]
    if len(views) < 2:
        raise RuntimeError(f"{scan} {item_stem}: {len(views)} valid hull frames of {len(sf)}")
    core = SS.fit_core(item, views, xyz[(lab > 0) & (lab != iid)].astype(float), frames, min_meshes=1, min_fuse=2, with_hull=True, with_sam=True)
    arms = SS.derive_arms(None, None, core.get("f"), core.get("f_old"), core.get("s_fuse"), core.get("s_ext"))
    return {"scan": scan, "item": item_stem, "item_id": iid, "core": core, "arms": {k: arms[k] for k in ("f", "f_old", "s_ext", "s_fuse", "s_mid", "s_mid_old")}, "s_raw": core.get("s_raw"), "n_valid_frames": len(valid)}


def f7_replay(scan_dir, masks_from, knobs_path, work, scan_name: str) -> dict:
    """The F7 job of `tools.voldial_real_f7` (reused as it is) for one real scan in both modes, and H5, H6 and E5, E6 of every item through THIS module's arm functions (E1 = the auto run's plane-closing volume)."""
    from eval import voldial_hull as HU
    from eval import voldial_run as VR
    from tools import voldial_real_f7 as VF
    knobs = VR.load_knobs(Path(knobs_path))
    cfg = HU.load_cfg(json.dumps(SS.HULL_SPEC))
    runs = {m: VF.run_one(Path(scan_dir), m, Path(masks_from), "stock", knobs, Path(work), cfg) for m in ("auto", "carve")}
    out = {}
    for it_a in runs["auto"]["items"]:
        it_c = next(i for i in runs["carve"]["items"] if i["id"] == it_a["id"])
        h = SS.h_volumes(it_c.get("f7"))
        arms = SS.derive_arms(it_a.get("volume_plane_ml"), it_c.get("f7"), None, None, None, None)
        out[it_a["name"]] = {"id": it_a["id"], "volume_plane_ml": it_a.get("volume_plane_ml"), "volume_carved_ml": it_c.get("volume_carved_ml"), "h5": h["h5"], "h6": h["h6"], "e5": arms["e5"], "e6": arms["e6"],
                             "f7_vol": (it_c.get("f7") or {}).get("vol")}
    return {"scan": scan_name, "items": out, "n_frames": runs["auto"].get("n_frames")}


def identity_task(out_json, which: str, views_root, sam_root, scans_root, masks_root, lift_root, f7_scans, f7_masks, knobs, work) -> dict:
    from tools import s3deasy_real_cells as RC
    res: dict = {"which": which, "sarms": {}, "f7": {}}
    with ReadAudit() as audit:
        if which in ("sarms", "all"):
            for scan in RC.SCANS:
                for item in RC.ITEMS:
                    t0 = time.time()
                    r = replay_midterm_cell(Path(scans_root) / scan, views_root, sam_root, item, Path(masks_root) / scan / "masks", Path(lift_root) / scan / "lift.npz")
                    r["seconds"] = round(time.time() - t0, 1)
                    res["sarms"][f"{scan}/{item}"] = r
                    print("a11 identity sarms", scan, item, {k: (None if v is None else round(v, 3)) for k, v in r.get("arms", {}).items()}, flush=True)
        if which in ("f7", "all"):
            for scan in RC.SCANS:
                t0 = time.time()
                res["f7"][scan] = f7_replay(Path(f7_scans) / scan, f7_masks, knobs, work, scan)
                res["f7"][scan]["seconds"] = round(time.time() - t0, 1)
                print("a11 identity f7", scan, {k: (round(v["e5"], 3), round(v["e6"], 3)) for k, v in res["f7"][scan]["items"].items()}, flush=True)
    res["audit"] = audit.receipt()
    TV._atomic_json(Path(out_json), res)
    return res


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("cell", "sil", "sam"):
        p = sub.add_parser(name)
        p.add_argument("--plan", type=Path, required=True)
        p.add_argument("--root", type=Path, required=True, help="the chain's automatic root (runs/<arm>/<set>/<scan>.json and .masks)")
        p.add_argument("--scans-root", type=Path, required=True)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--shard", type=int, default=0)
        p.add_argument("--nshards", type=int, default=1)
        if name == "cell":
            p.add_argument("--poses", default="arkit")
            p.add_argument("--work", type=Path)
            p.add_argument("--retry-errors", action="store_true")
        if name == "sam":
            p.add_argument("--sam3d", type=Path, required=True)
    c = sub.add_parser("collect")
    c.add_argument("--out", type=Path, required=True)
    i = sub.add_parser("identity")
    i.add_argument("--out", type=Path, required=True)
    i.add_argument("--which", choices=("sarms", "f7", "all"), default="all")
    P = os.environ.get("P", "/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
    S = os.environ.get("S", "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36")
    i.add_argument("--views", type=Path, default=Path(P) / "data/sam3d_real_more/views")
    i.add_argument("--sam3d", type=Path, default=Path(P) / "data/sam3d_real_more/sam3d_out")
    i.add_argument("--scans", type=Path, default=Path(S) / "real_alt/scans")
    i.add_argument("--masks", type=Path, default=Path(P) / "geom_real/masks")
    i.add_argument("--lift", type=Path, default=Path(P) / "data/sam3d_real/scans")
    i.add_argument("--f7-scans", type=Path, default=Path(P) / "geom_real/scans")
    i.add_argument("--knobs", type=Path, default=Path("../results/voldial/round1/inputs/knobs.json"))
    i.add_argument("--work", type=Path, default=Path("/tmp/a11_identity_work"))
    a = ap.parse_args(argv)
    if a.cmd == "collect":
        print(json.dumps(collect_task(a.out)))
        return 0
    if a.cmd == "identity":
        identity_task(a.out, a.which, a.views, a.sam3d, a.scans, a.masks, a.lift, a.f7_scans, a.masks, a.knobs, a.work)
        return 0
    cells = _cells(a.plan, a.shard, a.nshards)
    print(f"a11 {a.cmd}: {len(cells)} cells in this shard", flush=True)
    for cell in cells:
        if a.cmd == "cell":
            cell_task(cell, a.root, a.scans_root, a.out, a.poses, a.work, a.retry_errors)
        elif a.cmd == "sil":
            sil_task(cell, a.root, a.scans_root, a.out)
        else:
            sam_task(cell, a.root, a.scans_root, a.out, a.sam3d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
