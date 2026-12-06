"""realsession_support: amendment A9 of docs/REAL_SESSION_PREREG.md (track MAIN/realsession A9): the support under the food.  New file: nothing sealed, nothing of the session-day chain and nothing under
foodscan/ is edited.  Descriptive, no claim, no band; computed AFTER the session from the fetched folder, the stored scans and the saved masks of the chain's automatic run.

    python -m eval.realsession_support masks-list --fetch DIR --items I --scans S [--plates P] --scans-root D
    python -m eval.realsession_support run   --fetch DIR --items I --scans S [--plates P] --scans-root D --masks-root DIR --out DIR [--plate-floor FILE] [--workers N] [--shard i --nshards n] [--poses arkit] [--retry-errors]
    python -m eval.realsession_support table --fetch DIR --items I --scans S [--plates P] --scans-root D --out DIR [--plate-floor FILE] [--boot B] [--reference density|displacement] [--label L]

For every scored row of the masks-first order of the three-volume readout (`realsession_threevol.readout_rows`, `_usable`; the item identity of the registered matcher under the A6 guard):
(a) the base height the pipeline used under the item (mm above the fused table plane), (b) a flag when it is the dish-surface fit's floor `DISH_MIN_M`, (c) the volume change per millimetre of base
height of E1 (plane closing) and E2 (the forced carve) from runs with the base shifted by -1 and +1 mm, (d) the distance of the item from the orbit centre (the proxy for the plate centre).  When
`plate_floor.csv` (plate_id,mm) is in the session folder: (e) the support error = base used - measured, (f) E1 to E4 recomputed with the base at the measured height (E1s to E4s: the runs at the shift
measured - used, the arms by `realsession_threevol.arm_volumes`, the tables, intervals and Q_E label by `summarize_a8` / `a8_markdown` / `qe_outcome` on the substituted rows), (g) Q_E for E1s against E2s.

A run is one re-run of the masks-first cell under `realsession_threevol.forced_carve()` (the stage rs_tv's own setting and captures) and `covgap_support.base_shift(s)`; the run at s = 0 must reproduce the readout
row (identity gate, rel 1e-3 / abs 1e-3 mL) before any other run of the cell is made.  The automatic order is not computed (its cell starts from the SAM 3 dumps that exist only on the cluster).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):                # one BLAS thread per process, as covgap_support: set before numpy is first imported
    os.environ.setdefault(_v, "1")

import argparse
import contextlib
import csv
import json
import math
import re
import shutil
import statistics
import sys
import time
import traceback
from pathlib import Path

from eval import realsession_threevol as TV

ORDER = "masks-first"                                              # the registered primary order (A3); the only order A9 computes (reading point 1)
PLATE_FLOOR_FILE = "plate_floor.csv"
PLATE_FLOOR_MAX_MM = 100.0                                         # reading point 7: 0 <= mm <= 100
PM_MM = 1.0                                                        # the +-1 mm of the slope (A9 item 2 (c))
MIN_TOL_MM = 1e-6                                                  # reading point 4
FLAT_MIN_MM = 1.0                                                  # the pipeline's own rule: a dish lift above 1 mm (dzs > 0.001 m) builds the item's flat base plane
IDENTITY_REL_TOL = IDENTITY_ABS_TOL = 1e-3                         # A9.1 item 3: math.isclose(rel_tol=1e-3, abs_tol=1e-3 mL)
SHIFT_DECIMALS = 3                                                 # a measured-support shift is rounded to 0.001 mm (reading point 8)
KINDS = ("flat", "ring plane", "fused plane", "curved surface")    # reading point 3 and A9.1 item 1
SHIFTABLE = ("flat", "ring plane")
ARMS_S = ("e1", "e2", "e3", "e4")


# ------------------------------------------------------------------------------------------------------------------------------ small pure functions (the ones the tests pin)
def floor_mm() -> float:
    """The fit's minimum in mm: 1e3 * foodscan.dish_surface.DISH_MIN_M (imported, not typed)."""
    from foodscan.dish_surface import DISH_MIN_M
    return 1e3 * DISH_MIN_M


def at_minimum(base_mm, tol_mm: float = MIN_TOL_MM) -> bool:
    """(b) The flag: the base height used equals the fit's floor (within 1e-6 mm).  No base (None) is not at the minimum."""
    b = TV._num(base_mm)
    return b is not None and abs(b - floor_mm()) <= tol_mm


def base_height(support_local: dict | None, curved: bool = False) -> dict:
    """(a) The base the pipeline used under one item, from the item's `support_local` of the run at s = 0: kind "flat" (a dish lift `dish_dz_mm` above 1 mm: base = that lift), "ring plane" (`dz_mm` > 0 of the
    item-local ring estimate, A9.1 item 1), "fused plane" (neither: the pipeline closes against the fused table plane, base 0.0) or "curved surface" (a bowl surface: no flat base, base None).  Only flat and
    ring-plane bases are reached by `base_shift` (`shiftable`)."""
    sl = support_local or {}
    dz, ring = TV._num(sl.get("dish_dz_mm")), TV._num(sl.get("dz_mm"))
    if dz is not None and dz > FLAT_MIN_MM:
        kind, base = ("curved surface", None) if curved else ("flat", dz)
    elif ring is not None and ring > 0.0:
        kind, base = "ring plane", ring
    else:
        kind, base = "fused plane", 0.0
    return {"kind": kind, "base_mm": base, "shiftable": kind in SHIFTABLE, "dish_dz_mm": dz, "ring_dz_mm": ring}


def base_note(kind: str, ring_status, dish_surface: dict | None) -> str | None:
    """Why an item has the base it has, where the kind alone does not say: a fused plane (base 0.0 mm) after a ring estimate that fell back or a dish fit that fell back, a ring plane (no dish surface was fitted)."""
    ds = dish_surface or {}
    fit = None if ds.get("status") in (None, "ok") else str(ds["status"])
    if kind == "fused plane":
        return (f"ring estimate: {ring_status}" if ring_status not in (None, "ok") else None) or (f"dish fit: {fit}" if fit else None) or "the dish lift under the item is at most 1 mm"
    if kind == "ring plane":
        return "item-local ring estimate" + (f" (no dish surface fitted: {fit})" if fit else "")
    return None


def slope_per_mm(v_minus, v_plus, h_mm: float = PM_MM):
    """(c) (V(+h) - V(-h)) / (2 h): mL per millimetre of base height RAISED, from the runs at -h and +h mm.  Negative where raising the base lowers the volume.  None if either volume is missing."""
    a, b = TV._num(v_minus), TV._num(v_plus)
    return None if a is None or b is None else (b - a) / (2.0 * h_mm)


