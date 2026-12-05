"""covgap_real: E-real of the coverage-gap track (docs/COV_GAP.md 0.3 and 0.8): the two weighed real scans of the realcheck track with their frames restricted to arcs.

    python -m eval.covgap_real run   [--stage gate|arcs|all] [--workers N] [--retry-errors] [--scans-root DIR] [--masks-from DIR] [--out DIR] [--work DIR]
    python -m eval.covgap_real gate  [--out DIR]            identity gate (a): gap 0 reproduces the all-frame rows of results/corrfit_real/real_cells.csv (stock, carve, plane) to 1e-6 mL
    python -m eval.covgap_real table [--out DIR]            real_arcs.csv (one row per cell and item) and real_arcs.md (tables and the verdict of docs/COV_GAP.md 0.8.8)
    python -m eval.covgap_real list

A cell = (scan, gap G, placement j) as `eval.covgap_subset.grid("real")` gives them for scan A (20261017_212836: gap 0, then 5 gaps x 6 placements every 60 degrees) plus scan B (20261017_213105) as it is.
Each cell is run in two modes like `eval.szp_real.run_one` / `eval.corrfit_dual_real.run_one` (n = all): volume = auto (the stock gate) and volume = carve (forced), the stored SAM 3 masks with the oracle names of
`eval.realcheck_run.NAMES`, `run_meal.run(work, masks_dir, nutrition=False, poses='arkit', merge='name', volume=mode)`, learned correction off, with the plane-closing and height captures of
`eval.szp_run.captures` (pure additions).  The ONLY difference to those runners is the list of frame positions given to `eval.realcheck_run.make_work` (`eval.covgap_subset.subset`).  One BLAS thread per process; the jobs run in a
pool of spawn workers that are reused from job to job (each job builds its own work copy and `captures()` restores the wrapped function in a `finally`); output OUT/runs/<scan>__g<G>_p<j>_<auto|carve>.json (existing files are
skipped: resumable).  `run --stage arcs` refuses to start unless results/covgap/gates/identity_real.json says PASS; `--stage all` runs the gap-0 jobs, checks gate (a) and only then starts the arcs.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval import covgap_subset as CS

SCAN_A, SCAN_B = "20261017_212836_scan", "20261017_213105_scan"
SCANS_ROOT = Path("/home/nate/Thesis/lidarsim_data/real2")
MASKS_ROOT = Path("/home/nate/data/foodseg_main/tmp_keep/rc/masks_root")
CELLS_CSV = Path(__file__).resolve().parents[2] / "results/corrfit_real/real_cells.csv"
OUT_DIR = Path("results/covgap/real")
GATE_DIR = Path("results/covgap/gates")
TOL_ML = 1e-6
BLEND_W = (0.75, 0.5)
ESTIMATORS = ("stock", "carve", "plane", "bl075", "bl05")
EST_LABEL = {"stock": "shipped gate", "carve": "forced carve", "plane": "plane closing", "bl075": "BL w=0.75", "bl05": "BL w=0.5"}


def cells() -> list[tuple[str, int, int]]:
    """(scan name, gap, placement): scan A over the whole grid, scan B as it is."""
    return [(SCAN_A, g, j) for g, j in CS.grid("real")] + [(SCAN_B, 0, 0)]


def run_path(out: Path, scan: str, gap: int, placement: int, mode: str) -> Path:
    return Path(out) / "runs" / f"{scan}__g{int(gap):03d}_p{int(placement)}_{mode}.json"


# ------------------------------------------------------------------------------------------------------------------------------ one run
def run_cell(scan: Path, masks_from: Path, gap: int, placement: int, mode: str, work_root: Path) -> dict:
    """One (cell, mode) run: the call of `eval.szp_real.run_one` with the kept positions of `eval.covgap_subset.subset` instead of all frames."""
    from eval import realcheck_run as RR
    from eval import szp_run as SZ
    from eval.corrfit_dual_real import ITEM_KEYS
    from foodscan.run_meal import run
    rows = CS.read_rows(scan / "frames.jsonl")
    rec = CS.subset(rows, gap, placement, CS.STEP_DEG["real"])
    work = Path(work_root) / f"{scan.name}__g{gap:03d}_p{placement}_{mode}"
    msrc = masks_from / scan.name
    msrc = msrc / "masks" if (msrc / "masks").is_dir() else msrc
    idx = RR.make_work(scan, msrc, work, rec["kept"])
    t0 = time.time()
    try:
        with SZ.captures():
            r = run(work, masks_dir=work / "masks", nutrition=False, poses="arkit", merge="name", volume=mode)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    c = ((r.get("support") or {}).get("carve")) or {}
    return {"scan": scan.name, "gap_deg": gap, "placement": placement, "mode": mode, "n_frames": len(idx), "seconds": round(time.time() - t0, 1),
            "gate": {"used": c.get("used"), "why": c.get("why"), "sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "mode": c.get("mode")},
            "reported_gap_deg": CS.parse_reported_gap(c.get("why")), "subset": rec,
            "items": [{"name": it["name"], **{k: it.get(k) for k in ITEM_KEYS + SZ.CAPTURE_KEYS}} for it in r.get("items", [])],
            "pipeline_version": r.get("pipeline_version"), "frame_indices": idx}


def _job(args) -> str:
    """Process-pool entry (top level, picklable): run one (cell, mode) and write its JSON."""
    scan_name, gap, placement, mode, scans_root, masks_from, out, work = args
    f = run_path(Path(out), scan_name, gap, placement, mode)
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        res = run_cell(Path(scans_root) / scan_name, Path(masks_from), gap, placement, mode, Path(work))
    except Exception as e:                                                                  # noqa: BLE001
        res = {"scan": scan_name, "gap_deg": gap, "placement": placement, "mode": mode, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1, default=str))
    os.replace(tmp, f)
    return f"{f.name} {'ERROR ' + res['error'] if 'error' in res else 'ok %ss gate=%s' % (res['seconds'], res['gate']['why'])}"


def stage_jobs(stage: str):
    cs = cells()
    gate = [c for c in cs if c[1] == 0]
    arcs = [c for c in cs if c[1] > 0]
    pick = {"gate": gate, "arcs": arcs, "all": gate + arcs}[stage]
    return [(s, g, j, m) for (s, g, j) in pick for m in ("auto", "carve")]


def _gate_passed() -> bool:
    f = GATE_DIR / "identity_real.json"
    return f.exists() and json.loads(f.read_text()).get("status") == "PASS"


def _run_jobs(a, stage: str) -> None:
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    todo = []
    for s, g, j, m in stage_jobs(stage):
        f = run_path(a.out, s, g, j, m)
        if f.exists() and not (a.retry_errors and "error" in json.loads(f.read_text())):
            continue
        todo.append((s, g, j, m, str(a.scans_root), str(a.masks_from), str(a.out), str(a.work)))
    print(f"{len(todo)} jobs to run ({stage}), {a.workers} workers", flush=True)
    if not todo:
        return
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=mp.get_context("spawn")) as ex:
        for line in ex.map(_job, todo):
            print(line, flush=True)


def cmd_run(a) -> None:
    """gate: the gap-0 jobs; arcs: refused unless gate (a) passed; all: gate jobs, gate (a) check, then the arcs."""
    if a.stage == "gate":
        _run_jobs(a, "gate")
        return
    if a.stage == "all":
        _run_jobs(a, "gate")
        if cmd_gate(a) != 0:
            raise SystemExit("gate (a) did not pass: the arcs are not started")
    elif not _gate_passed():
        raise SystemExit(f"{GATE_DIR / 'identity_real.json'} is missing or does not say PASS: run gate (a) first (--stage gate, then the `gate` command)")
    _run_jobs(a, "arcs")


# ------------------------------------------------------------------------------------------------------------------------------ reading runs
def _load(out: Path, scan: str, gap: int, placement: int, mode: str) -> dict | None:
    f = run_path(out, scan, gap, placement, mode)
    return json.loads(f.read_text()) if f.exists() else None


def read_committed(cells_csv: Path = CELLS_CSV) -> dict:
    """{(scan id (15 characters), item): row} of the all-frame rows of results/corrfit_real/real_cells.csv."""
    return {(r["scan"], r["item"]): r for r in csv.DictReader(open(cells_csv)) if r["n"] == "all"}


def blend(vp: float, vc: float, w: float) -> float:
    from eval.voldial_r2a import log_blend
    return float(log_blend(np.array([vp]), np.array([vc]), w)[0])


def cell_rows(out: Path, scan: str, gap: int, placement: int, committed: dict) -> list[dict]:
    """One row per item of one cell, from its two run files (None when a run is missing or an error)."""
    ra, rc = _load(out, scan, gap, placement, "auto"), _load(out, scan, gap, placement, "carve")
    if ra is None or rc is None or "error" in ra or "error" in rc:
        return []
    cv = {i["name"]: i for i in rc["items"]}
    sub = ra["subset"]
    rows = []
    for it in ra["items"]:
        c = committed.get((scan[:15], it["name"]))
        if c is None or it["name"] not in cv:
            continue
        truth = float(c["truth_ml"])
        vs, vc, vp, env = it["volume_ml"], cv[it["name"]]["volume_ml"], it["volume_plane_ml"], it["volume_envelope_ml"]
        row = {"scan": scan[:15], "gap_deg": gap, "placement": placement, "n_frames_all": sub["n_frames"], "n_frames_kept": sub["n_kept"], "n_frames_run": ra["n_frames"],
               "sector_start_deg": sub["sector_start_deg"], "actual_gap_deg": sub["actual_gap_deg"], "full_gap_deg": sub["full_gap_deg"], "edge_margin_deg": sub["edge_margin_deg"],
               "reported_gap_deg": ra["reported_gap_deg"], "gate_why": ra["gate"]["why"], "gate_used": ra["gate"]["used"], "sigma_mm": ra["gate"]["sigma_mm"], "margin_mm": ra["gate"]["margin_mm"],
               "forced_carve_gate_why": rc["gate"]["why"], "item": it["name"], "truth_ml": truth, "stock_ml": vs, "carve_ml": vc, "plane_ml": vp, "envelope_ml": env,
               "plane_underside_ml": env - vp if env is not None and vp is not None else None, "carve_in_stock_run_ml": it.get("volume_carved_ml"),
               "bl075_ml": blend(vp, vc, 0.75), "bl05_ml": blend(vp, vc, 0.5)}
        for k in ESTIMATORS:
            row[f"err_{k}_pct"] = 100.0 * (row[f"{k}_ml"] / truth - 1.0)
        rows.append(row)
    return rows


def build_rows(out: Path, committed: dict) -> list[dict]:
    rows = []
    for s, g, j in cells():
        rows += cell_rows(out, s, g, j, committed)
    full = {(r["scan"], r["item"]): r for r in rows if r["gap_deg"] == 0}
    for r in rows:
        f = full.get((r["scan"], r["item"]))
        for k in ESTIMATORS:
            r[f"d_{k}_pts"] = r[f"err_{k}_pct"] - f[f"err_{k}_pct"] if f is not None else None        # change against the full scan of the same scan and item, percentage points
        r["d_sigma_mm"] = r["sigma_mm"] - f["sigma_mm"] if f is not None and r["sigma_mm"] is not None and f["sigma_mm"] is not None else None
    return rows


# ------------------------------------------------------------------------------------------------------------------------------ gate (a)
def cmd_gate(a) -> int:
    committed = read_committed()
    res = {"gate": "a: gap 0 on the real scans reproduces the all-frame rows of results/corrfit_real/real_cells.csv", "tolerance_ml": TOL_ML, "numbers": [], "missing": [], "bad": []}
    for scan in (SCAN_A, SCAN_B):
        ra, rc = _load(a.out, scan, 0, 0, "auto"), _load(a.out, scan, 0, 0, "carve")
        if ra is None or rc is None or "error" in ra or "error" in rc:
            res["missing"].append(scan)
            continue
        cv = {i["name"]: i for i in rc["items"]}
        for it in ra["items"]:
            c = committed.get((scan[:15], it["name"]))
            if c is None:
                continue
            pairs = {"stock_ml": it["volume_ml"], "carve_ml": cv[it["name"]]["volume_ml"], "plane_ml": it["volume_plane_ml"], "envelope_ml": it["volume_envelope_ml"]}
            for k, v in pairs.items():
                d = abs(float(v) - float(c[k]))
                res["numbers"].append({"scan": scan[:15], "item": it["name"], "key": k, "now": float(v), "committed": float(c[k]), "abs_diff_ml": d})
                if d > TOL_ML:
                    res["bad"].append(f"{scan[:15]} {it['name']} {k}: now {float(v):.9f} committed {float(c[k]):.9f}")
        res.setdefault("nominal_vs_reported_gap", {})[scan[:15]] = {"nominal_full_gap_deg": ra["subset"]["full_gap_deg"], "reported_gap_deg": ra["reported_gap_deg"], "gate_why": ra["gate"]["why"],
                                                                     "committed_why": next((r["why"] for (s, i), r in committed.items() if s == scan[:15]), None)}
    import platform
    import scipy
    res["env"] = {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "threads": os.environ.get("OMP_NUM_THREADS"), "executable": os.path.basename(os.path.dirname(os.path.dirname(os.sys.executable)))}
    try:
        import open3d
        res["env"]["open3d"] = open3d.__version__
    except Exception:                                                                      # noqa: BLE001
        res["env"]["open3d"] = None
    res["code_sha256"] = {f: CS.sha256_file(Path(__file__).with_name(f)) for f in ("covgap_subset.py", "covgap_real.py")}
    res["max_abs_diff_ml"] = max((n["abs_diff_ml"] for n in res["numbers"]), default=None)
    res["n_numbers"] = len(res["numbers"])
    res["status"] = "PASS" if len(res["numbers"]) == 16 and not res["bad"] and not res["missing"] else "STOP"
    GATE_DIR.mkdir(parents=True, exist_ok=True)
    (GATE_DIR / "identity_real.json").write_text(json.dumps(res, indent=1))
    print(res["status"], "max |diff| mL", res["max_abs_diff_ml"], "numbers", res["n_numbers"], "missing", res["missing"], "bad", res["bad"][:3])
    return 0 if res["status"] == "PASS" else 1


# ------------------------------------------------------------------------------------------------------------------------------ the verdict of 0.8.8 and the tables
def _mean(x):
    x = [v for v in x if v is not None and np.isfinite(v)]
    return float(np.mean(x)) if x else float("nan")


def verdict(rows: list[dict], gap: int = 150) -> dict:
    """The mechanical rule of docs/COV_GAP.md 0.8.8 on scan A at `gap`: per food the mean change of plane closing, the mean absolute change of the forced carve, the placement mean of the noise estimate against
    the full scan's; label 'holds' / 'rejected' / 'partial' (neither), or 'incomplete' when a food or a placement of gap 150 is missing."""
    foods = sorted({food for (scan, food) in read_committed() if scan == SCAN_A[:15]})           # BOTH foods of the weighed scan, from the committed cells (a food absent from the rows is incomplete, not skipped)
    per = {}
    for food in foods:
        arc = [r for r in rows if r["scan"] == SCAN_A[:15] and r["item"] == food and r["gap_deg"] == gap]
        full = next((r for r in rows if r["scan"] == SCAN_A[:15] and r["item"] == food and r["gap_deg"] == 0), None)
        if not arc or full is None:
            continue
        dp, dc = [r["d_plane_pts"] for r in arc], [r["d_carve_pts"] for r in arc]
        per[food] = {"n_placements": len(arc), "plane_change_mean_pts": _mean(dp), "plane_change_min_pts": float(np.min(dp)), "plane_change_max_pts": float(np.max(dp)),
                     "plane_abs_change_mean_pts": _mean(np.abs(dp)), "carve_change_mean_pts": _mean(dc), "carve_abs_change_mean_pts": _mean(np.abs(dc)),
                     "sigma_mean_mm": _mean([r["sigma_mm"] for r in arc]), "sigma_full_mm": full["sigma_mm"], "sigma_shift_mm": _mean([r["sigma_mm"] for r in arc]) - full["sigma_mm"]}
    ok = len(foods) > 0 and all(f in per and per[f]["n_placements"] == len(CS.placements("real")) for f in foods)
    holds = ok and all(v["plane_change_mean_pts"] <= -7.0 and v["carve_abs_change_mean_pts"] < 3.0 and abs(v["sigma_shift_mm"]) <= 0.5 for v in per.values())
    rejected = ok and all(v["plane_abs_change_mean_pts"] < 3.0 for v in per.values())
    label = "incomplete" if not ok else "holds" if holds else "rejected" if rejected else "partial"
    return {"gap_deg": gap, "per_food": per, "label": label, "complete": ok}


