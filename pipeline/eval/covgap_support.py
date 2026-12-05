"""covgap_support: amendment A1 of the coverage-gap track (docs/COV_GAP.md section A, A1 and the worker's reading A1.w): how the volume estimators react to the height of the base
the item is closed against, on the two weighed real scans (scan A = plate, scan B = paper towel).

    python -m eval.covgap_support run   [--stage gate|grid|exact|all] [--workers N] [--retry-errors] [--scans-root DIR] [--masks-from DIR] [--out DIR] [--work DIR]
    python -m eval.covgap_support gate  [--out DIR]     identity gate (A1.w4 (4)): shift 0 reproduces results/corrfit_real/real_cells.csv (1e-6 mL), stage 1's gap-0 run files (1e-9 mL) and the committed base heights
    python -m eval.covgap_support table [--out DIR]     support_shift.csv, support_shift.md, verdict.json, provenance.json (A1.w4 (5) to (9))
    python -m eval.covgap_support list

The base is shifted at run time, without touching foodscan/: `base_shift(shift_mm)` replaces the module attribute `foodscan.run_meal.Plane` (the name `run_meal.run` calls to build the item's flat base
`iplane = Plane(plane.normal, plane.d - dzs)`, the dish-surface plane of A1.w1) by a function that returns `Plane(normal, d - shift_mm / 1000)`, and restores it in a `finally`.  Sign: `shift_mm` is the change of the
base height above the fused plane, NEGATIVE = BASE LOWERED (the planner's convention); the planner's d = -shift is a positive number of millimetres lowered.  Everything that uses `iplane` moves with it (the point
re-selection, the envelope `mesh_prism_volume`, the footprint and underside term, the carve floor); the gate, the fit and the mesh do not.  A run is an error unless the wrapper was called exactly once per item
whose recorded `dish_dz_mm` exceeds 1 mm (those are the items that take the flat dish plane) and both foods are present.

Cells: both scans, all frames (the call of `eval.covgap_real.run_cell` at gap 0: the stored masks, `run_meal.run(work, masks_dir, nutrition=False, poses='arkit', merge='name', volume=auto|carve)`, learned correction off,
the captures of `eval.szp_run.captures`), both modes, at the shifts of `GRID` (the planner's -8 to +2 mm plus the extension points -9 and -10 mm); then the towel scan once more at the interpolated shift of each food.
Output OUT/runs/<scan>__s<+x.xxx>_<auto|carve>.json (existing files are skipped: resumable).  `run --stage grid|exact` refuses to start unless results/covgap/gates/identity_support.json says PASS.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import contextlib
import csv
import json
import re
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval import covgap_real as CR
from eval import covgap_subset as CS

SCAN_A, SCAN_B = CR.SCAN_A, CR.SCAN_B
KIND = {SCAN_A[:15]: "plate", SCAN_B[:15]: "towel"}
FOODS = ("kiwi", "sweet potato")
MODES = ("auto", "carve")
GRID_PLANNER = tuple(range(-8, 3))                    # the planner's grid of A1 item 4 (a): -8 to +2 mm in 1 mm steps
GRID_EXTENSION = (-10, -9)                            # A1.w4 (2): added so that d up to 9 mm is bracketed
GRID = GRID_EXTENSION + GRID_PLANNER
OUT_DIR = Path("results/covgap/support")
GATE_FILE = Path("results/covgap/gates/identity_support.json")
REALCHECK_RUNS = Path(__file__).resolve().parents[2] / "results/realcheck/tables_runs.csv"
TOL_COMMITTED_ML = 1e-6                               # A1.w4 (4) (a): as gate (a) of stage 1
TOL_STAGE1_ML = 1e-9                                  # A1.w4 (4) (b)
TOL_LIFT_MM = 0.005                                   # the committed base heights are given to 0.01 mm
D_RANGE_MM = (1.0, 9.0)                               # A1 item 3
D_DIFF_MM = 3.0
SLAB_TOL = 0.15                                       # A1.w6: slope of the envelope within 15 % of footprint x 0.1 mL per cm2 and mm
EST = ("envelope", "underside", "plane", "carve", "stock", "bl075")
EST_LABEL = {"envelope": "plane-closing envelope", "underside": "underside term", "plane": "plane closing", "carve": "forced carve", "stock": "shipped gate", "bl075": "BL w=0.75"}


# ------------------------------------------------------------------------------------------------------------------------------ the override
@contextlib.contextmanager
def base_shift(shift_mm: float, module=None):
    """Shift the item-local base plane of `foodscan.run_meal` by `shift_mm` millimetres (negative = lowered) while the context is open.

    Replaces `module.Plane` (default `foodscan.run_meal`) by a function returning `Plane(normal, d - shift_mm / 1000)`; yields a dict whose `calls` counts the planes built through it; restores `Plane` on exit,
    also after an exception.  `shift_mm = 0` passes `d - 0.0`, which is `d` exactly."""
    if module is None:
        import foodscan.run_meal as module
    saved = module.Plane
    s = float(shift_mm) / 1000.0
    rec = {"shift_mm": float(shift_mm), "calls": 0}

    def shifted(normal, d):
        rec["calls"] += 1
        return saved(normal, d - s)

    module.Plane = shifted
    try:
        yield rec
    finally:
        module.Plane = saved


def tag(shift_mm: float) -> str:
    """File-name form of a shift: +0.000, -8.000, -5.742 (never -0.000)."""
    return f"{round(float(shift_mm), 3) + 0.0:+.3f}"


def run_path(out: Path, scan: str, shift_mm: float, mode: str) -> Path:
    return Path(out) / "runs" / f"{scan}__s{tag(shift_mm)}_{mode}.json"


_RUN_RE = re.compile(r"^(?P<scan>.+)__s(?P<shift>[+-]\d+\.\d{3})_(?P<mode>auto|carve)\.json$")


# ------------------------------------------------------------------------------------------------------------------------------ one run
def run_cell(scan: Path, masks_from: Path, shift_mm: float, mode: str, work_root: Path) -> dict:
    """One (scan, shift, mode) run: the full-frame call of `eval.covgap_real.run_cell` with the base shifted by `shift_mm`."""
    from eval import realcheck_run as RR
    from eval import szp_run as SZ
    from eval.corrfit_dual_real import ITEM_KEYS
    from foodscan.run_meal import run
    rows = CS.read_rows(scan / "frames.jsonl")
    rec = CS.subset(rows, 0, 0, CS.STEP_DEG["real"])                                   # gap 0: every frame
    work = Path(work_root) / f"{scan.name}__s{tag(shift_mm)}_{mode}"
    msrc = masks_from / scan.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(scan, msrc, work, rec["kept"])
    t0 = time.time()
    try:
        with SZ.captures(), base_shift(shift_mm) as bs:
            r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    c = ((r.get("support") or {}).get("carve")) or {}
    items = [{"name": it["name"], **{k: it.get(k) for k in ITEM_KEYS + SZ.CAPTURE_KEYS}, "dish_dz_mm": (it.get("support_local") or {}).get("dish_dz_mm")} for it in r.get("items", [])]
    expected = sum(1 for it in items if (it["dish_dz_mm"] or 0.0) > 1.0)
    guard = {"calls": bs["calls"], "items_with_flat_base": expected, "n_items": len(items), "foods": sorted(it["name"] for it in items)}
    guard["ok"] = bs["calls"] == expected and len(items) == len(FOODS) and guard["foods"] == sorted(FOODS)
    if not guard["ok"]:
        raise RuntimeError(f"base-shift guard failed (the shift was not applied exactly once to each of the two foods): {guard}")
    return {"scan": scan.name, "shift_mm": float(shift_mm), "mode": mode, "n_frames": len(idx), "frames_first_last": [idx[0], idx[-1]], "seconds": round(time.time() - t0, 1),
            "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "reported_gap_deg": CS.parse_reported_gap(c.get("why")), "guard": guard, "dish_surface": (r.get("support") or {}).get("dish_surface"), "items": items,
            "pipeline_version": r.get("pipeline_version")}


def _job(args) -> str:
    """Process-pool entry (top level, picklable): run one (scan, shift, mode) and write its JSON."""
    scan_name, shift_mm, mode, scans_root, masks_from, out, work = args
    f = run_path(Path(out), scan_name, shift_mm, mode)
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        res = run_cell(Path(scans_root) / scan_name, Path(masks_from), shift_mm, mode, Path(work))
    except Exception as e:                                                              # noqa: BLE001
        res = {"scan": scan_name, "shift_mm": float(shift_mm), "mode": mode, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1, default=str))
    os.replace(tmp, f)
    return f"{f.name} {'ERROR ' + res['error'] if 'error' in res else 'ok %ss' % res['seconds']}"


def stage_jobs(stage: str) -> list[tuple[str, float, str]]:
    """(scan, shift_mm, mode): gate = the shift-0 runs; grid = every other shift of GRID; all = both.  The runs at the interpolated shifts depend on the grid results: `exact_jobs`."""
    scans = (SCAN_A, SCAN_B)
    gate = [(s, 0.0, m) for s in scans for m in MODES]
    grid = [(s, float(sh), m) for sh in GRID if sh != 0 for s in scans for m in MODES]
    return {"gate": gate, "grid": grid, "all": gate + grid}[stage]


def _gate_passed() -> bool:
    return GATE_FILE.exists() and json.loads(GATE_FILE.read_text()).get("status") == "PASS"


def _run_jobs(a, jobs) -> None:
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    todo = []
    for s, sh, m in jobs:
        f = run_path(a.out, s, sh, m)
        if f.exists() and not (a.retry_errors and "error" in json.loads(f.read_text())):
            continue
        todo.append((s, sh, m, str(a.scans_root), str(a.masks_from), str(a.out), str(a.work)))
    print(f"{len(todo)} jobs to run, {a.workers} workers", flush=True)
    if not todo:
        return
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context("spawn")) as ex:
        for line in ex.map(_job, todo):
            print(line, flush=True)


def exact_jobs(out: Path) -> list[tuple[str, float, str]]:
    """The towel scan at the interpolated shift -d of each food (rounded to 0.001 mm), both modes; needs the grid runs."""
    rows = build_rows(out)
    dmap = {f: v["d_mm"] for f, v in equalising_shifts(rows).items()}
    shifts = sorted({round(-d, 3) + 0.0 for d in dmap.values() if d is not None})
    return [(SCAN_B, float(sh), m) for sh in shifts for m in MODES]


def cmd_run(a) -> None:
    """gate: the shift-0 runs; grid: refused unless the identity gate passed; exact: refused unless it passed and the grid is complete; all: gate, gate check, grid, exact."""
    if a.stage == "gate":
        _run_jobs(a, stage_jobs("gate"))
        return
    if a.stage == "all":
        _run_jobs(a, stage_jobs("gate"))
        if cmd_gate(a) != 0:
            raise SystemExit("the identity gate did not pass: the other shifts are not started")
    elif not _gate_passed():
        raise SystemExit(f"{GATE_FILE} is missing or does not say PASS: run the gate first (--stage gate, then the `gate` command)")
    if a.stage in ("grid", "all"):
        _run_jobs(a, stage_jobs("grid"))
    if a.stage in ("exact", "all"):
        miss = [(s, sh, m) for s, sh, m in stage_jobs("all") if not _usable(a.out, s, sh, m)]
        if miss:
            raise SystemExit(f"the grid is incomplete ({len(miss)} runs missing or in error, first {miss[0]}): the shifts d cannot be interpolated")
        _run_jobs(a, exact_jobs(a.out))


# ------------------------------------------------------------------------------------------------------------------------------ reading runs
def load_run(out: Path, scan: str, shift_mm: float, mode: str) -> dict | None:
    f = run_path(out, scan, shift_mm, mode)
    return json.loads(f.read_text()) if f.exists() else None


def _usable(out: Path, scan: str, shift_mm: float, mode: str) -> bool:
    r = load_run(out, scan, shift_mm, mode)
    return r is not None and "error" not in r


def committed_lifts(path: Path = REALCHECK_RUNS) -> dict:
    """{(scan id (15 characters), food): dish lift in mm} of the shipped arm `base`, all frames, phase 0 (results/realcheck/tables_runs.csv)."""
    return {(r["scan"][:15], r["name"]): float(r["dish_dz_mm"]) for r in csv.DictReader(open(path)) if r["tag"] == "base" and r["n"] == "all" and r["phase"] == "0"}


def row_kind(shift_mm: float) -> str:
    s = round(float(shift_mm), 3)
    return "exact" if s != round(s) or int(round(s)) not in GRID else "extension" if int(round(s)) in GRID_EXTENSION else "grid"


def build_rows(out: Path, committed: dict | None = None) -> list[dict]:
    """One row per (scan, shift, food) for every (scan, shift) with a usable run in both modes (auto = the shipped gate, carve = forced)."""
    committed = committed if committed is not None else CR.read_committed()
    found = {}
    for f in sorted((Path(out) / "runs").glob("*.json")) if (Path(out) / "runs").is_dir() else []:
        m = _RUN_RE.match(f.name)
        if m:
            found.setdefault((m["scan"], float(m["shift"])), set()).add(m["mode"])
    rows = []
    for (scan, shift), modes in sorted(found.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        if modes != set(MODES):
            continue
        ra, rc = load_run(out, scan, shift, "auto"), load_run(out, scan, shift, "carve")
        if "error" in ra or "error" in rc:
            continue
        cv = {i["name"]: i for i in rc["items"]}
        for it in ra["items"]:
            c = committed.get((scan[:15], it["name"]))
            if c is None or it["name"] not in cv:
                continue
            truth = float(c["truth_ml"])
            vs, vc, vp, env = it["volume_ml"], cv[it["name"]]["volume_ml"], it["volume_plane_ml"], it["volume_envelope_ml"]
            row = {"scan": scan[:15], "kind": KIND.get(scan[:15], "?"), "food": it["name"], "shift_mm": shift, "row_kind": row_kind(shift), "n_frames": ra["n_frames"], "truth_ml": truth,
                   "lift_mm": it["dish_dz_mm"], "base_mm": it["dish_dz_mm"] + shift, "footprint_cm2": it["footprint_cm2"], "height_mm": it["height_mm"],
                   "envelope_ml": env, "plane_ml": vp, "underside_ml": env - vp, "carve_ml": vc, "stock_ml": vs, "bl075_ml": CR.blend(vp, vc, 0.75),
                   "plane_ml_carve_run": cv[it["name"]]["volume_plane_ml"], "envelope_ml_carve_run": cv[it["name"]]["volume_envelope_ml"],
                   "gate_why": ra["gate"]["why"], "gate_used": ra["gate"]["used"], "sigma_mm": ra["gate"]["sigma_mm"], "forced_gate_why": rc["gate"]["why"],
                   "shift_calls": ra["guard"]["calls"]}
            for k in ("envelope", "plane", "carve", "stock", "bl075"):
                row[f"err_{k}_pct"] = 100.0 * (row[f"{k}_ml"] / truth - 1.0)
            rows.append(row)
    return rows


# ------------------------------------------------------------------------------------------------------------------------------ gate
def _pairs(ra: dict, rc: dict, name: str) -> dict:
    ia = next(i for i in ra["items"] if i["name"] == name)
    ic = next(i for i in rc["items"] if i["name"] == name)
    return {"stock_ml": ia["volume_ml"], "carve_ml": ic["volume_ml"], "plane_ml": ia["volume_plane_ml"], "envelope_ml": ia["volume_envelope_ml"]}


def cmd_gate(a) -> int:
    committed = CR.read_committed()
    lifts = committed_lifts()
    res = {"gate": "A1 identity: shift 0 through the base_shift wrapper reproduces (a) the all-frame rows of results/corrfit_real/real_cells.csv, (b) stage 1's gap-0 run files, (c) the committed base heights",
           "tolerance_ml_committed": TOL_COMMITTED_ML, "tolerance_ml_stage1": TOL_STAGE1_ML, "tolerance_lift_mm": TOL_LIFT_MM, "numbers": [], "stage1_numbers": [], "lifts": [], "missing": [], "bad": [], "guards": []}
    for scan in (SCAN_A, SCAN_B):
        ra, rc = load_run(a.out, scan, 0.0, "auto"), load_run(a.out, scan, 0.0, "carve")
        if ra is None or rc is None or "error" in ra or "error" in rc:
            res["missing"].append(scan)
            continue
        s1a, s1c = CR._load(CR.OUT_DIR, scan, 0, 0, "auto"), CR._load(CR.OUT_DIR, scan, 0, 0, "carve")
        res["guards"].append({"scan": scan[:15], "auto": ra["guard"], "carve": rc["guard"]})
        for it in ra["items"]:
            name = it["name"]
            c = committed.get((scan[:15], name))
            if c is None:
                continue
            mine = _pairs(ra, rc, name)
            for k, v in mine.items():
                d = abs(float(v) - float(c[k]))
                res["numbers"].append({"scan": scan[:15], "item": name, "key": k, "now": float(v), "committed": float(c[k]), "abs_diff_ml": d})
                if d > TOL_COMMITTED_ML:
                    res["bad"].append(f"{scan[:15]} {name} {k}: now {float(v):.9f} committed {float(c[k]):.9f}")
            if s1a is None or s1c is None or "error" in s1a or "error" in s1c:
                res["missing"].append(f"stage 1 runs of {scan}")
            else:
                ref = _pairs(s1a, s1c, name)
                s1i = next(i for i in s1a["items"] if i["name"] == name)
                ref["footprint_cm2"], mine["footprint_cm2"] = s1i["footprint_cm2"], it["footprint_cm2"]
                for k, v in mine.items():
                    d = abs(float(v) - float(ref[k]))
                    res["stage1_numbers"].append({"scan": scan[:15], "item": name, "key": k, "now": float(v), "stage1": float(ref[k]), "abs_diff": d})
                    if d > TOL_STAGE1_ML:
                        res["bad"].append(f"{scan[:15]} {name} {k}: now {float(v):.12f} stage 1 {float(ref[k]):.12f}")
                res.setdefault("gate_strings_equal", {})[f"{scan[:15]} {name}"] = (ra["gate"]["why"] == s1a["gate"]["why"]) and (rc["gate"]["why"] == s1c["gate"]["why"])
            lift = lifts.get((scan[:15], name))
            ok = lift is not None and it["dish_dz_mm"] is not None and abs(it["dish_dz_mm"] - lift) <= TOL_LIFT_MM
            res["lifts"].append({"scan": scan[:15], "item": name, "dish_dz_mm_now": it["dish_dz_mm"], "dish_dz_mm_committed": lift, "ok": bool(ok)})
            if not ok:
                res["bad"].append(f"{scan[:15]} {name}: base height now {it['dish_dz_mm']} committed {lift}")
        if any(not g["ok"] for g in (ra["guard"], rc["guard"])):
            res["bad"].append(f"{scan[:15]}: base-shift guard")
    if not all(res.get("gate_strings_equal", {"x": False}).values()):
        res["bad"].append("a gate string differs from stage 1")
    import platform
    import scipy
    res["env"] = {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "threads": os.environ.get("OMP_NUM_THREADS"), "executable": os.path.basename(os.path.dirname(os.path.dirname(os.sys.executable)))}
    try:
        import open3d
        res["env"]["open3d"] = open3d.__version__
    except Exception:                                                                      # noqa: BLE001
        res["env"]["open3d"] = None
    res["code_sha256"] = {f: CS.sha256_file(Path(__file__).with_name(f)) for f in ("covgap_subset.py", "covgap_real.py", "covgap_support.py")}
    res["max_abs_diff_ml_committed"] = max((n["abs_diff_ml"] for n in res["numbers"]), default=None)
    res["max_abs_diff_stage1"] = max((n["abs_diff"] for n in res["stage1_numbers"]), default=None)
    res["n_numbers"], res["n_stage1_numbers"], res["n_lifts"] = len(res["numbers"]), len(res["stage1_numbers"]), len(res["lifts"])
    res["status"] = "PASS" if res["n_numbers"] == 16 and res["n_stage1_numbers"] == 20 and res["n_lifts"] == 4 and not res["bad"] and not res["missing"] else "STOP"
    GATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    GATE_FILE.write_text(json.dumps(res, indent=1))
    print(res["status"], "max |diff| mL committed", res["max_abs_diff_ml_committed"], "stage 1", res["max_abs_diff_stage1"], "numbers", res["n_numbers"], res["n_stage1_numbers"], res["n_lifts"], "missing", res["missing"], "bad", res["bad"][:3])
    return 0 if res["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------------------ analysis (pure functions of the rows)
def _sel(rows, scan=None, food=None, kinds=("grid", "extension")):
    out = [r for r in rows if (scan is None or r["scan"] == scan) and (food is None or r["food"] == food) and r["row_kind"] in kinds]
    return sorted(out, key=lambda r: r["shift_mm"])


def interp_d(shifts, values, target) -> float | None:
    """The shift (mm) at which the piecewise-linear curve `values(shifts)` equals `target`, by linear interpolation between the two grid points that bracket it; the crossing closest to shift 0 if there are several;
    None when no two adjacent points bracket the target."""
    s, v = np.asarray(shifts, float), np.asarray(values, float)
    o = np.argsort(s)
    s, v = s[o], v[o]
    hits = []
    for i in range(len(s) - 1):
        a, b = v[i] - target, v[i + 1] - target
        if a == 0.0:
            hits.append(float(s[i]))
        elif b == 0.0:
            hits.append(float(s[i + 1]))
        elif a * b < 0.0:
            hits.append(float(s[i] + (target - v[i]) * (s[i + 1] - s[i]) / (v[i + 1] - v[i])))
    if not hits:
        return None
    return min(hits, key=lambda x: abs(x))


def lowering_slope(shifts, values) -> float:
    """Least-squares slope of `values` against the shift, per millimetre of base LOWERING (positive = the value grows when the base is lowered)."""
    return float(-np.polyfit(np.asarray(shifts, float), np.asarray(values, float), 1)[0])


def secant_at_zero(shifts, values) -> float | None:
    """(V(-1) - V(+1)) / 2: the local change per millimetre of lowering at the shipped base; None when -1 or +1 is not in the data."""
    d = {round(float(s), 3): float(v) for s, v in zip(shifts, values)}
    return (d[-1.0] - d[1.0]) / 2.0 if -1.0 in d and 1.0 in d else None


def equalising_shifts(rows: list[dict]) -> dict:
    """A1.w4 (5): per food the base lowering d (mm, positive) that makes the towel-scan envelope equal to the plate-scan envelope at the shipped base, by linear interpolation of the towel curve over the grid (-10 to +2);
    {food: {d_mm or None, target_ml, bracket (the two grid shifts) or None, first_order_mm}}."""
    plate = next((s for s, k in KIND.items() if k == "plate"), None)
    towel = next((s for s, k in KIND.items() if k == "towel"), None)
    res = {}
    for food in FOODS:
        p0 = [r for r in _sel(rows, plate, food) if r["shift_mm"] == 0.0]
        curve = _sel(rows, towel, food)
        if not p0 or not curve:
            res[food] = {"d_mm": None, "target_ml": None, "bracket": None, "first_order_mm": None, "status": "incomplete"}
            continue
        target = p0[0]["envelope_ml"]
        sh, ev = [r["shift_mm"] for r in curve], [r["envelope_ml"] for r in curve]
        x = interp_d(sh, ev, target)
        t0 = next((r for r in curve if r["shift_mm"] == 0.0), None)
        first = (target - t0["envelope_ml"]) / (t0["footprint_cm2"] * 0.1) if t0 is not None else None
        br = None
        if x is not None:
            lo = max((s for s in sh if s <= x), default=None)
            hi = min((s for s in sh if s >= x), default=None)
            br = [lo, hi]
        res[food] = {"d_mm": None if x is None else -x, "target_ml": target, "bracket": br, "first_order_mm": first, "status": "ok" if x is not None else "outside the grid"}
    return res


def h3_verdict(dmap: dict) -> dict:
    """The mechanical rule of A1 item 3 / A1.w4 (8): NOT rejected iff both d lie in [1, 9] mm and differ by less than 3 mm; otherwise rejected."""
    vals = [dmap.get(f, {}).get("d_mm") for f in FOODS]
    complete = all(v is not None for v in vals)
    inside = complete and all(D_RANGE_MM[0] <= v <= D_RANGE_MM[1] for v in vals)
    diff = abs(vals[0] - vals[1]) if complete else None
    close = complete and diff < D_DIFF_MM
    return {"d_mm": dict(zip(FOODS, vals)), "diff_mm": diff, "both_inside_1_to_9": bool(inside), "differ_by_less_than_3": bool(close), "label": "not rejected" if inside and close else "rejected"}


def verdict_sentence(v: dict) -> str:
    k, s = (v["d_mm"][f] for f in FOODS)
    nums = "; ".join(f"{f}: {'outside the grid (no bracket in -10 to +2 mm)' if d is None else f'd = {d:.2f} mm'}" for f, d in v["d_mm"].items())
    why = "both values lie inside 1 to 9 mm and differ by %.2f mm (less than 3 mm)" % v["diff_mm"] if v["label"] == "not rejected" else (
        "a value lies outside 1 to 9 mm or no value could be found" if not v["both_inside_1_to_9"] else "the two values differ by %.2f mm (3 mm or more)" % v["diff_mm"])
    return (f"H3 is {'NOT rejected' if v['label'] == 'not rejected' else 'REJECTED'} by the prediction of A1 item 3 (base lowering d that equalises the towel-scan plane-closing envelope to the plate-scan envelope, "
            f"linear interpolation over the 1 mm grid): {nums}; {why}. By A1 item 6 this is consistency with the data, not proof.")


def sensitivity(rows: list[dict]) -> list[dict]:
    """A1 item 4 (c): per scan, food and estimator over the planner's 11 shifts: footprint at shift 0, slab per mm, slope per mm of lowering (mL, % of truth, multiple of the slab), local secant at 0."""
    out = []
    for scan in KIND:
        for food in FOODS:
            g = _sel(rows, scan, food, kinds=("grid",))
            if len(g) < 3:
                continue
            sh = [r["shift_mm"] for r in g]
            r0 = next((r for r in g if r["shift_mm"] == 0.0), None)
            slab = r0["footprint_cm2"] * 0.1 if r0 else None
            for e in EST:
                vals = [r[f"{e}_ml"] for r in g]
                sl = lowering_slope(sh, vals)
                sec = secant_at_zero(sh, vals)
                out.append({"scan": scan, "kind": KIND[scan], "food": food, "estimator": e, "n_shifts": len(g), "footprint_cm2": r0["footprint_cm2"] if r0 else None, "slab_ml_per_mm": slab,
                            "truth_ml": g[0]["truth_ml"], "slope_ml_per_mm": sl, "slope_pct_truth_per_mm": 100.0 * sl / g[0]["truth_ml"], "slope_over_slab": sl / slab if slab else None,
                            "secant0_ml_per_mm": sec, "within_slab_tol": (abs(sl / slab - 1.0) <= SLAB_TOL) if slab else None})
    return out