def pct_of(x, ref):
    x, ref = TV._num(x), TV._num(ref)
    return None if x is None or not ref else 100.0 * x / ref


def support_error_mm(base_used_mm, measured_mm):
    """(e) base height used minus measured height (mm); positive = the pipeline's base lies above the measured surface."""
    a, b = TV._num(base_used_mm), TV._num(measured_mm)
    return None if a is None or b is None else a - b


def measured_shift_mm(base_used_mm, measured_mm):
    """(f) the shift that puts the base at the measured height: measured - base used (= minus the support error), rounded to 0.001 mm (never -0.0)."""
    e = support_error_mm(base_used_mm, measured_mm)
    return None if e is None else round(-e, SHIFT_DECIMALS) + 0.0


def horizontal_distance_mm(centroid, centre, normal):
    """(d) Length in mm of the part of (centroid - centre) that is orthogonal to the plane normal (world coordinates in metres)."""
    import numpy as np
    if centroid is None or centre is None or normal is None:
        return None
    v = np.asarray(centroid, float) - np.asarray(centre, float)
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    return 1e3 * float(np.linalg.norm(v - (v @ n) * n))


def shift_tag(shift_mm: float) -> str:
    """File-name form of a shift: +0.000, -1.000, -5.894 (never -0.000)."""
    return f"{round(float(shift_mm), SHIFT_DECIMALS) + 0.0:+.3f}"


# ------------------------------------------------------------------------------------------------------------------------------ plate_floor.csv
class PlateFloorError(ValueError):
    """A clear message about plate_floor.csv (the file, the line, the text); never a silent default."""


_NUM_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")


def read_plate_floor(path, plates) -> tuple[dict, list]:
    """Parse `plate_floor.csv` (header `plate_id,mm`, one line per plate; blank lines and `#` lines ignored; reading point 7 of amendment A9) against the plate ids of the session (`plates`).
    Returns ({plate_id: mm}, [plates of the session without a line]).  Raises PlateFloorError (every problem named with its line) for a missing file, a missing or different header, a wrong number of
    fields, a non-numeric or non-finite value, a value outside 0..100, a duplicate plate id and a plate id that is not a plate of the session; a plate without a line is NOT an error."""
    path = Path(path)
    if not path.is_file():
        raise PlateFloorError(f"{path}: file not found (the owner's optional measurement of amendment A9: a header line `plate_id,mm` and one line per plate)")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise PlateFloorError(f"{path}: not UTF-8 text ({e})") from None
    known = list(dict.fromkeys(str(p) for p in plates))
    by_lower: dict[str, list] = {}
    for k in known:
        by_lower.setdefault(k.lower(), []).append(k)
    header, floors, seen, problems = False, {}, {}, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fields = [f.strip() for f in line.split(",")]
        if not header:
            if fields != ["plate_id", "mm"]:                                                       # exactly: a header that differs (also by case) is an error, as a plate id that differs by case is
                raise PlateFloorError(f"{path}:{n}: the first line must be the header `plate_id,mm` (exactly: the case is not corrected), got `{line}`")
            header = True
            continue
        if len(fields) != 2:
            problems.append(f"{path}:{n}: expected two fields `plate_id,mm`, got {len(fields)} in `{line}` (write the decimal with a point)")
            continue
        pid, val = fields
        bad = False
        if not pid:
            problems.append(f"{path}:{n}: the plate id is empty in `{line}`")
            bad = True
        elif pid not in known:
            hint = f" (probably {by_lower[pid.lower()][0]}: the case must match)" if pid.lower() in by_lower else ""
            problems.append(f"{path}:{n}: `{pid}` is not a plate of the session{hint}; the plates are {', '.join(known)}")
            bad = True
        mm = None
        if not _NUM_RE.match(val):
            problems.append(f"{path}:{n}: the value `{val}` of plate `{pid}` is not a number of millimetres (digits and a decimal point only, no unit)")
            bad = True
        else:
            mm = float(val) + 0.0                                                                    # + 0.0: a written `-0` is 0.0, not -0.0
            if not math.isfinite(mm) or mm < 0 or mm > PLATE_FLOOR_MAX_MM:
                problems.append(f"{path}:{n}: the value {val} mm of plate `{pid}` is outside 0 to {PLATE_FLOOR_MAX_MM:g} mm")
                bad = True
        if pid in seen and not bad:
            problems.append(f"{path}:{n}: plate `{pid}` appears twice (lines {seen[pid]} and {n})")
            bad = True
        if not bad:
            floors[pid] = mm
            seen[pid] = n
    if not header:
        raise PlateFloorError(f"{path}: no header line `plate_id,mm` (the file is empty)")
    if problems:
        raise PlateFloorError("\n".join(problems))
    return floors, [p for p in known if p not in floors]


def find_plate_floor(path, plates):
    """None when the file does not exist (the output then says so and (e) to (g) are not produced), else `read_plate_floor`."""
    return read_plate_floor(path, plates) if path is not None and Path(path).is_file() else None


def require_open3d() -> None:
    """`run` re-runs the pipeline, which needs open3d (the fusion): stop before the first run instead of writing an error record for every run of a python that lacks it."""
    try:
        import open3d  # noqa: F401
    except ImportError:
        raise SystemExit("FATAL: `run` needs a python with open3d (e.g. /home/nate/venvs/foodseg-cls/bin/python: `export PATH=/home/nate/venvs/foodseg-cls/bin:$PATH`); this python has none: nothing was run") from None


# ------------------------------------------------------------------------------------------------------------------------------ the identity gate
def identity_check(row: dict, run_item: dict | None) -> dict:
    """The run at s = 0 against the readout row of the same item: E1 (`plane_ml`), E2 (`carve_ml`) and the envelope volume within rel 1e-3 / abs 1e-3 mL (A9.1 item 3).  -> {"ok", "max_rel", "why"}."""
    if run_item is None:
        return {"ok": False, "max_rel": None, "why": "the item id is not in the re-run"}
    pairs = (("E1 plane closing", row.get("plane_ml"), run_item.get("volume_plane_ml")), ("E2 forced carve", row.get("carve_ml"), run_item.get("volume_ml")),
             ("envelope", row.get("envelope_ml"), run_item.get("volume_envelope_ml")))
    worst, why = 0.0, []
    for name, a, b in pairs:
        a, b = TV._num(a), TV._num(b)
        if a is None or b is None:
            why.append(f"{name}: a value is missing (row {a}, re-run {b})")
            continue
        worst = max(worst, abs(a - b) / max(abs(a), abs(b), 1e-12))
        if not math.isclose(a, b, rel_tol=IDENTITY_REL_TOL, abs_tol=IDENTITY_ABS_TOL):
            why.append(f"{name}: row {a:.6g} mL, re-run {b:.6g} mL")
    return {"ok": not why, "max_rel": worst, "why": "; ".join(why) or None}