def verdict_sentence(v: dict) -> str:
    p = v["per_food"]
    nums = "; ".join(f"{f}: plane closing {d['plane_change_mean_pts']:+.1f} points (mean of {d['n_placements']} placements, min {d['plane_change_min_pts']:+.1f}, max {d['plane_change_max_pts']:+.1f}), forced carve mean |change| {d['carve_abs_change_mean_pts']:.1f} points, "
                     f"noise estimate {d['sigma_mean_mm']:.2f} mm against {d['sigma_full_mm']:.2f} mm" for f, d in p.items())
    lab = {"holds": "H1 holds for these scans", "rejected": "H1 is rejected for these scans", "partial": "H1 neither holds nor is rejected for these scans (partial)",
           "incomplete": "NO VERDICT: cells are missing"}[v["label"]]
    return f"{lab} (rule of docs/COV_GAP.md 0.8.8, scan A, gap {v['gap_deg']} degrees, change against the full scan): {nums}."


def _fmt(vals, nd=1, sign=False):
    vals = [v for v in vals if v is not None and np.isfinite(v)]
    if not vals:
        return "-"
    f = f"{{:+.{nd}f}}" if sign else f"{{:.{nd}f}}"
    return f"{f.format(np.mean(vals))} [{f.format(min(vals))}, {f.format(max(vals))}]"