def at_d(rows: list[dict], dmap: dict) -> list[dict]:
    """A1 item 4 (d): the towel scan at the interpolated shift of each food (the exact runs): errors there next to the errors at the shipped base, and the envelope against the plate-scan target."""
    towel = next(s for s, k in KIND.items() if k == "towel")
    out = []
    for food in FOODS:
        d = dmap.get(food, {}).get("d_mm")
        if d is None:
            continue
        sh = round(-d, 3) + 0.0
        ex = [r for r in rows if r["scan"] == towel and r["food"] == food and abs(r["shift_mm"] - sh) < 5e-4]          # an 'exact' run, or the grid run when -d is a whole number of mm
        r0 = next((r for r in _sel(rows, towel, food) if r["shift_mm"] == 0.0), None)
        if not ex or r0 is None:
            continue
        r = ex[0]
        tgt = dmap[food]["target_ml"]
        out.append({"food": food, "d_mm": d, "run_shift_mm": r["shift_mm"], "target_envelope_ml": tgt, "envelope_ml": r["envelope_ml"], "residual_ml": r["envelope_ml"] - tgt, "residual_pct": 100.0 * (r["envelope_ml"] / tgt - 1.0),
                    "base_mm": r["base_mm"], "lift_mm": r["lift_mm"], **{f"err_{k}_pct_at_d": r[f"err_{k}_pct"] for k in ("plane", "carve", "bl075", "stock")}, **{f"err_{k}_pct_at_0": r0[f"err_{k}_pct"] for k in ("plane", "carve", "bl075", "stock")}})
    return out