# ------------------------------------------------------------------------------------------------------------------------------ the captures and the run
@contextlib.contextmanager
def capture_support():
    """Around one run: the orbit centre (`run_meal.look_at` of the scan that `run_meal.view_policy` receives, i.e. after pose correction and refinement) and, added to every item dict that
    `item_volume_result` returns, the centroid of the item's points and the base plane's normal.  Pure additions; restored on exit.  Enter it AFTER `forced_carve()` so that it wraps the captures of rs_tv."""
    import numpy as np
    import foodscan.run_meal as RM
    rec: dict = {"orbit_centre": None}
    saved_vp, saved_ivr = RM.view_policy, RM.item_volume_result

    def vp(scan, *a, **k):
        try:
            rec["orbit_centre"] = [float(x) for x in RM.look_at(scan)]
        except Exception as e:                                                              # noqa: BLE001
            rec["orbit_centre_error"] = repr(e)
        return saved_vp(scan, *a, **k)

    def ivr(volume_envelope_ml, item_pts, ref, name, kind=None, carved_ml=None):
        out = saved_ivr(volume_envelope_ml, item_pts, ref, name, kind, carved_ml)
        try:
            out["centroid_xyz"] = [float(x) for x in np.asarray(item_pts, float).mean(0)]
            nrm = getattr(ref, "normal", None)
            out["plane_normal"] = None if nrm is None else [float(x) for x in np.asarray(nrm, float)]
        except Exception:                                                                    # noqa: BLE001
            out["centroid_xyz"] = out["plane_normal"] = None
        return out

    RM.view_policy, RM.item_volume_result = vp, ivr
    try:
        yield rec
    finally:
        RM.view_policy, RM.item_volume_result = saved_vp, saved_ivr


def run_record(raw: dict, cap: dict, calls: int, scan: str, arm: str, shift_mm: float, seconds: float) -> dict:
    """The JSON record of one run: per item the recorded base (`dish_dz_mm`, `ring_dz_mm`), E2 (`volume_ml`), E1 (`volume_plane_ml`), the envelope and the captures; the cell's dish-surface info, the orbit
    centre and the guard (the planes built through `base_shift` must equal the number of items whose base is shiftable)."""
    ds = (raw.get("support") or {}).get("dish_surface") or {}
    curved = bool(ds.get("curved"))
    items = []
    for it in raw.get("items") or []:
        sl = it.get("support_local") or {}
        items.append({"id": it.get("id"), "name": it.get("name"), "dish_dz_mm": sl.get("dish_dz_mm"), "ring_dz_mm": sl.get("dz_mm"), "ring_status": sl.get("status"),
                      **{k: it.get(k) for k in ("volume_ml", "volume_plane_ml", "volume_envelope_ml", "footprint_cm2", "height_mm", "height_med_mm", "n_points", "centroid_xyz", "plane_normal")}})
    n_shiftable = sum(1 for it in items if base_height({"dish_dz_mm": it["dish_dz_mm"], "dz_mm": it["ring_dz_mm"]}, curved)["shiftable"])
    return {"scan": scan, "arm": arm, "order": ORDER, "shift_mm": float(shift_mm), "seconds": round(seconds, 1),
            "dish_surface": {k: ds.get(k) for k in ("mode", "status", "h_med_mm", "deg", "n_band", "curved")}, "orbit_centre": cap.get("orbit_centre"),
            "guard": {"calls": calls, "shiftable_items": n_shiftable, "n_items": len(items), "ok": calls == n_shiftable}, "items": items}


def find_set(root: Path, arm: str, scan: str) -> str | None:
    """The set name of a cell in the fetched automatic root (`root/runs/<arm>/<set>/<scan>.json`)."""
    for f in sorted((Path(root) / "runs" / arm).glob(f"*/{scan}.json")):
        return f.parent.name
    return None


def _stage_root(root: Path, masks_root: Path, arm: str, sset: str, scan: str, stage: Path) -> Path:
    """A one-cell automatic root for `famm_run.load_auto`: the result file copied, the saved masks of `masks_root` linked."""
    src_json = Path(root) / "runs" / arm / sset / f"{scan}.json"
    src_masks = Path(masks_root) / "runs" / arm / sset / f"{scan}.masks"
    if not src_json.is_file():
        raise RuntimeError(f"the automatic run's result file is absent: {src_json}")
    if not src_masks.is_dir():
        raise RuntimeError(f"the saved masks of the automatic run are not at {src_masks} (fetch them: `masks-list`, then one tar stream)")
    d = stage / "runs" / arm / sset
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src_json, d / f"{scan}.json")
    (d / f"{scan}.masks").symlink_to(src_masks.resolve())
    return stage


def rerun_masks_first_shifted(scan: str, arm: str, sset: str, scans_root: Path, root: Path, masks_root: Path, poses: str, work_root: Path, shift_mm: float) -> dict:
    """One run (reading point 2): the masks-first cell of (scan, arm) re-run under the forced carve with the base shifted by `shift_mm`; the saved masks and prompt names of the automatic run are given first
    (`famm_run.run_main_masks`, as the stage rs_tv).  Returns the run record; raises on a missing input or a failed guard."""
    from eval import famm_run as FAMM
    from eval.covgap_support import base_shift
    sd = Path(scans_root) / scan
    work = Path(work_root) / f"{scan}__{arm}__s{shift_tag(shift_mm)}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    t0 = time.time()
    try:
        stage = _stage_root(root, masks_root, arm, sset, scan, work / "stage")
        auto, msrc, why = FAMM.load_auto(stage, arm, sset, sd)
        if why is not None:
            raise RuntimeError(why)
        with TV.forced_carve(), capture_support() as cap, base_shift(shift_mm) as bs:
            _, raw = FAMM.run_main_masks(sd, work / "scan", work / "out", poses, msrc, auto.get("prompt_names"))
        calls = bs["calls"]
    finally:
        shutil.rmtree(work, ignore_errors=True)
    rec = run_record(raw, cap, calls, scan, arm, shift_mm, time.time() - t0)
    if not rec["guard"]["ok"]:
        raise RuntimeError(f"base-shift guard failed (the shift was not applied once to each item whose base is shiftable): {rec['guard']}")
    return rec


