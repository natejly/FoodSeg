"""Silhouette arms and SAM 3D arms on the weighed session (amendment A11 of docs/REAL_SESSION_PREREG.md; track MAIN/realsession A11).  New file: nothing sealed and nothing under foodscan/ is edited.

Descriptive read-outs, no claim.  For every scored item of every valid scan (the rows of the three-volume readout of A8, masks-first order, the item the registered matcher gives under the A6 guard):

    E5, E6   the blends C4 and C5 of docs/VOL_DIAL.md A7: log V = 0.75 log F(E1) + 0.25 log F(H), H5 / H6 the outline carve (eval.voldial_hull: on_carve d8m8, only d2m1)
    H5, H6   the raw outline-carve volumes
    F        the hull x height-map estimate (method f of the midterm, eval.s3deasy_fusion), the other items of the plate by the code's LATER rule (OTHER_TOL, nothing under their LiDAR top)
    F_old    the same with the rule of the midterm's reported numbers (the pixels of the other items are skipped)
    S_ext, S_fuse   the midterm's SAM 3D methods a and d (eval.s3deasy_fit.mesh_pass / sam_arms), K = 12 views by the midterm's rule
    S_mid    (S_fuse + F) / 2;  S_mid_old = (S_fuse + F_old) / 2;  T1 = S_mid blended with plane closing (E1) at weight 0.75 on plane closing (the arm frozen in docs/S3D_EASY.md A3)
    suffix s every arm that uses the item plane again with the base at A9's measured plate-floor height

The reading of A11 (docs/REAL_SESSION_PREREG.md) fixes every rule; this file is its code.  Where each step runs:

    local    python -m eval.realsession_silsam plan  --fetch DIR --items I --scans S --plates P --scans-root R --out OUT       the cells and the scored items (pipeline ids, no truth) and the measured plate heights
    cluster  python -m eval.realsession_silsam_run cell|sil|sam|collect ...                                                     (scripts/bouchet/rs_ss_*: one dependency chain, ONE GPU job between cell and sam)
    local    python -m eval.realsession_silsam table --fetch DIR --items I --scans S --plates P --scans-root R --out OUT       the arms, the statistics (the A8 functions), A11.md

No truth enters an arm: the arm functions below take volumes of the run, points, planes, masks and meshes, never a sheet; the plan lists scan, arm, plate, mode, the pipeline ids of the scored items and the measured plate heights.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

from eval import realsession_threevol as TV

ORDER = "masks-first"                                      # the only order A11 reads out (reading point 1)
HULL_SPEC = {"d": [2, 8], "m": [1, 8], "variants": ["on_carve", "only"], "free": False, "budget": False}      # the restricted spec of tools.voldial_real_f7 (the TEST batches)
H_KEYS = {"h5": ("on_carve", "d8m8"), "h6": ("only", "d2m1")}   # C4 = BS|on_carve|d8m8|w0.75, C5 = BS|only|d2m1|w0.75 (results/voldial/frozen.json)
BLEND_W = 0.75                                             # the weight on plane closing of C4, C5 and T1
K_VIEWS = 12
MIN_MESHES = MIN_FUSE = 3                                  # the session's rule (0.9.5, 0.10.2 item 5); the replay of the midterm uses 1 and 2
HULL_MIN_ABS_PX, HULL_MIN_REL = 1500, 0.2                  # the midterm's valid hull frame: area >= max(1500 px, 0.2 x median area)
NBR_PX, NBR_RING_ITERATIONS = 20, 6                        # build_views.py: --nbr-px 20, ring of 6 dilations
SUFFIX = "_s"
ARMS = ("e5", "e6", "h5", "h6", "f", "f_old", "s_ext", "s_fuse", "s_mid", "s_mid_old", "t1")
SIL_ARMS, SAM_ARMS = ("e5", "e6", "h5", "h6", "f", "f_old"), ("s_ext", "s_fuse", "s_mid", "s_mid_old", "t1")
LABELS = {"e5": "E5 = BS|on_carve|d8m8|w0.75 (C4)", "e6": "E6 = BS|only|d2m1|w0.75 (C5)", "h5": "H5 = outline carve on the carve survivors, d8m8", "h6": "H6 = outline cut of the plane-closed set, d2m1",
          "f": "F = hull x height map, later other-item rule", "f_old": "F_old = hull x height map, the midterm's rule", "s_ext": "S_ext = SAM 3D, extent-matched, median", "s_fuse": "S_fuse = SDF fusion of the extent-matched meshes",
          "s_mid": "S_mid = (S_fuse + F) / 2", "s_mid_old": "S_mid_old = (S_fuse + F_old) / 2", "t1": "T1 = S_mid blended with plane closing, w = 0.75"}
REFS = (("stock", "registered primary (shipped gate)"), ("e1", "E1 plane closing"), ("e3", "E3 blend w = 0.75"))
BASE_COLS = {"stock": "err_stock_pct", "e1": "err_e1_pct", "e2": "err_e2_pct", "e3": "err_e3_pct", "e4": "err_e4_pct"}


def s_key(k: str) -> str:
    """The key of the `s` variant of an arm: e5 -> e5_s."""
    return k + SUFFIX


def label_s(k: str) -> str:
    """Display label of an `s` arm: E5 -> E5s (the label's first word gets the suffix)."""
    first, _, rest = LABELS.get(k, k.upper()).partition(" ")
    return (first + "s" + (" " + rest if rest else ""))


# ------------------------------------------------------------------------------------------------------------------------------ the arms (pure functions of volumes)
def f7_volume(f7: dict | None, variant: str, key: str):
    """The raw voxel volume (mL) of one F7 setting from an item's `f7` entry (`vol[variant][key]`), None when absent or not finite."""
    v = (((f7 or {}).get("vol") or {}).get(variant) or {}).get(key)
    return TV._num(v)


def h_volumes(f7: dict | None) -> dict:
    """{"h5": ..., "h6": ...}: H5 = on_carve d8m8, H6 = only d2m1 of an item's F7 entry."""
    return {k: f7_volume(f7, *v) for k, v in H_KEYS.items()}


def mean_volume(a, b):
    """S_mid = (S_fuse + F) / 2 (the arithmetic of s3deasy_fit.sam_arms); None when a value is missing or not finite."""
    a, b = TV._num(a), TV._num(b)
    return None if a is None or b is None else (a + b) / 2.0


def derive_arms(e1, f7: dict | None, f_vol, f_old_vol, s_fuse, s_ext) -> dict:
    """Every arm of A11 for one item at one base from E1 (plane closing, mL), the F7 entry of the run, the hull volumes F and F_old and the mesh arms S_fuse and S_ext.  A missing input gives None for the arms that need it
    (never a fill from the shipped gate: A8 item 2)."""
    h = h_volumes(f7)
    s_mid, s_mid_old = mean_volume(s_fuse, f_vol), mean_volume(s_fuse, f_old_vol)
    return {"e5": TV.blend_volume(e1, h["h5"], BLEND_W), "e6": TV.blend_volume(e1, h["h6"], BLEND_W), "h5": h["h5"], "h6": h["h6"], "f": TV._num(f_vol), "f_old": TV._num(f_old_vol),
            "s_ext": TV._num(s_ext), "s_fuse": TV._num(s_fuse), "s_mid": s_mid, "s_mid_old": s_mid_old, "t1": TV.blend_volume(e1, s_mid, BLEND_W)}


# ------------------------------------------------------------------------------------------------------------------------------ items, labels, silhouettes
def item_label_ids(item_id, raw: dict) -> list[int]:
    """The raw label values of the saved label maps that make up pipeline item `item_id` (eval.voldial_hull.label_ids: its own id, the ids merged into it by the lift's id repair and the contiguous merge)."""
    from eval import voldial_hull as HU
    return HU.label_ids(int(item_id), raw)


def other_label_ids(item_id, raw: dict) -> list[int]:
    """The raw label values of every OTHER pipeline item of the run (scored or not): the union of `label_ids` of the other items.  The container (254), the clutter (253) and the table (0) are not items."""
    own = {int(item_id)}
    out: set[int] = set()
    for it in raw.get("items") or []:
        if it.get("id") is None or int(it["id"]) in own:
            continue
        out |= set(item_label_ids(it["id"], raw))
    return sorted(out - set(item_label_ids(item_id, raw)) - {0, 253, 254})


def neighbour_blocks(mask, other, nbr_px: int = NBR_PX, iterations: int = NBR_RING_ITERATIONS) -> bool:
    """The neighbour filter of build_views.py, verbatim: the frame is skipped when `(ring & other).mean() * ring.sum() > nbr_px`, the ring being the item's mask dilated `iterations` times minus the mask."""
    from scipy import ndimage as ndi
    ring = ndi.binary_dilation(mask, iterations=iterations) & ~mask
    return bool((ring & other).mean() * ring.sum() > nbr_px)


def valid_frame_ids(area: dict, min_abs: int = HULL_MIN_ABS_PX, min_rel: float = HULL_MIN_REL) -> set:
    """The midterm's valid hull frames: item mask area >= max(1500 px, 0.2 x the median area over the frames with a non-empty mask) (the same arithmetic as tools.s3deasy_real_cells.valid_frame_ids; a test pins the equality)."""
    import numpy as np
    pos = [a for a in area.values() if a > 0]
    med = float(np.median(pos)) if pos else 0.0
    return {i for i, a in area.items() if a >= max(min_abs, min_rel * med)}


def relabel_item(lab, label_ids: list[int], iid: int):
    """The lift labels with every raw id of the item replaced by `iid` (so that `splat_c_fit.item_points`, which selects `lab == iid`, finds all of the item's points whether the lift carries merged or raw ids)."""
    import numpy as np
    return np.where(np.isin(lab, np.asarray(label_ids, dtype=lab.dtype)), iid, lab)


def make_item(xyz, lab, label_ids: list[int], iid: int, n, d: float, scene: str = "", name: str = "item"):
    """The item of the fits: its lift points against the item plane (n, d), `item_points` of splat_c_fit (above 2 mm, within 15 cm of their median).  No truth: the volume fields are 0.0 and never read."""
    import numpy as np
    from eval.splat_c_fit import item_points
    from eval.splat_s3d.s3d_common import Item
    n = np.asarray(n, float)
    return Item(scene, name, 0.0, None, n, float(d), item_points(np.asarray(xyz), relabel_item(np.asarray(lab), label_ids, int(iid)), int(iid), n, float(d)))


def other_points(xyz, lab, other_ids: list[int]):
    """The lift points of the other items (float64), for the exclusion under their LiDAR top of the later rule."""
    import numpy as np
    return np.asarray(xyz)[np.isin(np.asarray(lab), np.asarray(other_ids, dtype=np.asarray(lab).dtype))].astype(float)


# ------------------------------------------------------------------------------------------------------------------------------ the hull views (loaded frame by frame)
class HullViews:
    """The views of the hull as a sized iterable of (T_cw OpenCV, K for 960 x 720, item mask, other items' mask, depth map or None): the label map of a frame is read when the frame is reached, so that a scan of 1125
    frames never holds more than one at a time.  `frames` = [(index, T_cw, K, depth_path or None, (depth_h, depth_w))]; `item_ids` / `other_ids` the raw label values of the item and of the other items."""

    def __init__(self, frames: list, masks_dir, item_ids: list[int], other_ids: list[int]):
        self.frames, self.masks_dir, self.item_ids, self.other_ids = list(frames), Path(masks_dir), list(item_ids), list(other_ids)

    def __len__(self) -> int:
        return len(self.frames)

    def __iter__(self):
        import numpy as np
        from eval.s3deasy_views import label_map960
        for idx, T, K, dpath, dshape in self.frames:
            lm = label_map960(self.masks_dir / f"{int(idx):06d}.png")
            depth = np.fromfile(dpath, np.float32).reshape(dshape) if dpath is not None and Path(dpath).exists() else None
            yield (np.asarray(T, float), np.asarray(K, float), np.isin(lm, self.item_ids), np.isin(lm, self.other_ids), depth)


def scan_frame_table(scan_dir) -> dict:
    """{frame index: {"K": K for 960 (intrinsics x 960 / imageWidth, K[2, 2] = 1), "depth": path of the depth map, "depth_shape": (h, w), "tracking": state}} from frames.jsonl (the midterm's `scan_frames`)."""
    import numpy as np
    sd, out = Path(scan_dir), {}
    for line in (sd / "frames.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        K = np.array(r["intrinsics"], float) * (960 / r["imageWidth"])
        K[2, 2] = 1.0
        out[int(r["index"])] = {"K": K, "depth": sd / "depth" / f"{int(r['index']):06d}.f32", "depth_shape": (int(r["depthHeight"]), int(r["depthWidth"])), "tracking": r.get("trackingState")}
    return out


def hull_frame_list(scan_dir, masks_dir, poses: dict, normal: dict, item_ids: list[int]) -> tuple[list, dict]:
    """The valid hull frames (reading point 4 (a)): normal tracking, a pose in the run, a camera, a saved label map, item area >= max(1500 px, 0.2 x median).  -> ([(index, T_cw, K, depth_path, depth_shape)], {index: area})."""
    import numpy as np
    from eval.s3deasy_views import label_map960
    table = scan_frame_table(scan_dir)
    area = {}
    for i in sorted(poses):
        p = Path(masks_dir) / f"{int(i):06d}.png"
        if normal.get(i, False) and i in table and p.exists():
            area[int(i)] = int(np.isin(label_map960(p), item_ids).sum())
    ok = valid_frame_ids(area)
    return [(i, poses[i], table[i]["K"], table[i]["depth"], table[i]["depth_shape"]) for i in sorted(ok) if area[i] > 0], area


# ------------------------------------------------------------------------------------------------------------------------------ the fits (arrays in, volumes out; no file access)
def hull_arms(grid, item, views, other_pts) -> dict:
    """F_old and F on one grid and one set of views (reading point 6): F_old = the pixels of the other items are skipped; F = the later rule (OTHER_TOL, the voxels under the other items' LiDAR top excluded).  With no
    other item the two coincide."""
    from eval import s3deasy_fusion as FU
    if len(views) < 2:
        return {"f_old": None, "f": None, "n_views": len(views), "why": "fewer than 2 valid frames"}
    v_old, d_old = FU.hull_x_heightmap(grid, item, views)
    excl = FU.other_items_occ(grid, other_pts)
    v_new, d_new = FU.hull_x_heightmap(grid, item, views, excl=excl, other_tol=FU.OTHER_TOL)
    return {"f_old": float(v_old), "f": float(v_new), "n_views": len(views), "hull_old_ml": d_old["hull_ml"], "hull_ml": d_new["hull_ml"], "extrusion_ml": d_new["extrusion_ml"], "n_excluded_voxels": int(excl.sum()),
            "grid_shape": d_new["grid_shape"]}


def sam_primitives(frames, item, grid, min_meshes: int = MIN_MESHES, min_fuse: int = MIN_FUSE, cache_dir=None) -> dict:
    """S_raw, S_ext and S_fuse of one item from its SAM 3D views (reading points 9 and 10): the per-view baseline rows and the voxelised meshes (`s3deasy_fit.mesh_pass`), the medians and the fusion (`sam_arms`).  An item with
    fewer than `min_meshes` usable meshes has no value (counted: n_meshes, n_voxelised, why)."""
    from eval import s3deasy_fit as FIT
    with FIT.volume_cache(cache_dir):
        per, occs = FIT.mesh_pass(list(frames), item, grid)
    arms = FIT.sam_arms(per, occs, grid, None, min_meshes, min_fuse)
    ok = {k: v for k, v in per.items() if "extent_matched" in v}
    out = {"s_raw": arms["S_raw"]["volume_ml"], "s_ext": arms["S_ext"]["volume_ml"], "s_fuse": arms["S_fuse"]["volume_ml"], "n_views": len(per), "n_meshes": len(ok), "n_voxelised": len(occs),
           "why": arms["S_ext"].get("why") or arms["S_fuse"].get("why")}
    out["per_view_errors"] = {k: v.get("error") or v.get("fuse_error") for k, v in per.items() if v.get("error") or v.get("fuse_error")}
    return out


def fit_core(item, views, other_pts, frames, *, min_meshes: int = MIN_MESHES, min_fuse: int = MIN_FUSE, with_hull: bool = True, with_sam: bool = True, cache_dir=None) -> dict:
    """The primitives of one item against its plane (the same code for the replay of the midterm's inputs and for the session): F_old and F from the hull `views` and, with `with_sam`, S_raw, S_ext and S_fuse from the
    frames (SAM 3D views); the derived arms (S_mid, S_mid_old, T1, E5, E6) are formed by `derive_arms`.  An item with fewer than 50 points has no value (counted)."""
    from eval import s3deasy_fusion as FU
    out = {"n_item_points": int(len(item.P)), "plane_d": float(item.d)}
    if len(item.P) < 50:
        return {**out, "f": None, "f_old": None, "s_raw": None, "s_ext": None, "s_fuse": None, "why": "fewer than 50 item points"}
    grid = FU.Grid(item)
    out["grid_shape"] = [int(x) for x in grid.shape]
    if with_hull:
        out.update(hull_arms(grid, item, views, other_pts))
    if with_sam:
        out.update(sam_primitives(frames, item, grid, min_meshes, min_fuse, cache_dir))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the plan (local)
def make_plan(rows: list[dict], floors: dict | None) -> dict:
    """The cells and the scored items of the masks-first order (`realsession_support.cells_of` on the readout rows): scan, arm, plate, mode, the pipeline ids and names of the scored items, and the plate's measured height (mm) or None.
    No truth volume, no mass and no sheet column is written."""
    from eval import realsession_support as RSUP
    cells = []
    for c in RSUP.cells_of(rows):
        ids = sorted({(int(r["pred_item_id"]), str(r["pred_name"])) for r in c["rows"] if r.get("pred_item_id") is not None})
        cells.append({"scan": c["scan"], "arm": c["arm"], "plate_id": c["plate_id"], "mode": c["mode"], "items": [{"pred_item_id": i, "pred_name": n} for i, n in ids],
                      "measured_mm": None if not floors else floors.get(c["plate_id"])})
    return {"amendment": "A11", "order": ORDER, "k_views": K_VIEWS, "hull_spec": HULL_SPEC, "cells": cells}


FORBIDDEN_PLAN_KEYS = ("vol_truth", "mass", "disp", "kcal", "truth", "food_name", "item_id")        # `item_id` (the sheet's id) is not in the plan: only `pred_item_id`


def plan_is_truth_free(plan: dict) -> bool:
    """True iff no key of the plan (at any depth) names a truth quantity or the sheet's item id."""
    def keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield str(k)
                yield from keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from keys(v)
    return not any(any(f == k or (f != "item_id" and f in k) for f in FORBIDDEN_PLAN_KEYS) for k in keys(plan))


# ------------------------------------------------------------------------------------------------------------------------------ reading the cluster results (local)
def tag_of(shift_mm: float) -> str:
    from eval import realsession_support as RSUP
    return RSUP.shift_tag(shift_mm)


def read_cell(a11: Path, scan: str, arm: str) -> dict | None:
    return TV._read_json(Path(a11) / "cells" / f"{scan}__{arm}" / "cell.json")


def read_run(a11: Path, scan: str, arm: str, shift_mm: float) -> dict | None:
    return TV._read_json(Path(a11) / "cells" / f"{scan}__{arm}" / f"run_s{tag_of(shift_mm)}.json")


def read_fit(a11: Path, kind: str, scan: str, arm: str) -> dict | None:
    return TV._read_json(Path(a11) / kind / f"{scan}__{arm}.json")


def item_of(rec: dict | None, pid) -> dict | None:
    """The item with pipeline id `pid` in a run record, a sil record or a sam record ({"items": {id: ...}} or {"items": [{"id": ...}]})."""
    items = (rec or {}).get("items")
    if isinstance(items, dict):
        return items.get(str(int(pid)))
    for it in items or []:
        if it.get("id") is not None and int(it["id"]) == int(pid):
            return it
    return None


def item_shift(run0_item: dict | None, measured_mm) -> float | None:
    """The shift of the `s` variants of one item (reading point 8): measured - base used (A9's `measured_shift_mm`) for an item whose base is flat or a ring plane and a plate with a measured height, else None."""
    from eval import realsession_support as RSUP
    if run0_item is None or measured_mm is None:
        return None
    b = run0_item.get("base") or {}
    if not b.get("shiftable") or b.get("base_mm") is None:
        return None
    return RSUP.measured_shift_mm(b["base_mm"], measured_mm)


ARM_FIELDS = [f"{k}{suf}_{kind}" for k in ARMS for suf in ("", SUFFIX) for kind in ("ml", "err_pct", "abs_err_pct")]
S_BASE_FIELDS = [f"{k}{SUFFIX}_{kind}" for k in ("e1", "e2", "e3", "e4") for kind in ("ml", "err_pct", "abs_err_pct")]
ROW_EXTRA = ["status_a11", "a11_why", "base_kind", "base_used_mm", "shift_mm", "n_views", "n_meshes", "n_voxelised", "n_hull_views", "n_item_points", "label_ids", "other_ids"]


def _err(v, truth):
    from eval import realsession_score as RS
    return None if v is None or truth is None else RS.pct(v, truth)


def fill_arms(row: dict, arms: dict, suffix: str) -> None:
    """Write `<arm>{suffix}_ml`, its signed error against the row's truth (the table step is the only place the truth is read) and the absolute error."""
    for k, v in arms.items():
        row[f"{k}{suffix}_ml"] = v
        e = _err(v, row["vol_truth_ml"]) if row.get("valid_volume") else None
        row[f"{k}{suffix}_err_pct"] = e
        row[f"{k}{suffix}_abs_err_pct"] = None if e is None else abs(e)


def build_rows(rows: list[dict], a11: Path, floors: dict | None) -> tuple[list[dict], list[dict]]:
    """The masks-first readout rows with the arms of A11 added (every arm column present, None where the arm has no value) and the identity gate of every cell (reading point 2).  A row of a cell whose gate fails or whose
    records are missing keeps status_a11 saying why and no arm.  -> (rows, cells)."""
    from eval import realsession_support as RSUP
    out, cells = [], []
    gate: dict = {}
    for c in RSUP.cells_of(rows):
        run0 = read_run(a11, c["scan"], c["arm"], 0.0)
        ident = RSUP.cell_identity(c, run0 if run0 and "error" not in run0 else None) if run0 is not None else {"ok": False, "max_rel": None, "why": "no run record (the cluster stage has not produced it)"}
        gate[(c["scan"], c["arm"])] = ident
        cells.append({"scan_folder": c["scan"], "arm": c["arm"], "plate_id": c["plate_id"], "mode": c["mode"], "items": len(c["rows"]), "identity_ok": ident["ok"], "max_rel_diff": ident["max_rel"], "why": ident["why"]})
    for r in rows:
        r = dict(r)
        for f in ARM_FIELDS + S_BASE_FIELDS + ROW_EXTRA:
            r.setdefault(f, None)
        out.append(r)
        if not (r["order"] == ORDER and r["scan_valid"] and r["valid_volume"] and r["status"] == "ok" and r["identity_ok"]):
            continue
        arm = TV.ARM_OF_MODE.get(r["mode"], "FROZEN1")
        scan, pid = r["scan_folder"], r["pred_item_id"]
        ident = gate[(scan, arm)]
        if not ident["ok"]:
            r["status_a11"], r["a11_why"] = "identity gate failed", str(ident["why"])
            continue
        run0, cell = read_run(a11, scan, arm, 0.0), read_cell(a11, scan, arm) or {}
        sil, sam = read_fit(a11, "sil", scan, arm), read_fit(a11, "sam", scan, arm)
        it0 = item_of(run0, pid)
        r["label_ids"] = json.dumps((it0 or {}).get("label_ids")) if it0 else None
        r["other_ids"] = json.dumps((it0 or {}).get("other_ids")) if it0 else None
        b = (it0 or {}).get("base") or {}
        r["base_kind"], r["base_used_mm"] = b.get("kind"), b.get("base_mm")
        if it0 is None or it0.get("plane") is None:
            r["status_a11"], r["a11_why"] = "no item plane", "the item went through no carve call in the run (no plane)"
            continue
        sh = item_shift(it0, (floors or {}).get(r["plate_id"]) if floors else None)
        r["shift_mm"] = sh
        views = (cell.get("views") or {}).get(str(int(pid))) or {}
        r["n_views"] = views.get("n_picked")
        r["status_a11"], reasons = "ok", []
        for suffix, shift in (("", 0.0), (SUFFIX, sh)):
            if shift is None:
                continue
            run_s = run0 if shift == 0.0 else read_run(a11, scan, arm, shift)
            it_s = item_of(run_s, pid)
            if it_s is None or (run_s or {}).get("error"):
                reasons.append(f"run at shift {shift:+.3f} missing or failed" if suffix else "run missing")
                continue
            key = f"s{tag_of(shift)}"
            fs = (item_of(sil, pid) or {}).get(key) or {}
            ss = (item_of(sam, pid) or {}).get(key) or {}
            e1 = r["plane_ml"] if suffix == "" else TV._num(it_s.get("volume_plane_ml"))
            arms = derive_arms(e1, it_s.get("f7"), fs.get("f"), fs.get("f_old"), ss.get("s_fuse"), ss.get("s_ext"))
            fill_arms(r, arms, suffix)
            if suffix == "":
                r["n_meshes"], r["n_voxelised"], r["n_hull_views"], r["n_item_points"] = ss.get("n_meshes"), ss.get("n_voxelised"), fs.get("n_views"), fs.get("n_item_points")
                for name, rec in (("sil", fs), ("sam", ss)):
                    if not rec:
                        reasons.append(f"no {name} record")
                if ss and (ss.get("n_meshes") or 0) < MIN_MESHES:
                    reasons.append(f"fewer than {MIN_MESHES} usable meshes ({ss.get('n_meshes')})")
            else:
                fill_arms(r, TV.arm_volumes(it_s.get("volume_ml"), it_s.get("volume_plane_ml")), SUFFIX)       # E1s to E4s of the shifted run (the A8 functions)
        r["a11_why"] = "; ".join(reasons) or None
    return out, cells


# ------------------------------------------------------------------------------------------------------------------------------ statistics: the A8 functions, more arms and three references
def _col(k: str, suffix: str = "") -> str:
    """The signed-error column of an arm: the A8 columns (`err_stock_pct`, `err_e1_pct` .. `err_e4_pct`) at the base used, `<arm><suffix>_err_pct` otherwise."""
    return BASE_COLS[k] if (k in BASE_COLS and suffix == "") else f"{k}{suffix}_err_pct"


def _arm_cols(arms, suffix: str = ""):
    return [(k, LABELS.get(k, k), _col(k, suffix)) for k in arms]


def summarize_a11(rows: list[dict], arms: tuple | list, boot: int, seed: int, suffix: str = "", restrict_common: bool = False, only_rows=None) -> dict:
    """The A8 statistics for the arms of A11 (reading point 11): per (scan mode) cell and arm the number of items and plates, the mean signed error and the median absolute error of the item errors (mean over the item's used
    scans) with the plate-clustered percentile intervals (`realsession_score.cluster_bootstrap`, B and seed of the readout), and the paired difference of the absolute item errors (arm minus reference, `paired_abs_diff`) to the
    registered primary arm (`stock`), to E1 and to E3.  `suffix` "_s" reads the `s` arms (references: stock, E1s, E3s).  `restrict_common` keeps, per cell, only the items that have a value of every arm (the same set for every
    arm).  `only_rows` (a set of (scan_folder, item_id)) keeps those rows only.  Only the masks-first order exists."""
    import numpy as np
    from eval import realsession_score as RS
    out: dict = {"suffix": suffix, "arms": list(arms), "cells": {}}
    refcols = {"stock": "err_stock_pct", "e1": _col("e1", suffix), "e3": _col("e3", suffix)}
    for mode in ("guided", "free"):
        used = [r for r in TV._usable(rows, ORDER, mode) if r.get("status_a11") == "ok"]          # a row of a failed cell, or without an item plane, is left out of every A11 table (listed in a11_rows.csv)
        if only_rows is not None:
            used = [r for r in used if (r["scan_folder"], r["item_id"]) in only_rows]
        e = {k: TV._item_means(used, col) for k, _, col in _arm_cols(arms, suffix)}
        ref = {k: TV._item_means(used, c) for k, c in refcols.items()}
        if restrict_common and arms:
            keys = set.intersection(*[set(v) for v in e.values()])
            e = {k: {i: x for i, x in v.items() if i in keys} for k, v in e.items()}
            ref = {k: {i: x for i, x in v.items() if i in keys} for k, v in ref.items()}
        cell: dict = {"n_rows_used": len(used), "gaps": {k: sum(1 for r in used if r.get(col) is None) for k, _, col in _arm_cols(arms, suffix)}, "arms": {}}
        for k, label, _ in _arm_cols(arms, suffix):
            vals, clusters = list(e[k].values()), [i[0] for i in e[k]]
            c = {"label": label, "n_items": len(vals), "n_plates": len(set(clusters)), "signed_mean": None, "abs_median": None, "paired_abs_diff_vs": {}}
            if vals:
                c["signed_mean"] = RS.cluster_bootstrap(vals, clusters, np.mean, boot, seed)
                c["abs_median"] = RS.cluster_bootstrap([abs(v) for v in vals], clusters, np.median, boot, seed)
                for rk, _ in REFS:
                    if not (rk == "e1" and k == "e1") and not (rk == "e3" and k == "e3"):
                        c["paired_abs_diff_vs"][rk] = TV.paired_abs_diff(e[k], ref[rk], boot, seed)
            cell["arms"][k] = c
        out["cells"][f"{ORDER}/{mode}"] = cell
    return out


def _fmt_arm_row(k: str, c: dict, suffix: str) -> str:
    cells = [(LABELS.get(k, k) if not suffix else label_s(k)).replace("|", "/"), str(c["n_items"]), str(c["n_plates"]), TV._fmt(c["signed_mean"]), TV._fmt_abs(c["abs_median"])]
    cells += [TV._fmt(c["paired_abs_diff_vs"].get(rk)) for rk, _ in REFS]
    return "| " + " | ".join(cells) + " |"


def markdown(rows: list[dict], cells: list[dict], summ: dict, label: str, reference: str, floors, missing_plates) -> str:
    """A11.md: the tables of the amendment (descriptive, no claim, no ranking)."""
    ref_words = TV.REFERENCE_WORDING[reference]
    out = [f"# A11: silhouette arms and SAM 3D arms ({label})", "",
           f"Descriptive read-outs of amendment A11 of `docs/REAL_SESSION_PREREG.md`: no claim, no verdict, no ranking.  Reference volume: {ref_words}.  Masks-first order only (no read-out is made for the automatic order).  Error = (V - reference) / reference in %, "
           "item error = mean over the item's used scans, plates are the clusters, intervals are the registered plate bootstrap (A8).  Paired difference = mean of |arm error| - |reference error| over the items that have both (negative: the arm is closer).", ""]
    ok_cells = [c for c in cells if c["identity_ok"]]
    out += [f"Identity gate (A9's, E1, E2 and the envelope volume of the run at shift 0 against the readout row): {len(ok_cells)} of {len(cells)} cells pass; a failing cell is listed and left out.", ""]
    for c in cells:
        if not c["identity_ok"]:
            out.append(f"* cell {c['scan_folder']} ({c['arm']}): FAILED, {c['why']}")
    scored = TV._usable(rows, ORDER)
    out += ["", f"Scored rows: {len(scored)}; rows with status_a11 ok: {sum(1 for r in scored if r.get('status_a11') == 'ok')}; rows with fewer than {MIN_MESHES} usable meshes or another counted reason: "
            f"{sum(1 for r in scored if r.get('a11_why'))} (listed in `a11_rows.csv`, column a11_why, and `a11_meshes.csv`).", ""]
    head = ["| arm | items | plates | mean signed error % [95 % CI] | median abs error % [95 % CI] | paired vs registered primary | paired vs E1 | paired vs E3 |", "|---|---|---|---|---|---|---|---|"]
    for title, key in (("All items that have the arm's value (cell read: guided scans)", "all"), ("The same arms on the items that have a value of every arm of the cell", "common")):
        for mode in ("guided", "free"):
            cell = summ[key]["cells"].get(f"{ORDER}/{mode}")
            if not cell:
                continue
            tag = "cell that is read" if mode == "guided" else "descriptive"
            out += [f"## {title}: {mode} scans ({tag}), masks-first", "", f"Rows used: {cell['n_rows_used']}.  Gaps (used rows without a value): " + ", ".join(f"{k} {v}" for k, v in cell["gaps"].items() if v) + ("" if any(cell["gaps"].values()) else "none"), ""]
            out += head + [_fmt_arm_row(k, c, "") for k, c in cell["arms"].items()] + [""]
    if floors is not None:
        out += ["## Measured support (suffix s: the base at the measured plate-floor height, A9)", "",
                "Only items with a flat or ring-plane base on a plate with a line in `plate_floor.csv`; references are the registered primary arm (unchanged), E1s and E3s." + (" Plates without a line: " + ", ".join(missing_plates) if missing_plates else ""), ""]
        for mode in ("guided", "free"):
            cell = summ["measured"]["cells"].get(f"{ORDER}/{mode}")
            base = summ["measured_base"]["cells"].get(f"{ORDER}/{mode}")
            if not cell or not cell["n_rows_used"]:
                continue
            out += [f"### {mode} scans, items with an `s` value: the arms at the base the pipeline used, then with the base at the measured height", ""] + head
            out += [_fmt_arm_row(k, c, "") for k, c in base["arms"].items()] + [_fmt_arm_row(k, c, SUFFIX) for k, c in cell["arms"].items()] + [""]
    return "\n".join(out) + "\n"


def meshes_table(rows: list[dict], a11: Path) -> list[dict]:
    """One line per scored (scan, item): views picked, tier, candidates, usable meshes, voxelised meshes and the reason an item has no S value (counted, never dropped silently)."""
    out, seen = [], set()
    for r in TV._usable(rows, ORDER):
        key = (r["scan_folder"], r["pred_item_id"])
        if key in seen:
            continue
        seen.add(key)
        arm = TV.ARM_OF_MODE.get(r["mode"], "FROZEN1")
        v = ((read_cell(a11, r["scan_folder"], arm) or {}).get("views") or {}).get(str(int(r["pred_item_id"]))) or {}
        out.append({"scan_folder": r["scan_folder"], "arm": arm, "plate_id": r["plate_id"], "pred_item_id": r["pred_item_id"], "pred_name": r["pred_name"], "n_candidates": v.get("n_candidates"), "tier": v.get("tier"), "n_picked": v.get("n_picked"),
                    "n_meshes": r.get("n_meshes"), "n_voxelised": r.get("n_voxelised"), "n_hull_views": r.get("n_hull_views"), "n_item_points": r.get("n_item_points"), "why": r.get("a11_why") or ("" if r.get("status_a11") == "ok" else r.get("status_a11"))})
    return out


def summarize_all(rows: list[dict], boot: int, seed: int, floors) -> dict:
    """Every statistic block of A11.md: all items, common items, and (with a plate floor) the `s` arms on the items that have them next to the same arms at the base used."""
    summ = {"all": summarize_a11(rows, ARMS, boot, seed), "common": summarize_a11(rows, ARMS, boot, seed, restrict_common=True)}
    if floors is not None:
        meas = {(r["scan_folder"], r["item_id"]) for r in TV._usable(rows, ORDER) if r.get("shift_mm") is not None and r.get(f"e1{SUFFIX}_ml") is not None}
        summ["measured"] = summarize_a11(rows, ARMS, boot, seed, suffix=SUFFIX, only_rows=meas)
        summ["measured_base"] = summarize_a11(rows, ARMS, boot, seed, only_rows=meas)
    return summ


def write_tables(rows: list[dict], a11: Path, out: Path, floors, missing: list, label: str, reference: str, boot: int | None = None, seed: int | None = None) -> dict:
    """The `table` stage: a11_rows.csv, a11_cells.csv (the gate), a11_meshes.csv, a11.json, A11.md under `out`."""
    from eval import realsession_score as RS
    boot = RS.BOOT_B if boot is None else boot
    seed = RS.BOOT_SEED if seed is None else seed
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows2, cells = build_rows(rows, a11, floors)
    summ = summarize_all(rows2, boot, seed, floors)
    meshes = meshes_table(rows2, a11)
    base_fields = [f for f in TV.ROW_FIELDS if f in (rows2[0] if rows2 else {})]
    fields = base_fields + [f for f in S_BASE_FIELDS + ARM_FIELDS + ROW_EXTRA if f not in base_fields]
    for name, flds, data in (("a11_rows.csv", fields, [r for r in rows2 if r["order"] == ORDER]), ("a11_cells.csv", ["scan_folder", "arm", "plate_id", "mode", "items", "identity_ok", "max_rel_diff", "why"], cells),
                             ("a11_meshes.csv", ["scan_folder", "arm", "plate_id", "pred_item_id", "pred_name", "n_candidates", "tier", "n_picked", "n_meshes", "n_voxelised", "n_hull_views", "n_item_points", "why"], meshes)):
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=flds, extrasaction="ignore")
            w.writeheader()
            w.writerows(data)
    (out / "a11.json").write_text(json.dumps({"label": label, "reference": reference, "boot": boot, "seed": seed, "plate_floor": floors, "plates_without_line": missing, "cells": cells, "summary": summ}, indent=1, default=float))
    (out / "A11.md").write_text(markdown(rows2, cells, summ, label, reference, floors, missing))
    return {"rows": rows2, "cells": cells, "summary": summ, "meshes": meshes}


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--fetch", type=Path, required=True)
    p.add_argument("--items", type=Path, required=True)
    p.add_argument("--scans", type=Path, required=True)
    p.add_argument("--plates", type=Path)
    p.add_argument("--scans-root", type=Path, required=True)
    p.add_argument("--plate-floor", type=Path)
    p.add_argument("--out", type=Path, required=True)


def main(argv=None) -> int:
    from eval import realsession_support as RSUP
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    _common(sub.add_parser("plan"))
    t = sub.add_parser("table")
    _common(t)
    t.add_argument("--a11", type=Path, help="the folder with the fetched cluster results (cells/, sil/, sam/); default OUT/fetch_a11")
    t.add_argument("--boot", type=int)
    t.add_argument("--label", default="session")
    t.add_argument("--reference", choices=sorted(TV.REFERENCE_WORDING), default="displacement")
    a = ap.parse_args(argv)
    session, rows = RSUP._session_rows(a)
    try:
        floors, missing, _ = RSUP._plate_floor(a, session)
    except RSUP.PlateFloorError as e:
        raise SystemExit(f"FATAL: plate_floor.csv is not usable; nothing was made:\n{e}") from None
    if a.cmd == "plan":
        plan = make_plan(rows, floors)
        assert plan_is_truth_free(plan)
        (a.out / "plan").mkdir(parents=True, exist_ok=True)
        (a.out / "plan" / "cells.json").write_text(json.dumps(plan, indent=1))
        print(f"A11 plan: {len(plan['cells'])} cells, {sum(len(c['items']) for c in plan['cells'])} scored items; {a.out / 'plan' / 'cells.json'}")
        return 0
    a11 = a.a11 or (a.out / "fetch_a11")
    res = write_tables(rows, a11, a.out, floors, missing, a.label, a.reference, a.boot)
    ok = sum(1 for r in res["rows"] if r.get("status_a11") == "ok")
    print(f"A11: {len([r for r in res['rows'] if r['order'] == ORDER])} masks-first rows, {ok} with status ok; tables in {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