def disagreement(rows: list[dict], dmap: dict) -> list[dict]:
    """(e) Added after the tables were read, descriptive: the signed error of the forced carve minus that of plane closing (points) at the shipped base on both scans and, on the towel scan, at the shift d of each food.
    A support offset common to both estimators would leave this difference (nearly) unchanged between the scans; it is shown so that the reader can see what the shift does and does not close."""
    out = []
    for scan, kind in KIND.items():
        for food in FOODS:
            r0 = next((r for r in _sel(rows, scan, food) if r["shift_mm"] == 0.0), None)
            if r0 is not None:
                out.append({"kind": kind, "food": food, "where": "shipped base", "shift_mm": 0.0, "err_plane_pct": r0["err_plane_pct"], "err_carve_pct": r0["err_carve_pct"], "carve_minus_plane_pts": r0["err_carve_pct"] - r0["err_plane_pct"]})
    for x in at_d(rows, dmap):
        out.append({"kind": "towel", "food": x["food"], "where": "at d", "shift_mm": x["run_shift_mm"], "err_plane_pct": x["err_plane_pct_at_d"], "err_carve_pct": x["err_carve_pct_at_d"],
                    "carve_minus_plane_pts": x["err_carve_pct_at_d"] - x["err_plane_pct_at_d"]})
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the tables
def _f(x, nd=1, sign=False):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def to_markdown(rows: list[dict], gate: dict | None = None) -> str:
    dmap = equalising_shifts(rows)
    v = h3_verdict(dmap)
    sens = sensitivity(rows)
    exact = at_d(rows, dmap)
    L = ["# A1: how the real-scan volumes react to the height of the base (docs/COV_GAP.md section A: A1 and the worker's reading A1.w)", "",
         "Written by `python -m eval.covgap_support table` from `support_shift.csv` (one row per scan, shift and food) and the run files under `runs/`; nothing is typed in. Scan A = plate (20261017_212836, 292 frames), "
         "scan B = paper towel (20261017_213105, 207 frames); all frames, the stored masks, the cell conventions of `results/corrfit_real/real_cells.csv`. Truth = weighed mass over a handbook density (90.5 mL kiwi, 252 mL sweet potato; not a measured volume). "
         "Shift = the change of the base height above the fused plane in mm, NEGATIVE = BASE LOWERED; the planner's d = -shift. 'Base above the fused plane' = the recorded dish lift plus the shift. Signed error = 100 (V - V_true) / V_true. "
         "Rows marked extension (-9, -10 mm) are outside the planner's grid and are used only for the interpolation; rows marked exact are the towel runs at the interpolated shifts.", "",
         "## Verdict on the prediction of A1 item 3", "", verdict_sentence(v), ""]
    if gate:
        L += ["## Identity gate (`results/covgap/gates/identity_support.json`)", "",
              f"Status {gate['status']}: shift 0 through the wrapper against the all-frame rows of `results/corrfit_real/real_cells.csv`: {gate['n_numbers']} numbers, max |difference| {gate['max_abs_diff_ml_committed']:.2e} mL (tolerance 1e-6); "
              f"against stage 1's gap-0 run files: {gate['n_stage1_numbers']} numbers, max |difference| {gate['max_abs_diff_stage1']:.2e} (tolerance 1e-9); base heights against `results/realcheck/tables_runs.csv`: {gate['n_lifts']} values within 0.005 mm. "
              "Base heights above the fused plane recorded by these runs (mm):", "", "| scan | food | dish lift now | dish lift committed |", "|---|---|---|---|"]
        for x in gate["lifts"]:
            L.append(f"| {KIND[x['scan']]} | {x['item']} | {x['dish_dz_mm_now']:.3f} | {x['dish_dz_mm_committed']:.3f} |")
        L.append("")
    L += ["## (a) Sensitivity tables: volumes and signed errors against the shift", "",
          "Plane closing = envelope minus underside term (`volume_plane_ml`); forced carve = `volume_ml` of the carve-mode run; BL w=0.75 = log blend of the two (`eval.voldial_r2a.log_blend`)."]
    for scan in KIND:
        for food in FOODS:
            rs = _sel(rows, scan, food, kinds=("grid", "extension", "exact"))
            if not rs:
                continue
            L += ["", f"### {KIND[scan]} scan ({scan}), {food} (truth {rs[0]['truth_ml']:.1f} mL)", "",
                  "| shift (mm) | kind | base above fused plane (mm) | footprint (cm2) | envelope (mL) | underside (mL) | plane closing (mL) | err % | forced carve (mL) | err % | BL w=0.75 (mL) | err % |", "|" + "---|" * 12]
            for r in rs:
                L.append(f"| {r['shift_mm']:+.3f} | {r['row_kind']} | {r['base_mm']:.2f} | {r['footprint_cm2']:.2f} | {r['envelope_ml']:.2f} | {r['underside_ml']:.2f} | {r['plane_ml']:.2f} | {r['err_plane_pct']:+.1f} | "
                         f"{r['carve_ml']:.2f} | {r['err_carve_pct']:+.1f} | {r['bl075_ml']:.2f} | {r['err_bl075_pct']:+.1f} |")
    L += ["", "## (c) Footprint, slab per millimetre and the change per millimetre of base lowering", "",
          "Footprint = `footprint_cm2` at the shipped base (shift 0); slab per mm = footprint x 0.1 mL; slope = least-squares slope over the planner's 11 shifts (-8 to +2 mm), per millimetre of base LOWERING (positive = the volume grows when the base is lowered); "
          "secant = (V(-1) - V(+1)) / 2; 'within 15 %' = the slope is within 15 % of the slab per mm (A1.w6; meaningful for the envelope and the carve, whose exact response is the slab).", "",
          "| scan | food | footprint (cm2) | slab per mm (mL) | estimator | slope (mL per mm) | slope (% of truth per mm) | slope / slab | secant at 0 (mL per mm) | within 15 % |", "|" + "---|" * 10]
    for s in sens:
        L.append(f"| {s['kind']} | {s['food']} | {_f(s['footprint_cm2'], 2)} | {_f(s['slab_ml_per_mm'], 2)} | {EST_LABEL[s['estimator']]} | {s['slope_ml_per_mm']:+.2f} | {s['slope_pct_truth_per_mm']:+.2f} | "
                 f"{_f(s['slope_over_slab'], 2)} | {_f(s['secant0_ml_per_mm'], 2, True)} | {'yes' if s['within_slab_tol'] else 'no'} |")
    L += ["", "## (b) The base lowering d that equalises the towel-scan envelope to the plate-scan envelope", "",
          "Target = the plate-scan envelope at its shipped base; curve = the towel-scan envelope against the shift (grid -10 to +2 mm), linear interpolation between the two bracketing points; "
          "first-order d = (plate envelope - towel envelope at shift 0) / (towel footprint x 0.1 mL per mm), which is what d would be if the envelope changed by exactly footprint x shift (known from committed numbers before the runs, A1.w5).", "",
          "| food | plate envelope at 0 (mL) | towel envelope at 0 (mL) | bracket (shifts, mm) | d by interpolation (mm) | first-order d (mm) | towel base at d, above the fused plane (mm) |", "|---|---|---|---|---|---|---|"]
    towel = next(s for s, k in KIND.items() if k == "towel")
    for food in FOODS:
        d = dmap[food]
        t0 = next((r for r in _sel(rows, towel, food) if r["shift_mm"] == 0.0), None)
        base_at_d = None if d["d_mm"] is None or t0 is None else t0["lift_mm"] - d["d_mm"]
        br = "-" if d["bracket"] is None else f"{d['bracket'][0]:+.0f} to {d['bracket'][1]:+.0f}"
        L.append(f"| {food} | {_f(d['target_ml'], 2)} | {_f(t0['envelope_ml'] if t0 else None, 2)} | {br} | {_f(d['d_mm'], 2)} | {_f(d['first_order_mm'], 2)} | {_f(base_at_d, 2, True)} |")
    L += ["", "## (d) Errors on the towel scan at the shift d of (b)", "",
          "One extra towel run per food at the interpolated shift (rounded to 0.001 mm; the food's own item is read); 'residual' = the envelope of that run minus the plate-scan target (the check of the interpolation, not iterated). "
          "Errors in % of the weighed truth, at the shipped base (shift 0) and at d.", "",
          "| food | d (mm) | run shift (mm) | envelope at d (mL) | target (mL) | residual (mL) | residual (%) | plane closing at 0 | at d | forced carve at 0 | at d | BL w=0.75 at 0 | at d | shipped gate at 0 | at d |", "|" + "---|" * 15]
    for x in exact:
        L.append(f"| {x['food']} | {x['d_mm']:.2f} | {x['run_shift_mm']:+.3f} | {x['envelope_ml']:.2f} | {x['target_envelope_ml']:.2f} | {x['residual_ml']:+.2f} | {x['residual_pct']:+.2f} | "
                 f"{x['err_plane_pct_at_0']:+.1f} | {x['err_plane_pct_at_d']:+.1f} | {x['err_carve_pct_at_0']:+.1f} | {x['err_carve_pct_at_d']:+.1f} | {x['err_bl075_pct_at_0']:+.1f} | {x['err_bl075_pct_at_d']:+.1f} | "
                 f"{x['err_stock_pct_at_0']:+.1f} | {x['err_stock_pct_at_d']:+.1f} |")
    if not exact:
        L.append("| (the runs at d are not done yet) | | | | | | | | | | | | | | |")
    dis = disagreement(rows, dmap)
    L += ["", "## (e) The disagreement between the forced carve and plane closing (added after the tables were read; descriptive)", "",
          "Signed error of the forced carve minus that of plane closing, in points, at the shipped base on both scans and at d on the towel scan. A support offset common to both estimators would leave it about unchanged.", "",
          "| scan | food | where | shift (mm) | plane closing err % | forced carve err % | carve minus plane closing (points) |", "|---|---|---|---|---|---|---|"]
    for x in dis:
        L.append(f"| {x['kind']} | {x['food']} | {x['where']} | {x['shift_mm']:+.3f} | {x['err_plane_pct']:+.1f} | {x['err_carve_pct']:+.1f} | {x['carve_minus_plane_pts']:+.1f} |")
    same_gate = {sc: len({r["gate_why"] for r in rows if r["scan"] == sc}) for sc in KIND}
    max_stock_carve = max((abs(r["stock_ml"] - r["carve_ml"]) for r in rows), default=float("nan"))
    max_mode = max((max(abs(r["plane_ml"] - r["plane_ml_carve_run"]), abs(r["envelope_ml"] - r["envelope_ml_carve_run"])) for r in rows), default=float("nan"))
    L += ["", "## Extras (A1.w4 (9))", "",
          f"* Gate strings per scan over all shifts: {same_gate} distinct string(s) (1 = the shift never changed the gate's decision input).",
          f"* Shipped gate against forced carve over all {len(rows)} rows: max |difference| {max_stock_carve:.3g} mL (the gate stayed on the carve at every shift: {all(r['gate_used'] for r in rows)}).",
          f"* Plane closing and envelope of the auto-mode and carve-mode runs: max |difference| {max_mode:.3g} mL.", ""]
    return "\n".join(L)