def run_path(out: Path, scan: str, arm: str, shift_mm: float) -> Path:
    return Path(out) / "runs" / f"{scan}__{arm}" / f"s{shift_tag(shift_mm)}.json"


def load_run(out: Path, scan: str, arm: str, shift_mm: float) -> dict | None:
    return TV._read_json(run_path(out, scan, arm, shift_mm))


def item_of(run: dict | None, item_id) -> dict | None:
    for it in (run or {}).get("items") or []:
        if it.get("id") is not None and item_id is not None and int(it["id"]) == int(item_id):
            return it
    return None


# ------------------------------------------------------------------------------------------------------------------------------ cells and the run stage
def scored_rows(rows: list[dict]) -> list[dict]:
    """The rows A9 covers: the masks-first rows that enter the A8 summaries (valid scan, valid truth, status ok, identity check ok)."""
    return TV._usable(rows, ORDER)


def cells_of(rows: list[dict]) -> list[dict]:
    """One cell per (scan, arm) holding scored rows: {"scan", "arm", "plate_id", "mode", "rows": [...]}."""
    cells: dict = {}
    for r in scored_rows(rows):
        arm = TV.ARM_OF_MODE.get(r["mode"], "FROZEN1")
        c = cells.setdefault((r["scan_folder"], arm), {"scan": r["scan_folder"], "arm": arm, "plate_id": r["plate_id"], "mode": r["mode"], "rows": []})
        c["rows"].append(r)
    return list(cells.values())


def cell_identity(cell: dict, run0: dict | None) -> dict:
    """The identity gate of one cell: every scored row against the run at s = 0."""
    if run0 is None or "error" in run0:
        return {"ok": False, "max_rel": None, "why": "no run at shift 0" if run0 is None else "run at shift 0 failed: " + str(run0.get("error"))[:160]}
    res = [identity_check(r, item_of(run0, r.get("pred_item_id"))) for r in cell["rows"]]
    rels = [x["max_rel"] for x in res if x["max_rel"] is not None]
    return {"ok": all(x["ok"] for x in res), "max_rel": max(rels) if rels else None, "why": "; ".join(x["why"] for x in res if x["why"]) or None}


def plan_shifts(cell: dict, run0: dict, floors: dict | None) -> list[float]:
    """The shifts a cell needs after the run at 0: -1 and +1 (when some scored item has a shiftable base) and, for the plates that have a line in plate_floor.csv, the distinct measured-support shifts
    (measured - base used, one per scored item with a shiftable base)."""
    curved = bool((run0.get("dish_surface") or {}).get("curved"))
    out: list[float] = []
    measured = (floors or {}).get(cell["plate_id"])
    for r in cell["rows"]:
        it = item_of(run0, r.get("pred_item_id"))
        b = base_height({"dish_dz_mm": it.get("dish_dz_mm"), "dz_mm": it.get("ring_dz_mm")}, curved) if it else None
        if b is None or not b["shiftable"]:
            continue
        out += [-PM_MM, PM_MM]
        if measured is not None:
            out.append(measured_shift_mm(b["base_mm"], measured))
    return sorted(set(out))