def to_markdown(rows: list[dict]) -> str:
    gaps = sorted({r["gap_deg"] for r in rows if r["scan"] == SCAN_A[:15]})
    foods = sorted({r["item"] for r in rows if r["scan"] == SCAN_A[:15]})
    v = verdict(rows)
    L = ["# E-real: scan A (20261017_212836) restricted to arcs, scan B as it is (docs/COV_GAP.md 0.3, 0.8)", "",
         "Written by `python -m eval.covgap_real table` from `real_arcs.csv` (one row per cell and item) and the run files under `runs/`; nothing is typed in. Truth = weighed mass over a handbook density (not a measured volume). "
         "Signed error = 100 (V - V_true) / V_true; 'change' = signed error minus the signed error of the full scan (gap 0) of the same item, in percentage points; cells show mean [min, max] over the six placements of a gap. "
         "Gap 0 is the full scan (one cell, identical to the all-frame rows of `results/corrfit_real/real_cells.csv`: gate (a), `results/covgap/gates/identity_real.json`).", "",
         "## Verdict on the prediction of docs/COV_GAP.md 0.2", "", verdict_sentence(v) if v["complete"] else "Not all cells of gap 150 are done: " + json.dumps(v["per_food"]), ""]
    for food in foods:
        for title, key, sign in (("signed error (%)", "err_{}_pct", True), ("change against the full scan (points)", "d_{}_pts", True)):
            L += [f"## Scan A, {food}: {title}", "", "| estimator | " + " | ".join(f"G = {g}" for g in gaps) + " |", "|---|" + "---|" * len(gaps)]
            for k in ESTIMATORS:
                cells_ = []
                for g in gaps:
                    sel = [r[key.format(k)] for r in rows if r["scan"] == SCAN_A[:15] and r["item"] == food and r["gap_deg"] == g]
                    cells_.append(_fmt(sel, 1, sign))
                L.append(f"| {EST_LABEL[k]} | " + " | ".join(cells_) + " |")
            L.append("")
    L += ["## Scan A: frames, gaps and noise estimate per gap (mean [min, max] over the six placements)", "",
          "| nominal gap G | frames kept | actual gap of the kept frames (deg) | gap the pipeline reports (deg) | noise estimate (mm) | stock gate on carve |", "|---|---|---|---|---|---|"]
    for g in gaps:
        sel = [r for r in rows if r["scan"] == SCAN_A[:15] and r["gap_deg"] == g and r["item"] == foods[0]]
        rep = [r["reported_gap_deg"] for r in sel if r["reported_gap_deg"] is not None]
        L.append(f"| {g} | {_fmt([r['n_frames_kept'] for r in sel], 0)} | {_fmt([r['actual_gap_deg'] for r in sel], 1)} | {_fmt(rep, 1)}{'' if len(rep) == len(sel) else f' ({len(sel) - len(rep)} none)'} | "
                 f"{_fmt([r['sigma_mm'] for r in sel], 2)} | {sum(1 for r in sel if r['gate_used'])} / {len(sel)} |")
    L += ["", "## Scan A: plane-closing envelope and underside term by gap, mL (mean [min, max] over the six placements; scan B as it is is in the reference rows below)", "",
          "| food | quantity | " + " | ".join(f"G = {g}" for g in gaps) + " |", "|---|---|" + "---|" * len(gaps)]
    for food in foods:
        for label, key in (("envelope", "envelope_ml"), ("underside", "plane_underside_ml")):
            L.append(f"| {food} | {label} | " + " | ".join(_fmt([r[key] for r in rows if r["scan"] == SCAN_A[:15] and r["item"] == food and r["gap_deg"] == g], 1) for g in gaps) + " |")
    L += ["", "## Scan B (20261017_213105), as it is (reference rows)", "", "| item | frames | gap printed (deg) | noise estimate (mm) | " + " | ".join(f"{EST_LABEL[k]} err %" for k in ESTIMATORS) + " | envelope mL | underside mL |",
          "|---|---|---|---|" + "---|" * len(ESTIMATORS) + "---|---|"]
    for r in rows:
        if r["scan"] == SCAN_B[:15]:
            L.append(f"| {r['item']} | {r['n_frames_kept']} | {r['reported_gap_deg']} | {r['sigma_mm']:.2f} | " + " | ".join(f"{r[f'err_{k}_pct']:+.1f}" for k in ESTIMATORS) + f" | {r['envelope_ml']:.1f} | {r['plane_underside_ml']:.1f} |")
    L += ["", "## Scan A, full scan (gap 0) rows", "", "| item | frames | gap printed (deg) | noise estimate (mm) | " + " | ".join(f"{EST_LABEL[k]} err %" for k in ESTIMATORS) + " | envelope mL | underside mL |",
          "|---|---|---|---|" + "---|" * len(ESTIMATORS) + "---|---|"]
    for r in rows:
        if r["scan"] == SCAN_A[:15] and r["gap_deg"] == 0:
            L.append(f"| {r['item']} | {r['n_frames_kept']} | {r['reported_gap_deg']} | {r['sigma_mm']:.2f} | " + " | ".join(f"{r[f'err_{k}_pct']:+.1f}" for k in ESTIMATORS) + f" | {r['envelope_ml']:.1f} | {r['plane_underside_ml']:.1f} |")
    L.append("")
    return "\n".join(L)