def load_rows_csv(path: Path) -> list[dict]:
    """The rows of support_shift.csv as `build_rows` made them (floats and one boolean), so that `to_markdown` renders the committed csv to exactly the committed md (no statistic is recomputed)."""
    rows = []
    for r in csv.DictReader(open(path)):
        out = {}
        for k, v in r.items():
            if k in ("scan", "kind", "food", "row_kind", "gate_why", "forced_gate_why"):
                out[k] = v
            elif k == "gate_used":
                out[k] = v == "True"
            elif k in ("n_frames", "shift_calls"):
                out[k] = int(float(v))
            else:
                out[k] = float(v)
        rows.append(out)
    return rows


def cmd_table(a) -> int:
    rows = build_rows(a.out)
    if not rows:
        raise SystemExit("no complete (scan, shift) under " + str(a.out))
    cols = list(rows[0].keys())
    with open(Path(a.out) / "support_shift.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    gate = json.loads(GATE_FILE.read_text()) if GATE_FILE.exists() else None
    (Path(a.out) / "support_shift.md").write_text(to_markdown(rows, gate))
    dmap = equalising_shifts(rows)
    v = h3_verdict(dmap)
    (Path(a.out) / "verdict.json").write_text(json.dumps({"verdict": v, "equalising": dmap, "sensitivity": sensitivity(rows), "at_d": at_d(rows, dmap), "disagreement": disagreement(rows, dmap), "sentence": verdict_sentence(v)}, indent=1))
    import platform
    import scipy
    prov = {"env": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "threads": os.environ.get("OMP_NUM_THREADS")},
            "code_sha256": {f: CS.sha256_file(Path(__file__).with_name(f)) for f in ("covgap_subset.py", "covgap_real.py", "covgap_support.py")}, "grid": list(GRID), "item_rows": len(rows),
            "note": "written by `table` in the environment that made the runs (the venv foodseg-cls on the machine that ran `run`); the run files carry no environment"}
    try:
        import open3d
        prov["env"]["open3d"] = open3d.__version__
    except Exception:                                                                      # noqa: BLE001
        prov["env"]["open3d"] = None
    (Path(a.out) / "provenance.json").write_text(json.dumps(prov, indent=1))
    print(f"{len(rows)} item rows; verdict: {v['label']}; d = {v['d_mm']}")
    return 0


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--stage", default="all", choices=["gate", "grid", "exact", "all"])
    r.add_argument("--workers", type=int, default=6)
    r.add_argument("--retry-errors", action="store_true")
    r.add_argument("--scans-root", type=Path, default=CR.SCANS_ROOT)
    r.add_argument("--masks-from", type=Path, default=CR.MASKS_ROOT)
    r.add_argument("--out", type=Path, default=OUT_DIR)
    r.add_argument("--work", type=Path, default=Path("/tmp/covgap_support_work"))
    for name in ("gate", "table"):
        s = sp.add_parser(name)
        s.add_argument("--out", type=Path, default=OUT_DIR)
    sp.add_parser("list")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cmd_run(a)
    elif a.cmd == "gate":
        raise SystemExit(cmd_gate(a))
    elif a.cmd == "table":
        raise SystemExit(cmd_table(a))
    else:
        for s, sh, m in stage_jobs("all"):
            print(s, tag(sh), m)
        print(len(stage_jobs("all")), "runs on the grid (+ 2 scans x 2 modes at each interpolated shift of the towel scan)")


if __name__ == "__main__":
    main()