def ensure_run(out: Path, cell: dict, shift_mm: float, rerun, retry_errors: bool = False) -> dict:
    """The run record at `shift_mm`: read when its file exists (an error record is kept unless retry_errors), else made by `rerun(cell, shift_mm)` and written; an exception becomes an error record."""
    f = run_path(out, cell["scan"], cell["arm"], shift_mm)
    old = TV._read_json(f)
    if old is not None and not (retry_errors and "error" in old):
        return old
    try:
        rec = rerun(cell, shift_mm)
    except Exception as e:                                                                  # noqa: BLE001
        rec = {"scan": cell["scan"], "arm": cell["arm"], "shift_mm": float(shift_mm), "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    TV._atomic_json(f, rec)
    return rec


def process_cell(out: Path, cell: dict, floors: dict | None, rerun, retry_errors: bool = False, log=print) -> dict:
    """Run one cell: s = 0 first (identity gate; a failing cell stops here, nothing is repaired), then the other shifts.  -> {"scan", "arm", "identity", "runs": n, "errors": n}."""
    run0 = ensure_run(out, cell, 0.0, rerun, retry_errors)
    ident = cell_identity(cell, run0)
    n, errors = 1, int("error" in run0)
    log(f"a9 {cell['scan']} {cell['arm']} shift +0.000 {'ERROR ' + str(run0['error'])[:100] if 'error' in run0 else 'ok'} identity {'ok' if ident['ok'] else 'FAILED: ' + str(ident['why'])[:120]}")
    if ident["ok"]:
        for s in plan_shifts(cell, run0, floors):
            if s == 0.0:
                continue
            rec = ensure_run(out, cell, s, rerun, retry_errors)
            n, errors = n + 1, errors + int("error" in rec)
            log(f"a9 {cell['scan']} {cell['arm']} shift {shift_tag(s)} {'ERROR ' + str(rec['error'])[:100] if 'error' in rec else 'ok'}")
    return {"scan": cell["scan"], "arm": cell["arm"], "identity": ident, "runs": n, "errors": errors}


def _cell_job(args) -> dict:
    """Process-pool entry (top level, picklable): one cell with the real runner."""
    cell, floors, out, scans_root, root, masks_root, poses, work, retry = args
    sset = find_set(Path(root), cell["arm"], cell["scan"]) or "real"
    rerun = lambda c, s: rerun_masks_first_shifted(c["scan"], c["arm"], sset, Path(scans_root), Path(root), Path(masks_root), poses, Path(work), s)      # noqa: E731
    return process_cell(Path(out), cell, floors, rerun, retry, log=lambda m: print(m, flush=True))


# ------------------------------------------------------------------------------------------------------------------------------ the table stage
def _fmt(x, nd=2, sign=False):
    return "n/a" if x is None else (f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}")


def assemble(rows: list[dict], out: Path, floors: dict | None) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    """Per scored row: the read-outs (a) to (g) from the run files of `out`.  Returns (items, rows_used, rows_measured, cells): the per-row dicts (`status_a9` says why a read-out is missing), the readout rows of
    the items that have a measured-support run (unchanged: the base the pipeline used) and the same rows with plane_ml, carve_ml, E1 to E4 and their errors replaced by the measured-support runs (E1s to E4s)."""
    from eval import realsession_score as RS
    items, used, meas, cell_rows = [], [], [], []
    for cell in cells_of(rows):
        run0 = load_run(out, cell["scan"], cell["arm"], 0.0)
        ident = cell_identity(cell, run0)
        cell_rows.append({"scan_folder": cell["scan"], "arm": cell["arm"], "plate_id": cell["plate_id"], "mode": cell["mode"], "items": len(cell["rows"]), "identity_ok": ident["ok"], "max_rel_diff": ident["max_rel"], "why": ident["why"]})
        curved = bool(((run0 or {}).get("dish_surface") or {}).get("curved"))
        floor_active = None if not run0 else (None if (run0.get("dish_surface") or {}).get("h_med_mm") is None else run0["dish_surface"]["h_med_mm"] >= floor_mm())
        for r in cell["rows"]:
            rec = {"order": ORDER, "scan_folder": r["scan_folder"], "plate_id": r["plate_id"], "mode": r["mode"], "item_id": r["item_id"], "food_name": r["food_name"], "pred_item_id": r["pred_item_id"], "pred_name": r["pred_name"],
                   "vol_truth_ml": r["vol_truth_ml"], "e1_ml": r["plane_ml"], "e2_ml": r["carve_ml"], "e3_ml": r["e3_ml"], "e4_ml": r["e4_ml"], "err_e1_pct": r["err_e1_pct"], "err_e2_pct": r["err_e2_pct"],
                   "err_e3_pct": r["err_e3_pct"], "err_e4_pct": r["err_e4_pct"], "status_a9": "ok", "base_kind": None, "base_note": None, "base_used_mm": None, "at_min": None,
                   "floor_active": floor_active, "band_median_mm": None if not run0 else (run0.get("dish_surface") or {}).get("h_med_mm"), "dist_orbit_mm": None, "identity_max_rel": ident["max_rel"],
                   "slope_e1_ml_per_mm": None, "slope_e2_ml_per_mm": None, "slope_e1_pct_truth_per_mm": None, "slope_e2_pct_truth_per_mm": None, "slope_e1_pct_own_per_mm": None, "slope_e2_pct_own_per_mm": None,
                   "slope_status": None, "measured_mm": None, "support_error_mm": None, "shift_mm": None, "measured_status": None,
                   **{f"{k}s_ml": None for k in ARMS_S}, **{f"err_{k}s_pct": None for k in ARMS_S}}
            items.append(rec)
            if run0 is None or "error" in run0:
                rec["status_a9"] = "A9 run at shift 0 missing" if run0 is None else "A9 run at shift 0 failed: " + str(run0["error"])[:100]
                continue
            if not ident["ok"]:
                rec["status_a9"] = "A9 identity check failed: " + str(ident["why"])[:140]
                continue
            it0 = item_of(run0, r["pred_item_id"])
            b = base_height({"dish_dz_mm": it0.get("dish_dz_mm"), "dz_mm": it0.get("ring_dz_mm")}, curved)
            rec.update(base_kind=b["kind"], base_note=base_note(b["kind"], it0.get("ring_status"), run0.get("dish_surface")), base_used_mm=b["base_mm"], at_min=at_minimum(b["base_mm"]), dist_orbit_mm=horizontal_distance_mm(it0.get("centroid_xyz"), run0.get("orbit_centre"), it0.get("plane_normal")))
            if not b["shiftable"]:
                why = "the base shift does not reach this item (base kind: " + b["kind"] + ")"
                rec["slope_status"] = rec["measured_status"] = "not computed: " + why
                continue
            rm, rp = load_run(out, cell["scan"], cell["arm"], -PM_MM), load_run(out, cell["scan"], cell["arm"], PM_MM)
            im, ip = item_of(rm, r["pred_item_id"]) if rm and "error" not in rm else None, item_of(rp, r["pred_item_id"]) if rp and "error" not in rp else None
            if im is None or ip is None:
                rec["slope_status"] = "not computed: run at -1 mm or +1 mm missing, failed or without the item"
            else:
                s1, s2 = slope_per_mm(im.get("volume_plane_ml"), ip.get("volume_plane_ml")), slope_per_mm(im.get("volume_ml"), ip.get("volume_ml"))
                rec.update(slope_e1_ml_per_mm=s1, slope_e2_ml_per_mm=s2, slope_e1_pct_truth_per_mm=pct_of(s1, r["vol_truth_ml"]), slope_e2_pct_truth_per_mm=pct_of(s2, r["vol_truth_ml"]),
                           slope_e1_pct_own_per_mm=pct_of(s1, r["plane_ml"]), slope_e2_pct_own_per_mm=pct_of(s2, r["carve_ml"]), slope_status="ok")
            measured = (floors or {}).get(r["plate_id"])
            if floors is None:
                rec["measured_status"] = "not computed: no plate_floor.csv"
                continue
            if measured is None:
                rec["measured_status"] = "not computed: no line for plate " + str(r["plate_id"]) + " in plate_floor.csv"
                continue
            s = measured_shift_mm(b["base_mm"], measured)
            rec.update(measured_mm=measured, support_error_mm=support_error_mm(b["base_mm"], measured), shift_mm=s)
            rs = load_run(out, cell["scan"], cell["arm"], s)
            its = item_of(rs, r["pred_item_id"]) if rs and "error" not in rs else None
            if its is None:
                rec["measured_status"] = f"not computed: run at shift {shift_tag(s)} missing, failed or without the item"
                continue
            arms = TV.arm_volumes(its.get("volume_ml"), its.get("volume_plane_ml"))
            if any(arms[k] is None for k in ARMS_S):
                rec["measured_status"] = "not computed: a forced-carve or plane-closing volume of the run is missing or not finite"
                continue
            rec.update({f"{k}s_ml": arms[k] for k in ARMS_S}, measured_status="ok")
            rec.update({f"err_{k}s_pct": RS.pct(arms[k], r["vol_truth_ml"]) for k in ARMS_S})
            used.append(dict(r))
            sub = dict(r)
            sub.update(plane_ml=arms["e1"], carve_ml=arms["e2"], **{f"{k}_ml": arms[k] for k in ARMS_S})
            for k in ARMS_S:
                sub[f"err_{k}_pct"] = RS.pct(arms[k], r["vol_truth_ml"])
                sub[f"abs_err_{k}_pct"] = None if sub[f"err_{k}_pct"] is None else abs(sub[f"err_{k}_pct"])
            sub["err_plane_pct"], sub["err_carve_pct"] = sub["err_e1_pct"], sub["err_e2_pct"]
            meas.append(sub)
    return items, used, meas, cell_rows


def _mean_ci(vals: list[float], clusters: list[str], boot: int, seed: int) -> dict:
    import numpy as np
    from eval import realsession_score as RS
    return RS.cluster_bootstrap(vals, clusters, np.mean, boot, seed)


def expectation(items: list[dict], a8_meas: dict, boot: int, seed: int) -> dict:
    """The expectation of A9 item 4 as numbers (reading point 10), per scan mode: (i) mean signed error of E1s and (ii) of E2s over the measured-support items (the A8 cell of the substituted rows) and whether
    the point estimates are within +-5 % and above 0; (iii) the mean signed error of E1 at the base the pipeline used over the items with flag (b) set, next to the others, and whether the first is below 0."""
    out: dict = {}
    for mode in ("guided", "free"):
        cell = a8_meas["cells"][f"{ORDER}/{mode}"]["arms"]
        e1, e2 = cell["e1"]["signed_mean"], cell["e2"]["signed_mean"]
        e = {"n_items_measured": cell["e1"]["n_items"], "e1s_mean": e1, "e2s_mean": e2,
             "e1s_within_5pct": None if not e1 or e1.get("est") is None else abs(e1["est"]) <= 5.0, "e2s_above_0": None if not e2 or e2.get("est") is None else e2["est"] > 0.0}
        for name, sel in (("at_min", lambda x: x["at_min"] is True), ("not_at_min", lambda x: x["at_min"] is False)):
            rows_m = [x for x in items if x["mode"] == mode and x["status_a9"] == "ok" and x["err_e1_pct"] is not None and sel(x)]
            per_item: dict = {}
            for x in rows_m:
                per_item.setdefault((x["plate_id"], x["item_id"]), []).append(x["err_e1_pct"])
            import numpy as np
            vals = [float(np.mean(v)) for v in per_item.values()]
            e[f"e1_{name}"] = _mean_ci(vals, [k[0] for k in per_item], boot, seed) if vals else {"n": 0, "n_clusters": 0, "est": None, "lo": None, "hi": None}
        m = e["e1_at_min"]
        e["e1_at_min_below_0"] = None if m.get("est") is None else m["est"] < 0.0
        out[mode] = e
    return out


def summarize(rows: list[dict], items: list[dict], used: list[dict], meas: list[dict], boot: int, seed: int) -> dict:
    """The A8 functions on the two row sets (the same items at the base used, and with the measured support) plus the expectation numbers."""
    a8_used, a8_meas = TV.summarize_a8(used, boot, seed), TV.summarize_a8(meas, boot, seed)
    return {"a8_used_base": a8_used, "a8_measured_support": a8_meas, "expectation": expectation(items, a8_meas, boot, seed)}


ITEM_FIELDS = ["order", "scan_folder", "plate_id", "mode", "item_id", "food_name", "pred_item_id", "pred_name", "vol_truth_ml", "status_a9", "base_kind", "base_note", "base_used_mm", "at_min", "floor_active", "band_median_mm",
               "dist_orbit_mm", "identity_max_rel", "e1_ml", "e2_ml", "e3_ml", "e4_ml", "err_e1_pct", "err_e2_pct", "err_e3_pct", "err_e4_pct", "slope_e1_ml_per_mm", "slope_e2_ml_per_mm", "slope_e1_pct_truth_per_mm", "slope_e2_pct_truth_per_mm",
               "slope_e1_pct_own_per_mm", "slope_e2_pct_own_per_mm", "slope_status", "measured_mm", "support_error_mm", "shift_mm", "measured_status", *(f"{k}s_ml" for k in ARMS_S), *(f"err_{k}s_pct" for k in ARMS_S)]


def _expectation_lines(summ: dict, with_floor: bool) -> list[str]:
    """Reading point 10: (iii) needs no measurement and is printed in every SUPPORT.md; (i) and (ii) (E1s and E2s) only with `plate_floor.csv`."""
    yn = lambda v: "n/a" if v is None else ("yes" if v else "no")                              # noqa: E731
    L = ["## The expectation of A9 item 4 as numbers (descriptive, no verdict)", ""]
    if with_floor:
        L += ["| scans | measured-support items | (i) mean signed error of E1s, % [95 % CI] | within +-5 % (point estimate) | (ii) mean signed error of E2s, % [95 % CI] | above 0 (point estimate) | "
              "(iii) E1 at the base used, items AT the floor: n, mean % [95 % CI] | below 0 | E1 at the base used, other items: n, mean % [95 % CI] |", "|---|---|---|---|---|---|---|---|---|"]
    else:
        L += ["(i) and (ii), the mean signed errors of E1s and of E2s with the measured support, are not produced: no `plate_floor.csv`. (iii) needs no measurement:", "",
              "| scans | (iii) E1 at the base used, items AT the floor: n, mean % [95 % CI] | below 0 (point estimate) | E1 at the base used, other items: n, mean % [95 % CI] |", "|---|---|---|---|"]
    for mode in ("guided", "free"):
        e = summ["expectation"][mode]
        tag = f"{mode}{' (read-out)' if mode == 'guided' else ' (descriptive)'}"
        iii = f"{e['e1_at_min']['n']}, {TV._fmt(e['e1_at_min'])} | {yn(e['e1_at_min_below_0'])} | {e['e1_not_at_min']['n']}, {TV._fmt(e['e1_not_at_min'])}"
        if with_floor:
            L.append(f"| {tag} | {e['n_items_measured']} | {TV._fmt(e['e1s_mean'])} | {yn(e['e1s_within_5pct'])} | {TV._fmt(e['e2s_mean'])} | {yn(e['e2s_above_0'])} | {iii} |")
        else:
            L.append(f"| {tag} | {iii} |")
    return L + [""]


def markdown(items: list[dict], cells: list[dict], summ: dict, floors, missing_plates: list, label: str, reference: str, a8_note: list[str]) -> str:
    """SUPPORT.md: the read-outs (a) to (d) per item, the slopes, the cells, and with plate_floor.csv (e) to (g) with the A8 tables of the substituted rows and the expectation as numbers."""
    L = [f"# Amendment A9, the support under the food: {label}", ""]
    if reference == "density":
        L += ["**REHEARSAL: the reference volumes are density-derived** (weighed mass over handbook density), **not water-displacement volumes**.", ""]
    L += ["`docs/REAL_SESSION_PREREG.md` A9 and A9.1 (the planner's text and the worker's reading): **descriptive; no claim, no band, no verdict; nothing here rescues or vetoes a registered claim.** Masks-first order only "
          "(the registered primary order): the automatic order is not computed (its cell starts from SAM 3 dumps that exist only on the cluster). Every number is a re-run of the stage's own cell on the saved masks of the "
          "automatic run with the base plane shifted (`eval.covgap_support.base_shift`); a cell enters only if its run at shift 0 reproduces the readout rows (identity gate, rel 1e-3). "
          "(a) base height = the median height of the fitted dish surface under the item above the fused table plane (mm); (b) flag = the base equals the fit's floor `DISH_MIN_M` = 5 mm (a constant of the model, not a "
          "height measured under the food); (c) slope = (V(+1) - V(-1)) / 2 in mL per mm of base height RAISED (negative: a higher base gives a smaller volume); (d) **distance from the orbit centre, the proxy for "
          "the plate centre** (the camera's mean aim, no plate outline is fitted; it is as good as the aim, a few cm).", ""]
    ok = [x for x in items if x["status_a9"] == "ok"]
    L += [f"## (a) to (d) per scored item ({len(items)} rows, {len(ok)} computed)", "",
          "| scan | plate | mode | item | pipeline item | kind of base | (a) base used, mm | (b) at the fit's floor | band median, mm | floor active | (d) distance from the orbit centre (proxy for the plate centre), mm | slope E1, mL/mm | slope E2, mL/mm | slope E1, % of truth/mm | slope E2, % of truth/mm | note |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in items:
        if x["status_a9"] != "ok":
            L.append(f"| {x['scan_folder']} | {x['plate_id']} | {x['mode']} | {x['item_id']} {x['food_name']} | {x['pred_name']} |  |  |  |  |  |  |  |  |  |  | not computed: {x['status_a9']} |")
            continue
        yn = lambda v: "n/a" if v is None else ("yes" if v else "no")                        # noqa: E731
        L.append(f"| {x['scan_folder']} | {x['plate_id']} | {x['mode']} | {x['item_id']} {x['food_name']} | {x['pred_name']} | {x['base_kind']} | {_fmt(x['base_used_mm'])} | {yn(x['at_min'])} | {_fmt(x['band_median_mm'])} | "
                 f"{yn(x['floor_active'])} | {_fmt(x['dist_orbit_mm'], 0)} | {_fmt(x['slope_e1_ml_per_mm'], 2, True)} | {_fmt(x['slope_e2_ml_per_mm'], 2, True)} | "
                 f"{_fmt(x['slope_e1_pct_truth_per_mm'], 2, True)} | {_fmt(x['slope_e2_pct_truth_per_mm'], 2, True)} | {'; '.join(s for s in (x['base_note'], None if x['slope_status'] in (None, 'ok') else x['slope_status']) if s)} |")
    sl = [x for x in ok if x["slope_status"] == "ok"]
    if sl:
        for key, nm in (("slope_e1_pct_truth_per_mm", "E1 plane closing"), ("slope_e2_pct_truth_per_mm", "E2 forced carve")):
            v = sorted(x[key] for x in sl)
            L += ["", f"One millimetre of base height changes {nm} by {_fmt(v[0], 2, True)} to {_fmt(v[-1], 2, True)} % of the reference volume (median {_fmt(statistics.median(v), 2, True)}, {len(v)} items)."]
    L += ["", f"Items at the fit's floor (b): {sum(1 for x in ok if x['at_min'])} of {len(ok)}.", "", "## Cells (identity gate: the run at shift 0 against the readout rows)", "",
          "| scan | arm | plate | mode | scored items | identity | largest relative difference | note |", "|---|---|---|---|---|---|---|---|"]
    for c in cells:
        L.append(f"| {c['scan_folder']} | {c['arm']} | {c['plate_id']} | {c['mode']} | {c['items']} | {'ok' if c['identity_ok'] else 'FAILED'} | {'n/a' if c['max_rel_diff'] is None else format(c['max_rel_diff'], '.2e')} | {c['why'] or ''} |")
    L.append("")
    if floors is None:
        L += ["## (e) to (g)", "", "**No `plate_floor.csv`: (e) to (g) are not produced; (a) to (d) are printed alone.**", ""]
    else:
        L += ["## (e) the support error, (f) E1s to E4s, (g) Q_E for E1s against E2s (with `plate_floor.csv`)", "",
              "Measured height of each plate (mm): " + (", ".join(f"{p} {v:g}" for p, v in sorted(floors.items())) or "none") + (f". **No line for: {', '.join(missing_plates)}** (their items get no (e) to (g))." if missing_plates else "."), "",
              "| scan | plate | item | pipeline item | base used, mm | measured, mm | (e) support error, mm | shift, mm | E1 | E1s | E2 | E2s | E3s | E4s | status |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for x in items:
            if x["status_a9"] != "ok" or (x["measured_mm"] is None and x["measured_status"] is None):
                continue
            L.append(f"| {x['scan_folder']} | {x['plate_id']} | {x['item_id']} {x['food_name']} | {x['pred_name']} | {_fmt(x['base_used_mm'])} | {_fmt(x['measured_mm'])} | {_fmt(x['support_error_mm'], 2, True)} | {_fmt(x['shift_mm'], 3, True)} | "
                     f"{_fmt(x['e1_ml'], 1)} ({_fmt(x['err_e1_pct'], 1, True)} %) | {_fmt(x['e1s_ml'], 1)} ({_fmt(x['err_e1s_pct'], 1, True)} %) | {_fmt(x['e2_ml'], 1)} ({_fmt(x['err_e2_pct'], 1, True)} %) | {_fmt(x['e2s_ml'], 1)} ({_fmt(x['err_e2s_pct'], 1, True)} %) | "
                     f"{_fmt(x['e3s_ml'], 1)} ({_fmt(x['err_e3s_pct'], 1, True)} %) | {_fmt(x['e4s_ml'], 1)} ({_fmt(x['err_e4s_pct'], 1, True)} %) | {x['measured_status']} |")
        L += ["", "Volumes in mL with the signed error against the reference in brackets; E1 and E2 are the readout's (the base the pipeline used), E1s to E4s the runs with the base at the measured height.", ""]
        L += ["### The A8 tables on the measured-support items, with the measured support (E1s to E4s: the A8 functions applied to the substituted rows, their labels with an s)", ""] + a8_note[0] + [
              "### The same items at the base the pipeline used (E1 to E4 of A8)", ""] + a8_note[1]
    L += _expectation_lines(summ, floors is not None)
    return "\n".join(L) + "\n"


_E_TOKEN = re.compile(r"\bE([1-4])\b")


def _a8_blocks(a8: dict, measured: bool = False) -> list[str]:
    """`a8_markdown` for the masks-first order only (the automatic order has no A9 rows): the lines of its block, header lines of A8 dropped.  `measured`: the block is the one of the substituted rows, so its
    arm labels read E1s to E4s (the A8 function labels them E1 to E4); the numbers are the function's."""
    lines = TV.a8_markdown(a8, ORDER)
    out, keep = [], False
    for ln in lines:
        if ln.startswith("### A8, "):
            keep = ln.startswith(f"### A8, {ORDER} order")
            if keep:
                out.append(ln.replace("### A8, ", "#### A8 tables, ", 1))
            continue
        if ln.startswith("## Amendment A8") or ln.startswith("Per-item values"):
            keep = False
            continue
        if keep:
            out.append(_E_TOKEN.sub(r"E\1s", ln) if measured else ln)
    return out


CELL_FIELDS = ["scan_folder", "arm", "plate_id", "mode", "items", "identity_ok", "max_rel_diff", "why"]


def write_tables(rows: list[dict], out: Path, floors: dict | None, missing_plates: list, label: str, reference: str, boot: int | None = None, seed: int | None = None) -> dict:
    """The `table` stage: support_items.csv, identity.csv, support.json, SUPPORT.md and (with plate_floor.csv) a9_measured_arms_items.csv / a9_measured_arms_scans.csv under `out`."""
    from eval import realsession_score as RS
    boot = RS.BOOT_B if boot is None else boot
    seed = RS.BOOT_SEED if seed is None else seed
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    items, used, meas, cells = assemble(rows, out, floors)
    summ = summarize(rows, items, used, meas, boot, seed)
    for name, fields, data in (("support_items.csv", ITEM_FIELDS, items), ("identity.csv", CELL_FIELDS, cells)):
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(data)
    if floors is not None:
        for name, fields, key in (("a9_measured_arms_items.csv", TV.A8_ITEM_FIELDS, "items"), ("a9_measured_arms_scans.csv", TV.A8_SCAN_FIELDS, "scans")):
            with (out / name).open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                w.writeheader()
                w.writerows([r for r in summ["a8_measured_support"][key] if r.get("order") == ORDER])
    (out / "support.json").write_text(json.dumps({"label": label, "reference": reference, "plate_floor": floors, "plates_without_line": missing_plates, "cells": cells, "summary": summ, "items": items}, indent=1, default=float))
    blocks = [_a8_blocks(summ["a8_measured_support"], measured=True), _a8_blocks(summ["a8_used_base"])] if floors is not None else [[], []]
    (out / "SUPPORT.md").write_text(markdown(items, cells, summ, floors, missing_plates, label, reference, blocks))
    return {"items": items, "cells": cells, "summary": summ}


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def _session_rows(a):
    from eval import realsession_sheet as sheet
    session = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    return session, TV.readout_rows(session, a.fetch)


def _plate_floor(a, session):
    """(floors or None, plates without a line, path): the file next to the items sheet unless --plate-floor is given (then it must exist)."""
    plates = sorted({s["plate_id"] for s in session["scans"]})
    path = a.plate_floor if a.plate_floor else Path(a.items).parent / PLATE_FLOOR_FILE
    if a.plate_floor and not Path(a.plate_floor).is_file():
        raise SystemExit(f"FATAL: {a.plate_floor}: file not found (--plate-floor was given)")
    res = find_plate_floor(path, plates)
    if res is None:
        print(f"no {path}: (e) to (g) are not produced; (a) to (d) only")
        return None, [], path
    return res[0], res[1], path


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--fetch", type=Path, required=True)
    p.add_argument("--items", type=Path, required=True)
    p.add_argument("--scans", type=Path, required=True)
    p.add_argument("--plates", type=Path)
    p.add_argument("--scans-root", type=Path, required=True)
    p.add_argument("--plate-floor", type=Path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("masks-list")
    _common(m)
    r = sub.add_parser("run")
    _common(r)
    r.add_argument("--masks-root", type=Path, required=True, help="the folder that holds runs/<arm>/<set>/<scan>.masks (the saved masks of the automatic run)")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    r.add_argument("--poses", default="arkit")
    r.add_argument("--work", type=Path, default=Path("/tmp/realsession_support_work"))
    r.add_argument("--retry-errors", action="store_true")
    t = sub.add_parser("table")
    _common(t)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--boot", type=int)
    t.add_argument("--label", default="session")
    t.add_argument("--reference", choices=sorted(TV.REFERENCE_WORDING), default="displacement")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        require_open3d()
    session, rows = _session_rows(a)
    if a.cmd == "masks-list":
        for c in cells_of(rows):
            sset = find_set(a.fetch / "root", c["arm"], c["scan"])
            if sset is None:
                print(f"WARNING: no automatic result file for {c['scan']} ({c['arm']}) under {a.fetch / 'root'}: no masks listed", file=sys.stderr)
                continue
            print(f"root/runs/{c['arm']}/{sset}/{c['scan']}.masks")
        return 0
    try:
        floors, missing, _ = _plate_floor(a, session)
    except PlateFloorError as e:                                                            # a clear stop (the file, the line, the text), before anything is run or written
        raise SystemExit(f"FATAL: plate_floor.csv is not usable; nothing was run or written:\n{e}") from None
    if floors is not None and missing:
        print("no line in plate_floor.csv for plate(s): " + ", ".join(missing) + " (their items get no (e) to (g))")
    if a.cmd == "table":
        res = write_tables(rows, a.out, floors, missing, a.label, a.reference, a.boot)
        print(f"A9: {len(res['items'])} scored rows, {sum(1 for x in res['items'] if x['status_a9'] == 'ok')} computed; tables in {a.out}")
        return 0
    cells = cells_of(rows)[a.shard::a.nshards]
    print(f"{len(cells)} cells of {len(cells_of(rows))} in this shard, {a.workers} worker(s)", flush=True)
    jobs = [(c, floors, str(a.out), str(a.scans_root), str(a.fetch / "root"), str(a.masks_root), a.poses, str(a.work), a.retry_errors) for c in cells]
    if a.workers <= 1:
        res = [_cell_job(j) for j in jobs]
    else:
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context("spawn")) as ex:
            res = list(ex.map(_cell_job, jobs))
    bad = [x for x in res if not x["identity"]["ok"] or x["errors"]]
    print(f"A9 run: {len(res)} cells, {sum(x['runs'] for x in res)} runs, {len(bad)} cell(s) with a failed identity gate or an error run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