def cmd_table(a) -> int:
    committed = read_committed()
    rows = build_rows(a.out, committed)
    done = {(r["scan"], r["gap_deg"], r["placement"]) for r in rows}
    n_cells = len(done)
    if not rows:
        raise SystemExit("no complete cell under " + str(a.out))
    cols = list(rows[0].keys())
    with open(Path(a.out) / "real_arcs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    (Path(a.out) / "real_arcs.md").write_text(to_markdown(rows))
    v = verdict(rows)
    (Path(a.out) / "verdict.json").write_text(json.dumps(v, indent=1))
    import platform
    import scipy
    prov = {"env": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "threads": os.environ.get("OMP_NUM_THREADS")},
            "code_sha256": {f: CS.sha256_file(Path(__file__).with_name(f)) for f in ("covgap_subset.py", "covgap_real.py")}, "cells_complete": n_cells, "cells_expected": len(cells()),
            "item_rows": len(rows), "note": "written by `table` in the environment that made the runs (the venv foodseg-cls on the machine that ran `run`); the run files themselves carry no environment"}
    try:
        import open3d
        prov["env"]["open3d"] = open3d.__version__
    except Exception:                                                                      # noqa: BLE001
        prov["env"]["open3d"] = None
    (Path(a.out) / "provenance.json").write_text(json.dumps(prov, indent=1))
    print(f"{len(rows)} item rows in {n_cells} cells of {len(cells())}; verdict:", v["label"])
    if n_cells < len(cells()):
        print(f"INCOMPLETE: {len(cells()) - n_cells} cells have no complete pair of runs", flush=True)
        return 1
    return 0


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--stage", default="all", choices=["gate", "arcs", "all"])
    r.add_argument("--workers", type=int, default=6)
    r.add_argument("--retry-errors", action="store_true")
    r.add_argument("--scans-root", type=Path, default=SCANS_ROOT)
    r.add_argument("--masks-from", type=Path, default=MASKS_ROOT)
    r.add_argument("--out", type=Path, default=OUT_DIR)
    r.add_argument("--work", type=Path, default=Path("/tmp/covgap_real_work"))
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
        for s, g, j in cells():
            print(s, g, j)
        print(len(cells()), "cells")


if __name__ == "__main__":
    main()
